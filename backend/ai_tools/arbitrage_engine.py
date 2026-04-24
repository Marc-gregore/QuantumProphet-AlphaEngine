import requests
import time
from typing import List, Dict, Any, Optional

class ArbitrageScanner:
    """
    Moteur de dÃ©tection de Surebets (Arbitrage) et Middle Bets.
    Scanne plusieurs bookmakers via The-Odds-API pour trouver des failles mathÃ©matiques.
    """
    def __init__(self, api_keys: List[str]):
        self.api_keys = [k for k in api_keys if k]
        self.current_key_idx = 0
        self.base_url = "https://api.the-odds-api.com/v4/sports"

    def _get_key(self) -> str:
        if not self.api_keys:
            return ""
        key = self.api_keys[self.current_key_idx % len(self.api_keys)]
        self.current_key_idx += 1
        return key

    def scan_sport_for_arbitrage(self, sport: str = "soccer_epl", regions: str = "eu,uk", markets: str = "h2h,totals") -> Dict[str, Any]:
        """ Fetches raw odds across multiple bookmakers for a given sport. """
        key = self._get_key()
        if not key:
            return {"error": "No API Keys available."}

        url = f"{self.base_url}/{sport}/odds/"
        params = {
            "apiKey": key,
            "regions": regions,
            "markets": markets,
            "oddsFormat": "decimal"
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                events = response.json()
                return self.process_events(events)
            else:
                return {"error": f"API Error: {response.text}"}
        except Exception as e:
            return {"error": f"Exception: {str(e)}"}

    def process_events(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        surebets = []
        middles = []

        for event in events:
            bookmakers = event.get('bookmakers', [])
            if not bookmakers:
                continue

            # 1. Scanner les Surebets 1X2 (h2h)
            sb = self._find_1x2_surebet(event, bookmakers)
            if sb:
                surebets.append(sb)

            # 2. Scanner les Middle Bets / Over-Under Arbitrage (totals)
            md = self._find_totals_arbitrage(event, bookmakers)
            if md:
                middles.extend(md)

        return {
            "surebets": sorted(surebets, key=lambda x: x['profit_pct'], reverse=True),
            "middles": middles,
            "scanned_matches": len(events)
        }

    def _find_1x2_surebet(self, event, bookmakers) -> Optional[Dict[str, Any]]:
        best_odds = {'home': 1.0, 'draw': 1.0, 'away': 1.0}
        best_bookies = {'home': '', 'draw': '', 'away': ''}

        for bookie in bookmakers:
            for market in bookie.get('markets', []):
                if market['key'] == 'h2h':
                    for outcome in market.get('outcomes', []):
                        name = outcome['name']
                        price = outcome['price']
                        
                        target_key = None
                        if name == event['home_team']: target_key = 'home'
                        elif name == event['away_team']: target_key = 'away'
                        elif name == 'Draw': target_key = 'draw'

                        if target_key and price > best_odds[target_key]:
                            best_odds[target_key] = price
                            best_bookies[target_key] = bookie['title']

        # Surebet Math: Margin = 1/O1 + 1/O2 + 1/O3
        if best_odds['home'] > 1.0 and best_odds['draw'] > 1.0 and best_odds['away'] > 1.0:
            margin = (1 / best_odds['home']) + (1 / best_odds['draw']) + (1 / best_odds['away'])
            
            if margin < 0.995: # At least 0.5% profit
                profit_pct = (1 / margin) - 1.0

                # Stake distribution for 100 unitÃ©s
                stakes = {k: round((100 / v) / margin, 2) for k, v in best_odds.items()}

                return {
                    "match": f"{event['home_team']} vs {event['away_team']}",
                    "id": event['id'],
                    "type": "1X2 Surebet",
                    "profit_pct": round(profit_pct * 100, 2),
                    "margin": round(margin * 100, 2),
                    "outcomes": {
                        "home": {"odds": best_odds['home'], "bookmaker": best_bookies['home'], "stake": stakes['home']},
                        "draw": {"odds": best_odds['draw'], "bookmaker": best_bookies['draw'], "stake": stakes['draw']},
                        "away": {"odds": best_odds['away'], "bookmaker": best_bookies['away'], "stake": stakes['away']}
                    }
                }
        return None

    def _find_totals_arbitrage(self, event, bookmakers) -> List[Dict[str, Any]]:
        middles = []
        best_over = {}  # key: point, value: (max_odd, bookie)
        best_under = {} # key: point, value: (max_odd, bookie)

        for bookie in bookmakers:
            for market in bookie.get('markets', []):
                if market['key'] == 'totals':
                    for outcome in market.get('outcomes', []):
                        name = outcome['name']
                        point = outcome.get('point')
                        price = outcome['price']
                        if not point: continue
                        
                        if name == 'Over':
                            if point not in best_over or price > best_over[point][0]:
                                best_over[point] = (price, bookie['title'])
                        elif name == 'Under':
                            if point not in best_under or price > best_under[point][0]:
                                best_under[point] = (price, bookie['title'])

        # 1. Arbitrage pur sur la mÃªme ligne (Ex: Over 2.5 @ 2.10, Under 2.5 @ 2.05)
        for point in set(best_over.keys()).intersection(best_under.keys()):
            o_odd, o_book = best_over[point]
            u_odd, u_book = best_under[point]
            margin = (1 / o_odd) + (1 / u_odd)

            if margin < 0.995: # Arbitrage pur garanti
                profit_pct = (1 / margin) - 1.0
                stakes = {
                    "over": round((100 / o_odd) / margin, 2),
                    "under": round((100 / u_odd) / margin, 2) 
                }
                middles.append({
                    "match": f"{event['home_team']} vs {event['away_team']}",
                    "id": event['id'],
                    "type": f"Totals Arbitrage ({point})",
                    "profit_pct": round(profit_pct * 100, 2),
                    "outcomes": {
                        "over": {"line": point, "odds": o_odd, "bookmaker": o_book, "stake": stakes['over']},
                        "under": {"line": point, "odds": u_odd, "bookmaker": u_book, "stake": stakes['under']}
                    }
                })

        # 2. Middle Bets purs croisÃ©s (Ex: Over 2.5 @ 1.95, Under 3.5 @ 2.15)
        for op in best_over:
            for up in best_under:
                if up > op: # Line gap (e.g., Under 3.5 and Over 2.5) => Middle exists if 3 goals exactly are scored
                    o_odd, o_book = best_over[op]
                    u_odd, u_book = best_under[up]
                    
                    # Cost of taking this middle
                    cost_margin = (1 / o_odd) + (1 / u_odd)
                    
                    # If cost_margin is close to 1.0, the "Middles" risk is virtually zero
                    # Meaning you lose maybe 2% if you miss, but win +90% if the score falls EXACTLY in the middle.
                    if cost_margin <= 1.03: # Very cheap middle
                        middles.append({
                            "match": f"{event['home_team']} vs {event['away_team']}",
                            "id": event['id'],
                            "type": "Asian Middle (High Value)",
                            "profit_pct": round((1/cost_margin)*100 - 100, 2),
                            "risk": round((cost_margin - 1) * 100, 2), # % loss if it doesn't land in middle
                            "outcomes": {
                                "over": {"line": op, "odds": o_odd, "bookmaker": o_book},
                                "under": {"line": up, "odds": u_odd, "bookmaker": u_book}
                            }
                        })
        return middles

