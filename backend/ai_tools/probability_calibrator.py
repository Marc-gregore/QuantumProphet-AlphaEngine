from __future__ import annotations

from typing import Dict, List


def _clamp(v: float, lo: float = 1e-6, hi: float = 1.0 - 1e-6) -> float:
    return max(lo, min(hi, float(v)))


class BinaryBinningCalibrator:
    def __init__(self, n_bins: int = 20, min_count_per_bin: int = 20):
        self.n_bins = max(5, int(n_bins))
        self.min_count_per_bin = max(1, int(min_count_per_bin))
        self.bin_probs: List[float] = [0.5 for _ in range(self.n_bins)]
        self.global_rate: float = 0.5
        self.fitted: bool = False

    def _bin_idx(self, p: float) -> int:
        x = _clamp(p, 0.0, 1.0)
        idx = int(x * self.n_bins)
        return min(self.n_bins - 1, idx)

    def fit(self, probs: List[float], labels: List[int]) -> "BinaryBinningCalibrator":
        if not probs or not labels or len(probs) != len(labels):
            self.fitted = False
            return self
        self.global_rate = sum(int(y) for y in labels) / max(1, len(labels))
        counts = [0 for _ in range(self.n_bins)]
        sums = [0 for _ in range(self.n_bins)]
        for p, y in zip(probs, labels):
            b = self._bin_idx(float(p))
            counts[b] += 1
            sums[b] += int(y)
        for i in range(self.n_bins):
            if counts[i] >= self.min_count_per_bin:
                self.bin_probs[i] = sums[i] / counts[i]
            else:
                self.bin_probs[i] = self.global_rate
        self.fitted = True
        return self

    def predict_one(self, p: float) -> float:
        if not self.fitted:
            return _clamp(p)
        return _clamp(self.bin_probs[self._bin_idx(p)])


class OVR1x2Calibrator:
    def __init__(self, n_bins: int = 20, min_count_per_bin: int = 20):
        self.home = BinaryBinningCalibrator(n_bins=n_bins, min_count_per_bin=min_count_per_bin)
        self.draw = BinaryBinningCalibrator(n_bins=n_bins, min_count_per_bin=min_count_per_bin)
        self.away = BinaryBinningCalibrator(n_bins=n_bins, min_count_per_bin=min_count_per_bin)
        self.fitted = False

    def fit(self, probs_triplets: List[List[float]], outcomes: List[str]) -> "OVR1x2Calibrator":
        if not probs_triplets or not outcomes or len(probs_triplets) != len(outcomes):
            self.fitted = False
            return self
        self.home.fit([p[0] for p in probs_triplets], [1 if o == "home" else 0 for o in outcomes])
        self.draw.fit([p[1] for p in probs_triplets], [1 if o == "draw" else 0 for o in outcomes])
        self.away.fit([p[2] for p in probs_triplets], [1 if o == "away" else 0 for o in outcomes])
        self.fitted = True
        return self

    def predict_one(self, p_home: float, p_draw: float, p_away: float) -> Dict[str, float]:
        if not self.fitted:
            s = max(1e-9, p_home + p_draw + p_away)
            return {"home": p_home / s, "draw": p_draw / s, "away": p_away / s}
        ch = self.home.predict_one(p_home)
        cd = self.draw.predict_one(p_draw)
        ca = self.away.predict_one(p_away)
        s = max(1e-9, ch + cd + ca)
        return {"home": ch / s, "draw": cd / s, "away": ca / s}


class SegmentedOVR1x2Calibrator:
    def __init__(self, n_bins: int = 20, min_count_per_bin: int = 20, min_segment_samples: int = 250):
        self.n_bins = n_bins
        self.min_count_per_bin = min_count_per_bin
        self.min_segment_samples = max(50, int(min_segment_samples))
        self.global_cal = OVR1x2Calibrator(n_bins=n_bins, min_count_per_bin=min_count_per_bin)
        self.segment_cals: Dict[str, OVR1x2Calibrator] = {}
        self.fitted = False

    def fit(self, probs_triplets: List[List[float]], outcomes: List[str], segments: List[str]) -> "SegmentedOVR1x2Calibrator":
        if not probs_triplets or not outcomes or len(probs_triplets) != len(outcomes) or len(segments) != len(outcomes):
            self.fitted = False
            return self
        self.global_cal.fit(probs_triplets, outcomes)
        grouped_probs: Dict[str, List[List[float]]] = {}
        grouped_outcomes: Dict[str, List[str]] = {}
        for p, y, s in zip(probs_triplets, outcomes, segments):
            key = str(s)
            grouped_probs.setdefault(key, []).append(p)
            grouped_outcomes.setdefault(key, []).append(y)
        self.segment_cals = {}
        for seg, arr in grouped_probs.items():
            if len(arr) < self.min_segment_samples:
                continue
            cal = OVR1x2Calibrator(n_bins=self.n_bins, min_count_per_bin=self.min_count_per_bin)
            cal.fit(arr, grouped_outcomes[seg])
            if cal.fitted:
                self.segment_cals[seg] = cal
        self.fitted = True
        return self

    def predict_one(self, p_home: float, p_draw: float, p_away: float, segment: str) -> Dict[str, float]:
        if not self.fitted:
            s = max(1e-9, p_home + p_draw + p_away)
            return {"home": p_home / s, "draw": p_draw / s, "away": p_away / s}
        cal = self.segment_cals.get(str(segment)) or self.global_cal
        return cal.predict_one(p_home, p_draw, p_away)
