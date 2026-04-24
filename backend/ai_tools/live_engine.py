import math

def calculate_live_probabilities(pre_xg_h: float, pre_xg_a: float, current_score_h: int, current_score_a: int, minute: int, rho: float = -0.05):
    """
    Recalculates match probabilities dynamically based on the current score and elapsed time.
    Uses a Time-Decay model to determine remaining expected goals (xG_rest),
    then applies the Bivariate Dixon-Coles model to find the probabilities of all remaining outcomes.
    These outcomes are then added to the current score to evaluate the Final Match Probability (1X2 & O/U).
    """
    
    # 1. Calculate time remaining (assuming 94 mins average total time with stoppage)
    total_time = 94.0
    elapsed = float(minute)
    
    # Cap elapsed at 99% to avoid zero-division or 0 probability matrices breaking the math
    if elapsed >= total_time:
        elapsed = total_time - 0.5 
        
    time_remaining = total_time - elapsed
    
    # Simple linear decay for remaining xG
    # Note: In professional models, goals increase slightly toward the end of halves (U-shape curve).
    # For now, a linear decay weighted by remaining time is a robust approximation.
    time_factor = time_remaining / total_time
    
    # If a team is losing toward the end, they push up, increasing both their xG and the opponent's counter-attack xG.
    # We apply a slight "Game State" multiplier if the game is not tied and > 70th min.
    game_state_multi_h = 1.0
    game_state_multi_a = 1.0
    
    if elapsed > 70:
        if current_score_h < current_score_a: # Home losing
            game_state_multi_h = 1.15 # Pushes for equalizer
            game_state_multi_a = 1.25 # Huge counter-attack threat
        elif current_score_h > current_score_a: # Away losing
            game_state_multi_a = 1.15
            game_state_multi_h = 1.25
            
    rest_xg_h = max(0.01, pre_xg_h * time_factor * game_state_multi_h)
    rest_xg_a = max(0.01, pre_xg_a * time_factor * game_state_multi_a)
    
    # 2. Get the matrix of remaining goals
    from ai_tools.bivariate_engine import BivariateEngine
    remaining_matrix = BivariateEngine.calculate_exact_score_matrix(rest_xg_h, rest_xg_a, rho=rho, max_goals=6)
    
    # 3. Map remaining goals to final score probabilities
    final_1x2 = {"home": 0.0, "draw": 0.0, "away": 0.0}
    final_ou_25 = {"over_2_5": 0.0, "under_2_5": 0.0}
    
    for score_str, prob_rest in remaining_matrix.items():
        if score_str == "Other":
            # For "Other", we assume a proportional split based on current dynamics, 
            # or just slightly favor the team with higher rest xG.
            if rest_xg_h > rest_xg_a:
                final_1x2["home"] += prob_rest
            else:
                final_1x2["away"] += prob_rest
            final_ou_25["over_2_5"] += prob_rest # Other usually implies high scores
            continue
            
        try:
            h_str, a_str = score_str.split("-")
            h, a = int(h_str), int(a_str)
        except:
            continue
            
        final_h = current_score_h + h
        final_a = current_score_a + a
        
        # 1X2 market
        if final_h > final_a:
            final_1x2["home"] += prob_rest
        elif final_h == final_a:
            final_1x2["draw"] += prob_rest
        else:
            final_1x2["away"] += prob_rest
            
        # Over/Under 2.5
        if (final_h + final_a) > 2.5:
            final_ou_25["over_2_5"] += prob_rest
        else:
            final_ou_25["under_2_5"] += prob_rest

    # Normalize to ensure exactly 1.0 (sometimes matrix truncation loses 0.001%)
    total_1x2 = sum(final_1x2.values())
    if total_1x2 > 0:
        final_1x2 = {k: v/total_1x2 for k, v in final_1x2.items()}
        
    total_ou = sum(final_ou_25.values())
    if total_ou > 0:
        final_ou_25 = {k: v/total_ou for k, v in final_ou_25.items()}

    return {
        "rest_xg": {"home": rest_xg_h, "away": rest_xg_a},
        "1x2": final_1x2,
        "goals": final_ou_25
    }

def calculate_live_ev(live_probs: dict, live_odds: dict):
    """
    Computes the Expected Value (EV) of live odds based on the live Time-Decay probabilities.
    """
    ev_market = {}
    
    # 1X2 EV
    if '1x2' in live_probs and live_odds:
        ev_market['home_win'] = (live_probs['1x2'].get('home', 0) * live_odds.get('home_win', 0)) - 1 if live_odds.get('home_win') else 0
        ev_market['draw'] = (live_probs['1x2'].get('draw', 0) * live_odds.get('draw', 0)) - 1 if live_odds.get('draw') else 0
        ev_market['away_win'] = (live_probs['1x2'].get('away', 0) * live_odds.get('away_win', 0)) - 1 if live_odds.get('away_win') else 0
        
    # O/U 2.5 EV
    if 'goals' in live_probs and live_odds:
        ev_market['over_2_5'] = (live_probs['goals'].get('over_2_5', 0) * live_odds.get('over_2_5', 0)) - 1 if live_odds.get('over_2_5') else 0
        ev_market['under_2_5'] = (live_probs['goals'].get('under_2_5', 0) * live_odds.get('under_2_5', 0)) - 1 if live_odds.get('under_2_5') else 0

    return ev_market

