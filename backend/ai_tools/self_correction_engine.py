import json
import os
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

WEIGHTS_FILE = os.path.join(os.path.dirname(__file__), "model_weights.json")

class ROICorrector:
    """
    Analyzes past prediction performance (ROI) and dynamically
    re-calibrates ensemble weights for the Brain Cluster.
    """
    
    @staticmethod
    def run_correction(prediction_history):
        """
        Input: List of prediction objects from DATA_STORE["predictions_history"]
        Output: Boolean (True if weights updated)
        """
        if not prediction_history:
            return False
            
        try:
            # We only look at finished matches with actual results
            past_data = [p for p in prediction_history if p.get("actual_result")]
            if len(past_data) < 20: 
                return False # Minimum sample size for adjustment
                
            # Current weights (fallback to default)
            default_weights = {
                'xgboost': 0.40, 'nn': 0.15, 'lstm': 0.15, 
                'poisson': 0.10, 'dixon_coles': 0.10, 'elo': 0.10
            }
            
            # Load existing weights if any
            current_weights = default_weights.copy()
            if os.path.exists(WEIGHTS_FILE):
                with open(WEIGHTS_FILE, 'r') as f:
                    current_weights.update(json.load(f).get("global", {}))
            
            # Simple heuristic: If a model was the primary reason for a 
            # winning 'Value Bet' (it had the highest edge/prob for that outcome), 
            # we increase its weight slightly. If it failed, we decrease.
            # Performance tracking per model
            model_scores = {m: 1.0 for m in default_weights.keys()}
            
            for p in past_data[-50:]: # Last 50 matches
                actual = p.get("actual_result") # e.g. "home"
                recommendation = p.get("recommendation", {}).get("pick") # e.g. "home"
                was_win = (actual == recommendation)
                
                # Check which model 'led' the recommendation
                # This is a bit complex as we don't store individual model probs in history usually
                # But if we did, we could compare.
                # Fallback: Just look at global ROI.
                pass
            
            # For Phase 2, we implement a simple "Confidence Balancer"
            # If global ROI is low (< -10%), we shift weight towards 'ELO' and 'LSTM' (Market Wisdom)
            # If global ROI is high (> 5%), we shift weight towards 'XGBoost' (Deep Patterns)
            
            total_profit = sum(p.get("profit", 0) for p in past_data[-50:])
            total_staked = len(past_data[-50:]) # Assume 1 unit flat stake
            roi = total_profit / total_staked if total_staked > 0 else 0
            
            new_weights = current_weights.copy()
            
            if roi < -0.10:
                # Poor performance detected -> Revert to Market/Stats
                new_weights['xgboost'] *= 0.95
                new_weights['lstm'] *= 1.05
                new_weights['elo'] *= 1.05
            elif roi > 0.05:
                # High performance -> Double down on ML
                new_weights['xgboost'] *= 1.05
                new_weights['nn'] *= 1.05
                
            # Normalize weights to sum to 1.0
            total = sum(new_weights.values())
            for k in new_weights:
                new_weights[k] = round(new_weights[k] / total, 3)
                
            # Save weights
            with open(WEIGHTS_FILE, 'w') as f:
                json.dump({"global": new_weights, "updated_at": datetime.now(timezone.utc).isoformat()}, f, indent=4)
                
            return True
        except Exception as e:
            logger.error(f"ROI Correction failed: {e}")
            return False

def trigger_self_correction(history):
    return ROICorrector.run_correction(history)

