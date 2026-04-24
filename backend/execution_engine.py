import json
import os
import time
from datetime import datetime, timezone
from broker_robinhood import RobinhoodBroker
from ai_tools.risk_engine import RiskEngine

# Configuration
TRADE_LOG_PATH = os.path.join(os.path.dirname(__file__), "trade_log.json")
MAX_EXPOSURE_PCT = 0.05 # Max 5% per trade
PAPER_TRADING_ENABLED = os.getenv("PAPER_TRADING_MODE", "True") == "True"

class ExecutionEngine:
    """
    Bridge between ValueBet signals and the Broker.
    Handles staking logic and trade recording.
    """
    
    def __init__(self):
        self.broker = RobinhoodBroker(paper_mode=PAPER_TRADING_ENABLED)
        self.risk_engine = RiskEngine()
        self._ensure_log_exists()
        
    def _ensure_log_exists(self):
        if not os.path.exists(TRADE_LOG_PATH):
            with open(TRADE_LOG_PATH, 'w') as f:
                json.dump([], f)

    def log_trade(self, entry):
        """Records a trade in the local history."""
        try:
            with open(TRADE_LOG_PATH, 'r') as f:
                history = json.load(f)
            
            history.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "paper_mode": PAPER_TRADING_ENABLED,
                **entry
            })
            
            with open(TRADE_LOG_PATH, 'w') as f:
                json.dump(history, f, indent=4)
        except Exception as e:
            print(f"⚠️ [Execution] Logging failed: {e}")

    def execute_trade_signal(self, signal):
        """
        signal format from main.py:
        {
            "id": "match_id",
            "teams": {"home": "Team A", "away": "Team B"},
            "proba": {"home_win": 0.55, ...},
            "odds": {"home_win": 2.15, ...},
            "pick": "home_win"
        }
        """
        pick = signal.get("pick")
        match_id = signal.get("id")
        
        if not pick or not match_id:
            print("⚠️ [Execution] Invalid signal received.")
            return False

        # 1. Fetch current bankroll (buying power)
        bankroll = self.broker.get_buying_power()
        if bankroll < 10.0:
            print(f"🛑 [Execution] Insufficient buying power: ${bankroll}")
            return False

        # 2. Calculate Stake using Kelly Criterion
        prob = signal["proba"].get(pick, 0.0)
        odds = signal["odds"].get(pick, 1.0)
        
        risk_calc = self.risk_engine.calculate_kelly_stake(prob, odds, bankroll=bankroll)
        stake_usd = risk_calc["stake_amount"]
        edge = risk_calc["edge"]

        print(f"🎯 [Execution] Signal Detected: {signal['teams']['home']} vs {signal['teams']['away']}")
        print(f"📊 [Execution] Pick: {pick} | Prob: {prob*100:.1f}% | Odds: {odds} | Edge: {edge}%")
        print(f"💰 [Execution] Recommended Stake: ${stake_usd}")

        if stake_usd <= 0:
            print("🚫 [Execution] Stake is 0 or negative. Passing.")
            return False

        # 3. Execution
        # Note: We need a mapping from team/match to a symbol (ticker) 
        # for real Robinhood stock/crypto execution.
        # For now, we use a placeholder symbol or the match ID.
        symbol = signal["teams"].get("home", "BET_SIGNAL") # Placeholder
        
        order_res = self.broker.place_order(symbol, stake_usd)
        
        # 4. Record
        self.log_trade({
            "match_id": match_id,
            "teams": signal["teams"],
            "pick": pick,
            "odds": odds,
            "prob": prob,
            "edge": edge,
            "stake": stake_usd,
            "status": order_res["status"],
            "broker_id": order_res.get("id"),
            "error": order_res.get("message")
        })
        
        return order_res["status"] == "success"

if __name__ == "__main__":
    # Test execution flow
    engine = ExecutionEngine()
    test_signal = {
        "id": "test_123",
        "teams": {"home": "Arsenal", "away": "Chelsea"},
        "proba": {"home_win": 0.60},
        "odds": {"home_win": 2.10},
        "pick": "home_win"
    }
    engine.execute_trade_signal(test_signal)

