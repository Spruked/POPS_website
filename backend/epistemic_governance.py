"""Website-scoped epistemic governance boundary.

The authoritative TPC, Correspondence Engine, and Doctrine v1 implementations
are not present in this checkout. This adapter makes that boundary explicit and
prevents the inference path from claiming they were consulted or silently
substituting a behavioral permission system for them.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GovernanceContext:
    tpc: str = "unavailable-authoritative-interface-not-present"
    correspondence: str = "unavailable-authoritative-interface-not-present"
    doctrine_v1: str = "unavailable-authoritative-interface-not-present"
    invariant: str = "Foundational epistemic governance may not be bypassed or substituted."

    def as_dict(self) -> dict[str, str]:
        return {
            "tpc": self.tpc,
            "correspondence_engine": self.correspondence,
            "doctrine_v1": self.doctrine_v1,
            "invariant": self.invariant,
        }


def context() -> GovernanceContext:
    return GovernanceContext()
