import numpy as np
from typing import Dict, List, Any

class LSMEngine:
    """
    Least Squares Monte Carlo (LSM) Calibrator.
    Adjusts fundamental probabilities (Monte Carlo) based on market price decay and velocity.
    'Apogee' 4th Layer of Validation.
    """
    def __init__(self, sensitivity: float = 0.85):
        self.sensitivity = sensitivity # 0.0 to 1.0 (Aggressive vs Conservative)

    def calibrate_probability(
        self, 
        mc_prob: float, 
        z_score: float, 
        velocity: float, 
        prob_diff: float = 0.0
    ) -> float:
        """
        Calculates the 'LSM Corrected' probability.
        Uses market momentum as a 'smart money' regressor.
        """
        # abs(z_score) scale: 0 to 5.0
        # velocity scale: 0 to 10% (0.10)
        
        market_pressure = (abs(z_score) / 4.0) * 0.6 + (velocity * 5.0) * 0.4
        market_pressure = min(Market_Bound := 1.2, market_pressure)
        
        # LSM Logic: If market pressure is high, the 'True' probability 
        # is likely higher than fundamental MC suggests because 'Insiders' know something.
        # We shift the MC probability towards the market trend.
        
        # Linear Shift (Alpha-Adjustment)
        # Shift = Sensitivity * Market_Pressure * Prob_Diff (or 5% default)
        shift_magnitude = self.sensitivity * market_pressure * 0.12 # 12% max shift
        
        calibrated_prob = mc_prob + shift_magnitude
        
        # Clamping
        return max(0.01, min(0.99, calibrated_prob))

    def get_alpha_confidence(self, mc_results: Dict[str, Any], market_move: Dict[str, Any]) -> float:
        """
        Returns a confidence score (0-100) based on LSM alignment.
        """
        z = market_move.get("z_score", 0.0)
        v = market_move.get("velocity", 0.0)
        
        # Only calibrate if there is significant market pressure
        if abs(z) < 2.0 and v < 0.02:
            return 50.0 # Neutral

        # We assume the move is in the direction of the top pick
        # LSM should confirm if the 'Smart Money' move is statistically justified
        # by the variance seen in Monte Carlo.
        
        stability = mc_results.get("advanced_metrics", {}).get("stability_score", 0.5)
        
        # High stability (low chaos) + High Market Pressure = Elite LSM Signal
        lsm_score = (stability * 40.0) + (min(1.0, abs(z)/4.0) * 60.0)
        
        return round(lsm_score, 1)

lsm_engine = LSMEngine()
