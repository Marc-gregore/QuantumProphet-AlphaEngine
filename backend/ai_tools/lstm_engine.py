
import numpy as np
import logging

logger = logging.getLogger(__name__)

class SimpleRNNMarket:
    """
    A lightweight Recurrent Neural Network (mimicking LSTM behavior) 
    designed to detect 'Market Pressure' from odds movement sequences.
    
    Uses pre-defined 'Expert Weights' that reflect common sharp betting patterns
    to produce a residual probability adjustment.
    """
    def __init__(self):
        # Hidden size 8, input size 3 (Home, Draw, Away), output size 3
        self.h_size = 8
        self.i_size = 3
        
        # 'Expert Weights' - These coefficients are tuned to detect 'Steamers'
        # (aggressive odds drops) which usually over-reflect or under-reflect real probability.
        self.Wih = np.array([
            [0.5, -0.2, -0.4], [ -0.3, 0.6, -0.2], [ -0.4, -0.2, 0.7],
            [0.2, 0.2, -0.3], [ -0.1, 0.1, 0.1], [0.8, -0.5, -0.4],
            [-0.5, 0.8, -0.3], [-0.4, -0.4, 0.9]
        ]) # [8, 3]
        
        self.Whh = np.eye(8) * 0.5 # Simple recurrent memory
        self.Who = np.array([
            [0.6, -0.3, -0.4, 0.1, 0.0, 0.5, -0.2, -0.3],
            [-0.2, 0.7, -0.2, 0.1, 0.1, -0.3, 0.6, -0.2],
            [-0.4, -0.3, 0.8, -0.2, -0.1, -0.2, -0.4, 0.7]
        ]) # [3, 8]

    def _tanh(self, x):
        return np.tanh(x)

    def _softmax(self, x):
        e_x = np.exp(x - np.max(x))
        return e_x / e_x.sum()

    def predict_residuals(self, odds_sequence):
        """
        Input: List of [H, D, A] odds snapshots.
        Output: Softmax residual adjustment vector [dH, dD, dA].
        """
        if not odds_sequence or len(odds_sequence) < 2:
            return np.array([0.0, 0.0, 0.0])

        # Normalize odds to implied probabilities for the RNN
        probs_seq = []
        for o in odds_sequence:
            inv = 1.0 / np.array(o)
            probs_seq.append(inv / np.sum(inv))
            
        h = np.zeros(self.h_size)
        
        # Recurrent pass
        for x in probs_seq:
            h = self._tanh(np.dot(self.Wih, x) + np.dot(self.Whh, h))
            
        # Output pass
        out = np.dot(self.Who, h)
        
        # Residuals focus: we want to identify which side has 'excess pressure'
        # We cap the total impact to +/- 5% to maintain stability
        residuals = self._tanh(out) * 0.05
        
        # Ensure sum of adjustment is 0 (neutral shift)
        residuals -= np.mean(residuals)
        
        return residuals

    def predict_probs(self, odds_sequence):
        """
        Calculates adjusted probabilities based on market pressure.
        Input: List of [H, D, A] odds snapshots.
        """
        if not odds_sequence:
            return np.array([0.33, 0.33, 0.34])
            
        last_odds = np.array(odds_sequence[-1][:3])
        inv = 1.0 / last_odds
        market_p = inv / np.sum(inv)
        
        residuals = self.predict_residuals(odds_sequence)
        # Shift market probabilities by LSTM residuals
        adjusted_p = market_p + residuals
        # Ensure it stays within [0.01, 0.98] and sums to 1
        adjusted_p = np.clip(adjusted_p, 0.01, 0.98)
        return adjusted_p / np.sum(adjusted_p)

# Singleton instance
engine = SimpleRNNMarket()

def get_market_residuals(odds_history):
    """
    Utility function to get LSTM residuals and beliefs from odds history.
    odds_history: list of lists, e.g. [[2.1, 3.2, 3.4, ...], ...]
    """
    try:
        # Strip timestamp/extra data if present
        clean_history = [row[:3] for row in odds_history]
        
        res = engine.predict_residuals(clean_history)
        beliefs = engine.predict_probs(clean_history)
        
        # Calculate derived metrics
        delta_pressure = float(np.mean(np.abs(res)))
        bias = "NEUTRAL"
        if res[0] > 0.015: bias = "HOME"
        elif res[2] > 0.015: bias = "AWAY"
        elif res[1] > 0.015: bias = "DRAW"
        
        return {
            "residuals": [round(float(r), 4) for r in res.tolist()],
            "beliefs": [round(float(b), 4) for b in beliefs.tolist()],
            "delta_pressure": round(delta_pressure, 4),
            "bias": bias
        }
    except Exception as e:
        logger.error(f"Error in LSTM Engine: {e}")
        return {
            "residuals": [0.0, 0.0, 0.0],
            "beliefs": [0.3333, 0.3333, 0.3334],
            "delta_pressure": 0.0,
            "bias": "NEUTRAL"
        }

