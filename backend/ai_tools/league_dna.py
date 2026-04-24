from typing import Dict, Any

class LeagueDNA:
    """
    League DNA Profiler.
    Applies statistical weighting modifiers based on the intrinsic tactical characteristics of different leagues.
    """

    @staticmethod
    def _normalize_league_name(league: str) -> str:
        return league.lower().replace('-', ' ').strip()

    @classmethod
    def get_league_profile(cls, league_name: str) -> Dict[str, float]:
        """
        Returns a dictionary of modifiers for the given league.
        Default is 1.0 (no modification).
        
        Keys:
        - home_advantage_modifier: > 1.0 increases home win probability.
        - draw_modifier: > 1.0 increases draw probability.
        - xg_multiplier: > 1.0 increases expected goals (more offensive).
        - btts_modifier: > 1.0 increases Both Teams To Score probability.
        """
        league_norm = cls._normalize_league_name(league_name)

        # -------------------------------------------------------------
        # DEFAULT BASELINE
        # -------------------------------------------------------------
        profile = {
            "home_advantage_modifier": 1.0,
            "draw_modifier": 1.0,
            "xg_multiplier": 1.0,
            "btts_modifier": 1.0,
            "profile_name": "Standard"
        }

        # -------------------------------------------------------------
        # SOUTH AMERICA (Massive home advantage, gritty games)
        # -------------------------------------------------------------
        if "brazil" in league_norm or "serie a (brazil" in league_norm or "argentina" in league_norm or "colombia" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.15, # Hard to play away in LATAM
                "draw_modifier": 1.10,          # High draw rate
                "xg_multiplier": 0.85,          # Lower scoring overall
                "btts_modifier": 0.90,
                "profile_name": "South American Grinder"
            })

        # -------------------------------------------------------------
        # HIGH SCORING / OPEN LEAGUES (Eredivisie, Bundesliga, MLS)
        # -------------------------------------------------------------
        elif "eredivisie" in league_norm or "netherlands" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.05,
                "draw_modifier": 0.85,
                "xg_multiplier": 1.25,          # Extreme attacking football
                "btts_modifier": 1.20,
                "profile_name": "Eredivisie Open Play"
            })
        elif "bundesliga" in league_norm and "germany" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.05,
                "draw_modifier": 0.90,
                "xg_multiplier": 1.15,          # Gegenpressing, high transition goals
                "btts_modifier": 1.15,
                "profile_name": "Bundesliga Transition"
            })
        elif "mls" in league_norm or "major league soccer" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.15, # Travel distances are huge
                "draw_modifier": 0.90,
                "xg_multiplier": 1.10,
                "btts_modifier": 1.15,
                "profile_name": "MLS High Pace & Travel"
            })

        # -------------------------------------------------------------
        # TACTICAL / LOW SCORING (Serie A, Serie B, Ligue 2)
        # -------------------------------------------------------------
        elif "serie b" in league_norm or ("italy" in league_norm and "b" in league_norm):
            profile.update({
                "home_advantage_modifier": 1.05,
                "draw_modifier": 1.25,          # One of the highest draw rates in Europe
                "xg_multiplier": 0.80,          # Very defensive
                "btts_modifier": 0.85,
                "profile_name": "Catenaccio Block"
            })
        elif "ligue 2" in league_norm or ("france" in league_norm and "2" in league_norm):
            profile.update({
                "home_advantage_modifier": 1.05,
                "draw_modifier": 1.22,          # Very high draw rate
                "xg_multiplier": 0.85,
                "btts_modifier": 0.85,
                "profile_name": "Ligue 2 Tactical Combat"
            })
        elif "serie a" in league_norm and "italy" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.03,
                "draw_modifier": 1.05,
                "xg_multiplier": 0.95,          # Slightly lower than avg goals, highly tactical
                "btts_modifier": 0.95,
                "profile_name": "Modern Serie A"
            })
        elif "ligue 1" in league_norm and "france" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.05,
                "draw_modifier": 1.08,          # Quite physical, many draws
                "xg_multiplier": 0.95,
                "btts_modifier": 0.95,
                "profile_name": "Ligue 1 Physical Combat"
            })

        # -------------------------------------------------------------
        # PREMIER LEAGUE / CHAMPIONSHIP
        # -------------------------------------------------------------
        elif "premier league" in league_norm and "england" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.0, # Very neutralized home advantage recently
                "draw_modifier": 0.95,          # High win rate for top teams
                "xg_multiplier": 1.08,          # High intensity, many goals
                "btts_modifier": 1.05,
                "profile_name": "EPL High Intensity"
            })
        elif "championship" in league_norm and "england" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.08, # Tough away grounds
                "draw_modifier": 1.10,          # Very competitive, high equality
                "xg_multiplier": 0.95,
                "btts_modifier": 0.98,
                "profile_name": "EFL Championship Grind"
            })

        # -------------------------------------------------------------
        # LA LIGA (Spain)
        # -------------------------------------------------------------
        elif "la liga" in league_norm and "spain" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.05,
                "draw_modifier": 1.10,          # Surprisingly high draw rate
                "xg_multiplier": 0.90,          # Lower scoring than Bundesliga/EPL
                "btts_modifier": 0.90,
                "profile_name": "La Liga Technical Control"
            })

        # -------------------------------------------------------------
        # SCANDINAVIAN / SUMMER LEAGUES (Eliteserien, Allsvenskan)
        # -------------------------------------------------------------
        elif "eliteserien" in league_norm or "allsvenskan" in league_norm:
            profile.update({
                "home_advantage_modifier": 1.10, # Weather and artificial pitches
                "draw_modifier": 0.95,
                "xg_multiplier": 1.15,
                "btts_modifier": 1.10,
                "profile_name": "Nordic Open Play"
            })

        return profile

    @classmethod
    def apply_dna_to_probabilities(cls, prob_dict: Dict[str, float], league_name: str) -> Dict[str, float]:
        """
        Takes raw 1X2 probabilities (and others if present, like btts, xg) 
        and adjusts them according to the league's DNA, renormalizing to ensure sum(1X2) == 1.0.
        """
        profile = cls.get_league_profile(league_name)
        
        # If no modification needed, return original
        if profile["profile_name"] == "Standard":
            return prob_dict
            
        adjusted_probs = dict(prob_dict)
        
        # Apply 1X2 Modifications
        if "home_win" in adjusted_probs and "draw" in adjusted_probs and "away_win" in adjusted_probs:
            home = adjusted_probs["home_win"] * profile["home_advantage_modifier"]
            draw = adjusted_probs["draw"] * profile["draw_modifier"]
            away = adjusted_probs["away_win"] # Away takes the brunt of home advantage increase
            
            # If home advantage was modified but away wasn't penalised explicitly, we just let normalization handle it
            # Normalization
            total = home + draw + away
            if total > 0:
                adjusted_probs["home_win"] = home / total
                adjusted_probs["draw"] = draw / total
                adjusted_probs["away_win"] = away / total

        # Apply BTTS Modifications
        if "btts_yes" in adjusted_probs:
            btts = adjusted_probs["btts_yes"] * profile["btts_modifier"]
            # Cap at 0.99
            adjusted_probs["btts_yes"] = min(0.99, btts)

        return adjusted_probs

