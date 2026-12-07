"""Pairwise identity-dimension interaction probes.

This module runs a controlled 2x2 factorial probe for each requested pair.
It records fingerprints and conditional response-change indicators only; raw
probe values and response content are never retained.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Callable

from remnant.v4.identity.discovery import (
    IdentityDimension,
    IdentityDiscoveryEngine,
    ProbeRequest,
    ProbeResponse,
    ProbeSender,
    ResponseFingerprint,
)


@dataclass(frozen=True, slots=True)
class FactorialCell:
    first_level: str
    second_level: str
    fingerprint: ResponseFingerprint


@dataclass(frozen=True, slots=True)
class PairwiseInteractionResult:
    first_dimension: str
    second_dimension: str
    cells: tuple[FactorialCell, ...]
    first_effect_changes_by_second_level: tuple[bool, bool]
    second_effect_changes_by_first_level: tuple[bool, bool]
    interaction_observed: bool


class PairwiseInteractionDiscovery:
    """Run 2x2 factorial probes for selected pairs of identity dimensions."""

    def __init__(self, engine: IdentityDiscoveryEngine | None = None) -> None:
        self.engine = engine or IdentityDiscoveryEngine()

    async def discover(
        self,
        baseline_request: ProbeRequest,
        dimensions: tuple[IdentityDimension, ...] | list[IdentityDimension],
        sender: ProbeSender,
        *,
        pairs: tuple[tuple[str, str], ...] | list[tuple[str, str]] | None = None,
    ) -> tuple[PairwiseInteractionResult, ...]:
        if not isinstance(baseline_request, ProbeRequest):
            raise TypeError("baseline_request must be a ProbeRequest")
        if not callable(sender):
            raise TypeError("sender must be an async callable")
        if not isinstance(dimensions, (tuple, list)) or len(dimensions) < 2:
            raise ValueError("at least two identity dimensions are required")
        if any(not isinstance(item, IdentityDimension) for item in dimensions):
            raise TypeError("dimensions must contain IdentityDimension values")
        by_name = {item.name: item for item in dimensions}
        if len(by_name) != len(dimensions):
            raise ValueError("dimension names must be unique")

        if pairs is None:
            selected_pairs = tuple(combinations(by_name, 2))
        else:
            if not isinstance(pairs, (tuple, list)) or not pairs:
                raise ValueError("pairs must be a non-empty sequence")
            selected_pairs = tuple(tuple(pair) for pair in pairs)
            if any(len(pair) != 2 for pair in selected_pairs):
                raise ValueError("each pair must contain exactly two dimension names")
            if any(a == b or a not in by_name or b not in by_name for a, b in selected_pairs):
                raise ValueError("each pair must reference two distinct known dimensions")
            normalized = [tuple(sorted(pair)) for pair in selected_pairs]
            if len(normalized) != len(set(normalized)):
                raise ValueError("duplicate dimension pairs are not allowed")

        results = []
        for first_name, second_name in selected_pairs:
            first = by_name[first_name]
            second = by_name[second_name]
            levels = (
                (("baseline", first.baseline_value), ("variant", first.variant_value)),
                (("baseline", second.baseline_value), ("variant", second.variant_value)),
            )
            fingerprints: dict[tuple[str, str], ResponseFingerprint] = {}
            for first_level, first_value in levels[0]:
                for second_level, second_value in levels[1]:
                    request = self.engine._apply(baseline_request, first, first_value)
                    request = self.engine._apply(request, second, second_value)
                    response = await sender(request)
                    if not isinstance(response, ProbeResponse):
                        raise TypeError("sender must return ProbeResponse")
                    fingerprints[(first_level, second_level)] = self.engine._fingerprint(response)

            f00 = fingerprints[("baseline", "baseline")]
            f10 = fingerprints[("variant", "baseline")]
            f01 = fingerprints[("baseline", "variant")]
            f11 = fingerprints[("variant", "variant")]
            first_effects = (f00 != f10, f01 != f11)
            second_effects = (f00 != f01, f10 != f11)
            interaction = first_effects[0] != first_effects[1] or second_effects[0] != second_effects[1]
            cells = tuple(
                FactorialCell(a, b, fingerprints[(a, b)])
                for a in ("baseline", "variant")
                for b in ("baseline", "variant")
            )
            results.append(PairwiseInteractionResult(
                first_name, second_name, cells, first_effects, second_effects, interaction
            ))
        return tuple(results)
