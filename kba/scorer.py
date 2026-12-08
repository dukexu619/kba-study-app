"""M4 - Familiarity scorer.

f(k | U) = sigmoid( alpha * S_emb + beta * S_prereq + gamma * S_evid + bias )

  S_evid   : direct evidence for k  = UKM mastery(k), centred to [-1, 1]
  S_prereq : prereq-coverage        = weighted mastery of k's prerequisites, centred
  S_emb    : embedding smoothing    = mastery of k's nearest known neighbours, centred

Weights (alpha, beta, gamma, bias) are config-set for the pilot and fitted on
calibration personas in the full run (see kba/calibration.py).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .concept_space import ConceptSpace
from .ukm import UKM


def _sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    e = math.exp(x)
    return e / (1.0 + e)


@dataclass
class ScorerWeights:
    alpha_emb: float = 1.2
    beta_prereq: float = 2.0
    gamma_evid: float = 3.0
    bias: float = -2.2


@dataclass
class FamiliarityScorer:
    cs: ConceptSpace
    w: ScorerWeights
    knn: int = 5

    def components(self, cid: str, ukm: UKM) -> Dict[str, float]:
        # direct evidence
        s_evid = 2.0 * ukm.mastery(cid) - 1.0
        # prerequisite coverage (mean mastery of direct prereqs; 1.0 if none)
        preqs = self.cs.direct_prereqs(cid)
        if preqs:
            s_prereq = 2.0 * (sum(ukm.mastery(p) for p in preqs) / len(preqs)) - 1.0
        else:
            s_prereq = 1.0
        # embedding smoothing: similarity-weighted mastery of neighbours
        nbrs = self.cs.neighbours(cid, k=self.knn)
        num = sum(max(sim, 0.0) * ukm.mastery(o) for o, sim in nbrs)
        den = sum(max(sim, 0.0) for _, sim in nbrs) or 1e-9
        s_emb = 2.0 * (num / den) - 1.0
        return {"emb": s_emb, "prereq": s_prereq, "evid": s_evid}

    def score(self, cid: str, ukm: UKM) -> float:
        c = self.components(cid, ukm)
        z = (
            self.w.alpha_emb * c["emb"]
            + self.w.beta_prereq * c["prereq"]
            + self.w.gamma_evid * c["evid"]
            + self.w.bias
        )
        return _sigmoid(z)

    def score_many(self, cids: List[str], ukm: UKM) -> Dict[str, float]:
        return {c: self.score(c, ukm) for c in cids}
