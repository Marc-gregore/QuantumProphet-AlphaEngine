import numpy as np

class PortfolioOptimizer:
    def __init__(self, bankroll_fraction=0.1):
        self.bankroll_fraction = bankroll_fraction # Max risk per portfolio batch

    def optimize_bets(self, active_bets):
        """
        active_bets: List of dicts {id, fixture_id, prob, odd, edge, label}
        Returns: List of bets with 'optimized_stake' percentage
        """
        if not active_bets:
            return []

        # 1. Group by Fixture to prevent overexposure (De-correlation)
        fixture_groups = {}
        for bet in active_bets:
            fid = bet.get('fixture_id', bet.get('id'))
            if fid not in fixture_groups:
                fixture_groups[fid] = []
            fixture_groups[fid].append(bet)

        results = []
        total_full_kelly = 0
        
        for fid, group in fixture_groups.items():
            # If multiple bets in same fixture (e.g. 1X2 and O/U), pick the best edge only
            # This protects against correlated losses in a single chaotic match
            best_in_fixture = max(group, key=lambda x: x['edge'])
            
            p = best_in_fixture['prob']
            b = best_in_fixture['odd'] - 1
            if b <= 0: continue
            
            q = 1 - p
            kelly_f = (b * p - q) / b
            
            # Apply Safety Shrinkage for Portfolio Correlation
            # Multi-bet Kelly typically requires smaller stakes than single-bet Kelly
            kelly_f *= 0.75 

            if kelly_f > 0:
                best_in_fixture['full_kelly'] = kelly_f
                total_full_kelly += kelly_f
                results.append(best_in_fixture)

        if not results:
            return []

        # 2. Normalize to fit our bankroll_fraction
        # If we have 10 bets, we don't want to bet the house.
        scaling_factor = self.bankroll_fraction / max(total_full_kelly, self.bankroll_fraction)
        
        for bet in results:
            bet['optimized_stake'] = round(bet['full_kelly'] * scaling_factor * 100, 2)
            # Hard limit: No single portfolio bet above 2.5%
            bet['optimized_stake'] = min(2.5, bet['optimized_stake'])
            
        return results

    def suggest_combos(self, active_bets, min_odd=1.5, max_legs=3):
        """
        FEATURE 6: ANTI-CORRELATION COMBOS
        Ensures combo legs are from DIFFERENT leagues to minimize variance correlation.
        """
        if len(active_bets) < 2:
            return []
            
        # Filter bets with decent odds
        candidates = [b for b in active_bets if b.get('odd', 0) >= min_odd]
        candidates = sorted(candidates, key=lambda x: x.get('edge', 0), reverse=True)
        
        combos = []
        used_leagues = set()
        chosen_legs = []
        
        for bet in candidates:
            league = bet.get('league', 'Unknown')
            if league not in used_leagues:
                chosen_legs.append(bet)
                used_leagues.add(league)
            
            if len(chosen_legs) >= max_legs:
                break
                
        if len(chosen_legs) >= 2:
            total_odd = np.prod([b['odd'] for b in chosen_legs])
            total_prob = np.prod([b['prob'] for b in chosen_legs])
            combos.append({
                "legs": chosen_legs,
                "total_odd": round(total_odd, 2),
                "composite_prob": round(total_prob, 4),
                "type": f"Anti-Correlation Combo ({len(chosen_legs)} legs)"
            })
            
        return combos

# Global Instance
portfolio_optimizer = PortfolioOptimizer()

