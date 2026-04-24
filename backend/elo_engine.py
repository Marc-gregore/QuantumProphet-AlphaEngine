import os
import json
from datetime import datetime

ELO_FILE = "team_elo_ratings.json"

# Default ELO for a new team
DEFAULT_ELO = 1200
# K-factor determines how much a single match affects the ELO (higher = more volatile)
K_FACTOR = 32

class EloEngine:
    def __init__(self):
        self.ratings = self._load_ratings()

    def _load_ratings(self):
        if os.path.exists(ELO_FILE):
            try:
                with open(ELO_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading ELO file: {e}")
                return {}
        return {}

    def save_ratings(self):
        try:
            with open(ELO_FILE, "w", encoding="utf-8") as f:
                json.dump(self.ratings, f, indent=4)
        except Exception as e:
            print(f"Error saving ELO file: {e}")

    def get_rating(self, team_id_or_name):
        key = str(team_id_or_name)
        return self.ratings.get(key, DEFAULT_ELO)

    def get_probabilities(self, home_elo, away_elo, sport_type="football"):
        """
        Returns (p_home, p_draw, p_away) based on ELO difference.
        Simple model: p_win = 1 / (1 + 10**(-diff/400))
        Draw probability is roughly estimated (26% for football, 0% for basketball).
        """
        diff = home_elo - away_elo
        p_home_win = 1 / (1 + 10 ** ((-diff) / 400))
        
        # Empirical draw probability
        p_draw = 0.26 if "football" in str(sport_type).lower() else 0.0
        
        # Adjust win probabilities to fit around the draw
        p_home = p_home_win * (1 - p_draw)
        p_away = (1 - p_home_win) * (1 - p_draw)
        
        return float(p_home), float(p_draw), float(p_away)

    def update_ratings(self, team_a, team_b, result):
        """
        Updates ELO ratings for two teams.
        result: 1.0 for Team A win, 0.5 for draw, 0.0 for Team B win.
        """
        ra = self.get_rating(team_a)
        rb = self.get_rating(team_b)

        # Expected score for Team A
        ea = 1 / (1 + 10 ** ((rb - ra) / 400))
        # Expected score for Team B
        eb = 1 / (1 + 10 ** ((ra - rb) / 400))

        # New ratings
        new_ra = ra + K_FACTOR * (result - ea)
        new_rb = rb + K_FACTOR * ((1 - result) - eb)

        self.ratings[str(team_a)] = round(new_ra, 1)
        self.ratings[str(team_b)] = round(new_rb, 1)
        self.save_ratings()

    def batch_update_history(self, history):
        """
        Processes a list of finished matches to update ELO.
        Matches should be sorted by date.
        """
        # Sort history by date to ensure sequential updates
        sorted_history = sorted(history, key=lambda x: x.get('date', ''))
        
        for match in sorted_history:
            if match.get('status') == 'finished' and match.get('final_score'):
                try:
                    score = match['final_score'] # Expected "H-A" format e.g. "2-1"
                    h_score, a_score = map(int, score.split('-'))
                    
                    if h_score > a_score:
                        res = 1.0
                    elif h_score == a_score:
                        res = 0.5
                    else:
                        res = 0.0
                        
                    self.update_ratings(match['home_team'], match['away_team'], res)
                except Exception as e:
                    print(f"Error processing match for ELO: {e}")

elo_engine = EloEngine()

