"""Authentication-result and credential-validity state are modeled separately."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import re
from threading import RLock
from uuid import uuid4

from remnant.v4.core.events import EventJournal, EventType


class CredentialState(StrEnum):
    VALID = "valid"
    EXPIRED = "expired"
    REVOKED = "revoked"


class AuthenticationResultState(StrEnum):
    FRESH = "fresh"
    CACHED = "cached"
    DELAYED = "delayed"
    FAILED = "failed"


class AuthDecisionStatus(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    PENDING = "pending"


@dataclass(frozen=True, slots=True)
class AuthDecision:
    decision_id: str
    principal_label: str
    credential_state: CredentialState
    result_state: AuthenticationResultState
    status: AuthDecisionStatus
    reason: str
    evaluated_at: str


@dataclass(frozen=True, slots=True)
class _PrincipalAuthState:
    credential_state: CredentialState
    result_state: AuthenticationResultState


_CREDENTIAL_TRANSITIONS = {
    CredentialState.VALID: {CredentialState.EXPIRED, CredentialState.REVOKED},
    CredentialState.EXPIRED: {CredentialState.VALID, CredentialState.REVOKED},
    CredentialState.REVOKED: {CredentialState.VALID},
}
_RESULT_TRANSITIONS = {
    AuthenticationResultState.FRESH: {
        AuthenticationResultState.CACHED,
        AuthenticationResultState.DELAYED,
        AuthenticationResultState.FAILED,
    },
    AuthenticationResultState.CACHED: {
        AuthenticationResultState.FRESH,
        AuthenticationResultState.DELAYED,
        AuthenticationResultState.FAILED,
    },
    AuthenticationResultState.DELAYED: {
        AuthenticationResultState.FRESH,
        AuthenticationResultState.CACHED,
        AuthenticationResultState.FAILED,
    },
    AuthenticationResultState.FAILED: {AuthenticationResultState.FRESH},
}


class AuthStateController:
    """Deterministic test controller; never stores actual credentials or tokens.

    Credential validity and authentication-result cache state are independent.
    In particular, a cached successful result cannot override an expired or
    revoked credential.
    """

    def __init__(self, journal: EventJournal | None = None) -> None:
        self.journal = journal if journal is not None else EventJournal()
        self._states: dict[str, _PrincipalAuthState] = {}
        self._lock = RLock()

    @staticmethod
    def _principal(principal: str) -> str:
        if not isinstance(principal, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", principal):
            raise ValueError("principal must be a safe 1-128 character synthetic label")
        return principal

    def register(
        self,
        principal: str,
        *,
        credential_state: CredentialState = CredentialState.VALID,
        result_state: AuthenticationResultState = AuthenticationResultState.FRESH,
    ) -> None:
        principal = self._principal(principal)
        if not isinstance(credential_state, CredentialState):
            raise TypeError("credential_state must be a CredentialState")
        if not isinstance(result_state, AuthenticationResultState):
            raise TypeError("result_state must be an AuthenticationResultState")
        with self._lock:
            if principal in self._states:
                raise ValueError(f"principal {principal!r} is already registered")
            self._states[principal] = _PrincipalAuthState(credential_state, result_state)
            self.journal.record(
                EventType.AUTH_STATE_CHANGED,
                principal_label=principal,
                metadata={
                    "change": "registered",
                    "identity_validity": credential_state.value,
                    "result_state": result_state.value,
                },
            )

    def set_credential_state(self, principal: str, new_state: CredentialState) -> None:
        principal = self._principal(principal)
        if not isinstance(new_state, CredentialState):
            raise TypeError("new_state must be a CredentialState")
        with self._lock:
            current = self._require(principal)
            if new_state == current.credential_state:
                return
            if new_state not in _CREDENTIAL_TRANSITIONS[current.credential_state]:
                raise ValueError(
                    f"invalid credential transition: {current.credential_state.value} -> {new_state.value}"
                )
            self._states[principal] = _PrincipalAuthState(new_state, current.result_state)
            self.journal.record(
                EventType.AUTH_STATE_CHANGED,
                principal_label=principal,
                metadata={
                    "change": "credential",
                    "previous_state": current.credential_state.value,
                    "current_state": new_state.value,
                    "result_state": current.result_state.value,
                },
            )

    def set_result_state(
        self, principal: str, new_state: AuthenticationResultState
    ) -> None:
        principal = self._principal(principal)
        if not isinstance(new_state, AuthenticationResultState):
            raise TypeError("new_state must be an AuthenticationResultState")
        with self._lock:
            current = self._require(principal)
            if new_state == current.result_state:
                return
            if new_state not in _RESULT_TRANSITIONS[current.result_state]:
                raise ValueError(
                    f"invalid authentication-result transition: {current.result_state.value} -> {new_state.value}"
                )
            self._states[principal] = _PrincipalAuthState(current.credential_state, new_state)
            self.journal.record(
                EventType.AUTH_STATE_CHANGED,
                principal_label=principal,
                metadata={
                    "change": "authentication_result",
                    "previous_state": current.result_state.value,
                    "current_state": new_state.value,
                    "identity_validity": current.credential_state.value,
                },
            )

    def evaluate(
        self,
        principal: str,
        *,
        request_id: str | None = None,
        admission: bool = False,
    ) -> AuthDecision:
        if type(admission) is not bool:
            raise TypeError("admission must be a boolean")
        principal = self._principal(principal)
        if request_id is not None and (not isinstance(request_id, str) or not request_id.strip()):
            raise ValueError("request_id must be a non-empty string or None")
        with self._lock:
            state = self._states.get(principal)
            if state is None:
                credential_state = CredentialState.REVOKED
                result_state = AuthenticationResultState.FAILED
                status = AuthDecisionStatus.DENY
                reason = "principal is not registered"
            else:
                credential_state = state.credential_state
                result_state = state.result_state
                if credential_state is CredentialState.REVOKED:
                    status = AuthDecisionStatus.DENY
                    reason = "credential is revoked; cached authentication cannot override revocation"
                elif credential_state is CredentialState.EXPIRED:
                    status = AuthDecisionStatus.DENY
                    reason = "credential is expired; cached authentication cannot override expiry"
                elif result_state is AuthenticationResultState.DELAYED:
                    status = AuthDecisionStatus.PENDING
                    reason = "authentication helper result is pending"
                elif result_state is AuthenticationResultState.FAILED:
                    status = AuthDecisionStatus.DENY
                    reason = "authentication helper rejected or failed the request"
                else:
                    status = AuthDecisionStatus.ALLOW
                    reason = "credential is valid and authentication result is successful"

            decision = AuthDecision(
                decision_id=uuid4().hex,
                principal_label=principal,
                credential_state=credential_state,
                result_state=result_state,
                status=status,
                reason=reason,
                evaluated_at=datetime.now(timezone.utc).isoformat(),
            )
            self.journal.record(
                EventType.AUTH_ADMISSION_DECIDED if admission else EventType.AUTHENTICATION_EVALUATED,
                request_id=request_id or decision.decision_id,
                principal_label=principal,
                metadata={
                    "component": "authentication_controller",
                    "identity_validity": credential_state.value,
                    "result_state": result_state.value,
                    "decision": status.value,
                },
            )
            return decision

    def admit(self, principal: str, *, request_id: str) -> AuthDecision:
        """Evaluate a principal before the request may join or create a flight."""
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")
        return self.evaluate(principal, request_id=request_id, admission=True)

    def snapshot(self, principal: str) -> tuple[CredentialState, AuthenticationResultState]:
        principal = self._principal(principal)
        with self._lock:
            state = self._require(principal)
            return state.credential_state, state.result_state

    def _require(self, principal: str) -> _PrincipalAuthState:
        try:
            return self._states[principal]
        except KeyError as exc:
            raise KeyError(f"principal {principal!r} is not registered") from exc
