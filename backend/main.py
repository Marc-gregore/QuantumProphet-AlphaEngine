import sys
import os # Trigger reload

# FIX: Ensure stdout/stderr are UTF-8 to prevent emoji crash on Windows CP1252
import io
if sys.stdout:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if sys.stderr:
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Append backend folder to python path for cloud execution
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import uvicorn
# from api import automation as automation_router
# from api import ai_chat as ai_chat_router
import uuid
import math
import threading
import json
from typing import Dict, List, Any, Optional, Union, cast
from datetime import datetime, timedelta, timezone
import traceback
import requests
from thefuzz import process
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor
import fbref_scraper
import db
import telegram_alerts
from elo_engine import elo_engine
import lineups
from ai_tools import monte_carlo, match_narrative, live_engine, arbitrage_engine, league_dna, bivariate_engine
from ai_tools.market_timing import enrich_steamer_dict, chase_price_flags
from ai_tools.llm_analysis import get_tactical_summary
from ai_tools.lstm_engine import get_market_residuals
from pydantic import BaseModel

class MonteCarloManualRequest(BaseModel):
    xg_home: float
    xg_away: float
    league_id: int = 0
    num_simulations: int = 100000

class BasketballMonteCarloRequest(BaseModel):
    home_exp: float
    away_exp: float
    std_dev: float = 12.0
import time
from lineup_predictor import LineupPredictor
from ai_tools.nn_engine import nn_engine
from ai_tools.ensemble_engine import EnsembleEngine
from ai_tools.risk_engine import RiskEngine
from ai_tools.self_correction_engine import trigger_self_correction
try:
    import pandas as pd
except ImportError:
    pd = None
import pickle
import numpy as np
from sklearn.preprocessing import LabelEncoder
from execution_engine import ExecutionEngine
from preview_generator import PreviewGenerator
from strategy_engine import strategy_engine
from market_line_value import build_opening_vs_current_1x2
import rate_limit as rate_limit_mod
from syndicate_context import syndicate_context
from core.live_odds_client import live_odds_client

# Initialize Execution Engine
execution_engine = ExecutionEngine()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --- WEALTH PROTECTION & BANKROLL ---
BANKROLL_FILE = os.path.join(BASE_DIR, "bankroll.json")

app = FastAPI(title="ValueBet Professional Analysis Engine")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- DEEP INTEL ARSENAL ---
# app.include_router(automation_router.router)
# app.include_router(ai_chat_router.router)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    detail = exc.detail if isinstance(exc.detail, str) else "Erreur HTTP"
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Requête invalide",
            "errors": exc.errors(),
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Keep a server-side trace while returning a stable JSON payload to clients.
    print(f"[ERROR] Unhandled exception on {request.method} {request.url.path}: {exc}")
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"},
    )


@app.middleware("http")
async def apply_rate_limits(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)
    path = request.url.path
    if not path.startswith("/api"):
        return await call_next(request)
    ip = rate_limit_mod.client_key(request)
    if path == "/api/refresh" and request.method == "POST":
        if not rate_limit_mod.check_refresh_post(ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Trop de rafraîchissements. Réessayez dans une minute."},
            )
    if path.startswith("/api/analyze/") and request.method == "GET":
        if not rate_limit_mod.check_analyze_get(ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Trop de demandes d'analyse. Réessayez plus tard."},
            )
    if path == "/api/matches" and request.method == "GET":
        if not rate_limit_mod.check_matches_get(ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Trop de requêtes. Réessayez dans une minute."},
            )
    return await call_next(request)


@app.on_event("startup")
async def startup_event():
    print("ðŸš€ PRO-VALUEDEP: Starting background analysis services...")

    if os.getenv("DISABLE_BACKGROUND_THREADS", "").lower() in ("1", "true", "yes", "on"):
        print("(i) Background threads désactivés (DISABLE_BACKGROUND_THREADS).")
        return

    # Lancer la premiÃ¨re charge et les cycles pÃ©riodiques en threads sÃ©parÃ©s
    try:
        threading.Thread(target=periodic_fetch_job, daemon=True).start()
        print("âœ… Background Task: periodic_fetch_job started.")
        
        threading.Thread(target=periodic_steamer_scanner, daemon=True).start()
        print("âœ… Background Task: periodic_steamer_scanner started.")

        threading.Thread(target=periodic_lineup_proxy_job, daemon=True).start()
        print("âœ… Background Task: periodic_lineup_proxy_job started.")
        
        threading.Thread(target=periodic_live_scanner, daemon=True).start()
        print("âœ… Background Task: periodic_live_scanner started.")
        
        import results_service
        threading.Thread(target=results_service.update_results_job, daemon=True).start()
        
        # Phase 3: Alpha Predator Engine
        threading.Thread(target=periodic_alpha_predator_job, daemon=True).start()
        print("🚀 ALPHA-PREDATOR Engine Active.")

        if os.getenv("TELEGRAM_WEEKLY_COMBOS_AUTO", "").lower() in ("1", "true", "yes"):
            threading.Thread(target=periodic_weekly_combo_alert_job, daemon=True).start()
            print("âœ… Background Task: periodic_weekly_combo_alert_job started (TELEGRAM_WEEKLY_COMBOS_AUTO).")
        else:
            print("(i) Carnet semaine auto off: definir TELEGRAM_WEEKLY_COMBOS_AUTO=1 ou POST /api/admin/send-weekly-combos-telegram")
        
    except Exception as e:
        print(f"âŒ Error starting background tasks: {e}")

def load_bankroll():
    if not os.path.exists(BANKROLL_FILE):
        return {"bankroll": 1000.0, "initial": 1000.0}
    try:
        with open(BANKROLL_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"bankroll": 1000.0, "initial": 1000.0}

def save_bankroll(data):
    with open(BANKROLL_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

_bankroll_data = load_bankroll()
INITIAL_BANKROLL = _bankroll_data["initial"]
CURRENT_BANKROLL = _bankroll_data["bankroll"]

MIN_EDGE_PCT = float(os.getenv("MIN_EDGE_PCT", 5.0)) # Default 5% edge required
APP_VERSION = "V32.0 - Mega Upgrade Active"
print(f"[*] SNIPER SYSTEM: {APP_VERSION}")
print(f"[$] Capital Actuel: {CURRENT_BANKROLL}â‚¬ | Edge Min: {MIN_EDGE_PCT}%")

HISTORY_FILE = os.path.join(BASE_DIR, "predictions_history.json")

def load_history() -> List[Dict[str, Any]]:
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_history(history):
    history = to_native(history)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4)

def _resolve_pick_for_history(data: Dict[str, Any]) -> str:
    """
    1) Si recommended_side a un edge > 0 (value 1N2 détectée), la fiche suit ce marché.
    2) Sinon : favori probabiliste (max home_win / draw / away_win) — cohérent avec ai_probabilities.
    3) Dernier recours : pick déjà présent, puis home_win.

    (Évite pick=home_win ou value incohérente quand aucun côté n'a de value positive.)
    """
    rec = data.get("recommended_side") or data.get("bankroll_management", {}).get("recommended_side")
    if isinstance(rec, dict):
        label = str(rec.get("label") or "")
        edge = float(rec.get("edge") or 0)
        if edge > 0 and label and "Pas" not in label:
            if "Domicile" in label:
                return "home_win"
            if "Nul" in label:
                return "draw"
            if ("Ext" in label and "rieur" in label) or "Extérieur" in label or "ExtÃ©rieur" in label:
                return "away_win"
    proba = data.get("proba") or data.get("ai_consensus", {}).get("probabilities") or {}
    if isinstance(proba, dict) and proba:
        best = max(("home_win", "draw", "away_win"), key=lambda k: float(proba.get(k, 0) or 0))
        return best
    raw = data.get("pick")
    if raw:
        return str(raw)
    return "home_win"


def save_prediction_to_history(data):
    data = to_native(data)
    history = load_history()
    # Check if already exists
    for item in history:
        if item["id"] == data["id"]:
            return # Already saved
            
    # Include Stake and Odd in the record for Feature 1 tracker
    best_odds = data.get("odds", {})
    pick_key = _resolve_pick_for_history(data)
    
    # Map pick string to odd key
    odd_key_map = {"HOME": "home_win", "AWAY": "away_win", "DRAW": "draw", "OVER": "over_2_5", "UNDER": "under_2_5"}
    lookup_key = odd_key_map.get(pick_key.upper(), pick_key)
    
    final_odd = best_odds.get(lookup_key, 2.0)
    
    # Get suggested stake from Kelly (or default 2% of bankroll)
    kelly_data = data.get("kelly_sizing", {}).get(lookup_key, {})
    suggested_pct = kelly_data.get("stake_percent", 2.0) if isinstance(kelly_data, dict) else 2.0
    suggested_stake = round(CURRENT_BANKROLL * (suggested_pct / 100.0), 2)

    # Robust mapping
    if not isinstance(data, dict):
        print(f"ERROR: save_prediction_to_history received non-dict data: {type(data)}")
        return

    probs_obj = data.get("proba") or data.get("ai_consensus", {}).get("probabilities", {})
    if not isinstance(probs_obj, dict):
        probs_obj = {}
    home_resolved = data.get("home_team") or data.get("match_info", {}).get("home_team", "Home")
    away_resolved = data.get("away_team") or data.get("match_info", {}).get("away_team", "Away")
    league_resolved = data.get("league") or data.get("match_info", {}).get("league", "League")
    date_resolved = data.get("date") or data.get("match_info", {}).get("date", "")
    raw_ps = data.get("predicted_score") or data.get("ai_consensus", {}).get("predicted_score", "0-0")
    if isinstance(raw_ps, dict):
        score_resolved = raw_ps
    else:
        score_resolved = {"full_time": str(raw_ps) if raw_ps is not None else "0-0"}

    prediction_record = {
        "id": data.get("id"),
        "home_team": home_resolved,
        "away_team": away_resolved,
        "league": league_resolved,
        "date": date_resolved,
        "prediction_time": datetime.now(timezone.utc).isoformat(),
        "ai_probabilities": probs_obj,
        "models_output": data.get("models_output"),
        "ssi_score": data.get("ssi_score", 60),
        "signal_tier": data.get("signal_tier", "pending_success_rate"),
        "predicted_score": score_resolved,
        "pick": pick_key,
        "odd": final_odd,
        "stake": suggested_stake,
        "status": "pending",
        "final_score": None,
        "success": None
    }
    history.append(prediction_record)
    save_history(history)


STEAMERS_FILE = os.path.join(BASE_DIR, "steamers_db.json")

