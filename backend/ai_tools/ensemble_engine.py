import numpy as np
from scipy.stats import poisson
import json
import os

class EnsembleEngine:
    """
    The Brain Cluster: Unifies multiple independent models into a single 1X2 probability vector.
    Architecture: Models -> Ensemble -> Monte Carlo
    """
    
    @staticmethod
    def get_dixon_coles_probs(mu_h, mu_a, rho=0.18):
        """
        Standalone Dixon-Coles 1X2 probability calculation.
        mu_h, mu_a: Expected goals for home and away.
        rho: Correlation factor.
        """
        # Maximum goals to consider for probability summation
        max_g = 10
        p_matrix = np.outer(poisson.pmf(range(max_g), mu_h), poisson.pmf(range(max_g), mu_a))
        
        # Apply Dixon-Coles correction for low scores (0-0, 0-1, 1-0, 1-1)
        # Correction factors
        tau = np.ones((max_g, max_g))
        tau[0, 0] = 1 - (mu_h * mu_a * rho)
        tau[0, 1] = 1 + (mu_h * rho)
        tau[1, 0] = 1 + (mu_a * rho)
        tau[1, 1] = 1 - rho
        
        # Ensure tau is positive (extreme mu can cause negative tau)
        tau = np.clip(tau, 0.01, None)
        
        p_matrix_dc = p_matrix * tau
        p_matrix_dc /= p_matrix_dc.sum() # Re-normalize
        
        p_h = np.sum(np.tril(p_matrix_dc, -1))
        p_d = np.sum(np.diag(p_matrix_dc))
        p_a = np.sum(np.triu(p_matrix_dc, 1))
        
        return p_h, p_d, p_a

    _weights_cache = None

    @staticmethod
    def calculate_ensemble_1x2(models_output, league_id=None, league_name=None):
        """
        Aggregates outputs from multiple models with dynamic weights.
        """
        # Default Weights
        weights = {
            'poisson': 0.15,
            'dixon_coles': 0.20,
            'elo': 0.10,
            'xgboost': 0.40,
            'nn': 0.15
        }
        
        # Load and Cache Weights
        if EnsembleEngine._weights_cache is None:
            weight_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model_weights.json")
            if os.path.exists(weight_file):
                try:
                    with open(weight_file, 'r') as f:
                        EnsembleEngine._weights_cache = json.load(f)
                except Exception as e:
                    print(f"âš ï¸ Ensemble: Error loading weights: {e}")
                    EnsembleEngine._weights_cache = {}
            else:
                EnsembleEngine._weights_cache = {}

        # Lookup Optimized Weights
        weights_db = EnsembleEngine._weights_cache
        league_name_str = str(league_name) if league_name else ""
        
        found_optimized = False
        if league_id and str(league_id) in weights_db:
            weights = weights_db[str(league_id)]
            found_optimized = True
        elif league_name_str in weights_db:
            weights = weights_db[league_name_str]
            found_optimized = True
        
        # Only print occasionally to avoid log flooding during backtests
        if found_optimized and not os.environ.get('BACKTEST_MODE'):
            print(f"ðŸ§  ENSEMBLE: Using optimized weights for {league_id or league_name}")
        
        e_h, e_d, e_a = 0.0, 0.0, 0.0
        total_weight = 0.0
        
        for name, probs in models_output.items():
            if probs and len(probs) == 3:
                w = weights.get(name, 0.0)
                e_h += probs[0] * w
                e_d += probs[1] * w
                e_a += probs[2] * w
                total_weight += w
        
        if total_weight > 0:
            # Calculate Confidence Score (Agreement between XGB and NN)
            xgb_h, xgb_d, xgb_a = models_output.get('xgboost', (0.33, 0.33, 0.34))
            nn_h, nn_d, nn_a = models_output.get('nn', (0.33, 0.33, 0.34))
            
            xgb_pick = 'H' if xgb_h > xgb_d and xgb_h > xgb_a else ('A' if xgb_a > xgb_d else 'D')
            nn_pick = 'H' if nn_h > nn_d and nn_h > nn_a else ('A' if nn_a > nn_d else 'D')
            
            confidence = 0.5
            if xgb_pick == nn_pick:
                confidence = 0.8 # High confidence when AI models agree
                # Apply slight boost to the agreed outcome
                if xgb_pick == 'H': e_h *= 1.05
                elif xgb_pick == 'A': e_a *= 1.05
                elif xgb_pick == 'D': e_d *= 1.05

            p_h = e_h / total_weight
            p_d = e_d / total_weight
            p_a = e_a / total_weight
            
            # Normalize
            total = p_h + p_d + p_a
            return p_h/total, p_d/total, p_a/total
        else:
            return 0.33, 0.33, 0.34 # Default fallback
            
    @staticmethod
    def get_reasoning_trace(models_output, ensemble_p):
        """
        Generates a human-readable trace of the ensemble's decision.
        """
        trace = ["ðŸ§  ENSEMBLE REASONING TRACE:"]
        for name, probs in models_output.items():
            if probs:
                p_h, p_d, p_a = probs
                pick_idx = np.argmax([p_h, p_d, p_a])
                dominance = "DOMICILE" if pick_idx == 0 else ("NUL" if pick_idx == 1 else "EXTÃ‰RIEUR")
                trace.append(f" - {name.upper()}: {dominance} (H:{p_h:.1%}, D:{p_d:.1%}, A:{p_a:.1%})")
        
        e_h, e_d, e_a = ensemble_p
        trace.append(f"ðŸ FINAL ENSEMBLE: H:{e_h:.1%}, D:{e_d:.1%}, A:{e_a:.1%}")
        return trace

