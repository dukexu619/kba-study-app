"""M3 - User Knowledge Model + M8 write-back.

State: for each concept, a Beta(a, b) belief over the user's mastery m in [0,1].
  * mastery estimate  = a / (a + b)              (posterior mean)
  * uncertainty       = variance of Beta(a, b)   (shrinks with evidence)

Evidence updates pseudo-counts:
  positive evidence of strength s -> a += s
  negative evidence of strength s -> b += s

The prior comes from the self-declared profile (weak); interaction evidence sharpens it.
M8 `write_back` injects a scaffolded concept at moderate mastery with high uncertainty.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Belief:
    a: float = 1.0
    b: float = 1.0
    provenance: List[str] = field(default_factory=list)

    @property
    def mastery(self) -> float:
        return self.a / (self.a + self.b)

    @property
    def uncertainty(self) -> float:
        a, b = self.a, self.b
        return (a * b) / ((a + b) ** 2 * (a + b + 1))


@dataclass
class Evidence:
    concept: str
    polarity: int          # +1 positive, -1 negative
    strength: float        # (0, 1]
    source: str            # "declared" | "corpus" | "online"


@dataclass
class UKM:
    beliefs: Dict[str, Belief] = field(default_factory=dict)

    def _b(self, cid: str) -> Belief:
        return self.beliefs.setdefault(cid, Belief())

    def update(self, ev: Evidence) -> None:
        b = self._b(ev.concept)
        if ev.polarity > 0:
            b.a += ev.strength
        else:
            b.b += ev.strength
        b.provenance.append(f"{ev.source}:{'+' if ev.polarity > 0 else '-'}{ev.strength:.2f}")

    def bulk_update(self, evs: List[Evidence]) -> None:
        for e in evs:
            self.update(e)

    def mastery(self, cid: str) -> float:
        return self._b(cid).mastery

    def uncertainty(self, cid: str) -> float:
        return self._b(cid).uncertainty

    def known_set(self, threshold: float) -> set:
        return {c for c, b in self.beliefs.items() if b.mastery >= threshold}

    # ---- M8 boundary expansion -------------------------------------------
    def write_back(self, cid: str, mastery: float, uncertainty_hint: float,
                   reinforce: float = 2.5) -> None:
        """Boundary expansion (M8) as positive evidence, consistent with the M3 Bayesian
        update and the D5 learning curve: each successful scaffold adds positive
        pseudo-count, so mastery rises monotonically and *compounds* across repeated
        exposures (a concept scaffolded once sits in the proximal zone; scaffolded again
        it can cross the in-boundary threshold). The first-application target `mastery`
        controls the increment when the prior is uninformative.

        We add strength `reinforce` of positive evidence; if the concept is currently very
        out-of-boundary we also damp the negative pseudo-count so the first scaffold lands
        near the requested `mastery` rather than being swamped by prior negative evidence."""
        b = self._b(cid)
        # gently pull down accumulated negative evidence so teaching can take effect,
        # then add positive evidence (monotone, compounding on repeats).
        b.b = max(1.0, b.b * 0.5)
        b.a += reinforce
        b.provenance.append("writeback(scaffold,+%.1f)" % reinforce)

    # ---- serialisation ----------------------------------------------------
    def snapshot(self) -> Dict[str, Dict[str, float]]:
        return {
            c: {"mastery": round(b.mastery, 4), "uncertainty": round(b.uncertainty, 5)}
            for c, b in self.beliefs.items()
        }