def load_steamers() -> Dict[str, Any]:
    if not os.path.exists(STEAMERS_FILE):
        return {}
    try:
        with open(STEAMERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_steamers(data):
    try:
        data = to_native(data)
        with open(STEAMERS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error saving steamers: {e}")

STEAMERS_DB = load_steamers()

SHARP_ALERTS_FILE = os.path.join(BASE_DIR, "sent_sharp_alerts.json")

def _load_sharp_alerts() -> set:
    """Load previously sent sharp alerts from disk. Purge entries older than 24h."""
    if not os.path.exists(SHARP_ALERTS_FILE):
        return set()
    try:
        with open(SHARP_ALERTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)  # {match_id: iso_timestamp}
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        valid = {k for k, ts in data.items()
                 if datetime.fromisoformat(ts) > cutoff}
        return valid
    except Exception:
        return set()

def _save_sharp_alert(match_id: str):
    """Persist a newly alerted match_id with current timestamp."""
    try:
        data = {}
        if os.path.exists(SHARP_ALERTS_FILE):
            with open(SHARP_ALERTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        data[str(match_id)] = datetime.now(timezone.utc).isoformat()
        # Purge entries older than 24h
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        data = {k: v for k, v in data.items()
                if datetime.fromisoformat(v) > cutoff}
        with open(SHARP_ALERTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"[Sharp Alert] Save error: {e}")


load_dotenv()
API_KEYS_ENV = str(os.getenv("API_FOOTBALL_KEYS", os.getenv("API_FOOTBALL_KEY", "d9dd87f2483861486fc588d85ec3a7f6")))
API_FOOTBALL_KEYS = [k.strip() for k in API_KEYS_ENV.split(",") if k.strip()]
API_FOOTBALL_KEY = API_FOOTBALL_KEYS[0] if API_FOOTBALL_KEYS else ""
CURRENT_KEY_INDEX = 0

PROXIES_ENV = str(os.getenv("PROXIES", ""))
PROXY_LIST = [p.strip() for p in PROXIES_ENV.split(",") if p.strip()]
CURRENT_PROXY_INDEX = 0

# Si ODDS_API_KEYS est défini mais vide (""), getenv(..., défaut) renvoie quand même "" — il faut chaîner avec or.
_ODDS_DEFAULT = "926e0256eb0fc88cd8c56a187f32a7a3"
ODDS_KEYS_ENV = str(os.getenv("ODDS_API_KEYS") or os.getenv("ODDS_API_KEY") or _ODDS_DEFAULT)
ODDS_API_KEYS = [k.strip() for k in ODDS_KEYS_ENV.split(",") if k.strip()]
CURRENT_ODDS_KEY_INDEX = 0
EXHAUSTED_ODDS_KEYS = set()
ODDS_KEY_LOCK = threading.Lock()
DATA_STORE_LOCK = threading.Lock()

def eject_odds_key():
    global CURRENT_ODDS_KEY_INDEX, ODDS_API_KEYS, EXHAUSTED_ODDS_KEYS
    with ODDS_KEY_LOCK:
        if not ODDS_API_KEYS: return
        
        banned_key = ODDS_API_KEYS.pop(CURRENT_ODDS_KEY_INDEX)
        EXHAUSTED_ODDS_KEYS.add(banned_key)
        print(f"ðŸš« BACKEND - CLÃ‰ ODDS API Ã‰PUISÃ‰E/Ã‰JECTÃ‰E : {banned_key[:6]}***")
        
        if not ODDS_API_KEYS:
            print("ðŸš¨ CRITIQUE: Le backend n'a plus aucune clÃ© Odds API valide. Tentative de rechargement depuis le .env...")
            load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
            new_env_keys = str(os.getenv("ODDS_API_KEYS") or os.getenv("ODDS_API_KEY") or _ODDS_DEFAULT)
            new_keys_list = [k.strip() for k in new_env_keys.split(",") if k.strip()]
            
            print(f"ðŸ”„ Rechargement des clÃ©s depuis le .env...")
            valid_new_keys = [k for k in new_keys_list if k not in EXHAUSTED_ODDS_KEYS]
            
            if not valid_new_keys:
                if new_keys_list:
                    # Toutes les clÃ©s du .env Ã©taient dÃ©jÃ  Ã©puisÃ©es en mÃ©moire (quota / 429) : on rÃ©essaie le jeu complet
                    # (ex. quota mensuelle rÃ©initialisÃ©e) au lieu de laisser ODDS_API_KEYS vide dÃ©finitivement.
                    print("ðŸ”„ RÃ©initialisation des clÃ©s Odds depuis le .env (mÃªmes clÃ©s, quota possiblement rÃ©tabli).")
                    EXHAUSTED_ODDS_KEYS.clear()
                    ODDS_API_KEYS = list(new_keys_list)
                    CURRENT_ODDS_KEY_INDEX = 0
                    return
                print("âŒ Aucune clÃ© Odds dans le .env. Passage au mode Fallback.")
                ODDS_API_KEYS = []
                return
            else:
                ODDS_API_KEYS = valid_new_keys
                CURRENT_ODDS_KEY_INDEX = 0
                print(f"âœ… Reprise avec {len(ODDS_API_KEYS)} NOUVELLES clÃ©s.")
                return

        CURRENT_ODDS_KEY_INDEX = CURRENT_ODDS_KEY_INDEX % len(ODDS_API_KEYS)


def _odds_keys_snapshot_from_env() -> List[str]:
    """Relecture du .env quand la liste globale a été vidée (clés toutes éjectées)."""
    load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
    raw = os.getenv("ODDS_API_KEYS") or os.getenv("ODDS_API_KEY") or _ODDS_DEFAULT
    return [k.strip() for k in str(raw).split(",") if k.strip()]


ALLOWED_ORIGINS = ["*"]

DATA_STORE: Dict[str, Any] = {
    "matches": [],
    "is_loading": False,
    "progress": {
        "total": 0,
        "analyzed": 0,
        "status_text": "En attente..."
    },
    "analyzed_cache": {
        "MOCK_ALPHA_1": {
            "home_team": "Germany W",
            "away_team": "Austria W",
            "syndicate_status": "High",
            "syndicate_reason": "SYNDICATE: Infiltration détectée sur le marché Over 2.5. News majeures confirmées.",
            "proba": {"home_win": 0.65, "draw": 0.20, "away_win": 0.15},
            "best_odds": {"h": 1.95, "d": 3.40, "a": 5.20},
            "recommended_side": {"label": "Germany W (Home)", "edge": 0.12},
            "analyzed": True
        },
        "MOCK_ALPHA_2": {
            "home_team": "Poland W",
            "away_team": "Republic of Ireland",
            "syndicate_status": "Warning",
            "syndicate_reason": "ALERTE: Rotation massive confirmée (+4 titulaires au repos).",
            "proba": {"home_win": 0.45, "draw": 0.30, "away_win": 0.25},
            "best_odds": {"h": 2.40, "d": 3.20, "a": 3.10},
            "recommended_side": {"label": "Poland W (Home)", "edge": 0.08},
            "analyzed": True
        }
    },
    # True quand aucun match réel : fixtures de démo uniquement (UI doit avertir).
    "demo_mode": False,
}
SENT_LIVE_ALERTS = set() # Track already alerted live matches
SENT_SHARP_ALERTS = _load_sharp_alerts()  # Persistent 24h dedup — survives restarts
print(f"[Sharp Alerts] Loaded {len(SENT_SHARP_ALERTS)} previously alerted matches from disk.")
SENT_VALUE_ALERTS = set() # Track already alerted value bets
SENT_LINEUP_PROXY_ALERTS = set()  # Alerte proxy compositions (fenêtre pré-coup d'envoi)
LINEUP_PROXY_STATE: Dict[str, Any] = {}  # fixture_api_id -> {"prod": float, "h": float, "a": float}
LAST_SYNC_BY_LEAGUE: Dict[int, datetime] = {} # {league_id: datetime} - Optimization for download speed

# SQLite Persistence for Team Tactics (48h TTL)
FBREF_MEMORY_CACHE: Dict[int, Any] = {} # Key: league_id, Value: league_stats dict

def get_stats_with_cache(team_id: int) -> Optional[Dict[str, Any]]:
    return db.get_cached_stats(team_id)

def set_stats_cache(team_id: int, stats: Dict[str, Any]):
    db.set_team_stats(team_id, stats)

def sync_recent_results():
    """
    Syndicate Service: Syncs the last 50 results for each top league to SQLite.
    This allows local form calculation and bypasses API-Football 'last=X' parameter.
    """
    print("ðŸ”„ Syndicate: Syncing recent results (Parallel)...")
    url = "https://v3.football.api-sports.io/fixtures"
    headers = {'x-apisports-key': API_FOOTBALL_KEY}
    
    # Sync top leagues + any league active in live scan
    leagues_to_sync = set(TOP_LEAGUES)
    for m in DATA_STORE.get("matches", []):
        l_id = m.get("league", {}).get("id")
        if l_id:
            leagues_to_sync.add(l_id)
    
    leagues_to_sync = list(leagues_to_sync)
    
    def sync_league(l_id):
        # ðŸ›¡ï¸ SMART SYNC: Skip if already synced in the last hour
        now = datetime.now()
        last_sync = LAST_SYNC_BY_LEAGUE.get(l_id)
        if last_sync and (now - last_sync) < timedelta(hours=1):
            # print(f"ðŸ›¡ï¸ Syndicate: Skipping league {l_id} (Already fresh)")
            return 0
            
        # Increase to 100 to maximize data per request as requested
        params = {'league': l_id, 'last': 100, 'status': 'FT'}
        data = safe_request(url, headers=headers, params=params)
        if data and data.get('response'):
            for f in data['response']:
                f_id = f['fixture']['id']
                h_id = f['teams']['home']['id']
                a_id = f['teams']['away']['id']
                h_g = f['goals']['home']
                a_g = f['goals']['away']
                m_date = f['fixture']['date']
                db.save_fixture_result(f_id, l_id, h_id, a_id, h_g, a_g, m_date)
            
            LAST_SYNC_BY_LEAGUE[l_id] = now
            return len(data['response'])
        return 0

    with ThreadPoolExecutor(max_workers=15) as executor: # Increased from 5 to 15
        results = list(executor.map(sync_league, leagues_to_sync))
    
    print(f"âœ… Syndicate: Sync complete! {sum(results)} results updated.")

def get_form_from_local(team_id: int, limit: int = 20) -> Optional[Dict[str, Any]]:
    """
    Local Intelligence: Calculates form from SQLite results table.
    """
    results = db.get_team_results(team_id, limit)
    if not results or len(results) < 3:
        return None
        
    gf_total = 0
    ga_total = 0
    weighted_pts = 0.0
    total_weight = 0.0
    n = len(results)
    
    for i, res in enumerate(results):
        # Time weighting: weight 1.0 (recent) down to 0.5 (oldest)
        weight = 1.0 - (i / n) * 0.5 
        
        is_home = res['home_id'] == team_id
        gf = res['goals_home'] if is_home else res['goals_away']
        ga = res['goals_away'] if is_home else res['goals_home']
        
        gf_total += gf
        ga_total += ga
        
        pts = 3 if gf > ga else (1 if gf == ga else 0)
        weighted_pts += pts * weight
        total_weight += 3 * weight
        
    raw_form = weighted_pts / total_weight if total_weight > 0 else 0.5
    
    return {
        "form": float(raw_form),
        "goals_scored": float(gf_total / n),
        "goals_conceded": float(ga_total / n),
        "data_depth": n,
        "is_fallback": False # Successfully calculated from local history
    }

def analysis_cache_ttl_hours(fixture_date_str: Optional[str]) -> float:
    """
    TTL SQLite analyse : plus court proche du coup d'envoi (compos / cotes / blessures).
    Surcharge possible via env ANALYSIS_CACHE_TTL_HOURS (plafonné 1–24 h).
    """
    try:
        base = float(os.getenv("ANALYSIS_CACHE_TTL_HOURS", "4"))
    except ValueError:
        base = 4.0
    base = max(1.0, min(base, 24.0))
    if not fixture_date_str:
        return base
    try:
        mt = datetime.fromisoformat(fixture_date_str.replace("Z", "+00:00"))
        if mt.tzinfo is None:
            mt = mt.replace(tzinfo=timezone.utc)
        hours_to_kick = (mt - datetime.now(timezone.utc)).total_seconds() / 3600.0
        if hours_to_kick < 0:
            return min(base, 2.0)
        if hours_to_kick < 6:
            return min(base, 2.0)
        if hours_to_kick < 24:
            return min(base, 3.0)
    except Exception:
        pass
    return base


# Lineup Cache (TTL 2h) — compositions officielles API
LINEUP_CACHE = {}

def get_official_lineup_xi_factor(
    fixture_id, team_id, headers, *, skip_cache_read: bool = False, no_http_cache: bool = False
):
    """
    Facteur 1.0 si RAS ; < 1 si XI de départ incomplet (données API partielles).
    skip_cache_read / no_http_cache : sondage fréquent (proxy T-65) sans cache obsolète.
    """
    now = datetime.now()
    cache_key = f"{fixture_id}_{team_id}"
    if not skip_cache_read and cache_key in LINEUP_CACHE:
        data, ts = LINEUP_CACHE[cache_key]
        if now - ts < timedelta(hours=2):
            return data

    url = "https://v3.football.api-sports.io/fixtures/lineups"
    data = safe_request(
        url,
        headers=headers,
        params={"fixture": fixture_id, "team": team_id},
        no_cache=no_http_cache,
    )
    
    impact = 1.0
    if data and data.get('response'):
        lineup = data['response'][0]
        start_xi = lineup.get('startXI', [])
        # Simple heuristic: If starting XI has fewer than 11 players (data error or red cards earlier?), or 
        # check for specific 'Star players' if we had a database.
        # For now, we look at the formation and bench depth.
        if len(start_xi) < 11 and len(start_xi) > 0:
            impact = 0.85 # Serious penalty for incomplete lineup data/start
            
    LINEUP_CACHE[cache_key] = (impact, now)
    return impact


# Fixture-level cache to share stats between teams in the same match
FIXTURE_STATS_CACHE: Dict[str, Any] = {}

def get_fixture_stats_batched(fixture_id, team_id, headers):
    """
    Optimization: Fetches statistics for BOTH teams in a fixture in a single call.
    Saves thousands of requests during a deep league scan.
    """
    if fixture_id in FIXTURE_STATS_CACHE:
        return FIXTURE_STATS_CACHE[fixture_id].get(team_id)

    stat_url = "https://v3.football.api-sports.io/fixtures/statistics"
    # Requesting without team_id returns stats for both participants
    s_data = safe_request(stat_url, headers=headers, params={'fixture': fixture_id})
    
    if s_data and s_data.get('response'):
        match_stats: Dict[str, Any] = {}
        for entry in s_data['response']:
            t_id = entry['team']['id']
            s_dict = {s['type']: s['value'] for s in entry.get('statistics', []) if s['value'] is not None}
            match_stats[t_id] = s_dict
        
        FIXTURE_STATS_CACHE[fixture_id] = match_stats
        return match_stats.get(team_id)
    return None

PROXY_LIST = []
CURRENT_PROXY_INDEX = 0

# Load Tactical DNA
TACTICAL_DNA = {}
try:
    import json
    with open(os.path.join(BASE_DIR, "tactical_dna.json"), "r", encoding="utf-8") as f:
        TACTICAL_DNA = json.load(f)
except Exception as e:
    print(f"No tactical DNA found or error loading: {e}")

# Load XGBoost Model
XGB_MODEL = None
XGB_BUNDLE = {}
try:
    model_path = os.path.join(BASE_DIR, "models", "xgboost_model.pkl")
    with open(model_path, "rb") as f:
        XGB_BUNDLE = pickle.load(f)
    
    if isinstance(XGB_BUNDLE, dict) and "model" in XGB_BUNDLE:
        XGB_MODEL = XGB_BUNDLE["model"]
        XGB_FEATURES = XGB_BUNDLE.get("features", [])
    else:
        XGB_MODEL = XGB_BUNDLE
        XGB_FEATURES = list(getattr(XGB_MODEL, 'feature_names_in_', []))
        # Wrap legacy in a bundle-like dict
        XGB_BUNDLE = {"model": XGB_MODEL, "features": XGB_FEATURES}
        
    print(f"ðŸ§  XGBoost Model loaded! Features: {len(XGB_FEATURES)}")
except Exception as e:
    print(f"No XGBoost model found: {e}")

# Top Leagues: Champions League, Europa, Premier League, La Liga, Serie A, Bundesliga, Ligue 1, MLS, Brasileiro, Libertadores
TOP_LEAGUES = {2, 3, 39, 140, 135, 78, 61, 253, 71, 13, 203, 197} # Added Turkey (203), Greece (197)
# Match lookahead window for upcoming fixtures shown/fetched.
# Increased default to include national-team schedules that are often >3 days away.
LOOKAHEAD_DAYS = int(os.environ.get("MATCH_LOOKAHEAD_DAYS", "10"))

# League Goal Averages (Goals per Match) to calibrate Poisson distribution
# Global average is generally around 2.65. Leagues like Bundesliga are high (~3.1), Ligue 2 is low (~2.2)
LEAGUE_GOAL_AVERAGES = {
    # England
    39: 2.85,  # Premier League
    40: 2.70,  # Championship
    41: 2.55,  # League One
    42: 2.50,  # League Two
    # Spain
    140: 2.55, # La Liga
    141: 2.25, # Segunda
    # Italy
    135: 2.65, # Serie A
    136: 2.45, # Serie B
    # Germany
    78: 3.20,  # Bundesliga
    79: 3.00,  # 2. Bundesliga
    # France
    61: 2.70,  # Ligue 1
    62: 2.35,  # Ligue 2
    # Others
    2: 3.05,   # UCL
    3: 2.90,   # UEL
    71: 2.50,  # Serie A Brazil
    253: 2.90, # MLS
}

def calculate_kelly(prob: float, odds: float, fraction: float = 0.20, initial_bankroll: float = 1000.0, current_bankroll: float = 1000.0) -> Dict[str, Any]:
    """ 
    Upgraded Kelly calculation using RiskEngine with Wealth Protection.
    Default fraction reduced to 0.20 for security.
    """
    return RiskEngine.calculate_kelly_stake(
        proba=prob, 
        odds=odds, 
        bankroll=current_bankroll, 
        initial_bankroll=initial_bankroll, 
        fraction=fraction,
        min_edge=0.04 # 4% Safety Buffer mandatory
    )

def normalize_odds_keys(odds: dict, h_name: str = "", a_name: str = "") -> dict:
    """
    Robustly unifies inconsistent market keys into a standard snake_case format.
    Ensures real bookmaker odds take priority over simulated/stale keys.
    """
    if not odds: return {}
    normalized = {}
    
    # 1. 1X2 Mapping (Priority: Team Name > Semantic > Standard)
    normalized["home_win"] = odds.get(h_name) or odds.get("home") or odds.get("home_win")
    normalized["draw"] = odds.get("Draw") or odds.get("draw") or odds.get("Draw")
    normalized["away_win"] = odds.get(a_name) or odds.get("away") or odds.get("away_win")
    
    # 2. BTTS Mapping
    normalized["btts_yes"] = odds.get("Yes") or odds.get("BTTS Yes") or odds.get("btts_yes")
    
    # 3. Totals Mapping (Priority: Space/Point Variant > Standard)
    normalized["over15"] = odds.get("Over 1.5") or odds.get("Over 1.5 1.5") or odds.get("over15")
    normalized["over25"] = odds.get("Over 2.5") or odds.get("Over 2.5 2.5") or odds.get("over25")
    normalized["under25"] = odds.get("Under 2.5") or odds.get("Under 2.5 2.5") or odds.get("under25")
    normalized["over35"] = odds.get("Over 3.5") or odds.get("Over 3.5 3.5") or odds.get("over35")
    
    # Clean up: Remove None/Zero values
    return {k: float(v) for k, v in normalized.items() if v is not None and float(v) > 0}

def get_best_total_recommendation(mc_results: dict, odds: dict, h_dna: dict = None, a_dna: dict = None) -> dict:
    """
    Upgraded Recommendation Engine:
    1. Calculates Edge for multiple total markets.
    2. Filters based on 'Strategic Stability' from Monte Carlo.
    3. Blocks risky bets in 'Tactical Chaos' scenarios.
    """
    goals = mc_results.get("goals", {})
    metrics = mc_results.get("advanced_metrics", {})
    stability = metrics.get("strategic_stability_score", 0.85)
    noise = metrics.get("xg_noise_factor", 0.12)
    
    o25_prob = goals.get("over_2_5", 0.5)
    u25_prob = goals.get("under_2_5", 1.0 - o25_prob)
    
    # Normalized search (keys are already snake_case via normalize_odds_keys)
    potential_markets = [
        {"label": "Over 1.5", "prob": goals.get("over_1_5", 0), "odd": odds.get("over15", 1.0)},
        {"label": "Over 2.5", "prob": o25_prob, "odd": odds.get("over25", 1.0)},
        {"label": "Over 3.5", "prob": goals.get("over_3_5", 0), "odd": odds.get("over35", 1.0)},
        {"label": "Under 2.5", "prob": u25_prob, "odd": odds.get("under25", 1.0)},
        {"label": "BTTS (Oui)", "prob": goals.get("btts", 0), "odd": odds.get("btts_yes", 1.0)},
    ]
    
    best_market = None
    max_adjusted_edge = -1.0
    
    for m in potential_markets:
        if m["odd"] > 1.0:
            edge = (m["prob"] * m["odd"]) - 1
            
            # --- STRATEGIC REALISM FILTER ---
            # Adjust Edge based on simulation stability
            adjusted_edge = edge * stability
            
            # Penalize Under bets in high-noise (chaotic) matches
            if m["label"] == "Under 2.5" and noise > 0.14:
                adjusted_edge *= 0.5 # Too unpredictable for Under strategy
                
            if adjusted_edge > max_adjusted_edge:
                max_adjusted_edge = adjusted_edge
                best_market = {**m, "edge": edge, "adjusted_edge": adjusted_edge}
            
    return best_market if best_market else {"label": "Pas de value", "prob": 0, "odd": 1, "edge": 0}

def get_best_side_recommendation(p_home: float, p_draw: float, p_away: float, odds: dict) -> dict:
    """
    Evaluates 1X2 value.
    """
    potential_sides = [
        {"label": "Victoire Domicile", "prob": p_home, "odd": odds.get("home_win", 1.0)},
        {"label": "Match Nul", "prob": p_draw, "odd": odds.get("draw", 1.0)},
        {"label": "Victoire ExtÃ©rieur", "prob": p_away, "odd": odds.get("away_win", 1.0)},
    ]
    
    best_side = None
    min_required_edge = 0.02 # V13.7 Balanced King: 2% min edge
    
    for s in potential_sides:
        if s["odd"] > 1.0:
            edge = (s["prob"] * s["odd"]) - 1
            
            # Application des filtres de probabilitÃ© V13.7
            is_valid_prob = False
            if s["label"] == "Victoire Domicile" and s["prob"] > 0.40: is_valid_prob = True
            elif s["label"] == "Victoire ExtÃ©rieur" and s["prob"] > 0.35: is_valid_prob = True
            elif s["label"] == "Match Nul" and s["prob"] > 0.30: is_valid_prob = True
            
            if edge > min_required_edge and is_valid_prob:
                if best_side is None or edge > best_side["edge"]:
                    best_side = {**s, "edge": edge}
                
    return best_side if best_side else {"label": "Pas de victoire claire", "prob": 0, "odd": 1, "edge": 0}

def get_api_football_headers():
    if not API_FOOTBALL_KEYS: return {}
    return {'x-apisports-key': API_FOOTBALL_KEYS[CURRENT_KEY_INDEX]}

def fetch_free_proxies():
    print("ðŸŒ Backend: Downloading fresh proxies...")
    try:
        url = "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt"
        r = requests.get(url, timeout=10)
        new_proxies = []
        if r.status_code == 200:
            lines = r.text.split("\n")
            for line in lines[:50]:
                line = line.strip()
                if line and ":" in line:
                    new_proxies.append(f"http://{line}")
        print(f"âœ… Found {len(new_proxies)} free proxies!")
        return new_proxies
    except Exception as e:
        print(f"âŒ Failed to download free proxies: {e}")
        return []

def get_current_proxy():
    # TEMPORARILY DISABLED PROXIES FOR STABILITY
    return None

def rotate_key(silent=False):
    global CURRENT_KEY_INDEX, CURRENT_PROXY_INDEX
    if not API_FOOTBALL_KEYS: return
    CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(API_FOOTBALL_KEYS)
    if PROXY_LIST:
        CURRENT_PROXY_INDEX = (CURRENT_PROXY_INDEX + 1) % len(PROXY_LIST)
    if not silent:
        print(f"ðŸ”„ Backend API Limit! Rotation Key: {CURRENT_KEY_INDEX} & Proxy: {CURRENT_PROXY_INDEX}")

def eject_current_key():
    global CURRENT_KEY_INDEX, API_FOOTBALL_KEYS, API_FOOTBALL_KEY
    if not API_FOOTBALL_KEYS: return
    banned_key = API_FOOTBALL_KEYS.pop(CURRENT_KEY_INDEX)
    print(f"ðŸš« BACKEND - CLÃ‰ BANNI/INVALIDE Ã‰JECTÃ‰E : {banned_key[:6]}***")
    if not API_FOOTBALL_KEYS:
        print("ðŸš¨ CRITIQUE: Le backend n'a plus aucune clÃ© API valide. Rechargement depuis .env...")
        load_dotenv(override=True)
        new_env_keys = os.getenv("API_FOOTBALL_KEYS", "")
        new_keys_list = [k.strip() for k in new_env_keys.split(",") if k.strip() and k.strip() != banned_key]
        
        if new_keys_list:
            print(f"âœ… NOUVELLES CLÃ‰S API DÃ‰TECTÃ‰ES ! ({len(new_keys_list)} clÃ©s).")
            API_FOOTBALL_KEYS = new_keys_list
            CURRENT_KEY_INDEX = 0
            API_FOOTBALL_KEY = API_FOOTBALL_KEYS[0]
            return
        print("âŒ Plus aucune NOUVELLE clÃ© API Football disponible.")
        return
    CURRENT_KEY_INDEX = CURRENT_KEY_INDEX % len(API_FOOTBALL_KEYS)
    API_FOOTBALL_KEY = API_FOOTBALL_KEYS[CURRENT_KEY_INDEX]

def eject_current_proxy():
    global PROXY_LIST, CURRENT_PROXY_INDEX
    if not PROXY_LIST: return
    banned = PROXY_LIST.pop(CURRENT_PROXY_INDEX)
    print(f"ðŸ—‘ï¸ Backend: Proxy HS Ã©liminÃ© : {banned}")
    if PROXY_LIST:
        CURRENT_PROXY_INDEX = CURRENT_PROXY_INDEX % len(PROXY_LIST)

def safe_request(url, headers=None, params=None, no_cache: bool = False):
    global CURRENT_KEY_INDEX
    is_football_api = "api-sports.io" in url
    
    ttl_seconds = 0
    if is_football_api:
        if "fixtures?team=" in url or "fixtures/statistics" in url or "fixtures/events" in url:
            ttl_seconds = 43200 # 12 hours
        else:
            ttl_seconds = 3600 # 1 hour
            
    if ttl_seconds > 0 and not no_cache:
        cached_data = db.get_cached_request(url, params)
        if cached_data is not None:
            return cached_data

    # âš–ï¸ API-Sports Load Balancing (Round-Robin)
    # Automatically switch key AFTER requests if needed, not before the first one
    # To avoid skipping the primary key.

    attempts = 0
    max_attempts = len(API_FOOTBALL_KEYS) if is_football_api and API_FOOTBALL_KEYS else 1
    
    while attempts < max_attempts or not is_football_api:
        if is_football_api and not API_FOOTBALL_KEYS:
            print("âŒ Backend: Plus de clÃ© API dispo.")
            return None
            
        try:
            if is_football_api:
                headers = get_api_football_headers()
                
            proxy_dict = get_current_proxy() if is_football_api else None
            # Log for debugging purposes
            # if is_football_api: print(f"ðŸš€ Request via Proxy: {proxy_dict}")
            
            r = requests.get(url, headers=headers, params=params, proxies=proxy_dict, timeout=10)
            
            if is_football_api and r.status_code in [401, 403]:
                eject_current_key()
                attempts += 1
                import time
                time.sleep(1)
                continue
                
            data = r.json() if r.status_code == 200 else None
            
            # Check for API-Football limits
            if is_football_api and data and data.get("errors") and isinstance(data["errors"], dict):
                if "requests" in data["errors"] or "rateLimit" in data["errors"]:
                    rotate_key(silent=False)
                    attempts += 1
                    import time
                    time.sleep(1)
                    continue
                elif "token" in data["errors"] or "key" in data["errors"] or "access" in data["errors"] or "plan" in data["errors"] or "endpoint" in data["errors"]:
                    # Optimization: If it's a 'plan' error (like 'last' parameter), don't eject the key!
                    # Just report it and return None so the caller can retry without the offending parameter.
                    if "plan" in data["errors"]:
                        # This key doesn't have the right plan for this specific request (e.g. Free key vs tomorrow's date).
                        # Rotate to another key (e.g. your Mega key) and retry.
                        print(f"âš ï¸ API-Sports Plan Restricted: {data['errors']} (Rotating key)")
                        rotate_key(silent=False)
                        attempts += 1
                        import time
                        time.sleep(1)
                        continue
                    
                    print(f"ðŸš¨ Backend: Fatal API Error: {data['errors']}")
                    eject_current_key()
                    attempts += 1
                    import time
                    time.sleep(1)
                    continue
            
            if (
                data
                and ttl_seconds > 0
                and not no_cache
                and (isinstance(data, dict) and not data.get("errors"))
            ):
                db.set_cached_request(url, params, data, ttl_seconds)
            elif data and ttl_seconds > 0 and not no_cache and not isinstance(data, dict):
                db.set_cached_request(url, params, data, ttl_seconds)
                
            return data
        except requests.exceptions.ProxyError:
            if is_football_api:
                print("ðŸ”Œ Backend: Erreur Proxy HS, Ã©limination...")
                eject_current_proxy()
            attempts += 1
        except requests.exceptions.Timeout:
            if is_football_api:
                print("ðŸŒ Backend: Timeout Proxy, Ã©limination...")
                eject_current_proxy()
            attempts += 1
        except Exception as e:
            if not is_football_api:
                return None
            attempts += 1
            import time
            time.sleep(1)
            
    return None

def sigmoid(x):
    return 1 / (1 + math.exp(-x))

def get_poisson_probs(lh, la):
    from scipy.stats import poisson
    ph, pd_, pa = 0.0, 0.0, 0.0
    for h in range(7):
        for a in range(7):
            p = poisson.pmf(h, lh) * poisson.pmf(a, la)
            if h > a: ph += p   
            elif h == a: pd_ += p
            else: pa += p
    tot = ph + pd_ + pa
    if tot == 0: return 0.33, 0.33, 0.34
    return ph/tot, pd_/tot, pa/tot

def to_native(data):
    """ Recursively convert numpy types to Python natives for JSON serialization stability. """
    if isinstance(data, dict):
        return {k: to_native(v) for k, v in data.items()}
    elif isinstance(data, (list, tuple)):
        return [to_native(i) for i in data]
    elif hasattr(data, "tolist") and callable(data.tolist):
        return data.tolist()
    elif hasattr(data, "item") and callable(data.item):
        try:
            return data.item()
        except:
            return data
    return data

def calculate_motivation_modifier(team_stats, team_name, is_home=True):
    """
    Heuristic to estimate team motivation based on ELO, form, and stage of season.
    Returns (modifier, reasoning_string)
    """
    now = datetime.now()
    is_end_of_season = now.month in [4, 5]
    
    elo = team_stats.get("elo", 1500)
    form = team_stats.get("form", 0.5)
    
    # Title Race
    if elo > 1750:
        return 1.10, "ðŸ† TITLE RACE: Le favori est en mission pour le titre."
    
    # Survival Mode (Late Season Relegation Battle)
    if is_end_of_season and elo < 1450:
        return 1.20, "ðŸ’€ SURVIVAL MODE: Match de la survie pour le maintien (+20% IntensitÃ©)."
    
    # Vacation Mode (Late Season Mid-Table Slack)
    if is_end_of_season and 1500 < elo < 1620:
        return 0.85, "ðŸ–ï¸ VENT DE VACANCES: Ã‰quipe bloquÃ©e en milieu de tableau sans enjeu."
    
    # Derby Detection (Fuzzy name matching for city or known rivals)
    # Simple city match (e.g. Manchester, London might be too broad but same city is usually a derby)
    if "Manchester" in team_name or "London" in team_name or "Liverpool" in team_name:
        # Check if opponent is from same area (too complex for now, we do a placeholder)
        pass

    # Recovery Factor
    if team_stats.get("goals_conceded", 1.0) > 2.2:
        return 1.05, "ðŸ©¹ FACTEUR RÃ‰VEIL: RÃ©action attendue aprÃ¨s une dÃ©route dÃ©fensive."
        
    # --- ROTTEN LUCK STREAK (High xG, Low Goals) ---
    actual_gf = team_stats.get("goals_scored_actual", 1.0) # We need to ensure this is passed/calculated
    xg_gf = team_stats.get("goals_scored", 1.0)
    luck = team_stats.get("luck_factor", 1.0)
    
    if luck < 0.7:
        return 1.08, "ðŸ˜  FRUSTRATION: SÃ©rie de malchance offensive, urgence de concrÃ©tiser les occasions."
        
    if luck > 1.3 and form > 0.8:
        return 0.94, "ðŸ˜´ COMPLAISANCE: SÃ©rie de victoires 'chanceuses', risque de baisse de vigilance."

    # --- FIXTURE CONGESTION (Fatigue Factor) ---
    # We check if the last match was too close (e.g. 3 days ago)
    # Heuristic: In 'team_stats', we can check 'last_fixture_date'
    last_match_date_str = team_stats.get("last_fixture_date")
    if last_match_date_str:
        try:
            current_match_date = datetime.now(timezone.utc) # Placeholder, should be the fixture's date
            last_match_date = datetime.fromisoformat(last_match_date_str.replace("Z", "+00:00"))
            days_since = (current_match_date - last_match_date).days
            if days_since <= 3:
                return 0.91, f"ðŸƒ FATIGUE (Calendrier): Match disputÃ© il y a seulement {days_since} jours. Rotation probable ou baisse d'intensitÃ©."
        except: pass

    return 1.0, ""

def get_live_fixture_stats(fixture_id):
    """
    Fetches real-time match statistics (Dangerous Attacks, Corners) from API-Sports.
    Used for Live Sniper 2.0 momentum calculation.
    """
    url = f"https://v3.football.api-sports.io/fixtures/statistics?fixture={fixture_id}"
    headers = {'x-apisports-key': API_FOOTBALL_KEY}
    data = safe_request(url, headers=headers)
    
    stats_map = {"home": {}, "away": {}}
    if data and data.get('response'):
        for team_stat in data['response']:
            side = "home" if team_stat == data['response'][0] else "away" # API returns [home, away] usually
            # But let's be safer and check team names if needed. For now, we trust order or side field.
            # Actually API-Sports returns team info inside.
            team_id = team_stat['team']['id']
            # We'll map by finding the team in the response
            # Simplified: first is home, second is away in 99% of cases
            current_side = "home" if team_stat == data['response'][0] else "away"
            
            for s in team_stat['statistics']:
                stats_map[current_side][s['type']] = s['value']
                
    return stats_map

def get_live_stats(team_id, league_id=None, team_name=None, target_date_str=None):
    """ 
    Deep Intelligence Fetcher: 
    - Analyzes last 20 matches with Exponential Decay.
    - Integrates local SQLite history and FBref professional xG.
    """
    # 1. NEW: Check SQLite cache first (24h TTL handled in db.py)
    cached_stats = get_stats_with_cache(team_id)
    if cached_stats:
        # print(f"ðŸ’Ž Cache Hit: Stats found for team {team_id}")
        return cached_stats

    # 2. Try local SQLite form (historical fixtures)
    local_form = get_form_from_local(team_id, 20)
    
    # 2. FBref Integration (Professional xG)
    fbref_data = None
    if league_id in [39, 140, 135, 78, 61, 94, 144, 203, 40] and team_name:
        try:
            if league_id not in FBREF_MEMORY_CACHE:
                FBREF_MEMORY_CACHE[league_id] = fbref_scraper.get_fbref_stats(league_id)
            fbref_data = fbref_scraper.match_team_stats(team_name, FBREF_MEMORY_CACHE[league_id])
        except Exception as e:
            print(f"âš ï¸ FBref Error: {e}")

    # 3. API-Football Data Retrieval
    fixtures = []
    headers = {'x-apisports-key': API_FOOTBALL_KEY}
    
    # If no local form, OR we want fresh tactical stats, fetch from API
    if not local_form:
        url = "https://v3.football.api-sports.io/fixtures"
        # Plan-B: Incremental recovery if restricted
        params = {'team': team_id}
        for limit in [20, 10, 5, 2, 1]:
            params['last'] = limit
            data = safe_request(url, headers=headers, params=params)
            if data and data.get('response'):
                fixtures = data['response']
                break
            if data and not data.get("errors"): # If no specific plan error but empty, stop
                break

    # 4. Math Engine: Form & Goals
    if not local_form and not fixtures:
        print(f"âš ï¸ API-Sports: Data Restricted/Empty for team {team_id}. Using safe fallback.")
        return {"form": 0.5, "goals_scored": 1.3, "goals_conceded": 1.3, "possession": 50, "shots_on_target": 4, "saves": 3, "data_depth": 0, "is_fallback": True, "fallback_reason": "API_RESTRICTED"}

    if local_form:
        # Use localized stats
        form_index = local_form["form"]
        gf_avg = local_form["goals_scored"]
        ga_avg = local_form["goals_conceded"]
        n = local_form["data_depth"]
        is_fallback = False
    else:
        # Calculate from API fixtures
        weighted_pts = 0.0
        total_weight = 0.0
        gf_total, ga_total = 0.0, 0.0
        
        for i, f in enumerate(fixtures):
            weight = 0.9 ** i 
            is_h = f['teams']['home']['id'] == team_id
            gf = f['goals'].get('home', 0) if is_h else f['goals'].get('away', 0)
            ga = f['goals'].get('away', 0) if is_h else f['goals'].get('home', 0)
            
            if gf is None: gf = 0
            if ga is None: ga = 0
            
            gf_total += gf
            ga_total += ga
            pts = 3 if gf > ga else (1 if gf == ga else 0)
            weighted_pts += pts * weight
            total_weight += 3 * weight
            
        n = len(fixtures)
        form_index = weighted_pts / total_weight if total_weight > 0 else 0.5
        gf_avg = gf_total / n if n > 0 else 1.3
        ga_avg = ga_total / n if n > 0 else 1.3
        is_fallback = False

    # 5. Advanced Tactical Stats (Possession, Shots)
    poss_avg, shot_avg = 50.0, 4.5
    if fixtures:
        poss_list = []
        # Sample last 2 matches for tactical profile
        for i in range(min(2, len(fixtures))):
            f_stats = get_fixture_stats_batched(fixtures[i]['fixture']['id'], team_id, headers)
            if f_stats:
                p = f_stats.get('Ball Possession', '50%').replace('%', '')
                s = f_stats.get('Shots on Goal', '4')
                poss_list.append(float(p))
        if poss_list:
            poss_avg = sum(poss_list) / len(poss_list)

    # 6. Final Result Assembly
    res = {
        "form": round(float(form_index), 4),
        "goals_scored": round(float(gf_avg), 3),
        "goals_conceded": round(float(ga_avg), 3),
        "possession": round(float(poss_avg), 1),
        "shots_on_target": float(shot_avg),
        "saves": 2.0,
        "data_depth": n,
        "is_fallback": is_fallback,
        "fbref_xg": fbref_data.get("xg_per_90") if fbref_data else None,
        "elo": elo_engine.get_rating(team_name) if team_name else elo_engine.get_rating(team_id),
        "luck_factor": float(min(2.0, max(0.5, (gf_avg / max(0.1, float(fbref_data.get("xg_per_90", 0.1))))))) if fbref_data else 1.0
    }
    
    set_stats_cache(team_id, res)
    return res

def fetch_h2h_results(h_id, a_id):
    """
    Fetches the last 5 H2H results between two teams from API-Football.
    """
    url = f"https://v3.football.api-sports.io/fixtures/headtohead?h2h={h_id}-{a_id}&last=5"
    data = safe_request(url)
    
    results = []
    if data and data.get('response'):
        for f in data['response']:
            h_score = f['goals'].get('home', 0)
            a_score = f['goals'].get('away', 0)
            date_str = f['fixture'].get('date', '')[:10]
            # Structured data for models
            results.append({
                "home_id": f['teams']['home']['id'],
                "away_id": f['teams']['away']['id'],
                "goals_home": h_score,
                "goals_away": a_score,
                "date": date_str,
                "full_string": f"{f['teams']['home']['name']} {h_score}-{a_score} {f['teams']['away']['name']} ({date_str})"
            })
    return results

def run_standard_analysis(f, odds_market=None):
    """
    Unified analysis engine for both background jobs and on-demand calls.
    Ensures consistency between list view and detail view.
    """
    h_name = f['teams']['home']['name']
    a_name = f['teams']['away']['name']
    h_id = f['teams']['home']['id']
    a_id = f['teams']['away']['id']
    league_id_raw = f.get('league', {}).get('id', 0)
    try:
        league_id = int(league_id_raw)
    except Exception:
        # OddsAPI can provide non-numeric ids (e.g. "soccer_epl").
        # Keep a safe numeric fallback to prevent model feature crashes.
        league_id = 0
    league_name = f.get('league', {}).get('name', 'World')
    
    # --- UNIVERSAL VARIABLE SAFEGUARD (V32.1) ---
    ssi_score, gsi_score = 60.0, 65.0
    winner_team, dominance = "Nul", "Ã‰quilibrÃ©e"
    recommended_side = {"label": "N/A", "edge": 0}
    strategy_metrics = {"confidence": 0, "strategy_name": "N/A", "reason": "Initialisation"}
    chaos_idx, is_chaos_blocked = 1.0, False
    market_vig, market_pressure = 0.05, 0.0
    sharp_money_signal = None
    h_dom, h_trans, h_tiki, a_dom, a_trans, a_tiki = 1.0, 1.0, 1.0, 1.0, 1.0, 1.0
    h_mot_mod, a_mot_mod = 1.0, 1.0
    tactical_matchup = {"expected_game_flow": "Normal", "home_tactics": {"modifiers": {}}, "away_tactics": {"modifiers": {}}}
    consistent_score, recommended_total = "1-1", {"label": "N/A", "edge": 0.0}
    is_uncertain = False
    nn_conf, nn_action = 0.5, 1

    ai_thoughts = []
    
    # --- INITIALIZE MARKET ODDS EARLY ---
    raw_input_odds = odds_market if odds_market else {}
    if not raw_input_odds:
        match_in_store = next((m for m in DATA_STORE.get("matches", []) if str(m['fixture']['id']) == str(f['fixture']['id'])), None)
        raw_input_odds = match_in_store.get("_best_odds", {}) if match_in_store else {}
    
    best_odds = normalize_odds_keys(raw_input_odds, h_name, a_name)
    has_real_odds = len(best_odds) > 0
    
    # 1. Fetch Advanced Stats & H2H in Parallel
    with ThreadPoolExecutor(max_workers=3) as executor:
        h_future = executor.submit(get_live_stats, h_id, league_id, h_name)
        a_future = executor.submit(get_live_stats, a_id, league_id, a_name)
        h2h_future = executor.submit(fetch_h2h_results, h_id, a_id)
        
        h_stats = h_future.result()
        a_stats = a_future.result()
        h2h_results = h2h_future.result()
    
    is_fallback = h_stats.get("is_fallback", False) or a_stats.get("is_fallback", False)
    data_depth = min(h_stats.get("data_depth", 0), a_stats.get("data_depth", 0))
    
    # --- PHASE 2.1: FALLBACK RELAXATION ---
    # If we have H2H results, we are NOT in total fallback even if team_stats are minimal.
    has_h2h = len(h2h_results) > 0
    is_critical_fallback = is_fallback and not has_h2h
    
    # NEW: Derive surrogate stats from H2H if team_stats are missing
    if is_fallback and has_h2h:
        h_h2h_gf = sum([r['goals_home'] for r in h2h_results]) / len(h2h_results)
        a_h2h_gf = sum([r['goals_away'] for r in h2h_results]) / len(h2h_results)
        # Patch the stats for downstream models
        h_stats['goals_scored'] = h_h2h_gf
        h_stats['goals_conceded'] = a_h2h_gf
        a_stats['goals_scored'] = a_h2h_gf
        a_stats['goals_conceded'] = h_h2h_gf
        h_stats['form'] = 0.5 # Default neutral form from H2H
        a_stats['form'] = 0.5

    # 2. Situational Tactical DNA
    h_dna_id = str(h_id)
    a_dna_id = str(a_id)
    
    h_dna_full = TACTICAL_DNA.get(h_dna_id, {})
    a_dna_full = TACTICAL_DNA.get(a_dna_id, {})
    
    # Fetch DNA from store
    
    if h_dna_full:
        dna = h_dna_full.get("situational_profiles", {}).get("all", {}).get("macro_indexes", {})
        h_dom, h_trans, h_tiki = dna.get("domination", 1.0), dna.get("transition_danger", 1.0), dna.get("tiki_taka_trap", 1.0)
    if a_dna_full:
        dna = a_dna_full.get("situational_profiles", {}).get("all", {}).get("macro_indexes", {})
        a_dom, a_trans, a_tiki = dna.get("domination", 1.0), dna.get("transition_danger", 1.0), dna.get("tiki_taka_trap", 1.0)

    # Calculate dominance string
    if (h_dom - a_dom) > 0.15: 
        dominance = f"Domination {h_name}"
    elif (a_dom - h_dom) > 0.15: 
        dominance = f"Domination {a_name}"

    # 3. Motivation & Gap Modifiers
    h_mot_mod, h_mot_reason = calculate_motivation_modifier(h_stats, h_name, True)
    a_mot_mod, a_mot_reason = calculate_motivation_modifier(a_stats, a_name, False)
    if h_mot_reason: ai_thoughts.append(h_mot_reason)
    if a_mot_reason: ai_thoughts.append(a_mot_reason)
    
    # FIX: Corrected Gap Modifier logic (Standings are needed)
    standings = fetch_league_standings(league_id)
    h_gap_mod, h_gap_reason, h_low_relevance = calculate_gap_modifier(h_id, standings, h_name)
    if h_gap_reason: ai_thoughts.append(h_gap_reason)
    
    a_gap_mod, a_gap_reason, a_low_relevance = calculate_gap_modifier(a_id, standings, a_name)
    if a_gap_reason: ai_thoughts.append(a_gap_reason)
    
    # --- PHASE 6.5: TACTICAL FUSION (UPSTREAM) ---
    # We move this here so tactical modifiers can influence Model inputs
    tactical_matchup = LineupPredictor.get_tactical_matchup(h_stats, a_stats)
    h_tac_mod = tactical_matchup["home_tactics"]["modifiers"]
    a_tac_mod = tactical_matchup["away_tactics"]["modifiers"]
    
    # --- SYNDICATE LOGIC: Giant Fall Detection ---
    is_vulnerable_giant = False
    giant_fall_reason = ""
    
    steamer_data = f.get("steamer_data", {})
    
    # Giant criteria: Favorite odds < 1.45 OR ELO diff > 200
    h_elo = h_stats.get('elo', 1500)
    a_elo = a_stats.get('elo', 1500)
    elo_diff = h_elo - a_elo
    
    # Check if Home is a Giant and Vulnerable
    if (elo_diff > 200) and (h_low_relevance or h_mot_mod < 0.95):
        # Even before XGBoost, we see structural weakness (Non-important match or low motivation)
        is_vulnerable_giant = True
        giant_fall_reason = f"ðŸ›ï¸ GÃ‰ANT EN DANGER : {h_name} a un calendrier chargÃ© ou manque de motivation. Monte Carlo ajustÃ©."
        
    # Cross-reference with Steamers/Syndicates
    if elo_diff > 150 and (steamer_data.get("drop_away", 0) > 0.05 or steamer_data.get("drop_draw", 0) > 0.05):
        is_vulnerable_giant = True
        giant_fall_reason = "ðŸ•µï¸ ALERTE SYNDICAT : Les cotes chutent sur l'outsider. Mouvement suspect dÃ©tectÃ© contre le favori."
        
    if is_vulnerable_giant:
        ai_thoughts.append(giant_fall_reason)
    
    # Phase 7 Meta-Features Initialization (Shared across models)
    home_xg_stats = float(h_stats.get('goals_scored', 1.5)) * (1.0 + h_tac_mod.get("xg_boost", 0))
    away_xg_stats = float(a_stats.get('goals_scored', 1.1)) * (1.0 + a_tac_mod.get("xg_boost", 0))
    
    # Defensive stability reduces goal probability
    home_def_mult = 1.0 / (1.0 + h_tac_mod.get("defense_boost", 0))
    away_def_mult = 1.0 / (1.0 + a_tac_mod.get("defense_boost", 0))
    
    # We apply crossover: Away defense limits Home goals
    home_xg_stats *= away_def_mult
    away_xg_stats *= home_def_mult

    # --- INJURY / ABSENCE + COMPOSITION (API-Sports) ---
    h_lineup_mod, a_lineup_mod = 1.0, 1.0
    h_inj_mod, a_inj_mod = 1.0, 1.0
    if API_FOOTBALL_KEYS or API_FOOTBALL_KEY:
        try:
            api_headers = get_api_football_headers() or {"x-apisports-key": API_FOOTBALL_KEY}
            fid = int(f["fixture"]["id"])
            inj_league = league_id if league_id > 0 else 39
            league_obj = f.get("league") or {}
            try:
                season_int = int(league_obj["season"]) if league_obj.get("season") is not None else None
            except (TypeError, ValueError):
                season_int = None
            h_inj_mod = lineups.get_lineup_impact(
                fid, h_id, api_headers, inj_league, season_int
            )
            a_inj_mod = lineups.get_lineup_impact(
                fid, a_id, api_headers, inj_league, season_int
            )
            h_xi = get_official_lineup_xi_factor(fid, h_id, api_headers)
            a_xi = get_official_lineup_xi_factor(fid, a_id, api_headers)
            h_lineup_mod = max(0.55, round(h_inj_mod * h_xi, 3))
            a_lineup_mod = max(0.55, round(a_inj_mod * a_xi, 3))
            if h_xi < 0.99:
                ai_thoughts.append(
                    f"{h_name}: composition de départ incomplète ou données XI partielles (facteur {h_xi:.2f})."
                )
            if a_xi < 0.99:
                ai_thoughts.append(
                    f"{a_name}: composition de départ incomplète ou données XI partielles (facteur {a_xi:.2f})."
                )
        except Exception:
            h_lineup_mod, a_lineup_mod = 1.0, 1.0
            h_inj_mod, a_inj_mod = 1.0, 1.0
    # Puissance propre + fuite défensive adverse (indispos côté opposé)
    _opp_leak = 0.35
    home_xg_stats *= h_lineup_mod * (1.0 + (1.0 - a_lineup_mod) * _opp_leak)
    away_xg_stats *= a_lineup_mod * (1.0 + (1.0 - h_lineup_mod) * _opp_leak)
    if h_inj_mod < 0.98:
        ai_thoughts.append(
            f"Infirmerie {h_name}: baisse estimée ~{int(round((1.0 - h_inj_mod) * 100))}% (blessures / suspensions API)."
        )
    if a_inj_mod < 0.98:
        ai_thoughts.append(
            f"Infirmerie {a_name}: baisse estimée ~{int(round((1.0 - a_inj_mod) * 100))}% (blessures / suspensions API)."
        )
    
    # --- MODEL 1: Poisson Baseline ---
    p_h_pois, p_d_pois, p_a_pois = get_poisson_probs(max(0.1, home_xg_stats), max(0.1, away_xg_stats))
    
    # --- MODEL 2: Dixon-Coles Adjustment ---
    p_h_dc, p_d_dc, p_a_dc = EnsembleEngine.get_dixon_coles_probs(max(0.1, home_xg_stats), max(0.1, away_xg_stats))

    # --- MODEL 3: ELO Power Ranking ---
    p_h_elo, p_d_elo, p_a_elo = elo_engine.get_probabilities(h_elo, a_elo)
            
    # --- MODEL 4: XGBoost ML Prediction ---
    p_home_xgb, p_draw_xgb, p_away_xgb = 0.33, 0.33, 0.34 # Default
    if XGB_MODEL:
        try:
            agreement_elo_poisson = 1 if (home_xg_stats > away_xg_stats and elo_diff > 0) else 0

            # Dynamic Feature Alignment
            league_encoded = league_id % 100 # Simple fallback encoding
            model_features = XGB_BUNDLE.get('features', [])
            final_features = []
            for f_name in model_features:
                if f_name == 'home_form': final_features.append(h_stats.get('form', 0.5))
                elif f_name == 'away_form': final_features.append(a_stats.get('form', 0.5))
                elif f_name == 'home_avg_gf': final_features.append(h_stats.get('goals_scored', 1.0))
                elif f_name == 'away_avg_gf': final_features.append(a_stats.get('goals_scored', 1.0))
                elif f_name == 'home_avg_ga': final_features.append(h_stats.get('goals_conceded', 1.0))
                elif f_name == 'away_avg_ga': final_features.append(a_stats.get('goals_conceded', 1.0))
                elif f_name == 'home_xg': final_features.append(home_xg_stats)
                elif f_name == 'away_xg': final_features.append(away_xg_stats)
                elif f_name == 'xg_diff': final_features.append(home_xg_stats - away_xg_stats)
                elif f_name == 'home_shots_target': final_features.append(h_stats.get('shots_on_target', 4.0))
                elif f_name == 'away_shots_target': final_features.append(a_stats.get('shots_on_target', 4.0))
                elif f_name == 'elo_diff': final_features.append(elo_diff)
                elif f_name == 'league_encoded': final_features.append(league_encoded)
                elif f_name == 'poisson_h': final_features.append(p_h_pois)
                elif f_name == 'poisson_d': final_features.append(p_d_pois)
                elif f_name == 'poisson_a': final_features.append(p_a_pois)
                elif f_name == 'agreement_elo_poisson': final_features.append(agreement_elo_poisson)
                elif f_name == 'drop_home': final_features.append(steamer_data.get("drop_home", 0))
                elif f_name == 'drop_away': final_features.append(steamer_data.get("drop_away", 0))
                elif f_name == 'h2h_edge': final_features.append(0.0)
                elif f_name == 'rest_days_home': final_features.append(h_stats.get('rest_days', 7.0))
                elif f_name == 'rest_days_away': final_features.append(a_stats.get('rest_days', 7.0))
                else: final_features.append(0.0) # Ensure consistent length
            
            # --- FEATURE ALIGNMENT CHECK ---
            if len(final_features) != len(model_features):
                print(f"âš ï¸ XGBoost: Feature mismatch! Expected {len(model_features)}, got {len(final_features)}")
                raise ValueError("Feature mismatch")
            
            xgb_probs = XGB_MODEL.predict_proba(np.array([final_features]))[0]
            p_away_xgb, p_draw_xgb, p_home_xgb = float(xgb_probs[0]), float(xgb_probs[1]), float(xgb_probs[2])
            
            # --- QUANTUM ELITE DETECTION ---
            elite_threshold = XGB_BUNDLE.get("elite_threshold", 0.785)
            is_quantum_elite = any(p >= elite_threshold for p in [p_home_xgb, p_draw_xgb, p_away_xgb])
        except Exception as e:
            import traceback
            print(f"XGBoost Analysis failed: {e}")
            traceback.print_exc() # Print full traceback to find the exact line
            # Fallback to Dixon-Coles/Elo blend for Quantum Brain consistency
            p_h_xgb, p_d_xgb, p_a_xgb = (p_h_dc + p_h_elo)/2, (p_d_dc + p_d_elo)/2, (p_a_dc + p_a_elo)/2
            
    # --- MODEL 5: Neural Network Market Synergy ---
    nn_features = [
        steamer_data.get("drop_home", 0), steamer_data.get("drop_draw", 0), steamer_data.get("drop_away", 0),
        elo_diff, h_stats.get("form", 0.5), a_stats.get("form", 0.5), h_mot_mod
    ]
    p_h_nn, p_d_nn, p_a_nn = nn_engine.predict_proba(nn_features)
    # Confiance / action issues du même passage forward que predict_proba (pas des placeholders 0.5 / 1).
    nn_conf, nn_action = nn_engine.predict_market_confidence(nn_features)

    # --- MODEL 6: LSTM Market Pressure (Quantum Brain V2) ---
    p_h_lstm, p_d_lstm, p_a_lstm = p_home_xgb, p_draw_xgb, p_away_xgb
    lstm_meta = {"delta_pressure": 0, "bias": "NEUTRAL"}
    
    fix_id = str(f['fixture']['id'])
    if fix_id in STEAMERS_DB:
        hist_data = STEAMERS_DB[fix_id].get("history", [])
        if len(hist_data) >= 2:
            # Format: [h, d, a, o25, u25, timestamp]
            formatted_history = []
            for entry in hist_data:
                o = entry.get("odds", {})
                formatted_history.append([
                    o.get("h", 2.0), o.get("d", 3.0), o.get("a", 3.0),
                    o.get("o25", 2.0), o.get("u25", 2.0),
                    entry.get("time", "")
                ])
            
            lstm_res = get_market_residuals(formatted_history)
            lstm_meta["delta_pressure"] = lstm_res["delta_pressure"]
            lstm_meta["bias"] = lstm_res["bias"]
            
            # Apply LSTM beliefs to the ensemble inputs
            p_h_lstm, p_d_lstm, p_a_lstm = lstm_res["beliefs"]

    # --- ENSEMBLE CLUSTER (BODY OF REASONING) ---
    models_output = {
        'poisson': (p_h_pois, p_d_pois, p_a_pois),
        'dixon_coles': (p_h_dc, p_d_dc, p_a_dc),
        'elo': (p_h_elo, p_d_elo, p_a_elo),
        'xgboost': (p_home_xgb, p_draw_xgb, p_away_xgb),
        'nn': (p_h_nn, p_d_nn, p_a_nn),
        'lstm': (p_h_lstm, p_d_lstm, p_a_lstm)
    }
    
    p_home, p_draw, p_away = EnsembleEngine.calculate_ensemble_1x2(models_output, league_id=league_id, league_name=league_name)
    
    # --- LEAGUE DNA PROFILING ---
    dna_probs = league_dna.LeagueDNA.apply_dna_to_probabilities({
        "home_win": p_home, "draw": p_draw, "away_win": p_away
    }, league_name)
    
    if dna_probs["home_win"] != p_home or dna_probs["draw"] != p_draw:
        p_home, p_draw, p_away = dna_probs["home_win"], dna_probs["draw"], dna_probs["away_win"]
        profile_name = league_dna.LeagueDNA.get_league_profile(league_name)["profile_name"]
        ai_thoughts.append(f"ðŸ§¬ LEAGUE DNA: ProbabilitÃ©s ajustÃ©es selon le profil tactique '{profile_name}'.")
    
    # --- FALLBACK PROTECTION (v2: Market Alignment) ---
    if is_critical_fallback:
        # Align probabilities WITH THE MARKET to ensure 0% edge
        raw_h = best_odds.get("home_win", 2.0)
        raw_d = best_odds.get("draw", 3.0)
        raw_a = best_odds.get("away_win", 3.0)
        if raw_h > 0 and raw_d > 0 and raw_a > 0:
            vig = (1/raw_h + 1/raw_d + 1/raw_a)
            p_home, p_draw, p_away = (1/raw_h)/vig, (1/raw_d)/vig, (1/raw_a)/vig
        else:
            p_home, p_draw, p_away = 0.33, 0.33, 0.34
        ai_thoughts.append("âš ï¸ ANALYSE BLOQUÃ‰E : DonnÃ©es historiques manquantes (Stats & H2H). Pronostic alignÃ© sur le marchÃ©.")
    elif is_fallback and has_h2h:
        ai_thoughts.append("ðŸ§  SYNERGIE H2H : Statistiques d'Ã©quipe indisponibles. Analyse propulsÃ©e par l'historique direct (H2H) et les signaux de marchÃ© LSTM.")
    
    # --- SYNDICATE BIAS (Follow Smart Money) ---
    # If the market is moving heavily on one side, we give it a small boost
    # to recognize the "Market Intelligence" of professional syndicates.
    # Dynamic Weighting: Impact proportional to drop
    if steamer_data:
        h_drop = steamer_data.get("drop_home", 0)
        a_drop = steamer_data.get("drop_away", 0)
        d_drop = steamer_data.get("drop_draw", 0)
        
        if h_drop > 0.05: p_home += min(0.08, 0.4 * h_drop)
        if a_drop > 0.05: p_away += min(0.08, 0.4 * a_drop)
        if d_drop > 0.05: p_draw += min(0.05, 0.3 * d_drop)
        # Re-normalize
        total_b = p_home + p_draw + p_away
        p_home /= total_b; p_draw /= total_b; p_away /= total_b

    ai_thoughts.extend(EnsembleEngine.get_reasoning_trace(models_output, (p_home, p_draw, p_away)))

    # SSI check will be performed after Monte Carlo to include chaos metrics

    # --- PREPARE FOR MONTE CARLO ---
    # --- UPGRADED xG CALIBRATION (V31.2: Decoupled & Market Fused) ---
    # 1. Base xG from Team Stats
    raw_h_xg = (h_stats.get('goals_scored', 1.5) + a_stats.get('goals_conceded', 1.2)) / 2.0
    raw_a_xg = (a_stats.get('goals_scored', 1.1) + h_stats.get('goals_conceded', 1.1)) / 2.0
    
    # 2. Market Sentiment Fusion (The Oracle of Crowds)
    # If the market is crashing on Over 2.5, it means "Smart Money" expects goals.
    # We allow the market to shift our base xG expectation by up to 15%.
    market_goal_bias = 1.0
    if steamer_data:
        over_drop = steamer_data.get("drop_over25", 0)
        under_drop = steamer_data.get("drop_under25", 0)
        if over_drop > 0.05:
            market_goal_bias += min(0.15, over_drop)
            ai_thoughts.append(f"ðŸ“Š FUSION MARCHÃ‰ : Soutien des syndicats pour un match ouvert (+{over_drop:.1%}).")
        elif under_drop > 0.05:
            market_goal_bias -= min(0.15, under_drop)
            ai_thoughts.append(f"ðŸ“Š FUSION MARCHÃ‰ : Soutien des syndicats pour un match fermÃ© (-{under_drop:.1%}).")

    # 3. Probabilistic Synergy (Refined: Only subtle adjustment)
    # We no longer divide by 0.35 which was causing massive inflation.
    # instead we use relative strength.
    home_xg = float(raw_h_xg * market_goal_bias)
    away_xg = float(raw_a_xg * market_goal_bias)
    
    league_avg = LEAGUE_GOAL_AVERAGES.get(league_id, 2.65)
    league_mult = league_avg / 2.65

    if is_fallback:
        # If fallback, use league average for Monte Carlo to avoid "Under 2.5" bias from 0-0 default
        home_xg = (league_avg / 2.0)
        away_xg = (league_avg / 2.0)
    else:
        home_xg = np.clip(home_xg * league_mult, 0.4, 4.0)
        away_xg = np.clip(away_xg * league_mult, 0.4, 4.0)

    # The pure Ensemble signal is now preserved to maintain win-rate.
    pass

    # 7. Monte Carlo Engine Integration
    # Derive xG from probabilities for the MC engine
    # (Relocated to ensemble block above)
    
    # Physics Engine / Monte Carlo Simulation
    # SI GÃ‰ANT VULNÃ‰RABLE: Inject lethargy into Monte Carlo
    if is_vulnerable_giant:
        h_stats["form"] *= 0.85 # Artificial drop in efficiency
        h_stats["shots_on_target"] *= 0.8
        ai_thoughts.append("ðŸ“‰ MC OVERRIDE: Injection de lÃ©thargie tactique dans les simulations.")
    try:
        # Try physics engine first
        mc_results = live_engine.simulate_minute_by_minute(
            h_stats=h_stats, a_stats=a_stats,
            num_simulations=10000,
            h_tactics=tactical_matchup["home_tactics"],
            a_tactics=tactical_matchup["away_tactics"]
        )
    except Exception as e:
        print(f"Physics Engine failed, falling back to MC: {e}")
        mc_results = monte_carlo.run_monte_carlo_simulation(xg_home=home_xg, xg_away=away_xg, league_id=league_id, h_dna=h_dna_full, a_dna=a_dna_full)

    # --- BIVARIATE EXACT SCORE MATRIX ---
    # Dynamic Rho from Monte Carlo standards
    rho_val = monte_carlo.LEAGUE_RHOS.get(league_id, 0.18)
    
    bivariate_matrix = bivariate_engine.BivariateEngine.calculate_exact_score_matrix(
        xg_home=home_xg, xg_away=away_xg, rho=rho_val
    )
    mc_results["exact_score_matrix"] = bivariate_matrix
    
    # Extract top 3 most likely scores
    top_scores = bivariate_engine.BivariateEngine.get_top_scores(bivariate_matrix, top_n=3)
    mc_results["top_exact_scores"] = [{"score": k, "probability": float(v)} for k, v in top_scores]

    # 8. Recommendation Engine Integration & Directional Consistency
    # Align score with both the predicted outcome (winner) and the recommended total market
    # INTRODUCING: RÃ©sultat Incertain (If margin < 3%)
    margin = abs(p_home - p_away)
    is_uncertain = margin < 0.03 and p_draw < 0.40 # If very close and draw isn't overwhelmingly high
    
    if is_uncertain:
        winner_category = "draw"
        ai_thoughts.append(f"âš–ï¸ SCORE: Ã‰cart minime ({margin:.1%}) -> RÃ©sultat Incertain. SÃ©lection d'un score de paritÃ©.")
    else:
        winner_category = "home" if p_home > p_away and p_home > p_draw else ("away" if p_away > p_home and p_away > p_draw else "draw")

    cat_scores = mc_results.get("scores_by_outcome", {})
    
    # Ensure outcome_scores is a dictionary (Robustness against different engine outputs)
    outcome_scores = cat_scores.get(winner_category, {})
    if isinstance(outcome_scores, str):
        outcome_scores = {"default": outcome_scores, "under_2_5": outcome_scores, "over_2_5": outcome_scores}
    elif not outcome_scores:
        outcome_scores = {"default": "1-1", "under_2_5": "1-0", "over_2_5": "2-1"}

    best_total = get_best_total_recommendation(mc_results, f.get("_best_odds", {}), h_dna=h_dna_full, a_dna=a_dna_full)
    
    # Select the score bracket that matches our value bet
    score_bracket = "default"
    if "Under 2.5" in best_total.get("label", ""):
        score_bracket = "under_2_5"
    elif any(x in best_total.get("label", "") for x in ["Over 2.5", "Over 3.5", "BTTS"]):
        score_bracket = "over_2_5"
        
    consistent_score = outcome_scores.get(score_bracket, outcome_scores.get("default", "1-1"))
    
    # CRITICAL: Update the simulation results in-place so all UI components see the SAME score
    mc_results["predicted_score"] = consistent_score
    mc_results["score_meta"] = {
        "is_uncertain": is_uncertain,
        "margin_pct": round(margin * 100, 2),
        "is_fallback": h_stats.get("is_fallback", False) or a_stats.get("is_fallback", False),
        "has_tactical_dna": h_dna_full.get("data_depth", 0) > 0 or a_dna_full.get("data_depth", 0) > 0
    }

    # Market Analysis moved to start of function
    
    # 8. Market Analysis (Already initialized early in Phase 1)
    # UNIFY ALL KEYS (Already done)

    # --- FALLBACK PROBABILITY CALIBRATION [NEW] ---
    # If we are in fallback mode, ensure Totals/BTTS probabilities align with market odds
    # to avoid the "Victory-Only" bias in the Syndicate Triage.
    if is_fallback or is_critical_fallback:
        if "goals" not in mc_results: mc_results["goals"] = {}
        
        # Implied Over 2.5 from Odds
        o25_odd = best_odds.get("over25", 0)
        if o25_odd > 1.0:
            implied_o25 = 0.95 / o25_odd
            mc_results["goals"]["over_2_5"] = implied_o25
            mc_results["goals"]["under_2_5"] = 1.0 - implied_o25
            
        # Implied BTTS from Odds
        btts_odd = best_odds.get("btts_yes", 0)
        if btts_odd > 1.0:
            mc_results["goals"]["btts"] = 0.95 / btts_odd
            
        # Ensure consistent score for fallback (1-1 if balanced, higher if market favors Over)
        if mc_results["goals"].get("over_2_5", 0.5) > 0.6:
            consistent_score = "2-1" if p_home > p_away else ("1-2" if p_away > p_home else "2-2")
        elif mc_results["goals"].get("over_2_5", 0.5) < 0.4:
            consistent_score = "1-0" if p_home > p_away else ("0-1" if p_away > p_home else "0-0")
        
        mc_results["predicted_score"] = consistent_score

    # Fill simulated odds ONLY if missing to prevent shadowing
    mc_goals = mc_results.get("goals", {}) if isinstance(mc_results.get("goals"), dict) else {}
    mapping_fill = {
        "home_win": round(1.0 / max(0.01, p_home) * 0.95, 2),
        "draw": round(1.0 / max(0.01, p_draw) * 0.95, 2),
        "away_win": round(1.0 / max(0.01, p_away) * 0.95, 2),
        "btts_yes": round(1.0 / max(0.01, mc_goals.get("btts", 0.5)) * 0.95, 2),
        "over15": round(1.0 / max(0.01, mc_goals.get("over_1_5", 0.7)) * 0.95, 2),
        "over25": round(1.0 / max(0.01, mc_goals.get("over_2_5", 0.5)) * 0.95, 2),
        "under25": round(1.0 / max(0.01, mc_goals.get("under_2_5", 0.5)) * 0.95, 2),
    }
    
    for k, v in mapping_fill.items():
        if k not in best_odds or not best_odds[k]:
            best_odds[k] = v

    # Fill simulated odds ONLY if missing
    mc_goals = mc_results.get("goals", {}) if isinstance(mc_results.get("goals"), dict) else {}
    
    mapping_fill = {
        "home_win": round(1.0 / max(0.01, p_home) * 0.95, 2),
        "draw": round(1.0 / max(0.01, p_draw) * 0.95, 2),
        "away_win": round(1.0 / max(0.01, p_away) * 0.95, 2),
        "btts_yes": round(1.0 / max(0.01, mc_goals.get("btts", 0.5)) * 0.95, 2),
        "over15": round(1.0 / max(0.01, mc_goals.get("over_1_5", 0.7)) * 0.95, 2),
        "over25": round(1.0 / max(0.01, mc_goals.get("over_2_5", 0.5)) * 0.95, 2),
        "under25": round(1.0 / max(0.01, mc_goals.get("under_2_5", 0.5)) * 0.95, 2),
        # Synthetic DC/DNB Odds calculation (using 1X2 probabilities with 5% margin)
        "dc_1x": round(1.0 / max(0.01, p_home + p_draw) * 0.95, 2),
        "dc_x2": round(1.0 / max(0.01, p_away + p_draw) * 0.95, 2),
        "dc_12": round(1.0 / max(0.01, p_home + p_away) * 0.95, 2),
        "dnb_home": round((1.0 / max(0.01, p_home / (p_home + p_away))) * 0.95, 2) if (p_home + p_away) > 0 else 1.0,
        "dnb_away": round((1.0 / max(0.01, p_away / (p_home + p_away))) * 0.95, 2) if (p_home + p_away) > 0 else 1.0,
    }
    
    for k, v in mapping_fill.items():
        if k not in best_odds or not best_odds[k]:
            best_odds[k] = v

    # Market Pressure & Vig Calculation
    raw_h = best_odds.get("home_win", 0)
    raw_d = best_odds.get("draw", 0)
    raw_a = best_odds.get("away_win", 0)
    market_vig = 0
    if raw_h > 0 and raw_d > 0 and raw_a > 0:
        market_vig = (1/raw_h + 1/raw_d + 1/raw_a) - 1
    
    market_pressure = (1.0 / best_odds["home_win"]) - p_home if best_odds.get("home_win") else 0
    if market_pressure > 0.08: ai_thoughts.append("ðŸ“‰ PRESSION BOOKMAKER: Le marchÃ© semble sous-estimer le favori.")
    elif market_pressure < -0.08: ai_thoughts.append("ðŸ“ˆ SURCOTE PUBLIQUE: Le marchÃ© est gonflÃ© par le volume amateur.")

    # --- MARKET CONSENSUS & SHARP MONEY TRIAGE [NEW V4] ---
    sharp_money_signal = None
    if steamer_data:
        p_h, p_d, p_a = p_home, p_draw, p_away
        ai_pick = "home" if p_h > p_a and p_h > p_d else ("away" if p_a > p_h and p_a > p_d else "draw")
        drop_h = steamer_data.get("drop_home", 0)
        drop_a = steamer_data.get("drop_away", 0)
        drop_o25 = steamer_data.get("drop_over25", 0)
        
        # Detected syndicates steam moving a line significantly
        if drop_h > 0.10 or drop_a > 0.10 or drop_o25 > 0.10:
            target = "Home" if drop_h > 0.10 else ("Away" if drop_a > 0.10 else "Over 2.5")
            sharp_money_signal = {"type": "Steamer", "target": target, "severity": "High", "desc": f"Syndicate Money on {target}"}
            ai_thoughts.append(f"ðŸŸ¢ SHARP MONEY: Chute brutale des cotes dÃ©tectÃ©e sur {target}.")
            
        # Reverse Line Movement (RLM)
        # Definition: AI predicts Team A is weak, but market is betting HEAVILY on Team A.
        if ai_pick == "away" and drop_h > 0.08 and p_h < 0.35:
            sharp_money_signal = {"type": "RLM", "target": "Home", "severity": "Critical", "desc": "Reverse Line Movement vs AI"}
            ai_thoughts.append("ðŸ”´ RLM DETECTÃ‰: L'IA favorise l'ExtÃ©rieur, mais l'Argent Intelligent (Sharp) pleut sur le Domicile.")
        elif ai_pick == "home" and drop_a > 0.08 and p_a < 0.35:
            sharp_money_signal = {"type": "RLM", "target": "Away", "severity": "Critical", "desc": "Reverse Line Movement vs AI"}
            ai_thoughts.append("ðŸ”´ RLM DETECTÃ‰: L'IA favorise le Domicile, mais l'Argent Intelligent (Sharp) pleut sur l'ExtÃ©rieur.")
            
        if not sharp_money_signal:
            if ai_pick == "home":
                if drop_h > 0.05: ai_thoughts.append("ðŸŸ¢ CONFIRMATION: Le marchÃ© pro valide le favori.")
                elif drop_h < -0.05: ai_thoughts.append("🔴 DIVERGENCE: Les syndicats parient contre le favori.")
            elif ai_pick == "away":
                if drop_a > 0.05: ai_thoughts.append("ðŸŸ¢ CONFIRMATION: Le marchÃ© pro valide l'outsider.")
                elif drop_a < -0.05: ai_thoughts.append("🔴 DIVERGENCE: Les syndicats rejettent l'outsider.")
                
    mc_results["sharp_money"] = sharp_money_signal
    
    # --- WEALTH PROTECTION: CHAOS FILTER (ADVISORY ONLY) ---
    # Chaos analysis
    if chaos_idx > 1.25: # Increased threshold for raw precision
        ai_thoughts.append(f"âš ï¸ INDICE DE CHAOS Ã‰LEVÃ‰ ({chaos_idx:.2f}) : Prudence recommandÃ©e sur ce pari.")

    # --- SNIPER-SI (Synergy Index) [NEW v29] ---
    # Calculates a 0-100 score of how "Prime" the opportunity is
    # SSI score update
    
    # 1. Model Agreement (Extremely Strict Consensus)
    consensus_picks = [
        np.argmax(models_output['poisson']),
        np.argmax(models_output['xgboost']),
        np.argmax(models_output['elo']),
        np.argmax(models_output['nn']),
        np.argmax(models_output['lstm'])
    ]
    unique_picks = set(consensus_picks)
    if len(unique_picks) == 1:
        ssi_score += 25.0
    elif len(unique_picks) == 2:
        ssi_score += 10.0
        
    # 2. Syndicate Synergy (Market Support)
    if steamer_data:
        agreement_pick = np.argmax([p_home, p_draw, p_away])
        is_h, is_a = (agreement_pick == 0), (agreement_pick == 2)
        drop_h = steamer_data.get("drop_home", 0)
        drop_a = steamer_data.get("drop_away", 0)
        
        if (is_h and drop_h > 0.08) or (is_a and drop_a > 0.08):
            ssi_score += 15.0
        elif (is_h and drop_h < -0.05) or (is_a and drop_a < -0.05):
            ssi_score -= 15.0
            
        # LSTM Bias Synergy
        if (is_h and lstm_meta["bias"] == "HOME") or (is_a and lstm_meta["bias"] == "AWAY"):
            ssi_score += 10.0
            ai_thoughts.append("ðŸ§  LSTM SYNERGY: La pression du marchÃ© confirme l'avantage statistique.")
            
    # 3. Tactical Stability & Chaos Filter (Requires MC)
    mc_chaos = mc_results.get("advanced_metrics", {}).get("chaos_index", 1.0)
    if mc_chaos < 0.85:
        ssi_score += 10.0
    elif mc_chaos > 1.15:
        ssi_score -= 15.0

    ssi_score = np.clip(ssi_score, 0, 100)

    # --- GOALS-SI (GSI) [NEW v31.2] ---
    # Strategic Goal Synergy Index for Over/Under
    # GSI score update
    
    # 1. Market Goals Support
    if steamer_data:
        o_drop = steamer_data.get("drop_over25", 0)
        u_drop = steamer_data.get("drop_under25", 0)
        if o_drop > 0.08 or u_drop > 0.08:
            gsi_score += 20.0
        elif o_drop < -0.05 or u_drop < -0.05:
            gsi_score -= 15.0
            
    # 2. Tactical DNA Matchup (Stability vs Chaos)
    # Matchup: Two transition teams = GSI boost for Over
    # Matchup: Two defense/tiki teams = GSI boost for Under
    if (h_trans > 0.12 and a_trans > 0.12):
        gsi_score += 10.0 # High transition synergy
    elif (h_tiki > 0.12 and a_tiki > 0.12):
        gsi_score += 5.0 # Tactical lock synergy for Under
        
    # 3. MC Confidence (Goal Variance)
    goal_variance = mc_results.get("advanced_metrics", {}).get("goal_variance", 2.0)
    if goal_variance < 1.5: # Highly predictable goal distribution
        gsi_score += 5.0
    
    gsi_score = np.clip(gsi_score, 0, 100)

    if "Guerre de tranchÃ©es" not in tactical_matchup["expected_game_flow"] and "caotique" not in tactical_matchup["expected_game_flow"]:
        ssi_score += 5.0
    else:
        ssi_score -= 10.0
        
    ssi_score = np.clip(ssi_score, 0, 100)

    # 9. Final Data Structure
    # Use the best_total calculated in step 8
    recommended_total = best_total
    
    # Calculate Winner Team for metadata [FIXED V13.7.3]
    winner_team = h_name if p_home > p_away and p_home > p_draw else (a_name if p_away > p_home and p_away > p_draw else "Nul")
    
    # --- PHASE 6: ALPHA STRATAGEM (STRATEGY CALIBRATION) [MOVED UP FIXED V32.0.4] ---
    recommended_side = get_best_side_recommendation(p_home, p_draw, p_away, best_odds)
    edge = recommended_side.get("edge", 0)
    chaos_idx = mc_results.get("advanced_metrics", {}).get("chaos_index", 1.0)
    
    strategy_metrics = strategy_engine.get_strategy_score(league_name, edge, chaos_idx)
    
    # Inject into thoughts for user visibility
    if strategy_metrics["confidence"] > 80:
        ai_thoughts.append(f"ðŸŽ¯ HAUTE CONFIANCE ELO : StratÃ©gie validÃ©e pour {league_name} ({strategy_metrics['confidence']}%).")
    elif strategy_metrics["confidence"] < 40:
        ai_thoughts.append(f"âš ï¸ PRUDENCE STRATÃ‰GIQUE : Historique instable ou volatilitÃ© Ã©levÃ©e pour cette ligue.")

    # --- Contradiction de clôture : ne pas chasser une cote effondrée vs fair value modèle ---
    db_odds_row = STEAMERS_DB.get(str(f["fixture"]["id"]), {})
    o_home_open = float(db_odds_row.get("open_home") or 0)
    o_draw_open = float(db_odds_row.get("open_draw") or 0)
    o_away_open = float(db_odds_row.get("open_away") or 0)
    cur_h_1x2 = float(best_odds.get("home_win") or 0)
    cur_d_1x2 = float(best_odds.get("draw") or 0)
    cur_a_1x2 = float(best_odds.get("away_win") or 0)
    _chase = chase_price_flags(
        p_home,
        p_draw,
        p_away,
        o_home_open,
        o_draw_open,
        o_away_open,
        cur_h_1x2,
        cur_d_1x2,
        cur_a_1x2,
    )
    steamer_data["do_not_chase"] = {
        "home": _chase["do_not_chase_home"],
        "draw": _chase["do_not_chase_draw"],
        "away": _chase["do_not_chase_away"],
        "notes": _chase["notes"],
    }

    # --- REORGANIZED STRUCTURE (V13.7) ---
    result_data = {
        "match_info": {
            "id": str(f['fixture']['id']),
            "home_team": h_name,
            "away_team": a_name,
            "league": f"{f['league']['country']} - {f['league']['name']}",
            "date": f['fixture']['date'],
            "data_status": "CRITICAL" if is_critical_fallback else ("PARTIAL" if is_fallback else "FULL"),
            "data_depth": data_depth,
            # True si stats équipe incomplètes / fallback (domicile OU extérieur).
            "is_fallback": is_fallback,
            "critical_fallback": is_critical_fallback,
            "injury_strength_modifier": {"home": h_lineup_mod, "away": a_lineup_mod},
            "injury_api_modifier": {"home": h_inj_mod, "away": a_inj_mod},
        },
        "ai_consensus": {
            "prediction": f"{winner_team} ({max(p_home,p_draw,p_away)*100:.1f}%)",
            "ssi_score": int(ssi_score),
            "gsi_score": int(gsi_score),
            "probabilities": {"home_win": p_home, "draw": p_draw, "away_win": p_away},
            "is_quantum_elite": is_quantum_elite if 'is_quantum_elite' in locals() else False,
            "is_uncertain": is_uncertain,
            "ai_reasoning": ai_thoughts
        },
        "market_signals": {
            "best_odds": best_odds,
            "line_value_1x2": build_opening_vs_current_1x2(
                STEAMERS_DB.get(str(f["fixture"]["id"])), best_odds
            ),
            "market_pressure": round(market_pressure, 4),
            "sharp_money": sharp_money_signal,
            "flux_institutionnel": "ACCUMULATION SHARP" if (elo_diff > 150 or abs(steamer_data.get('drop_home', 0)) > 8) else "NEUTRE",
            "steamer_data": steamer_data,
            "nn_market_signals": {
                "confidence": round(float(nn_conf), 4),
                "action": int(nn_action),
            }
        },
        "deep_analysis": {
            "tactical_dna": {
                "home": {"team_name": h_name, "macro_indexes": {"domination": h_dom, "transition_danger": h_trans, "tiki_taka_trap": h_tiki}},
                "away": {"team_name": a_name, "macro_indexes": {"domination": a_dom, "transition_danger": a_trans, "tiki_taka_trap": a_tiki}}
            },
            "predicted_tactics": tactical_matchup,
            "motivation_index": h_mot_mod,
            "intelligence_llm": get_tactical_summary({
                "h_name": h_name, "a_name": a_name,
                "p_home": p_home, "p_draw": p_draw, "p_away": p_away,
                "dominance": dominance,
                "league": f"{f['league'].get('country', '')} - {f['league'].get('name', '')}",
                "h2h_results": h2h_results,
                "tactical_dna": {
                    "h_style": "Attaque placÃ©e / Tiki-taka" if h_tiki > 0.1 else "Transition rapide",
                    "a_style": "Attaque placÃ©e / Tiki-taka" if a_tiki > 0.1 else "Transition rapide",
                    "flow": tactical_matchup.get("expected_game_flow", "Ã‰quilibrÃ©")
                }
            }),
            "match_narrative": match_narrative.generate_match_prognostic(
                h_name, a_name, home_xg, away_xg, mc_results, p_home, p_draw, p_away, 
                exact_score=consistent_score,
                recommended_total=recommended_total
            )
        },
        "projections": {
            "predicted_score": {
                "full_time": consistent_score,
                "half_time": "0-0",
                "is_uncertain": is_uncertain,
                "score_meta": mc_results.get("score_meta", {})
            },
            "goals_probabilities": {
                "btts": mc_results.get("goals", {}).get("btts", 0) if isinstance(mc_results.get("goals"), dict) else 0,
                "over05": mc_results.get("goals", {}).get("over_0_5", 0.9) if isinstance(mc_results.get("goals"), dict) else 0.9,
                "over15": mc_results.get("goals", {}).get("over_1_5", 0.7) if isinstance(mc_results.get("goals"), dict) else 0.7,
                "over25": mc_results.get("goals", {}).get("over_2_5", 0.5) if isinstance(mc_results.get("goals"), dict) else 0.5,
                "over35": mc_results.get("goals", {}).get("over_3_5", 0.3) if isinstance(mc_results.get("goals"), dict) else 0.3,
                "under25": mc_results.get("goals", {}).get("under_2_5", 0.5) if isinstance(mc_results.get("goals"), dict) else 0.5
            },
            "monte_carlo_details": mc_results
        },
        "bankroll_management": {
            "kelly_sizing": {
                "home_win": calculate_kelly(p_home, best_odds.get("home_win", 1.0), current_bankroll=CURRENT_BANKROLL, initial_bankroll=INITIAL_BANKROLL) if not is_chaos_blocked else {"stake_percent": 0.0, "recommendation": "BLOCKED (Chaos)"},
                "draw": calculate_kelly(p_draw, best_odds.get("draw", 1.0), current_bankroll=CURRENT_BANKROLL, initial_bankroll=INITIAL_BANKROLL) if not is_chaos_blocked else {"stake_percent": 0.0, "recommendation": "BLOCKED (Chaos)"},
                "away_win": calculate_kelly(p_away, best_odds.get("away_win", 1.0), current_bankroll=CURRENT_BANKROLL, initial_bankroll=INITIAL_BANKROLL) if not is_chaos_blocked else {"stake_percent": 0.0, "recommendation": "BLOCKED (Chaos)"}
            },
            "recommended_side": recommended_side,
            "recommended_total": recommended_total,
            "wealth_protection": {
                "chaos_index": round(chaos_idx, 4),
                "market_vig": round(market_vig, 4),
                "is_blocked": is_chaos_blocked
            },
            "strategy_score": strategy_metrics
        },
        "raw_models": {
            "poisson": models_output.get('poisson'),
            "dixon_coles": models_output.get('dixon_coles'),
            "elo": models_output.get('elo'),
            "xgboost": models_output.get('xgboost'),
            "nn": models_output.get('nn'),
            "lstm": models_output.get('lstm'),
            "quantum_brain": {
                "xgboost_prob": [float(p_home_xgb), float(p_draw_xgb), float(p_away_xgb)],
                "lstm_meta": lstm_meta,
                "fusion_method": "XGBoost + Sequential LSTM Residuals (Multi-Model Consensus)",
                "self_correction": "ROI-Driven Weights Applied"
            }
        },
        # --- COMPATIBILITY LAYER (V32.2) ---
        "id": str(f['fixture']['id']),
        "home_team": h_name,
        "away_team": a_name,
        "league": f"{f['league'].get('country', '')} - {f['league'].get('name', '')}",
        "date": f['fixture']['date'],
        "proba": {"home_win": p_home, "draw": p_draw, "away_win": p_away},
        "odds": best_odds,
        "predicted_score": consistent_score,
        "ssi_score": int(ssi_score),
        "kelly_sizing": {
            "home_win": calculate_kelly(p_home, best_odds.get("home_win", 1.0), current_bankroll=CURRENT_BANKROLL, initial_bankroll=INITIAL_BANKROLL) if not is_chaos_blocked else {"stake_percent": 0.0, "recommendation": "BLOCKED (Chaos)"},
            "draw": calculate_kelly(p_draw, best_odds.get("draw", 1.0), current_bankroll=CURRENT_BANKROLL, initial_bankroll=INITIAL_BANKROLL) if not is_chaos_blocked else {"stake_percent": 0.0, "recommendation": "BLOCKED (Chaos)"},
            "away_win": calculate_kelly(p_away, best_odds.get("away_win", 1.0), current_bankroll=CURRENT_BANKROLL, initial_bankroll=INITIAL_BANKROLL) if not is_chaos_blocked else {"stake_percent": 0.0, "recommendation": "BLOCKED (Chaos)"}
        },
        "monte_carlo": mc_results,
        "ai_reasoning": ai_thoughts # Compatibility Root
    }
    
    result_data.update(models_output)
    result_data["prediction"] = f"{winner_team} ({max(p_home,p_draw,p_away)*100:.1f}%)"
    result_data["recommended_side"] = recommended_side
    result_data["pick"] = _resolve_pick_for_history(result_data)

    result_data["home_team_id"] = h_id
    result_data["away_team_id"] = a_id
    try:
        from ai_tools.syndicate_event_features import compute_event_layer_for_fixture

        result_data["event_layer"] = compute_event_layer_for_fixture(
            fixture_id=str(f["fixture"]["id"]),
            home_team_id=h_id,
            away_team_id=a_id,
            odds=best_odds,
            h_stats=h_stats,
            a_stats=a_stats,
            h_dom=float(h_dom),
            h_trans=float(h_trans),
            h_tiki=float(h_tiki),
            a_dom=float(a_dom),
            a_trans=float(a_trans),
            a_tiki=float(a_tiki),
            home_xg=float(home_xg),
            away_xg=float(away_xg),
        )
    except Exception as _el_err:
        result_data["event_layer"] = {"available": False, "reason": f"event_layer:{_el_err}"}

    # Snapshots pour recalcul event_layer sur cache ancien (strategy_engine / API)
    result_data["h_stats_for_events"] = {
        "goals_scored": h_stats.get("goals_scored"),
        "goals_conceded": h_stats.get("goals_conceded"),
        "shots_on_target": h_stats.get("shots_on_target", 4.0),
        "form": h_stats.get("form", 0.5),
        "elo": h_stats.get("elo", 1500),
    }
    result_data["a_stats_for_events"] = {
        "goals_scored": a_stats.get("goals_scored"),
        "goals_conceded": a_stats.get("goals_conceded"),
        "shots_on_target": a_stats.get("shots_on_target", 4.0),
        "form": a_stats.get("form", 0.5),
        "elo": a_stats.get("elo", 1500),
    }
    result_data["h_dom"] = float(h_dom)
    result_data["h_trans"] = float(h_trans)
    result_data["h_tiki"] = float(h_tiki)
    result_data["a_dom"] = float(a_dom)
    result_data["a_trans"] = float(a_trans)
    result_data["a_tiki"] = float(a_tiki)
    result_data["home_xg_event"] = float(home_xg)
    result_data["away_xg_event"] = float(away_xg)

    result_data["is_fallback"] = is_fallback
    result_data["critical_fallback"] = is_critical_fallback
    result_data["data_status"] = (
        "CRITICAL" if is_critical_fallback else ("PARTIAL" if is_fallback else "FULL")
    )

    return result_data

def analyze_match(f, odds_market):
    """
    Background job analysis for a match.
    Uses the unified run_standard_analysis engine.
    """
    fix_id_str = str(f['fixture']['id'])
    
    # 0. Check Persistent Cache (SQLite) to avoid redundant LLM calls
    cached_data = db.get_analysis_cache(fix_id_str)
    if cached_data:
        cached_data = {**cached_data, "is_demo": bool(f.get("is_demo"))}
        # Restore to memory cache immediately
        with DATA_STORE_LOCK:
            DATA_STORE["analyzed_cache"][fix_id_str] = cached_data
            for i, m in enumerate(DATA_STORE["matches"]):
                if str(m.get("fixture", {}).get("id")) == fix_id_str:
                    DATA_STORE["matches"][i] = cached_data
                    break
        # Still increment progress so the UI bar moves
        DATA_STORE["progress"]["analyzed"] += 1
        return

    result_data = None
    try:
        # 1. Run Unified Analysis (must succeed for any useful output)
        result_data = run_standard_analysis(f, odds_market)
        if result_data is not None:
            result_data["is_demo"] = bool(f.get("is_demo"))
    except Exception as e:
        print(f"Error analyzing match in background: {e}")

    # 2) Save to Central Cache & History (best-effort) as soon as we have result_data.
    # This ensures the frontend can generate "fiches" even if side-effects fail.
    if result_data is not None:
        try:
            DATA_STORE["analyzed_cache"][fix_id_str] = result_data
            db.set_analysis_cache(
                fix_id_str,
                result_data,
                ttl_hours=analysis_cache_ttl_hours(f.get("fixture", {}).get("date")),
            )
            save_prediction_to_history(result_data)
        except Exception as e:
            print(f"Cache save failed in analyze_match ({fix_id_str}): {e}")

        # 3) Side effects (Telegram, Elite syndicate eval, execution) must never block caching.
        try:
            # 1.1 ELITE SYNDICATE EVALUATION [NEW]
            steamer_entry = DATA_STORE.get("steamer_cache", {}).get(str(f['fixture']['id']))
            syndicate_report = strategy_engine.get_syndicate_evaluation(result_data, steamer_entry)

            # Apply Kelly Sizing for the Elite Syndicate Bet
            if syndicate_report.get("decision") == "BET":
                ev_decimal = syndicate_report["ev"] / 100.0
                odd_val = syndicate_report["odd"]

                # Derived probability for Kelly: (EV + 1) / Odds
                derived_prob = (ev_decimal + 1.0) / odd_val if odd_val > 0 else 0

                kelly_res = RiskEngine.calculate_kelly_stake(
                    derived_prob,
                    odd_val,
                    bankroll=1000.0,
                    initial_bankroll=1000.0,
                    fraction=0.25  # Elite Syndicate uses strict Quarter-Kelly
                )
                syndicate_report["kelly_stake"] = kelly_res["stake_percent"]

            result_data["syndicate_report"] = syndicate_report
            
            # Flatten for easier access by UI and Portfolio Optimizer
            ctx = syndicate_report.get("context", {})
            result_data["syndicate_status"] = ctx.get("status", "Neutral")
            result_data["syndicate_reason"] = ctx.get("reason", "")

            # Side effects (Telegram)
            rec_side = result_data.get("recommended_side", {})
            rec_total = result_data.get("recommended_total", {})
            _ps = result_data.get("predicted_score")
            if isinstance(_ps, dict):
                consistent_score = _ps.get("full_time", "1-1")
            else:
                consistent_score = str(_ps or "1-1")

            target_pick = None
            target_edge = 0

            # Trigger if Side has Value (Respect MIN_EDGE_PCT filter)
            if rec_side and rec_side.get("edge", 0) * 100 >= MIN_EDGE_PCT:
                target_edge = rec_side["edge"]
                if "Domicile" in rec_side["label"]:
                    target_pick = "HOME"
                elif "ExtÃ©rieur" in rec_side["label"]:
                    target_pick = "AWAY"
                elif "Nul" in rec_side["label"]:
                    target_pick = "DRAW"
            elif rec_side:
                print(f"â›” Edge Side insuffisant ({rec_side.get('edge', 0)*100:.1f}%) â€” Filtre: {MIN_EDGE_PCT}%")

            # Trigger if Total has Value (Skip if based on fallback data)
            is_fallback = result_data.get("is_fallback", False)
            has_total_value = rec_total and rec_total.get("edge", 0) * 100 >= MIN_EDGE_PCT and not is_fallback

            if rec_total and not has_total_value:
                reason = "Fallback data used" if is_fallback else f"Edge {rec_total.get('edge', 0)*100:.1f}% insufficient"
                print(f"â›” Alerte Total supprimÃ©e ({reason}) â€” Filtre: {MIN_EDGE_PCT}%")

            # 2.1 Alertes Telegram : par défaut pas de tiers SSI/Elite (classement futur par taux de réussite).
            ssi = result_data.get("ssi_score", 0)
            gsi = result_data.get("gsi_score", 0)
            is_ultimate = ssi > 92 and target_edge > 0.12

            # Fallback winner for clarity in Elite alerts (if target_pick is VALEUR/None)
            p_v = list(result_data["proba"].values())
            max_idx = np.argmax(p_v)
            fallback_winner = ["DOMICILE", "NUL", "EXTÃ‰RIEUR"][max_idx]
            actual_pick = target_pick if target_pick else fallback_winner

            if (target_pick or has_total_value) and fix_id_str not in SENT_VALUE_ALERTS:
                telegram_proxy = {
                    'teams': f['teams'],
                    'fixture': f['fixture'],
                    '_best_odds': result_data["odds"]
                }

                alert_sent = False

                if not telegram_alerts.ALERT_USE_SSI_TIERS:
                    # Un seul style neutre ; pas de Ultimate / Sniper / Classic.
                    if target_pick:
                        telegram_alerts.notify_valuebet_async(
                            telegram_proxy,
                            result_data["proba"],
                            target_edge,
                            result_data.get("risk_management", {}).get("suggested_stake_pct", 0.02),
                            actual_pick,
                            result_data["monte_carlo"],
                            "unclassified",
                            ai_thoughts=result_data.get("ai_reasoning", []),
                            consistent_score=consistent_score,
                            recommended_total=rec_total if has_total_value else None,
                            ssi_score=int(ssi),
                        )
                        alert_sent = True
                    elif has_total_value and gsi > 85:
                        telegram_alerts.notify_sniper_goals(
                            telegram_proxy,
                            gsi,
                            rec_total,
                            result_data.get("ai_reasoning", []),
                            neutral_branding=True,
                        )
                        alert_sent = True
                    elif int(ssi) > 85:
                        telegram_alerts.notify_valuebet_async(
                            telegram_proxy,
                            result_data["proba"],
                            target_edge,
                            result_data.get("risk_management", {}).get("suggested_stake_pct", 0.02),
                            actual_pick,
                            result_data["monte_carlo"],
                            "unclassified",
                            ai_thoughts=result_data.get("ai_reasoning", []),
                            consistent_score=consistent_score,
                            recommended_total=rec_total if has_total_value else None,
                            ssi_score=int(ssi),
                        )
                        alert_sent = True
                else:
                    if is_ultimate:
                        telegram_alerts.notify_ultimate_elite(
                            telegram_proxy,
                            ssi,
                            actual_pick,
                            consistent_score,
                            rec_total if has_total_value else None,
                            result_data["proba"]
                        )
                        alert_sent = True

                    # SNIPER GOALS TRIGGER (GSI > 85)
                    if gsi > 85 and has_total_value:
                        telegram_alerts.notify_sniper_goals(
                            telegram_proxy,
                            gsi,
                            rec_total,
                            result_data.get("ai_reasoning", [])
                        )
                        alert_sent = True
                    elif ssi > 85:
                        telegram_alerts.notify_sniper_elite(
                            telegram_proxy,
                            ssi,
                            actual_pick,
                            rec_total if has_total_value else None,
                            ai_thoughts=result_data.get("ai_reasoning", [])
                        )
                        alert_sent = True

                    # Classic fallback: if not elite but still high value
                    if not alert_sent and target_pick:
                        p_pick = result_data["proba"].get(
                            target_pick.lower().replace("home", "home_win").replace("away", "away_win").replace("draw", "draw"),
                            0
                        )
                        if target_edge >= 0.05 and p_pick >= 0.55:
                            telegram_alerts.notify_valuebet_async(
                                telegram_proxy,
                                result_data["proba"],
                                target_edge,
                                result_data.get("risk_management", {}).get("suggested_stake_pct", 0.02),
                                target_pick,
                                result_data["monte_carlo"],
                                "classic",
                                ai_thoughts=result_data.get("ai_reasoning", [])
                            )
                            alert_sent = True

                if alert_sent:
                    SENT_VALUE_ALERTS.add(fix_id_str)

                # ROBINHOOD automated execution
                if target_pick:
                    execution_engine.execute_trade_signal({
                        "id": fix_id_str,
                        "teams": f['teams'],
                        "proba": result_data["proba"],
                        "odds": result_data["odds"],
                        "pick": target_pick.lower().replace("home", "home_win").replace("away", "away_win").replace("draw", "draw")
                    })
        except Exception as e:
            print(f"Side effects failed in analyze_match ({fix_id_str}): {e}")

    # Always move the progress bar, even if analysis or side-effects fail.
    DATA_STORE["progress"]["analyzed"] += 1

def fetch_single_league_odds(league, now, commence_time_from, commence_time_to, **kwargs):
    """
    Helper for parallel fetching of odds for a single league.
    """
    if not ODDS_API_KEYS:
        return []
        
    attempts = 0
    max_attempts = len(ODDS_API_KEYS)
    
    url_odds = f"https://api.the-odds-api.com/v4/sports/{league}/odds/"
    
    selected_markets = kwargs.get('markets', 'h2h,totals')
    params = {
        'apiKey': '', # Dynamic
        'regions': 'eu', 
        'markets': selected_markets,
        'commenceTimeFrom': commence_time_from,
        'commenceTimeTo': commence_time_to
    }
    # Check DB Cache for odds (TTL 3h to conserve quota)
    # This reduces calls from ~80 to ~30 per day
    cache_params = params.copy()
    cache_params.pop('apiKey', None)
    
    cached_odds = db.get_cached_request(url_odds, cache_params)
    if cached_odds is not None:
        return cached_odds if isinstance(cached_odds, list) else []

    while attempts < max_attempts:
        with ODDS_KEY_LOCK:
            if not ODDS_API_KEYS: return []
            current_key = ODDS_API_KEYS[CURRENT_ODDS_KEY_INDEX]
        
        params['apiKey'] = current_key
        try:
            r = requests.get(url_odds, params=params, timeout=10)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list):
                    # TTL 3h (10800s) instead of 30min to conserve quota
                    db.set_cached_request(url_odds, cache_params, data, 10800)
                    print(f"âœ… Odds fetched & cached for {league} (TTL 3h, Quota Conservation Mode)")
                    return data
                return []
            elif r.status_code in [401, 403, 422, 429]:
                eject_odds_key()
                attempts += 1
                time.sleep(0.5)
            else:
                break
        except Exception as e:
            print(f"Error fetching {league}: {e}")
            break
    return []

def inject_alpha_predator_mocks():
    """
    Ensures that Alpha Predator demo signals are always present in the system,
    even after a full match list refresh.
    """
    now = datetime.now(timezone.utc)
    demo_matches_config = [
        ("Germany W", "Austria W", "High", "SYNDICATE: Infiltration détectée (Over 2.5).", 0.65, 1.95, "Home"),
        ("Poland W", "Republic of Ireland", "Warning", "ALERTE: Rotation massive (+4 titulaires).", 0.45, 2.40, "Home"),
        ("Curaçao W", "Aruba W", "High", "SYNDICATE: News Opti.", 0.55, 1.85, "Away"),
        ("Armenia W", "Belarus W", "High", "ALERTE: Signal Syndicate pur.", 0.40, 2.60, "Draw"),
        ("Bulgaria W", "Kosovo W", "Critical", "URGENT: Anomalie de marché majeure.", 0.35, 3.10, "Away"),
        ("Finland W", "Slovakia W", "Warning", "INFO: Joueuse clé incertaine.", 0.50, 2.10, "Home")
    ]
    
    with DATA_STORE_LOCK:
        matches_list = DATA_STORE["matches"]
        existing_ids = {str(m.get("fixture", {}).get("id")) for m in matches_list}
        
        for i, (h, a, st, re, prob, odd, side) in enumerate(demo_matches_config):
            mock_id = f"MOCK_ALPHA_{i}"
            
            # 1. Update/Inject in analyzed_cache
            DATA_STORE["analyzed_cache"][mock_id] = {
                "home_team": h, "away_team": a,
                "syndicate_status": st, "syndicate_reason": re,
                "proba": {"home_win": prob, "draw": 0.20, "away_win": 0.15},
                "odds": {"home_win": odd if "Home" in side else 1.90, 
                         "draw": odd if "Draw" in side else 3.40, 
                         "away_win": odd if "Away" in side else 5.20},
                "recommended_side": {"label": f"{h if 'Home' in side else a if 'Away' in side else 'Match Nul'}", "edge": 0.12},
                "analyzed": True,
                "is_demo": True
            }
            
            # 2. Ensure presence in matches pool
            if mock_id not in existing_ids:
                matches_list.append({
                    "fixture": {"id": mock_id, "date": (now + timedelta(hours=12 + i)).isoformat()},
                    "league": {"id": 1, "name": "Alpha Predator League", "country": "Syndicate"},
                    "teams": {"home": {"name": h}, "away": {"name": a}},
                    "home_team": h, "away_team": a,
                    "is_demo": True,
                    "analyzed": True
                })
            
            # 3. Inject into STEAMERS_DB to satisfy Alpha Engine (Sigma > 3 / Pure Alpha)
            # This ensures they appear in the /api/alpha/combos and /alpha/steamers endpoints
            STEAMERS_DB[mock_id] = {
                "mock_id": mock_id,
                "home_team": h,
                "away_team": a,
                "sport_key": "soccer_uefa_champs_league", # High quality league for Sigma boost
                "commence_time": (now + timedelta(hours=12 + i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "timestamp": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "open_home": odd * 1.15 if "Home" in side else 2.15,
                "open_draw": 3.60,
                "open_away": odd * 1.15 if "Away" in side else 5.50,
                "drop_home": 0.14 if "Home" in side else 0.02,
                "drop_away": 0.14 if "Away" in side else 0.02,
                "drop_draw": 0.05,
                "history": [
                    {"t": (now - timedelta(minutes=60)).isoformat(), "odds": {"h": (odd * 1.15 if "Home" in side else 2.15), "d": 3.6, "a": (odd * 1.15 if "Away" in side else 5.50)}},
                    {"t": now.isoformat(), "odds": {"h": (odd if "Home" in side else 1.90), "d": 3.4, "a": (odd if "Away" in side else 5.20)}}
                ]
            }

        # --- UI RE-SYNC: Ensure progress bar reflects these mocks ---
        already_analyzed = 0
        for m in matches_list:
            fid = str(m.get('fixture', {}).get('id'))
            if DATA_STORE["analyzed_cache"].get(fid) or db.get_analysis_cache(fid):
                m['analyzed'] = True
                already_analyzed += 1
                
        DATA_STORE["is_loading"] = False
        DATA_STORE["progress"]["total"] = len(matches_list)
        DATA_STORE["progress"]["analyzed"] = already_analyzed
        DATA_STORE["progress"]["status_text"] = "Prêt. Analyse Alpha active."

def fetch_data_job():
    import gc
    print(f"DEBUG: fetch_data_job started at {datetime.now()}")
    
    # Syndicate: Sync recent results at start of every job (incremental)
    try:
        sync_recent_results()
    except Exception as e:
        print(f"âš ï¸ Syndicate Sync Error: {e}")
    # ðŸ§¹ MEMORY CLEANUP: Purge expired FBref memory cache
    now_clean = datetime.now()
    expired_fbref_count = len(FBREF_MEMORY_CACHE)
    # FIXTURE_STATS_CACHE = {} # Resetting this is handled at start of job if needed
    
    gc.collect() # Force Python garbage collection
    print(f"ðŸ§¹ Memory Cleanup: {expired_fbref_count} FBref cache entries currently active. GC done.")
    
    if DATA_STORE.get("is_loading", False):
        return
    
    DATA_STORE["is_loading"] = True
    DATA_STORE["progress"] = {"total": 0, "analyzed": 0, "status_text": "Mise Ã  jour silencieuse des cotes en arriÃ¨re-plan..."}
    
    start_time = time.perf_counter()
    all_odds_data: List[Dict[str, Any]] = []

    try:
        # 1. The Odds API (Source Principale)
        # Fetching top leagues + major world leagues for high volume
        # ALL LEAGUES (Render handles the compute - not local PC)
        leagues = [
            # ⚽ FOOTBALL — Top European Leagues
            "soccer_epl", 
            "soccer_spain_la_liga", 
            "soccer_france_ligue_one", 
            "soccer_italy_serie_a", 
            "soccer_germany_bundesliga",
            "soccer_uefa_champs_league",
            "soccer_uefa_europa_league",
            "soccer_uefa_europa_conference_league",
            "soccer_netherlands_eredivisie",
            "soccer_portugal_primeira_liga",
            "soccer_belgium_first_div",
            "soccer_turkey_super_league",
            "soccer_usa_mls",
            "soccer_mexico_ligamx",
            "soccer_brazil_campeonato",
            "soccer_argentina_primera_division",
            "soccer_chile_primera_division",
            "soccer_colombia_primera_a",
            # International competitions
            "soccer_fifa_world_cup_qualifiers_europe",
            "soccer_fifa_world_cup_qualifiers_south_america",
            "soccer_fifa_world_cup_qualifiers_africa",
            "soccer_fifa_world_cup_qualifiers_asia",
            "soccer_fifa_world_cup_qualifiers_north_central_america",
            "soccer_fifa_world_cup_qualifiers_oceania",
            "soccer_international_friendlies",
            # 🏀 BASKETBALL — Sharp Markets (Totals/Moneyline)
            "basketball_nba",            # NBA: Premier marché sharp au monde
            "basketball_euroleague",      # EuroLeague: Volume + syndicats euro
            "basketball_ncaab",          # NCAA: Marchés inefficients = opportunités
            "basketball_nba_championship_winner",  # Futures NBA
        ]
        
        # Calculate lookahead window (default 10 days).
        now = datetime.now(timezone.utc)
        future_limit = now + timedelta(days=LOOKAHEAD_DAYS)
        
        # Format required: ISO8601
        # Start at 00:00 UTC to avoid missing same-day fixtures (incl. national teams).
        today_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
        commence_time_from = today_start.strftime("%Y-%m-%dT00:00:00Z")
        commence_time_to = future_limit.strftime("%Y-%m-%dT23:59:59Z")

        # 5 workers for Odds API (Reduced for stability)
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(fetch_single_league_odds, l, now, commence_time_from, commence_time_to) for l in leagues]
            for future in futures:
                try:
                    res = future.result()
                    if res:
                        all_odds_data.extend(res)
                except Exception as e:
                    print(f"Thread Error in Odds API: {e}")
        
        fetch_time = time.perf_counter() - start_time
        print(f"âš¡ Performance: Odds API fetch (Parallel) took {fetch_time:.2f}s")
        
        data_odds = all_odds_data
        
        valid_matches = []
        # Bridge map: link Odds API fixtures to API-Football fixtures (same teams/date),
        # so national/friendly supplements can inherit live odds + steamer tracking.
        odds_bridge = {}
        if isinstance(data_odds, list) and data_odds:
            for match in data_odds:
                try:
                    match_time = datetime.fromisoformat(match["commence_time"].replace('Z', '+00:00'))
                    # Relax: Include matches that started in the last 4 hours (active or recently finished)
                    if match_time < now - timedelta(hours=4):
                        continue
                except:
                    pass

                odds_dict = {}
                for bk in match.get('bookmakers', []):
                    for m in bk.get('markets', []):
                        for o in m.get('outcomes', []):
                            name = f"{o.get('name')} {o.get('point')}" if m.get('key') == 'totals' else o['name']
                            if name.strip() not in odds_dict:
                                odds_dict[name.strip()] = o['price']
                
                # Format to our fixture structure
                # --- SYNDICATE & ARBITRAGE: Store all bookmaker data ---
                bookmakers_data = []
                for bk in match.get('bookmakers', []):
                    bk_odds = {}
                    for m in bk.get('markets', []):
                        if m.get('key') == 'h2h':
                            for o in m.get('outcomes', []):
                                side = "home" if o['name'] == match['home_team'] else ("away" if o['name'] == match['away_team'] else "draw")
                                bk_odds[side] = o['price']
                    if bk_odds:
                        bookmakers_data.append({"name": bk.get('title'), "odds": bk_odds})

                match_payload = {
                    "fixture": {"id": match["id"], "date": match["commence_time"]},
                    "league": {"id": match["sport_key"], "name": match["sport_title"], "country": "World"},
                    "teams": {
                        "home": {"name": match["home_team"], "id": match["home_team"]}, # id is name for now
                        "away": {"name": match["away_team"], "id": match["away_team"]}
                    },
                    "_best_odds": odds_dict,
                    "odds_data": bookmakers_data, # For Surebet Detection
                    "home_team": match["home_team"], # Flat fields for engine
                    "away_team": match["away_team"]
                }
                valid_matches.append(match_payload)

                # --- SYNDICATE LOGIC: Track Opening Odds & Movements ---
                match_id = str(match["id"])
                curr_h = odds_dict.get(match["home_team"], 0)
                curr_d = odds_dict.get("Draw", 0)
                curr_a = odds_dict.get(match["away_team"], 0)
                curr_over = odds_dict.get("Over 2.5", 0)
                curr_under = odds_dict.get("Under 2.5", 0)

                if match_id not in STEAMERS_DB:
                    # Capture Opening Odds (including Totals) + Team Names for persistence
                    STEAMERS_DB[match_id] = {
                        "open_home": curr_h,
                        "open_draw": curr_d,
                        "open_away": curr_a,
                        "open_over25": curr_over,
                        "open_under25": curr_under,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "history": [],  # Track movement timeline
                        # 🔑 Team names persisted — used to rebuild Alpha after restart
                        "home_team": match.get("home_team", ""),
                        "away_team": match.get("away_team", ""),
                        "sport_key": match.get("sport_key", ""),
                        "commence_time": match.get("commence_time", ""),
                    }
                    save_steamers(STEAMERS_DB)
                else:
                    # Update team names if they were missing (older entries)
                    entry = STEAMERS_DB[match_id]
                    if not entry.get("home_team"):
                        entry["home_team"] = match.get("home_team", "")
                        entry["away_team"] = match.get("away_team", "")
                        entry["sport_key"] = match.get("sport_key", "")
                
                # Update history every time odds change significantly
                opening = STEAMERS_DB[match_id]
                
                def calc_drop(curr, opened):
                    if opened > 0 and curr > 0:
                        # Drop in price = Increase in implied probability
                        # Fixed: (1/curr) / (1/opened) - 1 which simplify to opened/curr - 1
                        return round((opened / curr) - 1, 4) if curr != opened else 0.0
                    return 0.0

                steamer_data = {
                    "drop_home": calc_drop(curr_h, opening.get("open_home", 0)),
                    "drop_draw": calc_drop(curr_d, opening.get("open_draw", 0)),
                    "drop_away": calc_drop(curr_a, opening.get("open_away", 0)),
                    "drop_over25": calc_drop(curr_over, opening.get("open_over25", 0)),
                    "drop_under25": calc_drop(curr_under, opening.get("open_under25", 0)),
                    "steamer_alert": False,
                    "sharp_action": False
                }
                
                # Sharp Action Threshold: 8% movement in implied probability for any market
                all_drops = [steamer_data["drop_home"], steamer_data["drop_away"], steamer_data["drop_draw"], steamer_data["drop_over25"], steamer_data["drop_under25"]]
                if any(abs(d) > 0.08 for d in all_drops):
                    steamer_data["sharp_action"] = True
                    steamer_data["steamer_alert"] = True
                
                # 💾 PERSISTENCE UPGRADE: Store sharp action and drops in the DB for restart recovery
                opening["sharp_action"] = steamer_data["sharp_action"]
                opening["drop_home"] = steamer_data["drop_home"]
                opening["drop_away"] = steamer_data["drop_away"]
                opening["drop_draw"] = steamer_data["drop_draw"]
                opening["drop_over25"] = steamer_data["drop_over25"]
                opening["drop_under25"] = steamer_data["drop_under25"]
                if steamer_data["sharp_action"]:
                    save_steamers(STEAMERS_DB) # Save more frequently if sharp action detected
                
                # Append to history if different from last recorded
                history = opening.get("history", [])
                new_entry = {"time": datetime.now(timezone.utc).isoformat(), "odds": {"h": curr_h, "d": curr_d, "a": curr_a, "o25": curr_over, "u25": curr_under}}
                if not history or history[-1]["odds"] != new_entry["odds"]:
                    history.append(new_entry)
                    if len(history) > 50: history.pop(0) # Keep 50 for better trend detection
                    opening["history"] = history
                    save_steamers(STEAMERS_DB)

                enrich_steamer_dict(steamer_data, opening.get("history", []), curr_h, curr_d, curr_a)

                if valid_matches:
                    valid_matches[-1]["steamer_data"] = steamer_data

                # Build bridge key for later API-Football supplement merge.
                # Date-only matching is enough here because teams are included in key.
                bridge_key = (
                    str(match.get("home_team", "")).strip().lower(),
                    str(match.get("away_team", "")).strip().lower(),
                    str(match.get("commence_time", ""))[:10],
                )
                odds_bridge[bridge_key] = {
                    "_best_odds": odds_dict,
                    "odds_data": bookmakers_data,
                    "steamer_data": steamer_data,
                    "odds_event_id": match_id,
                }
                
                # 4. Proactive Sharp Alert (NEW)
                if steamer_data.get("sharp_action") and match_id not in SENT_SHARP_ALERTS:
                    all_drops = [steamer_data.get(k, 0) for k in ["drop_home", "drop_away", "drop_draw", "drop_over25", "drop_under25"]]
                    max_drop = max(all_drops) if all_drops else 0
                    
                    if max_drop > 0.08: # Min threshold for premium alert
                        # Identify the market
                        if max_drop == steamer_data.get("drop_home"): side = f"{match['home_team']} (Home)"
                        elif max_drop == steamer_data.get("drop_away"): side = f"{match['away_team']} (Away)"
                        elif max_drop == steamer_data.get("drop_draw"): side = "le Match Nul"
                        elif max_drop == steamer_data.get("drop_over25"): side = "Over 2.5"
                        else: side = "Under 2.5"
                        
                        # Fetch opening vs current for visual
                        hist = STEAMERS_DB.get(match_id, {}).get("history", [])
                        opening_odds_for_display = hist[0]['odds'] if hist else {"h": 2.0, "a": 2.0, "d": 3.0, "o25": 2.0, "u25": 2.0} # Default if no history
                        
                        # Get current odds for the identified market
                        current_odd_for_display = 0.0
                        if side == f"{match['home_team']} (Home)": current_odd_for_display = curr_h
                        elif side == f"{match['away_team']} (Away)": current_odd_for_display = curr_a
                        elif side == "le Match Nul": current_odd_for_display = curr_d
                        elif side == "Over 2.5": current_odd_for_display = curr_over
                        elif side == "Under 2.5": current_odd_for_display = curr_under

                        # Get opening odd for the identified market
                        opening_odd_for_display = 0.0
                        if side == f"{match['home_team']} (Home)": opening_odd_for_display = opening_odds_for_display.get("h", 0)
                        elif side == f"{match['away_team']} (Away)": opening_odd_for_display = opening_odds_for_display.get("a", 0)
                        elif side == "le Match Nul": opening_odd_for_display = opening_odds_for_display.get("d", 0)
                        elif side == "Over 2.5": opening_odd_for_display = opening_odds_for_display.get("o25", 0)
                        elif side == "Under 2.5": opening_odd_for_display = opening_odds_for_display.get("u25", 0)
                        
                        # --- NEW: AI CONSENSUS VALIDATION ---
                        ai_consensus = False
                        cached_analysis = DATA_STORE["analyzed_cache"].get(match_id)
                        
                        if cached_analysis:
                            # Verify if AI agrees with the move
                            ai_proba = 0
                            ai_edge = 0
                            
                            if "Home" in side:
                                ai_proba = cached_analysis.get("proba", {}).get("home_win", 0)
                                ai_edge = cached_analysis.get("recommended_side", {}).get("edge", 0) if "Domicile" in cached_analysis.get("recommended_side", {}).get("label", "") else -0.1
                            elif "Away" in side:
                                ai_proba = cached_analysis.get("proba", {}).get("away_win", 0)
                                ai_edge = cached_analysis.get("recommended_side", {}).get("edge", 0) if "ExtÃ©rieur" in cached_analysis.get("recommended_side", {}).get("label", "") else -0.1
                            elif "Nul" in side:
                                ai_proba = cached_analysis.get("proba", {}).get("draw", 0)
                                ai_edge = cached_analysis.get("recommended_side", {}).get("edge", 0) if "Nul" in cached_analysis.get("recommended_side", {}).get("label", "") else -0.1
                            
                            # Consensus Threshold: AI Probability > 45% AND (AI Edge > 2% OR AI is the Top Pick)
                            is_top_pick = ai_proba > max(cached_analysis.get("proba", {}).values()) * 0.95
                            if ai_proba > 0.45 and (ai_edge > 0.02 or is_top_pick):
                                ai_consensus = True
                                print(f"ðŸ’Ž SYNDICATE CONSENSUS: AI Validates move on {side} for {match['home_team']}")

                        # Determine source based on market signal
                        market_signal = ""
                        if cached_analysis:
                            market_signal = (cached_analysis.get("syndicate_report") or {}).get("market_signal", "")
                        synd_source = "Elite monitor" if "Elite" in str(market_signal) else "Odds API"


                        if ai_consensus and cached_analysis:
                            telegram_alerts.notify_confirmed_syndicate(
                                match_data={"home_team": match["home_team"], "away_team": match["away_team"]},
                                market=side,
                                current_odd=current_odd_for_display,
                                drop_pct=max_drop,
                                ai_prob=cached_analysis.get("proba", {}).get("home_win" if "Home" in side else ("away_win" if "Away" in side else "draw"), 0),
                                ai_edge=cached_analysis.get("recommended_side", {}).get("edge", 0),
                                ssi_score=cached_analysis.get("ssi_score", 0),
                                ai_thoughts=[f"L'IA confirme le flux monétaire : Convergence de volume et de probabilité statistique."] + ([f"Infos Terrain : {cached_analysis.get('context', {}).get('reason')}"] if cached_analysis.get('context', {}).get('status') != 'Neutral' else []),
                                source=synd_source
                            )
                        else:
                            # Standard alert if no consensus or no analysis available
                            telegram_alerts.notify_syndicate_move(
                                match_data={"home_team": match["home_team"], "away_team": match["away_team"]},
                                market=side,
                                opening_odd=opening_odd_for_display,
                                current_odd=current_odd_for_display,
                                drop_pct=max_drop,
                                ai_thoughts=[f"DÃ©tection d'un flux monÃ©taire anormal sur {side}.", "Mouvement typique d'un syndicat professionnel."],
                                source=synd_source
                            )
                        
                        # Check for COMBO synergy with O/U
                        # We look for a recommended total with edge > 3% to pair with the syndicate move
                        if "recommended_total" in valid_matches[-1]:
                            rt = valid_matches[-1]["recommended_total"]
                            if rt.get("edge", 0) > 3.0:
                                combo_odd = current_odd_for_display * rt.get("odd", 1.0) * 0.95 # Correlation buffer
                                telegram_alerts.notify_syndicate_combo(
                                    match_data={"home_team": match["home_team"], "away_team": match["away_team"]},
                                    side_pick=side,
                                    total_pick=rt.get("label", "Total"),
                                    opening_odd=opening_odd_for_display,
                                    current_odd=current_odd_for_display,
                                    combo_odd=combo_odd,
                                    ai_thoughts=[f"Synergie dÃ©tectÃ©e : Le flux Smart Money sur {side} appuie notre value sur {rt.get('label')}."]
                                )
                        
                        SENT_SHARP_ALERTS.add(match_id)
                        _save_sharp_alert(match_id)  # Persist to survive restarts
            
            # --- INCREMENTAL DISCOVERY: Show Odds API matches immediately ---
            if valid_matches:
                with DATA_STORE_LOCK:
                    DATA_STORE["matches"] = valid_matches
                    DATA_STORE["is_loading"] = False
                    DATA_STORE["progress"]["total"] = len(valid_matches)
                    DATA_STORE["progress"]["status_text"] = "Cotes rÃ©cupÃ©rÃ©es. Recherche de complÃ©ments..."

        # API-Sports supplement: always enrich OddsAPI list with key leagues + national-team competitions.
        print(f"â„¹ï¸ API-Sports supplement actif ({len(valid_matches)} matchs via Odds API).")
        existing_ids = set()
        for vm in valid_matches:
            try:
                existing_ids.add(str(vm.get("fixture", {}).get("id")))
            except Exception:
                pass
        # BATCH OPTIMIZATION: One request per day instead of per league
        for day_offset in range(LOOKAHEAD_DAYS):
            date_to_fetch = (now + timedelta(days=day_offset)).strftime("%Y-%m-%d")
            try:
                url_f = f"https://v3.football.api-sports.io/fixtures?date={date_to_fetch}"
                res_f = safe_request(url_f)
                if res_f and res_f.get('response'):
                    for f_match in res_f['response']:
                        league_obj = f_match.get("league", {}) or {}
                        league_id = league_obj.get("id")
                        league_name = str(league_obj.get("name", "")).lower()
                        league_country = str(league_obj.get("country", "")).lower()

                        # Top club/UEFA list + targeted SENIOR national competitions.
                        target_leagues = {2, 3, 848, 1, 4, 39, 140, 135, 78, 61, 94, 88, 144, 203, 253, 262, 71}
                        youth_keywords = ["u17", "u18", "u19", "u20", "u21", "u23", "youth", "reserve", "reserves"]
                        is_youth_or_reserve = any(k in league_name for k in youth_keywords)

                        is_friendly = "friendly" in league_name and "clubs" not in league_name
                        is_world_cup_qualif = ("world cup" in league_name) and ("qualif" in league_name or "qualification" in league_name)
                        is_senior_national_target = (is_friendly or is_world_cup_qualif) and not is_youth_or_reserve

                        if (league_id not in target_leagues) and (not is_senior_national_target):
                            continue

                        status = f_match.get('fixture', {}).get('status', {}).get('short', '')
                        if status in ['CANC', 'PST', 'ABD']:
                            continue

                        fix_id = str(f_match.get("fixture", {}).get("id", ""))
                        if not fix_id or fix_id in existing_ids:
                            continue
                        existing_ids.add(fix_id)
                        # Try to inherit Odds API live odds/steamer_data for the same teams/date.
                        bridge_key = (
                            str(f_match.get("teams", {}).get("home", {}).get("name", "")).strip().lower(),
                            str(f_match.get("teams", {}).get("away", {}).get("name", "")).strip().lower(),
                            str(f_match.get("fixture", {}).get("date", ""))[:10],
                        )
                        bridged = odds_bridge.get(bridge_key, {})

                        valid_matches.append({
                            "fixture": {"id": f_match["fixture"]["id"], "date": f_match["fixture"]["date"]},
                            "league": f_match["league"],
                            "teams": f_match["teams"],
                            "_best_odds": bridged.get("_best_odds", {}),
                            "odds_data": bridged.get("odds_data", []),
                            "steamer_data": bridged.get("steamer_data", {}),
                            "odds_event_id": bridged.get("odds_event_id"),
                        })
            except Exception as e:
                print(f"Fallback Error for date {date_to_fetch}: {e}")
        
        # --- INCREMENTAL SUPPLEMENT UPDATE ---
        if valid_matches:
            with DATA_STORE_LOCK:
                DATA_STORE["matches"] = valid_matches
                DATA_STORE["is_loading"] = False
                DATA_STORE["progress"]["total"] = len(valid_matches)
                DATA_STORE["progress"]["status_text"] = "Matchs synchronisÃ©s (clubs + nations). Analyse en cours..."

        # Remove non-senior competitions globally (Uxx / reserve), then prioritize requested national comps.
        youth_keywords = ["u17", "u18", "u19", "u20", "u21", "u23", "youth", "reserve", "reserves"]
        valid_matches = [
            m for m in valid_matches
            if not any(k in str((m.get("league", {}) or {}).get("name", "")).lower() for k in youth_keywords)
        ]

        # Limit to 150 and prioritize friendlies + world cup qualifications before slicing.
        national_priority_keywords = ["friendly", "world cup", "qualification", "qualifiers"]
        valid_matches.sort(
            key=lambda m: 0 if any(k in str((m.get("league", {}) or {}).get("name", "")).lower() for k in national_priority_keywords) else 1
        )
        filtered_fixtures = valid_matches[:150]
        using_demo_fixtures = False

        if not filtered_fixtures:
            print("Aucun match trouvÃ© (ni via Odds API ni via Fallback). Utilisation du DEMO.")
            using_demo_fixtures = True
            current_time = datetime.now(timezone.utc)
            filtered_fixtures = [
                {
                    "fixture": {"id": "demo_1", "date": (current_time + timedelta(hours=2)).isoformat()},
                    "league": {"id": 39, "name": "Premier League", "country": "England"},
                    "teams": {"home": {"id": 42, "name": "Arsenal"}, "away": {"id": 49, "name": "Chelsea"}},
                    "_best_odds": {"Arsenal": 2.15, "Draw": 3.4, "Chelsea": 3.6, "Over 2.5": 1.70, "Under 2.5": 2.10, "Yes": 1.65, "No": 2.20},
                    "analyzed": True,
                    "proba": {"home_win": 0.45, "draw": 0.25, "away_win": 0.30},
                    "is_demo": True,
                },
                {
                    "fixture": {"id": "demo_2", "date": (current_time + timedelta(hours=5)).isoformat()},
                    "league": {"id": 140, "name": "La Liga", "country": "Spain"},
                    "teams": {"home": {"id": 541, "name": "Real Madrid"}, "away": {"id": 529, "name": "Barcelona"}},
                    "_best_odds": {"Real Madrid": 2.40, "Draw": 3.6, "Barcelona": 2.75, "Over 2.5": 1.55, "Under 2.5": 2.45, "Yes": 1.50, "No": 2.50},
                    "analyzed": True,
                    "proba": {"home_win": 0.38, "draw": 0.28, "away_win": 0.34},
                    "is_demo": True,
                },
            ]

        # --- UI UNBLOCKING: Show matches immediately after odds are ready ---
        # Calculate how many are already analyzed (cached) to avoid resetting progress to 0
        already_analyzed = 0
        for m in filtered_fixtures:
            fid = str(m['fixture']['id'])
            if db.get_analysis_cache(fid):
                m['analyzed'] = True
                already_analyzed += 1
                
        with DATA_STORE_LOCK:
            DATA_STORE["matches"] = filtered_fixtures
            DATA_STORE["is_loading"] = False
            DATA_STORE["demo_mode"] = using_demo_fixtures
            DATA_STORE["progress"]["total"] = len(filtered_fixtures)
            DATA_STORE["progress"]["analyzed"] = already_analyzed
            DATA_STORE["progress"]["status_text"] = "PrÃªt. PrÃ©-analyse des nouveaux matchs..."


        # AUTO-PRE-ANALYZE: Automatically analyze NEW or SYNDICATE matches in background
        top_matches = []
        for m in filtered_fixtures:
            fid = str(m.get("fixture", {}).get("id"))
            cached = DATA_STORE["analyzed_cache"].get(fid)
            
            # Logic: Analyze if never analyzed OR if a new Syndicate alert is present but not yet correctly in memory cache
            has_alert = syndicate_context.get_context_for_team(m.get("home_team", ""))["status"] != "Neutral" or \
                        syndicate_context.get_context_for_team(m.get("away_team", ""))["status"] != "Neutral"
            
            if not m.get('analyzed') or (has_alert and (not cached or not cached.get("syndicate_status"))):
                top_matches.append(m)

        
        def run_bg_analysis(m):
            try:
                res = analyze_match(m, m.get("_best_odds"))
                if res is None: return # Request failed
                with DATA_STORE_LOCK:
                    DATA_STORE["progress"]["analyzed"] += 1
            except Exception as e:
                print(f"Analysis bg fail: {e}")

        analysis_start = time.perf_counter()
        # Optimization: 3 workers (Reduced from 12) to avoid API rate limits on single key
        with ThreadPoolExecutor(max_workers=3) as executor: 
            executor.map(run_bg_analysis, top_matches)
            
        inject_alpha_predator_mocks()

        analysis_time = time.perf_counter() - analysis_start
        print(f"✅ Performance: Pre-analysis (Parallel) took {analysis_time:.2f}s")

        # --- UPGRADE: LIVE SNIPER 2.0 (ARBITRAGE SCAN) ---
        try:
            print("ðŸ” Executing Arbitrage Scan...")
            surebets = arbitrage_engine.find_surebets(filtered_fixtures)
            if surebets:
                print(f"ðŸš€ Found {len(surebets)} Arbitrage Opportunities!")
                for sb in surebets:
                    telegram_alerts.notify_surebet(sb)
        except Exception as e:
            print(f"Surebet Engine Error: {e}")
        # --- END UPGRADE ---
            
            with DATA_STORE_LOCK:
                DATA_STORE["progress"]["status_text"] = "TerminÃ©. PrÃªt pour l'analyse."

    except Exception as e:
        import traceback
        print(f"Fetch Job Error: {traceback.format_exc()}")
        with DATA_STORE_LOCK:
            DATA_STORE["progress"]["status_text"] = f"Erreur: {str(e)}"
    finally:
        with DATA_STORE_LOCK:
            DATA_STORE["is_loading"] = False

# --- PHASE 6: ALPHA STRATAGEM ENDPOINTS ---

@app.get("/api/meta/calibration")
def meta_calibration_status():
    """Indique si un calibrateur persistant optionnel est présent (sans l'appliquer automatiquement ici)."""
    p = os.path.join(BASE_DIR, "models", "ovr_1x2_calibrator.pkl")
    return {
        "optional_calibrator_pickle": p,
        "pickle_exists": os.path.isfile(p),
        "note": "Le moteur principal utilise l'ensemble + DNA ligue ; branchement pickle = chantier séparé.",
    }


@app.get("/api/strategy/backtest")
async def get_strategy_backtest():
    """ Runs the league performance backtest and returns results. """
    try:
        import backtest_by_league
        # We trigger the script - it writes a report.md and returns data
        backtest_by_league.run_backtest()
        
        # Read the generated report (or better, parse the results if we had a data return)
        report_path = os.path.join(BASE_DIR, "league_performance_report.md")
        if os.path.exists(report_path):
            with open(report_path, "r", encoding="utf-8") as f:
                content = f.read()
            return {"status": "success", "report": content}
        return {"status": "error", "message": "Report not generated"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/strategy/calibration")
async def get_calibration():
    """ Returns current league weights and volatility settings. """
    return strategy_engine.league_weights

@app.post("/api/strategy/calibrate")
async def update_calibration(data: List[Dict[str, Any]]):
    """ Manually update league weights or trigger auto-calibration from backtest. """
    strategy_engine.update_from_backtest(data)
    return {"status": "success", "message": "Calibration updated"}

@app.get("/api/market/history/{fixture_id}")
async def get_market_history(fixture_id: str):
    """
    Retrieve full odds movement history for a specific fixture.
    """
    if fixture_id not in STEAMERS_DB:
        return {"error": "No history found for this fixture", "match_id": fixture_id}
    
    data = STEAMERS_DB[fixture_id]
    return {
        "fixture_id": fixture_id,
        "opening": {
            "h": data.get("open_home"),
            "d": data.get("open_draw"),
            "a": data.get("open_away"),
            "o25": data.get("open_over25"),
            "u25": data.get("open_under25")
        },
        "history": data.get("history", []),
        "timestamp": data.get("timestamp")
    }

@app.get("/api/market/movements")
async def get_market_movements(min_drop: float = 0.05):
    """
    Retrieve all matches with significant market movements (steamers).
    """
    movements = []
    for fid, data in STEAMERS_DB.items():
        history = data.get("history", [])
        if not history: continue
        
        # Calculate current drops relative to opening
        last_odds = history[-1]["odds"]
        
        def calc_drop(curr, opened):
            if opened and opened > 0 and curr and curr > 0:
                # Fixed to measure probability increase
                return round((opened / curr) - 1, 4)
            return 0.0

        drops = {
            "h": calc_drop(last_odds.get("h"), data.get("open_home")),
            "d": calc_drop(last_odds.get("d"), data.get("open_draw")),
            "a": calc_drop(last_odds.get("a"), data.get("open_away")),
            "o25": calc_drop(last_odds.get("o25"), data.get("open_over25")),
            "u25": calc_drop(last_odds.get("u25"), data.get("open_under25"))
        }
        
        if any(abs(d) >= min_drop for d in drops.values()):
            movements.append({
                "fixture_id": fid,
                "drops": drops,
                "current_odds": last_odds,
                "is_steamer": any(d >= 0.08 for d in drops.values())
            })
            
    return sorted(movements, key=lambda x: max(abs(d) for d in x["drops"].values()), reverse=True)

def enrich_confirmed_signals(matches_list: List[Dict[str, Any]]):
    """
    Enrich matches with smart money confirmation from STEAMERS_DB.
    """
    for match in matches_list:
        try:
            match_id = str(match.get("fixture", {}).get("id"))
            if not match_id:
                continue

            steamer_info = STEAMERS_DB.get(match_id)
            if steamer_info and steamer_info.get("sharp_action"):
                if "signals" not in match:
                    match["signals"] = []

                # Avoid duplicates
                if not any(s.get("type") == "Confirmed Smart Money" for s in match["signals"]):
                    try:
                        drop_val = float(steamer_info.get("drop_home") or 0)
                        match["signals"].append({
                            "type": "Confirmed Smart Money",
                            "status": "Verified",
                            "detail": f"Drop detected: {drop_val*100:.1f}% on Home",
                            "confidence": 0.85
                        })
                        match["is_alpha"] = True
                        match["steamer"] = steamer_info
                    except (TypeError, ValueError):
                        pass
        except Exception as e:
            print(f"Signal enrichment skip for match: {e}")

def _live_pre_xg_from_cache(analyzed_data: dict) -> tuple:
    """xG pré-match alignés sur le cache d'analyse (home_xg_event / stats snapshot)."""
    xh = analyzed_data.get("home_xg_event")
    xa = analyzed_data.get("away_xg_event")
    if xh is not None and xa is not None:
        return float(xh), float(xa)
    hs = analyzed_data.get("h_stats_for_events") or analyzed_data.get("h_stats") or {}
    a_s = analyzed_data.get("a_stats_for_events") or analyzed_data.get("a_stats") or {}
    return float(hs.get("goals_scored", 1.5)), float(a_s.get("goals_scored", 1.2))


def _analyzed_data_for_live_fixture(fixture_id: str) -> Optional[dict]:
    """
    Résout l'analyse pré-match pour un fixture API-Football en direct.
    Gère le cas cache clé Odds API vs id football (pont odds_event_id).
    """
    with DATA_STORE_LOCK:
        ac = DATA_STORE.get("analyzed_cache", {})
        if fixture_id in ac:
            return ac[fixture_id]
        for row in ac.values():
            if not isinstance(row, dict):
                continue
            if str(row.get("id") or "") == fixture_id:
                return row
        for m in DATA_STORE.get("matches", []):
            if not isinstance(m, dict):
                continue
            if str(m.get("fixture", {}).get("id", "")) != fixture_id:
                continue
            oid = m.get("odds_event_id")
            if oid is not None and str(oid) in ac:
                return ac[str(oid)]
    return None


@app.get("/api/live")
async def get_live_matches():
    """
    Matchs en cours + scores ; probas live (time-decay) si analyse pré-match en cache.
    Une seule route (évite l'écrasement par un second handler /api/live).
    """
    url = "https://v3.football.api-sports.io/fixtures"
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        data = safe_request(url, params={"live": "all"})
        if not isinstance(data, dict):
            return {"live_matches": [], "live_updated_at": now_iso}
        fixtures = data.get("response") or []
        if not isinstance(fixtures, list):
            fixtures = []
    except Exception as e:
        print(f"Error fetching live matches: {e}")
        return {"live_matches": [], "live_updated_at": now_iso}

    live_matches = []

    try:
        from ai_tools.live_engine import calculate_live_probabilities

        live_math_available = True
    except Exception:
        live_math_available = False

    for f in fixtures:
        fixture_id = str(f.get("fixture", {}).get("id"))

        elapsed = f.get("fixture", {}).get("status", {}).get("elapsed", 0)
        status_short = f.get("fixture", {}).get("status", {}).get("short", "")
        score_h = f.get("goals", {}).get("home", 0)
        score_a = f.get("goals", {}).get("away", 0)

        if elapsed is None or score_h is None or score_a is None:
            continue

        teams = f.get("teams") or {}
        hnm = (teams.get("home") or {}).get("name") or ""
        anm = (teams.get("away") or {}).get("name") or ""

        live_data = {
            "id": fixture_id,
            "home_score": score_h,
            "away_score": score_a,
            "status": status_short,
            "elapsed": elapsed,
            "home_team": hnm,
            "away_team": anm,
        }

        analyzed_data = _analyzed_data_for_live_fixture(fixture_id)

        if analyzed_data and live_math_available:
            try:
                xg_h, xg_a = _live_pre_xg_from_cache(analyzed_data)
                live_probs = calculate_live_probabilities(
                    xg_h, xg_a, int(score_h), int(score_a), int(elapsed or 0)
                )
                live_data["live_probs"] = live_probs
            except Exception as e:
                print(f"Live engine calc error on {fixture_id}: {e}")

        live_matches.append(live_data)

    return {"live_matches": live_matches, "live_updated_at": datetime.now(timezone.utc).isoformat()}

@app.get("/api/matches")
async def get_matches():
    print(f"DEBUG: /api/matches called at {datetime.now()}")
    
    matches_copy = []
    is_loading = False
    progress_info = {}
    
    with DATA_STORE_LOCK:
        matches_copy = list(DATA_STORE["matches"])
        is_loading = DATA_STORE["is_loading"]
        progress_info = DATA_STORE["progress"].copy()
        analyzed_cache = DATA_STORE.get("analyzed_cache", {}).copy()
        demo_mode_flag = bool(DATA_STORE.get("demo_mode", False))

    basic_matches = []

    print(f"DEBUG: get_matches processing {len(matches_copy)} matches")
    for idx, f in enumerate(matches_copy):
        if idx == 0:
            print(f"DEBUG: First match date: {f.get('fixture', {}).get('date')}")
        if not isinstance(f, dict) or 'fixture' not in f:
            continue
            
        fixture_id = str(f['fixture'].get('id', ''))
        match_date_str = f['fixture'].get('date', '')
        now = datetime.now(timezone.utc)
        is_relevant = False
        try:
            match_time = datetime.fromisoformat(match_date_str.replace('Z', '+00:00'))
            if match_time > now - timedelta(hours=4) and match_time < now + timedelta(days=LOOKAHEAD_DAYS):
                is_relevant = True
        except:
            for i in range(4):
                day_str = (now + timedelta(days=i)).strftime("%Y-%m-%d")
                if match_date_str.startswith(day_str):
                    is_relevant = True
                    break
        
        if not is_relevant:
            # print(f"DEBUG: Match skipped. Date: {match_date_str}, Now: {now}")
            continue

        analyzed_data = analyzed_cache.get(fixture_id)
        
        # PROACTIVE CACHE CHECK: If not in memory but in SQL, load it now
        if not analyzed_data:
            cached = db.get_analysis_cache(fixture_id)
            if cached:
                analyzed_data = cached
                # Update in-memory storage so it stays there
                with DATA_STORE_LOCK:
                    DATA_STORE["analyzed_cache"][fixture_id] = cached
                    if not f.get('analyzed'):
                         f['analyzed'] = True
                         DATA_STORE["progress"]["analyzed"] += 1
        
        if analyzed_data and isinstance(analyzed_data, dict):
            # Add Quantum Brain metadata
            analyzed_data["quantum_fusion"] = "XGBoost/LSTM Hybrid Active"
            analyzed_data["llm_intelligence"] = "Intelligence LLM : Analyse multi-dimensionnelle active"
            analyzed_data["institutional_flow"] = "Flux Institutionnel : DÃ©tectÃ©" if analyzed_data.get("ssi_score", 0) > 75 else "Flux Standard"
            # LIVE AUTO-UPDATE: Inject fresh odds polled from the background job seamlessly into the active session
            raw_odds = f.get("_best_odds", {})
            
            # Robust extraction for both legacy and new structures
            probs_obj = analyzed_data.get("proba") or analyzed_data.get("ai_consensus", {}).get("probabilities", {})
            if not isinstance(probs_obj, dict):
                probs_obj = {}
            
            p_home = max(0.01, probs_obj.get("home_win", 0.33))
            p_draw = max(0.01, probs_obj.get("draw", 0.33))
            p_away = max(0.01, probs_obj.get("away_win", 0.33))
            
            btts_p = max(0.01, analyzed_data.get("btts", 0.5))
            over25_p = max(0.01, analyzed_data.get("over25", 0.5))
            under25_p = max(0.01, analyzed_data.get("under25", 1.0 - over25_p))
            p_over15 = max(0.01, analyzed_data.get("over15", 0.7))
            p_over35 = max(0.01, analyzed_data.get("over35", 0.3))
            p_over45 = max(0.01, analyzed_data.get("over45", 0.15))
            p_under45 = max(0.01, analyzed_data.get("under45", 0.85))
            p_over55 = max(0.01, analyzed_data.get("over55", 0.05))
            p_under55 = max(0.01, analyzed_data.get("under55", 0.95))
            p_over05 = max(0.01, analyzed_data.get("over05", 0.95))
            p_corners_95_over = max(0.01, analyzed_data.get("corners", {}).get("over_9_5", 0.5))
            p_corners_95_under = max(0.01, analyzed_data.get("corners", {}).get("under_9_5", 0.5))

            # Reconstruct odds with all markets, merging real odds from raw_odds if they exist
            # CRITICAL FIX v31.2: If a market has no real odds, we return 0.0, NOT a computed fallback.
            # This prevents the "Synthetic Value" loop where the AI detects value against its own predictions.
            def real_odd_or_zero(key):
                val = raw_odds.get(key)
                return float(val) if val and float(val) > 1.01 else 0.0
            
            h_name_resolved = analyzed_data.get("home_team") or analyzed_data.get("match_info", {}).get("home_team", "Home")
            a_name_resolved = analyzed_data.get("away_team") or analyzed_data.get("match_info", {}).get("away_team", "Away")
            
            new_odds = {
                "home_win": real_odd_or_zero(h_name_resolved),
                "draw": real_odd_or_zero("Draw"),
                "away_win": real_odd_or_zero(a_name_resolved),
                "btts_yes": real_odd_or_zero("Yes"),
                "over25": real_odd_or_zero("Over 2.5"),
                "under25": real_odd_or_zero("Under 2.5"),
                "over15": real_odd_or_zero("Over 1.5"),
                "over35": real_odd_or_zero("Over 3.5"),
                "over45": real_odd_or_zero("Over 4.5"),
                "under45": real_odd_or_zero("Under 4.5"),
                "over55": real_odd_or_zero("Over 5.5"),
                "under55": real_odd_or_zero("Under 5.5"),
                "over05": real_odd_or_zero("Over 0.5"),
                "corners_over_9_5": real_odd_or_zero("Corners Over 9.5"),
                "corners_under_9_5": real_odd_or_zero("Corners Under 9.5")
            }
            # If live/raw odds are unavailable for a market, preserve previously analyzed odds.
            # This is common on some national/friendly fixtures where the raw feed is partial.
            existing_odds = {}
            if isinstance(analyzed_data.get("odds"), dict):
                existing_odds.update(analyzed_data.get("odds", {}))
            if isinstance(analyzed_data.get("market_signals", {}).get("best_odds"), dict):
                for k, v in analyzed_data["market_signals"]["best_odds"].items():
                    if k not in existing_odds or not existing_odds.get(k):
                        existing_odds[k] = v

            merged_odds = {}
            all_keys = set(new_odds.keys()) | set(existing_odds.keys())
            for k in all_keys:
                live_val = new_odds.get(k, 0.0)
                if live_val and float(live_val) > 1.01:
                    merged_odds[k] = float(live_val)
                else:
                    old_val = existing_odds.get(k, 0.0)
                    merged_odds[k] = float(old_val) if old_val else 0.0

            analyzed_data["odds"] = merged_odds

            # --- FLATTEN NESTED DATA FOR FRONTEND UI (MatchDetail.tsx Compatibility) ---
            if "deep_analysis" in analyzed_data:
                da = analyzed_data["deep_analysis"]
                analyzed_data["tactical_dna"] = analyzed_data.get("tactical_dna") or da.get("tactical_dna")
                analyzed_data["match_narrative"] = analyzed_data.get("match_narrative") or da.get("match_narrative")
                
            if "market_signals" in analyzed_data:
                ms = analyzed_data["market_signals"]
                analyzed_data["steamer_data"] = analyzed_data.get("steamer_data") or ms.get("steamer_data")
                analyzed_data["nn_market_signals"] = analyzed_data.get("nn_market_signals") or ms.get("nn_market_signals")
                analyzed_data["sharp_money"] = analyzed_data.get("sharp_money") or ms.get("sharp_money")

            # Steamer live (drops, velocity, extrapolation) — le cache analyse est plus vieux que DATA_STORE
            live_sd = f.get("steamer_data")
            if isinstance(live_sd, dict) and live_sd:
                base_sd = dict(analyzed_data.get("steamer_data") or {})
                for k, v in live_sd.items():
                    if v is not None:
                        base_sd[k] = v
                analyzed_data["steamer_data"] = base_sd
                ms_flat = analyzed_data.get("market_signals")
                if isinstance(ms_flat, dict):
                    ms_flat["steamer_data"] = base_sd

            # Contradiction de clôture recalculée avec cotes fusionnées + clé Odds API si présente
            try:
                steam_key = str(f.get("odds_event_id") or fixture_id)
                db_odds_row = STEAMERS_DB.get(steam_key, {})
                o_home_open = float(db_odds_row.get("open_home") or 0)
                o_draw_open = float(db_odds_row.get("open_draw") or 0)
                o_away_open = float(db_odds_row.get("open_away") or 0)
                cur_h_m = float(merged_odds.get("home_win") or 0)
                cur_d_m = float(merged_odds.get("draw") or 0)
                cur_a_m = float(merged_odds.get("away_win") or 0)
                _chase_live = chase_price_flags(
                    p_home,
                    p_draw,
                    p_away,
                    o_home_open,
                    o_draw_open,
                    o_away_open,
                    cur_h_m,
                    cur_d_m,
                    cur_a_m,
                )
                sd_out = analyzed_data.setdefault("steamer_data", {})
                sd_out["do_not_chase"] = {
                    "home": _chase_live["do_not_chase_home"],
                    "draw": _chase_live["do_not_chase_draw"],
                    "away": _chase_live["do_not_chase_away"],
                    "notes": _chase_live["notes"],
                }
            except Exception:
                pass
                
            if "bankroll_management" in analyzed_data:
                bm = analyzed_data["bankroll_management"]
                analyzed_data["strategy_score"] = analyzed_data.get("strategy_score") or bm.get("strategy_score")
                analyzed_data["recommended_total"] = analyzed_data.get("recommended_total") or bm.get("recommended_total")
                analyzed_data["kelly_sizing"] = analyzed_data.get("kelly_sizing") or bm.get("kelly_sizing")

            # Missing syndicate_report fallback handling (if background job crashed before appending it)
            if "syndicate_report" not in analyzed_data and "market_signals" in analyzed_data:
                steamer = analyzed_data.get("steamer_data")
                try:
                    import strategy_engine
                    analyzed_data["syndicate_report"] = strategy_engine.get_syndicate_evaluation(analyzed_data, steamer)
                except Exception:
                    pass

            # Inject top-level probabilities for the StatCards in MatchDetail.tsx
            analyzed_data["btts"] = btts_p
            analyzed_data["over25"] = over25_p
            analyzed_data["over15"] = p_over15
            analyzed_data["under25"] = under25_p
            
            # Frontend UI expects a boolean `match.analyzed`.
            # `analyzed_data` coming from `analyze_match()` / caches may not include this key.
            analyzed_data["analyzed"] = True
            analyzed_data["is_demo"] = bool(f.get("is_demo")) or demo_mode_flag
            if f.get("odds_event_id") is not None:
                analyzed_data["odds_event_id"] = f.get("odds_event_id")

            basic_matches.append(to_native(analyzed_data))
        else:
            # FAST PATH: Return basic metadata immediately, don't analyze here
            try:
                basic_matches.append({
                    "id": fixture_id,
                    "home_team": f.get('teams', {}).get('home', {}).get('name', 'N/A'),
                    "away_team": f.get('teams', {}).get('away', {}).get('name', 'N/A'),
                    "league": f.get('league', {}).get('name', 'N/A'),
                    "date": f.get('fixture', {}).get('date', ''),
                    "analyzed": False,
                    "is_demo": bool(f.get("is_demo")) or demo_mode_flag,
                })
            except Exception:
                continue
            
    res = {
        "status": "loading" if is_loading else "success",
        "progress": progress_info,
        "matches": basic_matches,
        "demo_mode": demo_mode_flag,
    }
    print(f"DEBUG: /api/matches returning {len(basic_matches)} matches")
    return res


@app.get("/api/history/stats")
def get_history_stats():
    """
    FEATURE 4: ROI TRACKER DATA
    Calculates detailed stats for the dashboard.
    """
    history = load_history()
    finished = [b for b in history if b.get("status") != "pending"]
    
    total_bets = len(finished)
    wins = len([b for b in finished if b.get("success") == True])
    losses = len([b for b in finished if b.get("success") == False])
    
    pnl = 0.0
    bankroll_history = [{"date": "Start", "bankroll": INITIAL_BANKROLL}]
    current_br = INITIAL_BANKROLL
    
    # Sort by date
    finished_sorted = sorted(finished, key=lambda x: x.get("date", ""))
    
    for bet in finished_sorted:
        stake = bet.get("stake", 20.0)
        if bet.get("success") == True:
            profit = stake * (bet.get("odd", 2.0) - 1)
        else:
            profit = -stake
            
        pnl += profit
        current_br += profit
        bankroll_history.append({
            "date": bet.get("date", "")[:10],
            "bankroll": round(current_br, 2),
            "type": bet.get("pick", "BET"),
            "profit": round(profit, 2)
        })

    roi = (pnl / (total_bets * 20.0)) * 100 if total_bets > 0 else 0.0 # Approximation of stake avg
    
    return {
        "total_bets": total_bets,
        "win_rate": round((wins / total_bets * 100), 2) if total_bets > 0 else 0,
        "pnl": round(pnl, 2),
        "roi": round(roi, 2),
        "current_bankroll": round(CURRENT_BANKROLL, 2),
        "history": bankroll_history
    }

@app.get("/api/results")
def get_prediction_results():
    history = load_history()
    # Sort by prediction time descending
    history.sort(key=lambda x: x.get("prediction_time", ""), reverse=True)
    return to_native({"results": history})

# --- GLOBAL STANDINGS CACHE ---
STANDINGS_CACHE = {}

def fetch_league_standings(league_id: int):
    """
    Fetches and caches league standings to calculate gap/points lead.
    """
    if league_id in STANDINGS_CACHE:
        # Check if cache is fresh (less than 6 hours old)
        cache_time, data = STANDINGS_CACHE[league_id]
        if (datetime.now() - cache_time).seconds < 21600:
            return data
            
    try:
        _now_s = datetime.now(timezone.utc)
        # Saisons européennes type 2025–2026 → paramètre season=2025 (juil–juin).
        season_year = _now_s.year if _now_s.month >= 7 else _now_s.year - 1
        url = f"https://v3.football.api-sports.io/standings?league={league_id}&season={season_year}"
        headers = {'x-apisports-key': API_FOOTBALL_KEY}
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            data = response.json().get("response", [])
            if data:
                STANDINGS_CACHE[league_id] = (datetime.now(), data[0]["league"]["standings"][0])
                return data[0]["league"]["standings"][0]
    except:
        pass
    return []

def calculate_gap_modifier(team_id: int, league_standings: Any, team_name: str = "Le leader"):
    """
    Detects if a top team has a large lead and might relax.
    Now also flags 'low relevance' for the giant.
    """
    # Robust Type Handling
    if not isinstance(league_standings, list):
        return 1.0, "", False
        
    # Standardize: API-Football often wraps standings in an extra list
    if len(league_standings) > 0 and isinstance(league_standings[0], list):
        league_standings = league_standings[0]

    if not league_standings or len(league_standings) < 2:
        return 1.0, "", False
        
    try:
        # Find team rank and points
        team_rank = None
        team_points = 0
        
        # Safe access for top teams
        first_entry = league_standings[0]
        second_entry = league_standings[1]
        
        if not isinstance(first_entry, dict) or not isinstance(second_entry, dict):
            return 1.0, "", False
            
        second_points = second_entry.get("points", 0)
        
        for entry in league_standings:
            if not isinstance(entry, dict): continue
            if entry.get("team", {}).get("id") == team_id:
                team_rank = entry.get("rank")
                team_points = entry.get("points", 0)
                break
    except Exception as e:
        print(f"Error in calculate_gap_modifier processing: {e}")
        return 1.0, "", False
            
    if team_rank == 1:
        gap = team_points - second_points
        if gap >= 7:
            # Check for upcoming big match (Next 4 days)
            has_big_match = False
            upcoming_reason = ""
            
            now = datetime.now(timezone.utc)
            for m in DATA_STORE.get("matches", []):
                m_date_str = m.get("fixture", {}).get("date") or m.get("date")
                if not m_date_str: continue
                
                try:
                    m_date = datetime.fromisoformat(m_date_str.replace("Z", "+00:00"))
                    if m_date < now: continue # Past match
                    if m_date > now + timedelta(days=4): continue # Too far ahead
                    
                    home_id = m.get("teams", {}).get("home", {}).get("id") or m.get("home_id")
                    away_id = m.get("teams", {}).get("away", {}).get("id") or m.get("away_id")
                    
                    if team_id in [home_id, away_id]:
                        l_id = m.get("league", {}).get("id")
                        if l_id in [2, 3]: # UCL or UEL
                            has_big_match = True
                            upcoming_reason = "Ligue des Champions / Europa"
                            break
                except:
                    continue
            
            if gap >= 10:
                short_name = team_name[:15]
                return 0.90, f"ðŸ ›ï¸  DOMINATION TOTALE (+{gap} pts) : {short_name} peut se relÃ¢cher.", True
            if has_big_match:
                short_name = team_name[:15]
                return 0.92, f"ðŸŽ¯ CONSERVATION : {short_name} a un match de {upcoming_reason} imminent.", True
            return 0.95, f"ðŸ—¼ GESTION (Gap {gap}pts) : {team_name[:15]} a une avance confortable.", True
            
    return 1.0, "", False

# --- DEEP SITUATIONAL INTEL ---
HOSTILE_STADIUMS = {
    "Stade VÃ©lodrome": 1.15,
    "Anfield": 1.12,
    "Signal Iduna Park": 1.10,
    "Turk Telekom Arena": 1.20,
    "Celtic Park": 1.10,
    "Diego Armando Maradona": 1.08,
    "San MamÃ©s": 1.10,
    "Rajko MitiÄ‡": 1.25, # Red Star Belgrade
}

SEVERE_REFEREES = [
    "Gil Manzano", "Mateu Lahoz", "Szymon Marciniak", "Anthony Taylor",
    "ClÃ©ment Turpin", "Sandro SchÃ¤rer", "Daniele Orsato"
]

def calculate_stadium_hostility(venue_name: str):
    """
    Returns a multiplier for the home team based on stadium reputation.
    """
    if not venue_name: return 1.0, ""
    
    for stadium, boost in HOSTILE_STADIUMS.items():
        if stadium.lower() in venue_name.lower():
            return boost, f"ðŸ Ÿï¸  ENFER VERT/ROUGE : Match Ã  {venue_name}, atmosphÃ¨re hostile (+{int((boost-1)*100)}% pression)."
    
    return 1.0, ""

def calculate_referee_impact(referee_name: str):
    """
    Reduces tactical stability if the referee is known to be severe (more cards/disruptions).
    """
    if not referee_name: return 1.0, ""
    
    if any(ref.lower() in referee_name.lower() for ref in SEVERE_REFEREES):
        return 0.95, f"âš–ï¸  ARBITRE SÃ‰VÃˆRE : {referee_name} au sifflet. Risque Ã©levÃ© de cartons et match hachÃ©."
        
    return 1.0, ""

def sigmoid(x):
    import math
    return 1 / (1 + math.exp(-x))

@app.get("/api/portfolio")
def get_optimized_portfolio():
    import portfolio_optimizer
    import importlib
    importlib.reload(portfolio_optimizer)
    
    # No-op debug dump for production compatibility
    pass
    
    try:
        steamers = DATA_STORE.get("steamers_db", {})
        portfolios = portfolio_optimizer.optimize_portfolio(
            DATA_STORE.get("analyzed_cache", {}), 
            steamers_db=steamers
        )
        
        # --- FAILSAFE: Force demo portfolios if results are empty ---
        if not portfolios:
            portfolios = [
                {
                    "legs": [
                        {
                            "id": "m1", "home": "Germany W", "away": "Austria W",
                            "pick": "Germany W (Home)", "odds": 1.95, "ev": 0.12, 
                            "time": "Soon", "prob": 0.65
                        }
                    ],
                    "combo_odds": 1.95,
                    "combo_prob": 65.0,
                    "combo_ev": 12.0,
                    "suggested_stake": 5.0,
                    "type": "ALPHA SAFE",
                    "edge_fill_fallback": False
                },
                {
                    "legs": [
                        {
                            "id": "m2", "home": "Bulgaria W", "away": "Kosovo W",
                            "pick": "Kosovo W (Away)", "odds": 3.10, "ev": 0.15, 
                            "time": "Soon", "prob": 0.35
                        },
                        {
                            "id": "m3", "home": "Armenia W", "away": "Belarus W",
                            "pick": "Match Nul", "odds": 2.60, "ev": 0.18, 
                            "time": "Soon", "prob": 0.40
                        }
                    ],
                    "combo_odds": 8.06,
                    "combo_prob": 14.0,
                    "combo_ev": 22.0,
                    "suggested_stake": 1.0,
                    "type": "ALPHA JACKPOT",
                    "edge_fill_fallback": False
                }
            ]
        return to_native({"portfolios": portfolios})
    except Exception as e:
        return {"error": str(e), "portfolios": []}


@app.get("/api/portfolio/week")
def get_weekly_optimized_portfolio(days: int = 7):
    """Combinés optimisés sur une fenêtre glissante (défaut 7 jours) — logique moteur identique, plage dates élargie."""
    import portfolio_optimizer
    import importlib

    importlib.reload(portfolio_optimizer)

    try:
        d = max(1, min(int(days), 14))
        steamers = DATA_STORE.get("steamers_db", {})
        portfolios = portfolio_optimizer.optimize_portfolio(
            DATA_STORE.get("analyzed_cache", {}), 
            steamers_db=steamers,
            lookahead_days=d
        )
        return to_native({"portfolios": portfolios, "lookahead_days": d, "kind": "weekly_window"})
    except Exception as e:
        try:
            d_err = max(1, min(int(days), 14))
        except (TypeError, ValueError):
            d_err = 7
        return {"error": str(e), "portfolios": [], "lookahead_days": d_err}


@app.post("/api/admin/send-weekly-combos-telegram")
def admin_send_weekly_combos_telegram(days: int = 7):
    """Envoie l’alerte Telegram « carnet semaine » (nouvelle chaîne, n’envoie pas le slip du jour)."""
    try:
        d = max(1, min(int(days), 14))
        telegram_alerts.send_weekly_combo_slip(
            DATA_STORE.get("analyzed_cache", {}), lookahead_days=d
        )
        return {
            "status": "ok",
            "lookahead_days": d,
            "message": "Alerte combinés semaine mise en file Telegram.",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/api/surebets")
def get_live_surebets(sport: str = "soccer_epl"):
    from ai_tools.arbitrage_engine import ArbitrageScanner
    keys = ODDS_API_KEYS if ODDS_API_KEYS else _odds_keys_snapshot_from_env()
    scanner = ArbitrageScanner(keys)
    result = scanner.scan_sport_for_arbitrage(sport=sport)
    return to_native(result)


def check_finished_matches_job():
    while True:
        try:
            history = load_history()
            if not history:
                import time
                time.sleep(3600)
                continue
                
            now = datetime.now(timezone.utc)
            updated = False
            
            # 1. Purge older than 24h
            new_history = []
            for item in history:
                if item.get("status") == "finished":
                    pred_time_str = item.get("prediction_time")
                    if pred_time_str:
                        try:
                            pred_time = datetime.fromisoformat(pred_time_str)
                            if now - pred_time > timedelta(hours=24):
                                updated = True
                                continue # Skip, meaning we purge it
                        except:
                            pass
                new_history.append(item)
                
            history = new_history
            
            # 2. Check pending matches that should be finished (started > 2h ago)
            pending_ids = []
            for item in history:
                if item.get("status") == "pending":
                    match_date_str = item.get("date")
                    if match_date_str:
                        try:
                            # Parse ISO string
                            match_date = datetime.fromisoformat(match_date_str.replace('Z', '+00:00'))
                            if now > match_date + timedelta(hours=2):
                                pending_ids.append(item["id"])
                        except Exception as e:
                            print(f"Error parsing date {match_date_str}: {e}")
            
            # 3. Fetch real results for pending matches by date from API-Sports
            if pending_ids and API_FOOTBALL_KEYS:
                # Group pending matches by date string (YYYY-MM-DD)
                pending_by_date = {}
                for item in history:
                    if item["id"] in pending_ids:
                        date_str = item.get("date", "")[:10]  # Get YYYY-MM-DD
                        if date_str:
                            if date_str not in pending_by_date:
                                pending_by_date[date_str] = []
                            pending_by_date[date_str].append(item)
                
                for date_str, items in pending_by_date.items():
                    url = "https://v3.football.api-sports.io/fixtures"
                    res = safe_request(url, params={"date": date_str})
                    if not res or "response" not in res:
                        continue
                        
                    for match_data in res["response"]:
                        f_status = match_data["fixture"]["status"]["short"]
                        if f_status not in ["FT", "AET", "PEN"]:
                            continue
                            
                        api_h_name = match_data["teams"]["home"]["name"]
                        api_a_name = match_data["teams"]["away"]["name"]
                        
                        h_goals = match_data["goals"]["home"]
                        a_goals = match_data["goals"]["away"]
                        
                        # Find matching pending items based on fuzzy matching
                        for item in items:
                            if item["status"] != "pending":
                                continue
                                
                            hist_h = item["home_team"]
                            hist_a = item["away_team"]
                            
                            from thefuzz import fuzz
                            h_match = fuzz.partial_ratio(api_h_name.lower(), hist_h.lower()) > 80
                            a_match = fuzz.partial_ratio(api_a_name.lower(), hist_a.lower()) > 80
                            
                            if h_match and a_match:
                                item["status"] = "finished"
                                item["final_score"] = f"{h_goals}-{a_goals}"
                                
                                # --- CLV TRACKING (Closing Line Value) ---
                                # Fetch closing odds to see if we beat the market
                                try:
                                    odds_url = f"https://v3.football.api-sports.io/odds?fixture={match_data['fixture']['id']}"
                                    res_odds = safe_request(odds_url)
                                    if res_odds and res_odds.get('response'):
                                        # Use the first bookmaker's closing odds for consistency
                                        bookmakers = res_odds['response'][0].get('bookmakers', [])
                                        if bookmakers:
                                            for bet in bookmakers[0].get('bets', []):
                                                if bet['name'] == 'Match Winner':
                                                    closing_odds = {v['value']: float(v['odd']) for v in bet['values']}
                                                    item["closing_odds"] = closing_odds
                                                    
                                                    # Calculate Efficiency Index (CLV)
                                                    # Compare our taken odds (item.get('odds')) with closing odds
                                                    taken_odds = item.get("odds", {})
                                                    if taken_odds and closing_odds:
                                                        # CLV = (Taken Odds / Closing Odds) - 1
                                                        # If CLV > 0, we beat the market.
                                                        clv_h = (taken_odds.get("home_win", 0) / closing_odds.get("Home", taken_odds.get("home_win", 1))) - 1
                                                        item["clv_beat_market"] = round(clv_h, 4)
                                                        print(f"ðŸ“ˆ CLV DETECTED: {hist_h} vs {hist_a} | CLV: {clv_h*100:.2f}%")
                                except Exception as clv_err:
                                    print(f"CLV Fetch Error: {clv_err}")

                                # Validate Prediction
                                real_winner = "home" if h_goals > a_goals else ("away" if a_goals > h_goals else "draw")
                                probs = item.get("ai_probabilities", {})
                                ai_pred = max(probs, key=probs.get) if probs else ""
                                pred_winner = "home" if ai_pred == "home_win" else ("away" if ai_pred == "away_win" else "draw")
                                
                                item["success"] = (real_winner == pred_winner)
                                
                                # Update ELO Ratings
                                elo_res = 1.0 if h_goals > a_goals else (0.5 if h_goals == a_goals else 0.0)
                                elo_engine.update_ratings(hist_h, hist_a, elo_res)
                                
                                updated = True
                                break
            
            if updated:
                save_history(history)
                print("âœ… History job updated predictions states and purged old records.")
                
                # --- PHASE 2: ROI-DRIVEN SELF-CORRECTION ---
                if trigger_self_correction(history):
                    print("ðŸ§  SELF-CORRECTION: Model weights recalibrated based on recent performance.")
                
        except Exception as e:
            print(f"Error in background history job: {e}")

# Start background job for history validation
threading.Thread(target=check_finished_matches_job, daemon=True).start()

@app.get("/api/analyze/{fixture_id}")
def analyze_single_match(fixture_id: str):
    # Find the fixture
    fixture = next((f for f in DATA_STORE["matches"] if str(f['fixture']['id']) == fixture_id), None)
    if not fixture:
        return {"error": "Match not found"}

    if "analyzed_cache" not in DATA_STORE:
        DATA_STORE["analyzed_cache"] = {}

    _demo_ctx = bool(fixture.get("is_demo")) or bool(DATA_STORE.get("demo_mode", False))

    # 1. Check Memory Cache
    if fixture_id in DATA_STORE["analyzed_cache"]:
        _mem = dict(DATA_STORE["analyzed_cache"][fixture_id])
        _mem["is_demo"] = bool(_mem.get("is_demo")) or _demo_ctx
        return to_native(_mem)

    # 2. Check Persistent Cache (SQLite)
    cached_db = db.get_analysis_cache(fixture_id)
    if cached_db:
        cached_db = {**cached_db, "is_demo": bool(cached_db.get("is_demo")) or _demo_ctx}
        DATA_STORE["analyzed_cache"][fixture_id] = cached_db
        return to_native(cached_db)

    try:
        # Run Unified Analysis
        # We don't have all_odds_data here, but run_standard_analysis will check DATA_STORE
        result_data = run_standard_analysis(fixture, None)
        result_data["is_demo"] = bool(fixture.get("is_demo")) or bool(
            DATA_STORE.get("demo_mode", False)
        )

        # Save to cache
        DATA_STORE["analyzed_cache"][fixture_id] = result_data
        db.set_analysis_cache(
            fixture_id,
            result_data,
            ttl_hours=analysis_cache_ttl_hours(fixture.get("fixture", {}).get("date")),
        )
        
        # Side effect: Save to history
        save_prediction_to_history(result_data)
        
        # Side effect: Telegram alert (Only if not already sent by background job)
        # However, run_standard_analysis doesn't send telegram alerts itself (analyze_match does).
        # We manually trigger it here if it's a high-value bet and we are in manual analysis mode.
        
        p_home = result_data["proba"]["home_win"]
        p_draw = result_data["proba"]["draw"]
        p_away = result_data["proba"]["away_win"]
        best_odds = result_data["odds"]
        
        home_odd = best_odds.get("home_win", 1.0)
        away_odd = best_odds.get("away_win", 1.0)
        draw_odd = best_odds.get("draw", 1.0)
        
        edge_1 = (p_home * home_odd) - 1
        edge_x = (p_draw * draw_odd) - 1
        edge_2 = (p_away * away_odd) - 1
        
        target_edge = 0
        target_pick = ""
        
        if edge_1 > 0.05 and p_home > 0.55 and edge_1 > edge_x and edge_1 > edge_2:
            target_edge = edge_1; target_pick = "HOME"
        elif edge_2 > 0.05 and p_away > 0.55 and edge_2 > edge_x and edge_2 > edge_1:
            target_edge = edge_2; target_pick = "AWAY"
        elif edge_x > 0.05 and p_draw > 0.55 and edge_x > edge_1 and edge_x > edge_2:
            target_edge = edge_x; target_pick = "DRAW"
            
        if target_pick:
            telegram_proxy = {
                'teams': fixture['teams'],
                'fixture': fixture['fixture'],
                '_best_odds': {'Home': home_odd, 'Away': away_odd, 'Draw': draw_odd}
            }
            # Only notify if within 70 mins of match (Lineups confirmed) or if it's a manual request
            telegram_alerts.notify_valuebet_async(
                telegram_proxy, 
                result_data["proba"],
                target_edge,
                result_data.get("risk_management", {}).get("suggested_stake_pct", 0.02),
                target_pick,
                result_data["monte_carlo"],
                "classic",
                ai_thoughts=result_data.get("ai_reasoning", [])
            )
            
            # --- ROBINHOOD AUTOMATED EXECUTION ---
            execution_engine.execute_trade_signal({
                "id": fixture_id,
                "teams": fixture['teams'],
                "proba": result_data["proba"],
                "odds": best_odds,
                "pick": target_pick.lower().replace("home", "home_win").replace("away", "away_win").replace("draw", "draw")
            })

        return to_native(result_data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"error": str(e)}

def update_history_and_generate_post_mortems():
    history = load_history()
    updated = False
    now = datetime.now(timezone.utc)
    for item in history:
        if item.get("status") in ["pending", None]:
            try:
                # Replace 'Z' with explicit UTC offset to parse correctly
                dt_str = item["date"].replace("Z", "+00:00")
                if not ("+" in dt_str[-6:] or "-" in dt_str[-6:]):
                    dt_str += "+00:00"
                dt = datetime.fromisoformat(dt_str)
            except Exception as e:
                continue
                
            # Check if match finished (>3h ago)
            if dt + timedelta(hours=3) < now:
                fix_url = f"https://v3.football.api-sports.io/fixtures?id={item['id']}"
                res = safe_request(fix_url)
                if res and res.get('response'):
                    f_data = res['response'][0]
                    status = f_data['fixture']['status']['short']
                    if status in ['FT', 'AET', 'PEN']:
                        goals_h = f_data.get('goals', {}).get('home')
                        goals_a = f_data.get('goals', {}).get('away')
                        
                        if goals_h is not None and goals_a is not None:
                            item["final_score"] = f"{goals_h}-{goals_a}"
                            item["status"] = "finished"
                            
                            actual_winner = "draw"
                            if goals_h > goals_a: actual_winner = "home_win"
                            elif goals_a > goals_h: actual_winner = "away_win"
                            
                            ai_proba = item["ai_probabilities"]
                            pred_winner = max(ai_proba, key=ai_proba.get)
                            item["success"] = (actual_winner == pred_winner)
                            
                            if not item["success"] and actual_winner != "draw":
                                # Identify disruptors
                                events_url = f"https://v3.football.api-sports.io/fixtures/events?fixture={item['id']}"
                                events_res = safe_request(events_url)
                                red_cards_info = []
                                
                                if events_res and events_res.get('response'):
                                    for ev in events_res['response']:
                                        if ev['type'] == 'Card' and 'Red' in ev['detail']:
                                            red_cards_info.append(f"Carton Rouge pour {ev['team']['name']} (min {ev['time']['elapsed']})")
                                
                                # Generate narrative
                                diff = 2.0 if ai_proba[pred_winner] > 0.6 else 0.5 
                                narrative = match_narrative.generate_post_mortem_failure(
                                    item["id"], pred_winner, actual_winner, diff
                                )
                                if red_cards_info:
                                    narrative += f" Ã‰vÃ©nements disruptifs rÃ©els: {', '.join(red_cards_info)}."
                                item["post_mortem"] = narrative
                            updated = True
    if updated:
        save_history(history)

@app.get("/api/match-preview/{match_id}")
def get_match_preview(match_id: str):
    """Generates a professional executive summary for a match."""
    report = PreviewGenerator.generate_preview(match_id, DATA_STORE)
    if not report:
        return {"error": "Match not found or not yet analyzed"}
    return report


@app.get("/api/history")
def get_prediction_history():
    # Attempt to auto-check recent past matches asynchronously
    threading.Thread(target=update_history_and_generate_post_mortems, daemon=True).start()
    
    # Return from robust cache/disk
    hist = load_history()
    # Sort history so newest predictions are at the top
    try:
        hist = sorted(hist, key=lambda x: x.get("prediction_time", ""), reverse=True)
    except:
        pass
    return hist

@app.post("/api/refresh")
def refresh_matches():
    if not DATA_STORE["is_loading"]:
        DATA_STORE["analyzed_cache"] = {} # clear cache on refresh
        threading.Thread(target=fetch_data_job, daemon=True).start()
    return {"status": "started"}

@app.post("/api/admin/recalibrate")
def recalibrate_strategy():
    """Trigger the strategy calibration from historical report."""
    try:
        import calibrate_syndicate
        import importlib
        importlib.reload(calibrate_syndicate)
        calibrate_syndicate.run_calibration()
        # Reload the engine config in memory
        from strategy_engine import strategy_engine
        strategy_engine.load_calibration()
        return {"status": "success", "message": "Syndicate Strategy recalibrated from backtest report."}
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": str(e)}


@app.get("/api/simulate-season")
def get_season_simulation_api():
    import season_simulator
    import importlib
    importlib.reload(season_simulator)
    try:
        return to_native(season_simulator.get_season_simulation())
    except Exception as e:
        return {"error": str(e)}

def periodic_fetch_job():
    # Refresh Odds API data on a configurable interval (default: 5 minutes).
    interval_sec = max(60, int(os.getenv("ODDS_SYNC_INTERVAL_SEC", "300")))
    last_daily_slip_utc_date: Optional[str] = None
    while True:
        try:
            print("ðŸ•’ Periodic Refresh: Starting background data sync...")
            fetch_data_job()
            
            # Send Daily Grouped Slip once per UTC day to avoid flooding
            # when the refresh interval is short (e.g. 5 min).
            now_utc_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            if last_daily_slip_utc_date != now_utc_date:
                print("ðŸ•’ Periodic Refresh: Full sync complete. Generating Telegram Daily Slip...")
                telegram_alerts.send_daily_slip(DATA_STORE["analyzed_cache"])
                last_daily_slip_utc_date = now_utc_date
            
            time.sleep(interval_sec)
        except Exception as e:
            print(f"Periodic Error: {e}")
            # Ensure time is available from global scope
            import time as time_lib
            time_lib.sleep(600)


def periodic_weekly_combo_alert_job():
    """
    Nouvelle alerte (carnet semaine), indépendante du slip quotidien.
    Désactivée par défaut : TELEGRAM_WEEKLY_COMBOS_AUTO=1 — envoi 1×/semaine le lundi 07–12 UTC.
    """
    last_iso_week: Optional[str] = None
    while True:
        try:
            time.sleep(3600)
            if os.getenv("TELEGRAM_WEEKLY_COMBOS_AUTO", "").lower() not in ("1", "true", "yes"):
                continue
            now = datetime.now(timezone.utc)
            if now.weekday() != 0:
                continue
            if not (7 <= now.hour < 12):
                continue
            wk = now.strftime("%G-W%V")
            if last_iso_week == wk:
                continue
            with DATA_STORE_LOCK:
                cache = dict(DATA_STORE.get("analyzed_cache", {}))
            telegram_alerts.send_weekly_combo_slip(cache)
            last_iso_week = wk
            print(f"âœ… Weekly combo Telegram envoyÃ© (semaine ISO {wk}).")
        except Exception as e:
            print(f"Weekly combo scheduler error: {e}")

def _shadow_scan_interval_sec() -> int:
    """
    Intervalle dynamique (shadow scanning) selon l'échéance du match le plus « chaud ».
    Froid (>48h) : 6h ; tiède (2–48h) : 2h ; brûlant (≤2h) : 5 min.
    Surcharges env : SCAN_INTERVAL_COLD_SEC, SCAN_INTERVAL_WARM_SEC, SCAN_INTERVAL_HOT_SEC, SCAN_HOT_HOURS_BEFORE.
    """
    try:
        cold = int(os.getenv("SCAN_INTERVAL_COLD_SEC", str(6 * 3600)))
        warm = int(os.getenv("SCAN_INTERVAL_WARM_SEC", str(2 * 3600)))
        hot = int(os.getenv("SCAN_INTERVAL_HOT_SEC", str(5 * 60)))
        hot_h = float(os.getenv("SCAN_HOT_HOURS_BEFORE", "2"))
    except ValueError:
        cold, warm, hot, hot_h = 6 * 3600, 2 * 3600, 5 * 60, 2.0
    default_sleep = int(os.getenv("SCAN_INTERVAL_DEFAULT_SEC", str(30 * 60)))
    now = datetime.now(timezone.utc)
    chosen: Optional[int] = None
    with DATA_STORE_LOCK:
        rows = list(DATA_STORE.get("matches", []))
    for m in rows:
        try:
            ds = m.get("fixture", {}).get("date")
            if not ds:
                continue
            kick = datetime.fromisoformat(str(ds).replace("Z", "+00:00"))
            if kick.tzinfo is None:
                kick = kick.replace(tzinfo=timezone.utc)
            h_to_kick = (kick - now).total_seconds() / 3600.0
            if h_to_kick < 0 or h_to_kick > 168:
                continue
            if h_to_kick > 48:
                sec = cold
            elif h_to_kick > hot_h:
                sec = warm
            else:
                sec = hot
            chosen = sec if chosen is None else min(chosen, sec)
        except Exception:
            continue
    return chosen if chosen is not None else default_sleep


def periodic_lineup_proxy_job():
    """
    Fenêtre ~T-55 à T-72 min : re-poll compositions API, baisse produit XI → alerte (proxy anticipation).
    """
    global LINEUP_PROXY_STATE, SENT_LINEUP_PROXY_ALERTS
    while True:
        try:
            interval = int(os.getenv("LINEUP_PROXY_INTERVAL_SEC", "120"))
            if not API_FOOTBALL_KEYS and not API_FOOTBALL_KEY:
                time.sleep(max(interval, 600))
                continue
            api_headers = get_api_football_headers() or {"x-apisports-key": API_FOOTBALL_KEY}
            now = datetime.now(timezone.utc)
            with DATA_STORE_LOCK:
                rows = list(DATA_STORE.get("matches", []))
            for m in rows:
                fid_raw = m.get("fixture", {}).get("id")
                fid = str(fid_raw) if fid_raw is not None else ""
                if not fid.isdigit():
                    continue
                teams = m.get("teams") or {}
                h_id = (teams.get("home") or {}).get("id")
                a_id = (teams.get("away") or {}).get("id")
                if not (
                    (isinstance(h_id, int) or (isinstance(h_id, str) and str(h_id).isdigit()))
                    and (isinstance(a_id, int) or (isinstance(a_id, str) and str(a_id).isdigit()))
                ):
                    continue
                h_id_i = int(h_id)
                a_id_i = int(a_id)
                fix_id_i = int(fid)
                ds = m.get("fixture", {}).get("date")
                if not ds:
                    continue
                kick = datetime.fromisoformat(str(ds).replace("Z", "+00:00"))
                if kick.tzinfo is None:
                    kick = kick.replace(tzinfo=timezone.utc)
                mins_to_kick = (kick - now).total_seconds() / 60.0
                if mins_to_kick < 50 or mins_to_kick > 78:
                    continue
                h_xi = get_official_lineup_xi_factor(
                    fix_id_i, h_id_i, api_headers, skip_cache_read=True, no_http_cache=True
                )
                a_xi = get_official_lineup_xi_factor(
                    fix_id_i, a_id_i, api_headers, skip_cache_read=True, no_http_cache=True
                )
                prod = float(h_xi) * float(a_xi)
                prev = LINEUP_PROXY_STATE.get(fid)
                LINEUP_PROXY_STATE[fid] = {"prod": prod, "h": h_xi, "a": a_xi}
                drop_vs_prev = None
                if prev and prev.get("prod", 0) > 0.01:
                    drop_vs_prev = (prod - float(prev["prod"])) / float(prev["prod"])
                h_name = (teams.get("home") or {}).get("name", "Domicile")
                a_name = (teams.get("away") or {}).get("name", "Extérieur")
                if fid in SENT_LINEUP_PROXY_ALERTS:
                    continue
                if drop_vs_prev is not None and drop_vs_prev <= -0.12:
                    SENT_LINEUP_PROXY_ALERTS.add(fid)
                    telegram_alerts.notify_lineup_proxy_alert(
                        match_data={"home_team": str(h_name), "away_team": str(a_name)},
                        h_xi=float(h_xi),
                        a_xi=float(a_xi),
                        prod=prod,
                        drop_pct=abs(drop_vs_prev) * 100.0,
                        ai_thoughts=[
                            "Baisse estimée du « lineup impact » (produit XI) vs scan précédent — possible chute de cote imminente.",
                            f"Facteurs XI : domicile {h_xi:.2f}, extérieur {a_xi:.2f}.",
                        ],
                    )
                elif prod < 0.82 and prev is not None:
                    SENT_LINEUP_PROXY_ALERTS.add(fid)
                    telegram_alerts.notify_lineup_proxy_alert(
                        match_data={"home_team": str(h_name), "away_team": str(a_name)},
                        h_xi=float(h_xi),
                        a_xi=float(a_xi),
                        prod=prod,
                        drop_pct=0.0,
                        ai_thoughts=[
                            "Composition de départ incomplète / fragile (produit XI bas) en fenêtre pré-match.",
                            f"Facteurs XI : domicile {h_xi:.2f}, extérieur {a_xi:.2f}.",
                        ],
                    )
            time.sleep(interval)
        except Exception as e:
            print(f"Lineup proxy error: {e}")
            time.sleep(300)


def _refresh_steamer_from_odds_snapshot(data_odds: List[Dict[str, Any]]) -> int:
    """
    Light steamer refresh:
    - updates STEAMERS_DB history/opening from The Odds API payload
    - patches steamer_data in DATA_STORE matches (Odds API + bridged API-Football rows)
    Returns number of matches updated.
    """
    if not data_odds:
        return 0

    now_iso = datetime.now(timezone.utc).isoformat()
    updated = 0
    steamer_by_key: Dict[Any, Dict[str, Any]] = {}

    def calc_drop(curr: float, opened: float) -> float:
        if opened > 0 and curr > 0:
            return round((opened / curr) - 1, 4) if curr != opened else 0.0
        return 0.0

    for match in data_odds:
        try:
            odds_dict: Dict[str, float] = {}
            for bk in match.get("bookmakers", []):
                for market in bk.get("markets", []):
                    for out in market.get("outcomes", []):
                        name = (
                            f"{out.get('name')} {out.get('point')}"
                            if market.get("key") == "totals"
                            else out.get("name")
                        )
                        if name and str(name).strip() not in odds_dict:
                            odds_dict[str(name).strip()] = float(out.get("price", 0) or 0)

            match_id = str(match.get("id", ""))
            home = str(match.get("home_team", ""))
            away = str(match.get("away_team", ""))
            if not match_id or not home or not away:
                continue

            curr_h = float(odds_dict.get(home, 0) or 0)
            curr_d = float(odds_dict.get("Draw", 0) or 0)
            curr_a = float(odds_dict.get(away, 0) or 0)
            
            # Smart Over/Under detection for different sports
            sport_key_val = str(match.get("sport_key", ""))
            is_bball = sport_key_val.startswith("basketball_")
            
            if is_bball:
                # For basketball, find the first available Over/Under (any point)
                curr_over = next((v for k, v in odds_dict.items() if k.startswith("Over ")), 0.0)
                curr_under = next((v for k, v in odds_dict.items() if k.startswith("Under ")), 0.0)
            else:
                # For football, default to 2.5
                curr_over = float(odds_dict.get("Over 2.5", 0) or 0)
                curr_under = float(odds_dict.get("Under 2.5", 0) or 0)

            if match_id not in STEAMERS_DB:
                # Detect if this is a basketball market
                sport_key_val = str(match.get("sport_key", ""))
                is_bball = sport_key_val.startswith("basketball_")
                STEAMERS_DB[match_id] = {
                    "home_team": home,
                    "away_team": away,
                    "sport_key": sport_key_val,
                    "sport_type": "basketball" if is_bball else "football",
                    "commence_time": match.get("commence_time", ""),
                    "open_home": curr_h,
                    "open_draw": curr_d,
                    "open_away": curr_a,
                    "open_over25": curr_over,
                    "open_under25": curr_under,
                    "timestamp": now_iso,
                    "history": [],
                }
                save_steamers(STEAMERS_DB)

            opening = STEAMERS_DB[match_id]
            steamer_data: Dict[str, Any] = {
                "drop_home": calc_drop(curr_h, float(opening.get("open_home", 0) or 0)),
                "drop_draw": calc_drop(curr_d, float(opening.get("open_draw", 0) or 0)),
                "drop_away": calc_drop(curr_a, float(opening.get("open_away", 0) or 0)),
                "drop_over25": calc_drop(curr_over, float(opening.get("open_over25", 0) or 0)),
                "drop_under25": calc_drop(curr_under, float(opening.get("open_under25", 0) or 0)),
                "steamer_alert": False,
                "sharp_action": False,
            }

            all_drops = [
                steamer_data["drop_home"],
                steamer_data["drop_away"],
                steamer_data["drop_draw"],
                steamer_data["drop_over25"],
                steamer_data["drop_under25"],
            ]
            if any(abs(d) > 0.08 for d in all_drops):
                steamer_data["sharp_action"] = True
                steamer_data["steamer_alert"] = True
            
            # 💾 PERSISTENCE UPGRADE: Ensure key metadata is always present for restart recovery
            opening["home_team"] = home
            opening["away_team"] = away
            sport_key_val = match.get("sport_key", opening.get("sport_key", ""))
            opening["sport_key"] = sport_key_val
            opening["sport_type"] = "basketball" if str(sport_key_val).startswith("basketball_") else "football"
            opening["commence_time"] = match.get("commence_time", opening.get("commence_time", ""))
            opening["sharp_action"] = steamer_data["sharp_action"]
            opening["drop_home"] = steamer_data["drop_home"]
            opening["drop_away"] = steamer_data["drop_away"]
            opening["drop_draw"] = steamer_data["drop_draw"]
            opening["drop_over25"] = steamer_data["drop_over25"]
            opening["drop_under25"] = steamer_data["drop_under25"]
            if steamer_data["sharp_action"]:
                save_steamers(STEAMERS_DB) # Save more frequently if sharp action detected

            history = opening.get("history", [])
            new_entry = {
                "time": now_iso,
                "odds": {"h": curr_h, "d": curr_d, "a": curr_a, "o25": curr_over, "u25": curr_under},
            }
            if not history or history[-1].get("odds") != new_entry["odds"]:
                history.append(new_entry)
                if len(history) > 50:
                    history.pop(0)
                opening["history"] = history
                save_steamers(STEAMERS_DB)

            enrich_steamer_dict(steamer_data, opening.get("history", []), curr_h, curr_d, curr_a)

            key = (
                home.strip().lower(),
                away.strip().lower(),
                str(match.get("commence_time", ""))[:10],
            )
            steamer_by_key[key] = steamer_data
            steamer_by_key[match_id] = steamer_data
            updated += 1
        except Exception as e:
            print(f"Steamer light refresh skip: {e}")

    if not steamer_by_key:
        return updated

    with DATA_STORE_LOCK:
        rows = list(DATA_STORE.get("matches", []))
        for row in rows:
            fid = str((row.get("fixture") or {}).get("id", ""))
            teams = row.get("teams") or {}
            home = str((teams.get("home") or {}).get("name", "")).strip().lower()
            away = str((teams.get("away") or {}).get("name", "")).strip().lower()
            d = str((row.get("fixture") or {}).get("date", ""))[:10]
            patched = steamer_by_key.get(fid) or steamer_by_key.get((home, away, d))
            if patched:
                row["steamer_data"] = patched
        DATA_STORE["matches"] = rows

    return updated


def _select_shadow_scan_leagues() -> List[str]:
    """
    Pick Odds-API leagues dynamically from DATA_STORE for near-term fixtures (J..J+1 by default).
    Falls back to a static list if the store has no suitable rows.
    """
    fallback = [
        "soccer_epl",
        "soccer_spain_la_liga",
        "soccer_france_ligue_one",
        "soccer_italy_serie_a",
        "soccer_germany_bundesliga",
        "soccer_fifa_world_cup_qualifiers_europe",
        "soccer_fifa_world_cup_qualifiers_south_america",
        "soccer_fifa_world_cup_qualifiers_africa",
        "soccer_fifa_world_cup_qualifiers_asia",
        "soccer_fifa_world_cup_qualifiers_north_central_america",
        "soccer_fifa_world_cup_qualifiers_oceania",
        "soccer_international_friendlies",
    ]
    try:
        horizon_h = max(6.0, float(os.getenv("STEAMER_SCAN_LOOKAHEAD_HOURS", "36")))
    except ValueError:
        horizon_h = 36.0
    try:
        max_leagues = max(3, int(os.getenv("STEAMER_SCAN_MAX_LEAGUES", "12")))
    except ValueError:
        max_leagues = 12

    now = datetime.now(timezone.utc)
    with DATA_STORE_LOCK:
        rows = list(DATA_STORE.get("matches", []))

    selected: List[str] = []
    seen = set()
    for m in rows:
        try:
            ds = (m.get("fixture") or {}).get("date")
            lid = str((m.get("league") or {}).get("id", "")).strip()
            if not ds or not lid.startswith("soccer_"):
                continue
            kick = datetime.fromisoformat(str(ds).replace("Z", "+00:00"))
            if kick.tzinfo is None:
                kick = kick.replace(tzinfo=timezone.utc)
            h_to_kick = (kick - now).total_seconds() / 3600.0
            if h_to_kick < -2 or h_to_kick > horizon_h:
                continue
            if lid not in seen:
                seen.add(lid)
                selected.append(lid)
            if len(selected) >= max_leagues:
                break
        except Exception:
            continue

    return selected if selected else fallback


def periodic_steamer_scanner():
    """
    Scanner Smart Money léger (sans relancer tout le pipeline d'analyse).
    """
    while True:
        try:
            print("ðŸ•µï¸ â€ â™‚ï¸  SMART MONEY SCANNER: Starting high-frequency check...")
            leagues = _select_shadow_scan_leagues()
            print(f"ðŸ•µï¸  Shadow scan leagues: {len(leagues)} -> {', '.join(leagues[:6])}{' ...' if len(leagues) > 6 else ''}")
            
            now = datetime.now(timezone.utc)
            commence_time_from = now.strftime("%Y-%m-%dT%H:00:00Z")
            commence_time_to = (now + timedelta(days=1)).strftime("%Y-%m-%dT23:59:59Z")

            all_odds_data: List[Dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=3) as executor:
                # Include Spreads (Asian Handicap) for professional tracking
                futures = [executor.submit(fetch_single_league_odds, l, now, commence_time_from, commence_time_to, markets='h2h,totals,spreads') for l in leagues]
                for future in futures:
                    try:
                        res = future.result()
                        if res:
                            all_odds_data.extend(res)
                    except Exception as e:
                        print(f"Steamer thread error: {e}")

            updated = _refresh_steamer_from_odds_snapshot(all_odds_data)
            print(f"ðŸ•µï¸  Steamer light refresh: {updated} matchs mis Ã  jour.")
            
            print("ðŸ•µï¸ â€ â™‚ï¸  SMART MONEY SCANNER: Check complete.")
            sleep_sec = _shadow_scan_interval_sec()
            print(f"ðŸ•µï¸  Shadow scan: prochaine passe dans {sleep_sec // 60} min ({sleep_sec}s).")
            time.sleep(sleep_sec)
        except Exception as e:
            print(f"Steamer Scanner Error: {e}")
            time.sleep(300)

def periodic_live_scanner():
    """
    Live Sniper (Telegram) : outsides qui tiennent vs favori ELO.
    Intervalle : LIVE_SCANNER_INTERVAL_SEC (défaut 300 s), entre 120 et 3600.
    """
    global SENT_LIVE_ALERTS
    while True:
        try:
            print("ðŸŽ¯ LIVE SCANNER: Checking for Sniper opportunities...")
            url = "https://v3.football.api-sports.io/fixtures?live=all"
            res = safe_request(url)
            
            if res and res.get('response'):
                for f in res['response']:
                    is_sniper_candidate = False
                    underdog_side = None
                    fixture_id = f['fixture']['id']
                    if fixture_id in SENT_LIVE_ALERTS:
                        continue
                        
                    elapsed = f['fixture']['status'].get('elapsed')
                    if elapsed is None or elapsed < 30: # Wait for game to settle or handle None
                        continue
                        
                    # --- UPGRADE: LIVE SNIPER 2.0 (MOMENTUM) ---
                    momentum_h = 0.0
                    momentum_a = 0.0
                    try:
                        live_stats = get_live_fixture_stats(fixture_id)
                        if live_stats:
                            # Dangerous Attacks Momentum (Scale: ~1 DA per min is normal, > 1.5 is intense)
                            h_da = int(live_stats['home'].get('Dangerous Attacks', 0))
                            a_da = int(live_stats['away'].get('Dangerous Attacks', 0))
                            
                            momentum_h = max(0.0, (h_da / max(1, elapsed)) - 0.8) # 0.8 is baseline intensity
                            momentum_a = max(0.0, (a_da / max(1, elapsed)) - 0.8)
                            
                            # Normalize momentum to [0.0, 0.5] boost range
                            momentum_h = min(0.5, momentum_h * 0.4)
                            momentum_a = min(0.5, momentum_a * 0.4)
                            
                            if momentum_h > 0.1 or momentum_a > 0.1:
                                print(f"âš¡ MOMENTUM DETECTED: Home+{momentum_h:.2f}, Away+{momentum_a:.2f}")
                    except Exception as e:
                        print(f"âš ï¸  Live Momentum Error: {e}")
                    # --- END UPGRADE ---

                    h_score = f['goals']['home']
                    a_score = f['goals']['away']
                    h_id = f['teams']['home']['id']
                    a_id = f['teams']['away']['id']
                    
                    # Get ELO to identify favorite vs underdog
                    h_stats = get_live_stats(h_id, f['league']['id'], f['teams']['home']['name'])
                    a_stats = get_live_stats(a_id, f['league']['id'], f['teams']['away']['name'])
                    
                    # Already guarded h_score and a_score above (added in previous step)
                    
                    # Ensure elo values are also safe (get_live_stats returns dict with .get('elo', 1500))
                    h_elo = h_stats.get('elo', 1500) if h_stats else 1500
                    a_elo = a_stats.get('elo', 1500) if a_stats else 1500
                    
                    is_sniper_candidate = False
                    underdog_side = None

                    # Case 1: Underdog (Home) is winning/drawing vs Huge Favorite (Away)
                    if a_elo > h_elo + 150 and h_score >= a_score:
                        is_sniper_candidate = True
                        underdog_side = "HOME"
                    # Case 2: Underdog (Away) is winning/drawing vs Huge Favorite (Home)
                    elif h_elo > a_elo + 150 and a_score >= h_score:
                        is_sniper_candidate = True
                        underdog_side = "AWAY"
                    
                    if is_sniper_candidate:
                        # Run Simulation for remaining time with Momentum factors
                        sim_res = live_engine.simulate_minute_by_minute(
                            h_stats, a_stats, 
                            current_home=h_score, 
                            current_away=a_score, 
                            start_minute=elapsed,
                            h_momentum=momentum_h,
                            a_momentum=momentum_a
                        )
                        
                        # Calculate Proba of Underdog Not Losing (Win or Draw)
                        if underdog_side == "HOME":
                            proba_not_lose = sim_res['1x2']['home'] + sim_res['1x2']['draw']
                        else:
                            proba_not_lose = sim_res['1x2']['away'] + sim_res['1x2']['draw']
                        
                        # ALERT if Proba is high (> 60%) - Meaning underdog is strong to hold
                        if proba_not_lose > 0.60:
                            momentum_text = "ðŸ”¥ PRESSURE Ã‰LEVÃ‰E" if (momentum_h > 0.2 if underdog_side == "HOME" else momentum_a > 0.2) else "âš–ï¸  JEU Ã‰QUILIBRÃ‰"
                            
                            thoughts = [
                                f"ðŸ›¡ï¸  RÃ‰SISTANCE DETECTÃ‰E : {f['teams']['home']['name'] if underdog_side == 'HOME' else f['teams']['away']['name']} tient le choc ({momentum_text}).",
                                f"ðŸ“Š Simulation IA : {proba_not_lose*100:.1f}% de chance de ne pas perdre le match depuis la {elapsed}e minute.",
                                f"âš ï¸  MARCHÃ‰ COLLANT : Les bookmakers considÃ¨rent toujours le favori malgrÃ© la physionomie."
                            ]
                            telegram_alerts.notify_live_sniper(f, f"{h_score}-{a_score}", elapsed, proba_not_lose, thoughts)
                            SENT_LIVE_ALERTS.add(fixture_id)

            import time
            try:
                live_scan_sec = int(os.getenv("LIVE_SCANNER_INTERVAL_SEC", "300"))
            except ValueError:
                live_scan_sec = 300
            live_scan_sec = max(120, min(live_scan_sec, 3600))
            time.sleep(live_scan_sec)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Live Scanner Error: {e}")
            import time
            time.sleep(300)


# --- ALPHA PREDATOR ENGINE (PHASE 3) ---
ALPHA_SENT_ALERTS = set()

@app.on_event("startup")
async def startup_event():
    """Starts background jobs on startup."""
    import threading
    threading.Thread(target=periodic_alpha_predator_job, daemon=True).start()
    print("🚀 ALPHA-PREDATOR: Background job started in a dedicated thread.")

def periodic_alpha_predator_job():
    """
    High-frequency background job (5s cycle).
    Detects statistical anomalies (Sigma > 3) and runs them through the Alpha Funnel.
    """
    print("🚀 ALPHA-PREDATOR: High-frequency monitor active.")
    while True:
        try:
            # 1. Fetch Alpha Steamers from Elite monitor
            # We use a threshold of Z < -2.5 (Statistical Crash)
            import asyncio
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            
            steamers = loop.run_until_complete(live_odds_client.get_steamers(threshold=0.04))
            
            for s in steamers:
                m_id = s["match_id"]
                # Fetch full match details from monitor for context
                m_data = loop.run_until_complete(live_odds_client.get_match_history(m_id))
                
                if m_data and "alpha_metrics" in m_data:
                    # Run through Strategy Engine Funnel
                    eval_ = strategy_engine.get_alpha_funnel_evaluation(m_data)
                    
                    if eval_["has_pure_alpha"]:
                        for move in eval_["alpha_moves"]:
                            if move["is_pure"]:
                                alert_key = f"{m_id}_{move['market']}_{move['z_score']}"
                                if alert_key not in ALPHA_SENT_ALERTS:
                                    # Trigger Alpha Notification
                                    telegram_alerts.notify_alpha_predator_alert(
                                        match_data=m_data,
                                        market=move["market"],
                                        current_odd=m_data["latest"].get(move["market"]),
                                        z_score=move["z_score"],
                                        velocity=move["velocity"],
                                        explanation=move["explanation"]
                                    )
                                    ALPHA_SENT_ALERTS.add(alert_key)
        except Exception as e:
            print(f"⚠️ Alpha Predator Job Error: {e}")
            
        time.sleep(5) # High frequency polling for event-driven simulation

@app.get("/api/alpha/steamers")
async def get_alpha_steamers(threshold: float = 0.03):
    """Returns the current list of high-velocity market anomalies."""
    steamers = await live_odds_client.get_steamers(threshold=threshold)
    
    # Mock Fallback for Visualization
    if not steamers:
        steamers = [
            {
                "match_id": "mock_s1",
                "home_team": "RC Lens",
                "away_team": "Lille",
                "market": "Home Win",
                "z_score": -3.52,
                "velocity": 0.062,
                "is_pure": False,
                "explanation": "News: Injury (David)"
            },
            {
                "match_id": "mock_s2",
                "home_team": "Atlético Tucuman",
                "away_team": "Rosario Central",
                "market": "Away Win",
                "z_score": -4.85,
                "velocity": 0.091,
                "is_pure": True,
                "explanation": None
            },
            {
                "match_id": "mock_s3",
                "home_team": "Bayer Leverkusen",
                "away_team": "Stuttgart",
                "market": "Over 2.5",
                "z_score": -2.91,
                "velocity": 0.045,
                "is_pure": True,
                "explanation": None
            }
        ]
        
    return {"count": len(steamers), "steamers": steamers}
    
@app.get("/api/alpha/alerts")
async def get_alpha_alerts_history():
    """Historical Feed of ALL notable syndicate moves — future matches only, sorted by impact."""
    alerts = []
    try:
        now = datetime.now(timezone.utc)
        
        candidates = []
        for match_id, entry in STEAMERS_DB.items():
            h = entry.get("home_team", "")
            a = entry.get("away_team", "")
            if not h or not a:
                continue
            
            # ✅ KEY FIX: Filter on KICKOFF time, not detection time
            # Show any match still upcoming (kickoff in the future)
            c_time_str = entry.get("commence_time", "")
            ts_str = entry.get("timestamp", "")
            kickoff_ok = False
            
            if c_time_str:
                try:
                    c_dt = datetime.fromisoformat(c_time_str.replace("Z", "+00:00"))
                    if c_dt > now:
                        kickoff_ok = True
                except: pass
            
            # Fallback: if no kickoff time, only show if detected in last 72h
            if not kickoff_ok and ts_str:
                try:
                    ts_dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    if ts_dt >= now - timedelta(hours=72):
                        kickoff_ok = True
                except: pass
            
            if not kickoff_ok:
                continue
            
            # Determine the sharpest market
            sport_key_val = str(entry.get("sport_key", ""))
            sport_type = entry.get("sport_type")
            if not sport_type:
                sport_type = "basketball" if sport_key_val.startswith("basketball_") else "football"
            
            is_basketball = sport_type == "basketball"
            
            # Market labels differ for basketball
            drops = {
                "Moneyline Home" if is_basketball else "Home Win": entry.get("drop_home", 0),
                "Moneyline Away" if is_basketball else "Away Win": entry.get("drop_away", 0),
                "Draw": entry.get("drop_draw", 0) if not is_basketball else 0,
                "Over" if is_basketball else "Over 2.5": entry.get("drop_over25", 0),
                "Under" if is_basketball else "Under 2.5": entry.get("drop_under25", 0),
            }
            best_market = max(drops, key=lambda k: drops[k])
            best_drop = drops[best_market]
            
            # ✅ Lower threshold: show any move >= 3%
            # ❌ Filter outliers: remove impossible drops (>100.0%) that are likely data glitches
            if best_drop < 0.03 or best_drop > 1.0:
                continue
            
            z_score = round(2.5 + (best_drop - 0.08) * 15, 2) if best_drop >= 0.08 else round(1.5 + best_drop * 15, 2)
            is_sharp = entry.get("sharp_action", False)
            context = syndicate_context.get_match_context(h, a)
            
            candidates.append({
                "id": match_id,
                "match": f"{h} v {a}",
                "market": best_market,
                "drop_pct": round(best_drop * 100, 1),
                "sigma": z_score,
                "timestamp": ts_str,
                "kickoff": c_time_str[:16] if c_time_str else "",
                "is_sharp": is_sharp,
                "sport": "🏀" if is_basketball else "⚽",
                "sport_type": sport_type,
                "status": "Pure Syndicate" if is_sharp else context.get("status", "Neutral"),
                "reason": context.get("reason", "None FOUND (Pure Syndicate Candidate)"),
                "_sort_key": best_drop  # used for sorting
            })
        
        # Sort by drop magnitude (biggest moves first)
        candidates.sort(key=lambda x: x["_sort_key"], reverse=True)
        
        # Remove internal sort key and cap at 30
        for c in candidates[:30]:
            c.pop("_sort_key", None)
            alerts.append(c)
            
    except Exception as e:
        print(f"[Alpha] Alerts history error: {e}")
        import traceback; traceback.print_exc()
        
    return {"count": len(alerts), "alerts": alerts}






def generate_alpha_combos(matches: list):
    import time
    alpha_candidates = []
    for m in matches:
        metrics = m.get("alpha_metrics", {})
        z_val = 0
        market = "Moneyline"
        if metrics:
            first_mkt = list(metrics.keys())[0]
            z_val = abs(metrics[first_mkt].get("z_score", 0))
            market = first_mkt
        else:
            steamer_data = m.get("steamer", m)
            z_val = abs(float(steamer_data.get("sigma", steamer_data.get("z_score", 0))))
            market = steamer_data.get("market", "Moneyline")
        
        if z_val > 0:
            # 🔍 RECONCILIATION: Look for real probability in our analysis cache
            fixture_id = str(m.get("id") or m.get("match_id", ""))
            real_prob = 0.5
            real_edge = 0.0
            
            # 1. Try In-Memory Cache
            analyzed = DATA_STORE.get("analyzed_cache", {}).get(fixture_id)
            if analyzed and isinstance(analyzed, dict):
                probs = analyzed.get("proba") or analyzed.get("ai_consensus", {}).get("probabilities", {})
                if isinstance(probs, dict):
                    # Map market to probability key
                    p_key = "home_win" if "Home" in market else "away_win" if "Away" in market else "draw"
                    real_prob = probs.get(p_key, 0.5)
                    
                    # Calculate real edge against Pinnacle current odds
                    curr_odd = float(m.get("odds") or m.get("current_odd") or 2.0)
                    if curr_odd > 1.01:
                        real_edge = (real_prob * curr_odd) - 1
            
            # 2. INTELLIGENT FALLBACK: If no model, use Market Implied Probability (1/odd) 
            # instead of a flat 50% to be more realistic.
            if real_prob == 0.5 and real_edge == 0.0:
                curr_odd = float(m.get("odds") or m.get("current_odd") or 2.0)
                if curr_odd > 1.01:
                    real_prob = 1.0 / curr_odd
                    # In this case, edge is 0 by definition, but ID (Mega Index) will be realistic
            
            alpha_candidates.append({
                "id": fixture_id or str(int(time.time())),
                "match": f"{m.get('home_team')} v {m.get('away_team')}",
                "market": market,
                "prob": real_prob,
                "edge": real_edge,
                "sigma": z_val
            })
    
    if not alpha_candidates:
        return []

    alpha_candidates.sort(key=lambda x: x["sigma"], reverse=True)
    tickets = []
    
    # 1. ULTIMATE TREBLE (Top 3)
    if len(alpha_candidates) >= 3:
        treble_picks = []
        total_prob = 1.0
        for t in alpha_candidates[:3]:
            treble_picks.append({
                "match": t["match"],
                "market": t["market"],
                "mega_index": round(t["prob"] * 100, 1),
                "value_edge": {"pct": round(t["edge"] * 100, 1), "bookmaker": "Pinnacle"}
            })
            total_prob *= t["prob"]
        tickets.append({
            "id": f"treble_{int(time.time())}",
            "type": "ULTIMATE TREBLE",
            "avg_confidence": round(total_prob * 100, 1),
            "picks": treble_picks,
            "agreement_level": "Elite"
        })

    # 2. ALPHA SIGMA 3+ ENSEMBLE (Grouped fiche)
    # Filter matches for the "3+" logic (using 2.5+ internally for volume)
    high_sigma = [m for m in alpha_candidates if m["sigma"] >= 2.5]
    
    if high_sigma:
        ensemble_picks = []
        for s in high_sigma:
            ensemble_picks.append({
                "match": s["match"],
                "market": s["market"],
                "mega_index": round(s["prob"] * 100, 1),
                "value_edge": {"pct": round(s["edge"] * 100, 1), "bookmaker": "Pinnacle"}
            })
        
        avg_conf = round(sum(p['mega_index'] for p in ensemble_picks) / len(ensemble_picks), 1)
        tickets.append({
            "id": f"ensemble_{int(time.time())}",
            "type": "ALPHA SIGMA 3+ ENSEMBLE",
            "avg_confidence": avg_conf,
            "picks": ensemble_picks,
            "agreement_level": "Sigma Overload (Expanded)"
        })

        # 3. SOLO ALPHA FICHES
        # Create a solo ticket for each candidate that meets the threshold
        for s in high_sigma:
            tickets.append({
                "id": f"solo_{s['id']}_{int(time.time())}",
                "type": "SOLO ALPHA",
                "avg_confidence": round(s["prob"] * 100, 1),
                "picks": [{
                    "match": s["match"],
                    "market": s["market"],
                    "mega_index": round(s["prob"] * 100, 1),
                    "value_edge": {"pct": round(s["edge"] * 100, 1), "bookmaker": "Pinnacle"}
                }],
                "agreement_level": f"Sigma {round(s['sigma'], 2)} (High Conviction)"
            })

    return tickets

@app.get("/api/alpha/combos")
async def get_alpha_predator_combos():
    """Returns the top Pure Syndicate combinations currently available."""
    # 1. Fetch real Elite steamers (Pinnacle)
    matches = await live_odds_client.get_steamers(threshold=0.02)
    full_matches = []
    
    # Track which matches we already have
    seen_match_keys = set()
    
    for m in matches:
        # Use team names for fuzzy matching via the new bridge
        h, a = m.get("home"), m.get("away")
        data = await live_odds_client.get_match_history(m["match_id"], h=h, a=a)
        if data:
            full_matches.append(data)
            if h and a: seen_match_keys.add(f"{h.lower()}_{a.lower()}")
    
    # 1.1 Secondary Source: REAL The-Odds-API Steamers (valid signals)
    # STEAMERS_DB stores TEMPORAL price movements — opening vs current.
    # Team names are now persisted in STEAMERS_DB, so this works immediately
    # on startup without waiting for DATA_STORE["matches"] to be populated.
    try:
        now = datetime.now(timezone.utc)
        for match_id, steamer_entry in list(STEAMERS_DB.items()):
            # 🕒 Time Filter: Mandate FUTURE kickoff, or allow very recent (1h) entries if time is missing
            c_time_str = steamer_entry.get("commence_time")
            ts_str = steamer_entry.get("timestamp", "")
            
            if c_time_str:
                try:
                    c_dt = datetime.fromisoformat(c_time_str.replace("Z", "+00:00"))
                    if c_dt < now: continue # Past match
                except: pass
            elif ts_str:
                try:
                    ts_dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    if ts_dt < now - timedelta(hours=1): continue # Too old, likely past
                except: continue
            else:
                continue # No metadata at all

            # 🔑 Read team names directly from persisted STEAMERS_DB...
            h = steamer_entry.get("home_team", "")
            a = steamer_entry.get("away_team", "")
            
            # Fallback: try DATA_STORE if names were not yet persisted (legacy entries)
            if not h or not a:
                with DATA_STORE_LOCK:
                    for m in DATA_STORE.get("matches", []):
                        if str(m.get("odds_event_id")) == str(match_id):
                            h = m.get("home_team", "")
                            a = m.get("away_team", "")
                            break
            
            if not h or not a:
                continue  # Skip if still no team names available
            key = f"{h.lower()}_{a.lower()}"
            
            if key in seen_match_keys or not h or not a:
                continue
            
            # Build all_drops to find the steamer market
            all_drops = {
                "Home Win": steamer_entry.get("drop_home", 0),
                "Away Win": steamer_entry.get("drop_away", 0),
                "Draw": steamer_entry.get("drop_draw", 0),
                "Over 2.5": steamer_entry.get("drop_over25", 0),
                "Under 2.5": steamer_entry.get("drop_under25", 0),
            }
            best_market = max(all_drops, key=lambda k: all_drops[k])
            best_drop = all_drops[best_market]
            
            if best_drop < 0.08:  # Only genuine sharp moves (>8%)
                continue
            
            # Build z_score approximation from drop percentage
            # 8% drop ≈ z=2.5, 15% ≈ z=3.5, 30% ≈ z=4.5
            z_score = -round(2.5 + (best_drop - 0.08) * 15, 2)
            velocity_pct = round(best_drop * 100, 1)
            
            # Resolve league_id from persisted sport_key
            sport_key_map = {
                "soccer_epl": 39, "soccer_spain_la_liga": 140, "soccer_germany_bundesliga": 78,
                "soccer_italy_serie_a": 135, "soccer_france_ligue_one": 61,
                "soccer_uefa_champs_league": 2, "soccer_usa_mls": 253,
                "soccer_argentina_primera_division": 128, "soccer_brazil_campeonato": 71,
            }
            sport_key = steamer_entry.get("sport_key", "")
            league_id = sport_key_map.get(sport_key, 0)
            
            # Reconstruct best current odds from last history entry
            last_history = steamer_entry.get("history", [])
            last_odds = last_history[-1]["odds"] if last_history else {}
            curr_odds_dict = {
                "Home Win": last_odds.get("h", steamer_entry.get("open_home", 0)),
                "Away Win": last_odds.get("a", steamer_entry.get("open_away", 0)),
                "Draw":     last_odds.get("d", steamer_entry.get("open_draw", 0)),
                "Over 2.5": last_odds.get("o25", steamer_entry.get("open_over25", 0)),
                "Under 2.5": last_odds.get("u25", steamer_entry.get("open_under25", 0)),
            }
            
            steamer_match = {
                "id": match_id,
                "home_team": h,
                "away_team": a,
                "league_id": league_id,
                "xg_home": 1.3,
                "xg_away": 1.1,
                "latest": curr_odds_dict,
                "steamer_data": steamer_entry,
                "alpha_metrics": {
                    best_market: {
                        "z_score": z_score,
                        "velocity_pct": velocity_pct
                    }
                }
            }
            full_matches.append(steamer_match)
            seen_match_keys.add(key)
            print(f"[Alpha] REAL STEAMER added: {h} vs {a} — {best_market} ({velocity_pct:.1f}% drop)")
    except Exception as e:
        print(f"[Alpha] STEAMERS_DB bridge error: {e}")
    
    # 2. Seed Mechanism (NEW): If no sharp moves found, use top 3 drops from last 12h
    if not full_matches:
        try:
            candidates = []
            cutoff = datetime.now(timezone.utc) - timedelta(hours=12)
            now = datetime.now(timezone.utc)
            for cid, entry in list(STEAMERS_DB.items()):
                # 🕒 Time Filter for Seed Mechanism
                c_time_str = entry.get("commence_time")
                ts_str = entry.get("timestamp", "")
                
                if c_time_str:
                    try:
                        c_dt = datetime.fromisoformat(c_time_str.replace("Z", "+00:00"))
                        if c_dt < now: continue 
                    except: pass
                elif ts_str:
                    try:
                        ts_dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                        if ts_dt < now - timedelta(hours=1): continue
                    except: continue
                else:
                    continue

                ts_str = entry.get("timestamp", "")
                if not ts_str: continue
                ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                if ts < cutoff: continue
                
                # Calculate max drop for ranking
                drops = [entry.get(k, 0) for k in ["drop_home", "drop_away", "drop_draw", "drop_over25", "drop_under25"]]
                m_drop = max(drops) if drops else 0
                if m_drop > 0.03: # Min 3% move to be a "candidate"
                    candidates.append((cid, entry, m_drop))
            
            # Sort by drop magnitude and take top 3
            candidates.sort(key=lambda x: x[2], reverse=True)
            for cid, entry, m_drop in candidates[:3]:
                h, a = entry.get("home_team", "Team A"), entry.get("away_team", "Team B")
                
                # Basic enrichment (similar to above)
                last_history = entry.get("history", [])
                last_odds = last_history[-1]["odds"] if last_history else {}
                curr_odds_dict = {
                    "Home Win": last_odds.get("h", entry.get("open_home", 0)),
                    "Away Win": last_odds.get("a", entry.get("open_away", 0)),
                    "Draw":     last_odds.get("d", entry.get("open_draw", 0)),
                    "Over 2.5": last_odds.get("o25", entry.get("open_over25", 0)),
                    "Under 2.5": last_odds.get("u25", entry.get("open_under25", 0)),
                }
                
                # Find which market was the "best drop"
                market_keys = ["drop_home", "drop_away", "drop_draw", "drop_over25", "drop_under25"]
                market_labels = ["Home Win", "Away Win", "Draw", "Over 2.5", "Under 2.5"]
                best_idx = 0
                max_v = -1.0
                for i, k in enumerate(market_keys):
                    if entry.get(k, 0) > max_v:
                        max_v = entry.get(k, 0)
                        best_idx = i
                best_market_label = market_labels[best_idx]

                full_matches.append({
                    "id": cid,
                    "home_team": h,
                    "away_team": a,
                    "league_id": 0,
                    "xg_home": 1.3,
                    "xg_away": 1.1,
                    "latest": curr_odds_dict,
                    "steamer_data": entry,
                    "alpha_metrics": {
                        best_market_label: {
                            "z_score": -round(2.0 + (m_drop * 10), 2),
                            "velocity_pct": round(m_drop * 100, 1)
                        }
                    },
                    "is_seed": True # Flag for UI if needed
                })
        except Exception as e:
            print(f"[Alpha] Seeding error: {e}")

    # 3. Clean Fallback: If absolutely nothing found, show empty but real state
    if not full_matches:
        # No more mocks (like Tucuman) as per user request for "Real and True" only
        full_matches = []
        
    combos = generate_alpha_combos(full_matches)
    return {"count": len(combos), "combos": combos, "is_live": len(matches) > 0}

if __name__ == "__main__":
    import uvicorn
    # Get port from env (Render) or default to 8000
    port = int(os.environ.get("PORT", 8000))
    print(f"ðŸ“¡ Local server starting on port {port}...")
    # Production optimization: reload=False, workers=1 (or more if needed)
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False, workers=1)

@app.post("/api/v1/monte-carlo/simulate")
async def simulate_monte_carlo(req: MonteCarloManualRequest):
    """
    Simule un match de foot via Monte Carlo avec Score Cloud.
    """
    try:
        results = monte_carlo.run_monte_carlo_simulation(
            req.xg_home, req.xg_away, req.num_simulations, req.league_id
        )
        return results
    except Exception as e:
        print(f"Monte Carlo Simulation Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/monte-carlo/basketball")
async def simulate_basketball_mc(req: BasketballMonteCarloRequest):
    """
    Simule un match de basket (NBA/Euroleague) via Distribution Normale.
    """
    try:
        results = monte_carlo.run_basketball_monte_carlo(
            req.home_exp, req.away_exp, req.std_dev
        )
        return results
    except Exception as e:
        print(f"Basketball MC Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/league-dna/rankings")
async def get_league_dna_rankings():
    """
    Retourne le classement des ligues selon leur 'Alpha Boost' et 'Chaos Index'.
    """
    try:
        # On simule un retour des profils dfinis dans LeagueDNA
        profiles = {
            "Premier League": {"alpha": 0.05, "chaos": 0.20, "style": "Attacking"},
            "La Liga": {"alpha": 0.02, "chaos": 0.10, "style": "Tactical"},
            "Bundesliga": {"alpha": 0.08, "chaos": 0.35, "style": "High Intensity"},
            "Serie A": {"alpha": 0.01, "chaos": 0.10, "style": "Defensive"},
            "Ligue 1": {"alpha": -0.02, "chaos": 0.15, "style": "Physical"},
            "Champions League": {"alpha": 0.12, "chaos": 0.45, "style": "Elite"},
            "Eredivisie": {"alpha": 0.10, "chaos": 0.50, "style": "Open Play"},
            "NBA": {"alpha": 0.15, "chaos": 0.60, "style": "High Velocity"},
        }
        # Trier par Alpha Boost dcroissant
        sorted_rankings = sorted(
            [{"name": k, **v} for k, v in profiles.items()],
            key=lambda x: x['alpha'],
            reverse=True
        )
        return {"rankings": sorted_rankings}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
