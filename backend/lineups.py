import requests
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

# Cache simple des blessures par fixture (évite les doublons)
INJURY_CACHE: Dict[str, list] = {}
TOP_SCORER_CACHE: Dict[str, list] = {}


def football_season_year_utc(utc_now: Optional[datetime] = None) -> int:
    """Saison football type API-Football : 2024 = exercice 2024/25 (juillet = nouvelle saison)."""
    now = utc_now or datetime.now(timezone.utc)
    return now.year if now.month >= 7 else now.year - 1


def get_top_scorers(
    team_id: int, league_id: int, headers: dict, season: Optional[int] = None
) -> List[Optional[str]]:
    """Top buteurs de l'équipe dans la ligue (pour détecter un sniper absent)."""
    sea = season if season is not None else football_season_year_utc()
    lid = league_id if league_id and league_id > 0 else 39
    cache_key = f"{team_id}_{lid}_{sea}"
    if cache_key in TOP_SCORER_CACHE:
        return TOP_SCORER_CACHE[cache_key]

    try:
        url = f"https://v3.football.api-sports.io/players/topscorers?league={lid}&season={sea}&team={team_id}"
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json()
            players = [p.get("player", {}).get("name") for p in data.get("response", [])]
            TOP_SCORER_CACHE[cache_key] = players[:3]
            return TOP_SCORER_CACHE[cache_key]
    except Exception:
        pass
    TOP_SCORER_CACHE[cache_key] = []
    return []


def _injury_meta(inj: dict) -> Tuple[str, str, str]:
    """Poste API, nom joueur, blob raison/type (suspension, etc.)."""
    pl = inj.get("player") or {}
    name = (pl.get("name") or "").lower()
    pos = (pl.get("position") or "").lower().strip()
    blob = " ".join(
        [
            str(inj.get("reason", "")),
            str(inj.get("type", "")),
            str(pl.get("reason", "")),
            str(pl.get("type", "")),
        ]
    ).lower()
    return pos, name, blob


def _positional_penalty(pos: str, name: str) -> float:
    """Pénalité supplémentaire selon le poste (API) ou repli minimal sur le nom."""
    p = pos.strip()
    if p:
        if p in ("g", "goalkeeper") or "goalkeeper" in p:
            return 0.12
        if "def" in p or "back" in p:
            return 0.07
        if "mid" in p:
            return 0.045
        if "attacker" in p or "forward" in p or p == "f" or "striker" in p:
            return 0.055
        return 0.04
    # Pas de poste : éviter les faux positifs, léger bonus si le nom suggère un gardien
    if "keeper" in name or "gardien" in name:
        return 0.08
    return 0.0


def get_lineup_impact(
    fixture_id: int,
    team_id: int,
    headers: dict,
    league_id: int = 39,
    season: Optional[int] = None,
) -> float:
    """
    Modificateur de puissance (1.0 = RAS) à partir des blessures / absences API-Sports
    pour ce fixture, filtrées par équipe. Prend en compte le poste joueur quand l'API le fournit.
    """
    cache_key = str(fixture_id)

    if cache_key not in INJURY_CACHE:
        try:
            url = f"https://v3.football.api-sports.io/injuries?fixture={fixture_id}"
            response = requests.get(url, headers=headers, timeout=5)
            if response.status_code == 200:
                data = response.json()
                INJURY_CACHE[cache_key] = data.get("response", [])
            else:
                INJURY_CACHE[cache_key] = []
        except Exception as e:
            print(f"Error fetching injuries for fixture {fixture_id}: {e}")
            INJURY_CACHE[cache_key] = []

    injuries = INJURY_CACHE[cache_key]

    if not injuries:
        return 1.0

    team_injuries = [inj for inj in injuries if str(inj.get("team", {}).get("id")) == str(team_id)]

    if not team_injuries:
        return 1.0

    penalty = len(team_injuries) * 0.04

    lid = league_id if league_id and league_id > 0 else 39
    sea = season if season is not None else football_season_year_utc()
    snipers = get_top_scorers(team_id, lid, headers, sea)

    for inj in team_injuries:
        pos, name, reason_blob = _injury_meta(inj)
        penalty += _positional_penalty(pos, name)

        if "suspension" in reason_blob or "red card" in reason_blob:
            penalty += 0.025

        for sniper in snipers:
            if sniper and sniper.lower() in name:
                penalty += 0.15
                break

    if penalty > 0.4:
        penalty = 0.4

    modifier = 1.0 - penalty
    return round(modifier, 2)


def get_player_decay_penalty(team_id: int, team_stats: dict) -> float:
    elo = team_stats.get("elo", 1500)
    goals = team_stats.get("goals_scored", 1.0)

    if elo > 1650 and goals < 1.1:
        print(f"Decaying stars detected for team {team_id}: high ELO but low output.")
        return 0.92
    return 1.0
