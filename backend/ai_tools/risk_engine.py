import numpy as np

class RiskEngine:
    """
    Syndicate-level Risk Management Engine.
    Uses Fractional Kelly Criterion to determine optimal stake sizes while protecting bankroll.
    """
    
    @staticmethod
    def calculate_kelly_stake(proba, odds, bankroll=1000.0, initial_bankroll=1000.0, fraction=0.25, min_edge=0.04):
        """
        Calculates the recommended bet size using Fractional Kelly with Dynamic Safety Filters.
        
        Args:
            proba (float): AI-calculated probability (buffer adjusted).
            odds (float): Decimal odds.
            bankroll (float): Current bankroll.
            initial_bankroll (float): Starting bankroll for drawdown tracking.
            fraction (float): Base Kelly fraction (e.g., 0.25).
            min_edge (float): Minimum threshold for betting (Safety Buffer).
        """
        if odds <= 1.0:
            return {"stake_percent": 0.0, "stake_amount": 0.0, "edge": 0.0, "recommendation": "PASS (Invalid Odds)"}

        # 1. Calculate Raw Edge
        b = odds - 1
        edge = (proba * odds) - 1
        
        # 2. Dynamic Drawdown Scaling (Defense Mechanism)
        current_drawdown = (initial_bankroll - bankroll) / initial_bankroll if initial_bankroll > 0 else 0
        
        adjusted_fraction = fraction
        if current_drawdown > 0.15: # 15% Loss
            adjusted_fraction = fraction * 0.5 # Reduce risk by half
            drawdown_alert = True
        else:
            drawdown_alert = False

        # 3. Apply Safety Thresholds
        if edge < min_edge:
            return {
                "stake_percent": 0.0, 
                "stake_amount": 0.0, 
                "edge": float(round(edge, 4)), 
                "recommendation": f"PASS (Edge {edge*100:.1f}% below {min_edge*100:.1f}% buffer)"
            }
            
        # 4. Kelly Formula
        full_kelly = edge / b
        suggested_stake_pct = full_kelly * adjusted_fraction
        
        # Max cap at 3% per bet for Wealth Protection (reduced from 5%)
        suggested_stake_pct = min(0.03, suggested_stake_pct)
        
        stake_amount = bankroll * suggested_stake_pct
        
        # 5. Categorize Quality
        if edge > 0.12:
            rec = "ELITE VALUE"
        elif edge > 0.07:
            rec = "SECURE VALUE"
        else:
            rec = "STANDARD VALUE"
            
        if drawdown_alert:
            rec += " (DEFENSIVE MODE)"
            
        return {
            "stake_percent": float(round(suggested_stake_pct * 100, 2)),
            "stake_amount": float(round(stake_amount, 2)),
            "edge": float(round(edge * 100, 2)),
            "recommendation": rec,
            "drawdown_level": round(current_drawdown * 100, 2)
        }

    @staticmethod
    def check_global_stop_loss(current_bankroll, initial_bankroll, daily_stop_loss=0.05, total_stop_loss=0.20):
        """
        Global "Kill-Switch" logic.
        daily_stop_loss: Stops if 5% lost today.
        total_stop_loss: Stops if 20% lost total.
        """
        total_loss_pct = (initial_bankroll - current_bankroll) / initial_bankroll if initial_bankroll > 0 else 0
        
        if total_loss_pct >= total_stop_loss:
            return True, f"🔴 GLOBAL STOP-LOSS TRIGGERED: Loss {total_loss_pct*100:.1f}% >= {total_stop_loss*100:.1f}% limit."
            
        # Daily stop loss would require tracking starting bankroll of the day in DB/State
        return False, "✅ Risk levels within acceptable bounds."

    @staticmethod
    def calculate_hedge_stake(original_bet_amount, original_odds, hedge_odds):
        """
        Calculates the amount to bet on the opposite outcome to guarantee a result or minimize loss.
        """
        # Simplistic "Sure-win" hedge: Hedge_Amount = (Original_Bet * Original_Odds) / Hedge_Odds
        hedge_amount = (original_bet_amount * original_odds) / hedge_odds
        
        # Profit if hedged: (Original_Bet * Original_Odds) - Original_Bet - Hedge_Amount
        guaranteed_profit = (original_bet_amount * original_odds) - original_bet_amount - hedge_amount
        
        return {
            "hedge_amount": round(hedge_amount, 2),
            "guaranteed_profit": round(guaranteed_profit, 2),
            "is_profitable": guaranteed_profit > 0
        }

if __name__ == "__main__":
    # Test cases
    engine = RiskEngine()
    # 55% prob on 2.10 odds
    print(f"Test 1 (55% on 2.10): {engine.calculate_kelly_stake(0.55, 2.10)}")
    # 40% prob on 3.50 odds (Big Underdog Value)
    print(f"Test 2 (40% on 3.50): {engine.calculate_kelly_stake(0.40, 3.50)}")
    # 60% prob on 1.50 odds (No Value/Margin)
    print(f"Test 3 (60% on 1.50): {engine.calculate_kelly_stake(0.60, 1.50)}")

