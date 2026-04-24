import random

class LineupPredictor:
    """
    Predicts team formations and coaching strategies to adapt AI reasoning.
    In the future, this can be connected to real-time injury/suspension APIs 
    or deeper historical scraping. For V1, we deduce tactical intent from team stats and ELO.
    """

    # Baseline formation probabilities for modern football
    DEFAULT_FORMATIONS = ["4-3-3", "4-2-3-1", "3-5-2", "4-4-2", "5-3-2", "3-4-2-1"]

    @staticmethod
    def predict_tactics(team_stats, is_home, is_favorite, elo_diff):
        """
        Deduces the most likely formation and tactical strategy based on the matchup context.
        """
        possession_avg = team_stats.get("possession", 50)
        goals_scored = team_stats.get("goals_scored", 1.0)
        goals_conceded = team_stats.get("goals_conceded", 1.0)
        
        predicted_formation = "4-3-3" # Default
        playstyle = "Balanced"
        modifiers = {
            "xg_boost": 0.0,
            "defense_boost": 0.0,
            "possession_modifier": 0.0
        }

        # --- TACTICAL LOGIC TREE ---

        # 1. High Possession Dominators (Expected to dictate play)
        if possession_avg > 58:
            predicted_formation = random.choice(["4-3-3", "4-2-3-1"])
            playstyle = "Possession Dominant (Tiki-Taka / Control)"
            modifiers["possession_modifier"] += 5.0 # Will stubbornly hold the ball
            modifiers["xg_boost"] += 0.1 # Patient build-ups lead to quality chances
            
        # 2. Heavy Underdogs (Expected to park the bus)
        elif not is_favorite and elo_diff < -150:
            predicted_formation = random.choice(["5-3-2", "5-4-1", "3-5-2"])
            playstyle = "Low Block / Counter-Attack (Park the Bus)"
            modifiers["defense_boost"] += 0.3 # Harder to break down
            modifiers["xg_boost"] -= 0.1 # Fewer chances, relying on counters
            modifiers["possession_modifier"] -= 8.0 # Happy to concede possession
            
        # 3. Aggressive Pressing Teams (High scoring, but leaky)
        elif goals_scored > 1.8 and goals_conceded > 1.2:
            predicted_formation = random.choice(["4-3-3", "3-4-2-1"])
            playstyle = "High Press / High Output (Gegenpressing)"
            modifiers["xg_boost"] += 0.25 # Lots of chances created
            modifiers["defense_boost"] -= 0.15 # Vulnerable at the back
            
        # 4. Solid Defensive Units
        elif goals_conceded < 0.9:
            predicted_formation = random.choice(["4-4-2", "4-2-3-1"])
            playstyle = "Compact Midfield / Structured Defense"
            modifiers["defense_boost"] += 0.2
            
        # 5. Home Advantage Aggression
        if is_home and -50 <= elo_diff <= 100:
            # If it's a relatively close game, home team pushes slightly more
            if predicted_formation in ["4-4-2", "5-3-2"]:
                predicted_formation = "4-2-3-1" # Shift to more attacking shape
            playstyle += " + Home Aggression"
            modifiers["xg_boost"] += 0.05
            
        # Deduce a "Key Matchup" narrative
        key_player_type = LineupPredictor._guess_key_player(predicted_formation, playstyle)

        return {
            "formation": predicted_formation,
            "playstyle": playstyle,
            "key_player_role": key_player_type,
            "modifiers": modifiers
        }

    @staticmethod
    def _guess_key_player(formation, playstyle):
        if "5-" in formation or "Park the Bus" in playstyle:
            return "Defensive Anchors & Speedy Wingbacks"
        if "4-3-3" in formation or "Possession" in playstyle:
            return "Playmaking Pivot (Deep-lying #6) & Inside Forwards"
        if "4-2-3-1" in formation:
            return "Creative #10 (Attacking Midfielder)"
        if "Pressing" in playstyle:
            return "Box-to-Box Midfielders (High Stamina)"
        return "Target Man Striker & Crossing Wingers"

    @staticmethod
    def get_tactical_matchup(h_stats, a_stats):
        """
        Analyzes the clash between home and away strategies.
        Returns the tactical objects for both teams to be fed into the simulator.
        """
        h_elo = h_stats.get("elo", 1500)
        a_elo = a_stats.get("elo", 1500)
        
        h_tactics = LineupPredictor.predict_tactics(
            h_stats, is_home=True, is_favorite=(h_elo > a_elo), elo_diff=(h_elo - a_elo)
        )
        
        a_tactics = LineupPredictor.predict_tactics(
            a_stats, is_home=False, is_favorite=(a_elo > h_elo), elo_diff=(a_elo - h_elo)
        )
        
        # Generate a coaching narrative (The Clash)
        clash_narrative = f"Affrontement: {h_tactics['playstyle']} ({h_tactics['formation']}) vs {a_tactics['playstyle']} ({a_tactics['formation']})."
        
        # Determine macro game flow
        game_flow = "Équilibré"
        if "Possession" in h_tactics['playstyle'] and "Counter" in a_tactics['playstyle']:
            game_flow = "Domination stérile locale attendue face à un bloc bas vicieux."
        elif "Pressing" in h_tactics['playstyle'] and "Pressing" in a_tactics['playstyle']:
            game_flow = "Match très ouvert et chaotique (Heavy Metal Football)."
        elif "Compact" in h_tactics['playstyle'] and "Compact" in a_tactics['playstyle']:
            game_flow = "Guerre de tranchées toxique au milieu de terrain. Peu de buts attendus."

        return {
            "home_tactics": h_tactics,
            "away_tactics": a_tactics,
            "matchup_narrative": clash_narrative,
            "expected_game_flow": game_flow
        }

