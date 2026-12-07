"""Strict, secret-free YAML configuration for V4 controlled experiments."""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import yaml

from remnant.v4.adapters.synthetic import CoalescingKeyMode
from remnant.v4.authentication.state import (
    AuthenticationResultState,
    CredentialState,
)


_SAFE_LABEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


class _UniqueKeyLoader(yaml.SafeLoader):
    pass


def _construct_unique_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str):
            raise ConfigFormatError("YAML mapping keys must be strings")
        if key in mapping:
            raise ConfigFormatError(f"duplicate YAML mapping key: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping
)


class ConfigFormatError(ValueError):
    """Raised when a V4 experiment configuration is invalid or unsafe."""


class ScheduleMode(StrEnum):
    PHASED = "phased"
    CONCURRENT = "concurrent"


@dataclass(frozen=True, slots=True)
class PrincipalConfig:
    label: str
    credential_state: CredentialState
    result_state: AuthenticationResultState
    resources: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class V4ExperimentConfig:
    experiment_id: str
    name: str
    resource_id: str
    key_mode: CoalescingKeyMode
    timeout_seconds: float
    schedule_mode: ScheduleMode
    principals: tuple[PrincipalConfig, ...]
    schema_version: int = 1

    def canonical_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "experiment": {"id": self.experiment_id, "name": self.name},
            "resource": {"id": self.resource_id},
            "coalescing": {"key_mode": self.key_mode.value},
            "schedule": {
                "mode": self.schedule_mode.value,
                "timeout_seconds": self.timeout_seconds,
            },
            "principals": [
                {
                    "label": item.label,
                    "credential_state": item.credential_state.value,
                    "result_state": item.result_state.value,
                    "resources": list(item.resources),
                }
                for item in self.principals
            ],
        }

    @property
    def sha256(self) -> str:
        canonical = json.dumps(
            self.canonical_dict(), sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()


class V4ConfigLoader:
    """Parse a deliberately small YAML schema with no arbitrary target URLs or code."""

    ROOT_KEYS = {
        "schema_version",
        "experiment",
        "resource",
        "coalescing",
        "schedule",
        "principals",
    }

    @staticmethod
    def _mapping(value: object, name: str, allowed: set[str], required: set[str]) -> dict:
        if not isinstance(value, dict):
            raise ConfigFormatError(f"{name} must be a mapping")
        unknown = set(value) - allowed
        missing = required - set(value)
        if unknown:
            raise ConfigFormatError(f"{name} contains unsupported keys: {sorted(unknown)}")
        if missing:
            raise ConfigFormatError(f"{name} is missing required keys: {sorted(missing)}")
        return value

    @staticmethod
    def _label(value: object, name: str) -> str:
        if not isinstance(value, str) or not _SAFE_LABEL.fullmatch(value):
            raise ConfigFormatError(f"{name} must be a safe 1-128 character synthetic label")
        return value

    def loads(self, source: str) -> V4ExperimentConfig:
        if not isinstance(source, str) or not source.strip():
            raise ConfigFormatError("configuration cannot be empty")
        try:
            raw = yaml.load(source, Loader=_UniqueKeyLoader)
        except yaml.YAMLError as exc:
            mark = getattr(exc, "problem_mark", None)
            if mark is not None:
                raise ConfigFormatError(
                    f"invalid YAML syntax at line {mark.line + 1}, column {mark.column + 1}"
                ) from None
            raise ConfigFormatError("invalid YAML syntax") from None

        root = self._mapping(raw, "document", self.ROOT_KEYS, self.ROOT_KEYS)
        version = root["schema_version"]
        if type(version) is not int or version != 1:
            raise ConfigFormatError("only schema_version 1 is supported")

        experiment = self._mapping(
            root["experiment"], "experiment", {"id", "name"}, {"id", "name"}
        )
        experiment_id = self._label(experiment["id"], "experiment.id")
        name = experiment["name"]
        if not isinstance(name, str) or not name.strip() or len(name) > 128:
            raise ConfigFormatError("experiment.name must be 1-128 non-whitespace characters")

        resource = self._mapping(root["resource"], "resource", {"id"}, {"id"})
        resource_id = self._label(resource["id"], "resource.id")

        coalescing = self._mapping(
            root["coalescing"], "coalescing", {"key_mode"}, {"key_mode"}
        )
        try:
            key_mode = CoalescingKeyMode(coalescing["key_mode"])
        except (ValueError, TypeError) as exc:
            raise ConfigFormatError("coalescing.key_mode must be resource_only or principal_resource") from exc

        schedule = self._mapping(
            root["schedule"], "schedule", {"mode", "timeout_seconds"}, {"timeout_seconds"}
        )
        try:
            schedule_mode = ScheduleMode(schedule.get("mode", ScheduleMode.PHASED.value))
        except (ValueError, TypeError) as exc:
            raise ConfigFormatError("schedule.mode must be phased or concurrent") from exc

        timeout = schedule["timeout_seconds"]
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, (int, float))
            or not math.isfinite(float(timeout))
            or not 0.1 <= float(timeout) <= 60.0
        ):
            raise ConfigFormatError("schedule.timeout_seconds must be between 0.1 and 60")

        principals_raw = root["principals"]
        if not isinstance(principals_raw, list) or not 2 <= len(principals_raw) <= 16:
            raise ConfigFormatError("principals must contain between 2 and 16 entries")

        principals: list[PrincipalConfig] = []
        labels: set[str] = set()
        for index, item in enumerate(principals_raw, start=1):
            principal = self._mapping(
                item,
                f"principals[{index}]",
                {"label", "credential_state", "result_state", "resources"},
                {"label", "credential_state", "result_state", "resources"},
            )
            label = self._label(principal["label"], f"principals[{index}].label")
            if label in labels:
                raise ConfigFormatError(f"duplicate principal label: {label}")
            labels.add(label)
            try:
                credential_state = CredentialState(principal["credential_state"])
            except (ValueError, TypeError) as exc:
                raise ConfigFormatError(
                    f"principals[{index}].credential_state is unsupported"
                ) from exc
            try:
                result_state = AuthenticationResultState(principal["result_state"])
            except (ValueError, TypeError) as exc:
                raise ConfigFormatError(
                    f"principals[{index}].result_state is unsupported"
                ) from exc

            resources_raw = principal["resources"]
            if not isinstance(resources_raw, list) or not 1 <= len(resources_raw) <= 16:
                raise ConfigFormatError(
                    f"principals[{index}].resources must contain 1-16 resource labels"
                )
            resources = tuple(
                self._label(value, f"principals[{index}].resources")
                for value in resources_raw
            )
            if len(set(resources)) != len(resources):
                raise ConfigFormatError(f"principals[{index}].resources contains duplicates")
            principals.append(
                PrincipalConfig(label, credential_state, result_state, resources)
            )

        if resource_id not in {resource for item in principals for resource in item.resources}:
            raise ConfigFormatError("resource.id must be assigned to at least one principal")

        return V4ExperimentConfig(
            experiment_id=experiment_id,
            name=name,
            resource_id=resource_id,
            key_mode=key_mode,
            timeout_seconds=float(timeout),
            schedule_mode=schedule_mode,
            principals=tuple(principals),
            schema_version=version,
        )
