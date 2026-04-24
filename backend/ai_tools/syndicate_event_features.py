"""
Couche « événements » (Opta / Wyscout / StatsBomb…) pour enrichir l’analyse Syndicate.

- Ne produit pas de probabilité 1X2 magique : des scores 0–1 calibrables et un indice de pression.
- Attend un DataFrame d’événements + des identifiants d’équipe cohérents avec les colonnes.

Colonnes supportées (souples) :
  team_id, opponent_id, type, minute,
  xt (optionnel), is_line_break (bool optionnel),
  seconds_to_final_third (récup → tiers offensif),
  zone ou (x, y) + (end_x, end_y) pour PitchMapper.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    import pandas as pd
except ImportError:
    pd = None  # type: ignore


def _require_pandas():
    if pd is None:
        raise ImportError("pandas requis pour syndicate_event_features")


def devig_implied_probs(odds_home: float, odds_draw: float, odds_away: float) -> Tuple[float, float, float]:
    """Probabilités implicites dé-vigorées (normalisation simple)."""
    ih, id_, ia = 1.0 / max(odds_home, 1e-9), 1.0 / max(odds_draw, 1e-9), 1.0 / max(odds_away, 1e-9)
    s = ih + id_ + ia
    if s <= 0:
        return 1 / 3, 1 / 3, 1 / 3
    return ih / s, id_ / s, ia / s


class PitchMapper:
    """Grille 0–100 x 0–100 : tiers + couloirs + zone 14."""

    def __init__(self, length: float = 100.0, width: float = 100.0):
        self.length = length
        self.width = width

    def get_zone_name(self, x: float, y: float) -> str:
        x = float(np.clip(x, 0, self.length))
        y = float(np.clip(y, 0, self.width))

        if (66.6 <= x <= 80.0) and (40.0 <= y <= 60.0):
            return "Zone14"

        if x < 33.3:
            tier = "Defensive"
        elif x < 66.6:
            tier = "Middle"
        else:
            tier = "FinalThird"

        if y < 20:
            lane = "LeftWing"
        elif y < 40:
            lane = "LeftHalfSpace"
        elif y < 60:
            lane = "Center"
        elif y < 80:
            lane = "RightHalfSpace"
        else:
            lane = "RightWing"

        return f"{tier}_{lane}"

    def process_dataframe(self, df: "pd.DataFrame") -> "pd.DataFrame":
        _require_pandas()
        out = df.copy()
        if "x" not in out.columns or "y" not in out.columns:
            return out
        out["start_zone"] = out.apply(lambda r: self.get_zone_name(float(r["x"]), float(r["y"])), axis=1)
        if "end_x" in out.columns and "end_y" in out.columns:
            out["end_zone"] = out.apply(
                lambda r: self.get_zone_name(float(r["end_x"]), float(r["end_y"])), axis=1
            )
            out["is_central_breach"] = out["start_zone"].str.contains("Middle", na=False) & (
                out["end_zone"] == "Zone14"
            )
        return out


@dataclass
class SyndicateEventEngine:
    """
    Moteur de scores sur un match (un seul DataFrame d’événements, plusieurs équipes).
    """

    data: "pd.DataFrame"

    def __post_init__(self):
        _require_pandas()
        if not isinstance(self.data, pd.DataFrame):
            raise TypeError("data doit être un pandas.DataFrame")

    def _rows_team(self, team_id: Any) -> "pd.DataFrame":
        return self.data[self.data["team_id"] == team_id]

    def sequence_engine(self, team_id: Any) -> Dict[str, float]:
        """
        Capacité à déformer le bloc (xT + line breaks), normalisé ~ [0, 1].
        """
        seq = self._rows_team(team_id)
        n = max(1, len(seq))
        if "xt" in seq.columns:
            xt_gain = float(seq["xt"].fillna(0).sum())
            xt_part = xt_gain / (n * max(float(seq["xt"].abs().max() or 1.0), 1e-6))
        else:
            xt_part = 0.0

        if "is_line_break" in seq.columns:
            lb = float((seq["is_line_break"] == True).sum())  # noqa: E712
        elif "is_central_breach" in seq.columns:
            lb = float((seq["is_central_breach"] == True).sum())
        else:
            lb = 0.0
        lb_part = lb / n

        raw = 0.6 * np.tanh(xt_part) + 0.4 * min(1.0, lb_part * 3.0)
        return {"sequence_raw": float(raw), "n_events": float(n), "xt_part": float(xt_part), "line_break_rate": float(lb / n)}

    def chaos_index(self, team_id: Any) -> Dict[str, float]:
        """
        Transitions rapides après récup : score élevé si entrée tiers adverse plus rapide.
        """
        if "type" not in self.data.columns:
            return {"chaos_raw": 0.5, "note": "missing_type_column"}
        rec = self.data[(self.data["team_id"] == team_id) & (self.data["type"] == "recovery")]
        if len(rec) == 0 or "seconds_to_final_third" not in rec.columns:
            return {"chaos_raw": 0.5, "note": "no_recovery_or_no_seconds_column"}
        ts = rec["seconds_to_final_third"].replace([np.inf, -np.inf], np.nan).dropna()
        if len(ts) == 0:
            return {"chaos_raw": 0.5, "note": "empty_transition_times"}
        transition_speed = float(ts.mean())
        # Rapide = faible nombre de secondes → chaos_raw élevé
        chaos_raw = float(1.0 / (1.0 + transition_speed / 12.0))
        return {"chaos_raw": chaos_raw, "mean_seconds_to_final_third": transition_speed, "n_recoveries": float(len(ts))}

    def fragility_map(self, defending_team_id: Any) -> Dict[str, float]:
        """
        Stress défensif : passes adverses pénétrantes / fin de match.
        `defending_team_id` = équipe qui défend (subit les attaques).
        """
        if "opponent_id" not in self.data.columns or "type" not in self.data.columns:
            return {"fragility_raw": 0.5, "note": "missing_opponent_or_type"}

        opp_passes = self.data[(self.data["opponent_id"] == defending_team_id) & (self.data["type"] == "pass")]
        tot = max(1, len(opp_passes))

        if "zone" in opp_passes.columns:
            central_breaches = float((opp_passes["zone"] == "central_defense").sum())
        elif "end_zone" in opp_passes.columns:
            central_breaches = float(opp_passes["end_zone"].str.contains("Center|Zone14", na=False, regex=True).sum())
        else:
            central_breaches = 0.0

        if "minute" in opp_passes.columns:
            late_breaches = float((opp_passes["minute"] > 70).sum())
        else:
            late_breaches = 0.0

        rate_c = central_breaches / tot
        rate_l = late_breaches / tot
        fragility_raw = float(np.clip(0.5 * min(1.0, rate_c * 5.0) + 0.5 * min(1.0, rate_l * 5.0), 0.0, 1.0))
        return {
            "fragility_raw": fragility_raw,
            "central_breach_rate": rate_c,
            "late_pass_rate": rate_l,
            "opp_passes_sample": float(tot),
        }

    def pressure_index(self, attack_team_id: Any, defend_team_id: Any) -> float:
        """Combine une attaque + la fragilité défensive adverse → [0,1]."""
        seq = self.sequence_engine(attack_team_id)["sequence_raw"]
        chaos = self.chaos_index(attack_team_id)["chaos_raw"]
        frag = self.fragility_map(defend_team_id)["fragility_raw"]
        # Poids : séquence + chaos = pression créée ; frag = facilité à exploiter
        return float(np.clip(0.35 * seq + 0.35 * chaos + 0.3 * frag, 0.0, 1.0))


def matchup_feature_bundle(
    df: "pd.DataFrame",
    home_team_id: Any,
    away_team_id: Any,
    odds_1x2: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Retourne des scores comparables, sans probabilité de victoire inventée.

    odds_1x2: clés optionnelles home_win, draw, away_win pour alignement marché dé-vigoré.
    """
    _require_pandas()
    mapper = PitchMapper()
    df_m = mapper.process_dataframe(df) if "x" in df.columns else df.copy()
    eng = SyndicateEventEngine(df_m)

    ph = eng.pressure_index(home_team_id, away_team_id)
    pa = eng.pressure_index(away_team_id, home_team_id)

    out: Dict[str, Any] = {
        "available": True,
        "pressure_home": round(ph, 4),
        "pressure_away": round(pa, 4),
        "edge_pressure": round(ph - pa, 4),
        "home_sequence": eng.sequence_engine(home_team_id),
        "home_chaos": eng.chaos_index(home_team_id),
        "away_fragility": eng.fragility_map(away_team_id),
        "away_sequence": eng.sequence_engine(away_team_id),
        "away_chaos": eng.chaos_index(away_team_id),
        "home_fragility": eng.fragility_map(home_team_id),
    }

    if odds_1x2 and all(k in odds_1x2 for k in ("home_win", "draw", "away_win")):
        oh, od, oa = odds_1x2["home_win"], odds_1x2["draw"], odds_1x2["away_win"]
        ih, id_, ia = devig_implied_probs(oh, od, oa)
        out["market_devig"] = {"home": round(ih, 4), "draw": round(id_, 4), "away": round(ia, 4)}
        # Alignement : pression dominante vs côté favori implicite (heuristique, pas une proba)
        if ph + pa > 1e-9:
            ph_share = ph / (ph + pa)
            out["pressure_vs_market_home"] = round(ph_share - ih, 4)

    return out


def load_events_from_disk(fixture_id: str) -> Optional["pd.DataFrame"]:
    """SYNDICATE_EVENTS_DIR/{fixture_id}.parquet ou .csv si présent."""
    _require_pandas()
    base = (os.getenv("SYNDICATE_EVENTS_DIR") or "").strip()
    if not base or not os.path.isdir(base):
        return None
    fid = str(fixture_id).strip()
    for ext, loader in (
        (".parquet", lambda p: pd.read_parquet(p)),
        (".csv", lambda p: pd.read_csv(p)),
    ):
        path = os.path.join(base, f"{fid}{ext}")
        if os.path.isfile(path):
            try:
                return loader(path)
            except Exception:
                return None
    return None


def synthetic_events_from_team_stats(
    home_id: Any,
    away_id: Any,
    h_stats: Dict[str, Any],
    a_stats: Dict[str, Any],
    h_dom: float,
    h_trans: float,
    h_tiki: float,
    a_dom: float,
    a_trans: float,
    a_tiki: float,
    home_xg: float,
    away_xg: float,
    n_passes_each: int = 42,
    n_rec_each: int = 8,
) -> "pd.DataFrame":
    """
    Événements pseudo–Opta dérivés des agrégats déjà calculés (pas de feed événementiel).
    Convention : x augmente vers le but de l’extérieur (le domicile attaque vers x élevé).
    """
    _require_pandas()
    rng = np.random.default_rng(abs(hash(f"{home_id}_{away_id}")) % (2**31 - 1))

    def _sig(x: float) -> float:
        return float(1.0 / (1.0 + np.exp(-np.clip(x, -4, 4))))

    rows: List[Dict[str, Any]] = []

    def add_team_passes(
        tid: Any,
        oid: Any,
        dom: float,
        trans: float,
        tiki: float,
        xg: float,
        attacking_high_x: bool,
    ) -> None:
        dom_n = _sig(float(dom) - 1.0)
        trans_n = _sig(float(trans) - 1.0)
        for m in range(n_passes_each):
            minute = int(rng.integers(1, 91))
            if attacking_high_x:
                x0 = float(rng.normal(55 + 28 * dom_n, 12))
                x0 = float(np.clip(x0, 32, 94))
                end_x = float(np.clip(x0 + rng.uniform(2, 18) * (0.5 + trans_n), 35, 98))
            else:
                x0 = float(rng.normal(45 - 28 * dom_n, 12))
                x0 = float(np.clip(x0, 5, 68))
                end_x = float(np.clip(x0 - rng.uniform(2, 18) * (0.5 + trans_n), 2, 72))
            y0 = float(rng.uniform(18, 82))
            end_y = float(np.clip(y0 + rng.normal(0, 14), 8, 92))
            lb = rng.random() < (0.04 + 0.22 * trans_n) or (
                attacking_high_x and end_x > 78 and 35 < end_y < 65
            )
            xt_val = max(0.001, float(xg) / 50.0 * rng.uniform(0.3, 1.2)) * (1.0 + 0.2 * tiki if tiki > 1.1 else 1.0)
            if attacking_high_x and x0 < 48 and rng.random() < 0.35:
                zone = "central_defense"
            elif not attacking_high_x and x0 > 52 and rng.random() < 0.35:
                zone = "central_defense"
            else:
                zone = "wide"
            rows.append(
                {
                    "team_id": tid,
                    "opponent_id": oid,
                    "type": "pass",
                    "minute": minute,
                    "x": x0,
                    "y": y0,
                    "end_x": end_x,
                    "end_y": end_y,
                    "xt": xt_val,
                    "is_line_break": bool(lb),
                    "zone": zone,
                }
            )

    def add_recoveries(tid: Any, oid: Any, trans: float) -> None:
        trans_n = _sig(float(trans) - 1.0)
        mean_sec = float(max(2.5, 20.0 * (1.01 - 0.85 * trans_n)))
        for _ in range(n_rec_each):
            rows.append(
                {
                    "team_id": tid,
                    "opponent_id": oid,
                    "type": "recovery",
                    "minute": int(rng.integers(20, 88)),
                    "seconds_to_final_third": float(max(1.0, rng.normal(mean_sec, 3.5))),
                    "x": float(rng.uniform(35, 58)),
                    "y": float(rng.uniform(25, 75)),
                    "end_x": float(rng.uniform(62, 88)),
                    "end_y": float(rng.uniform(28, 72)),
                }
            )

    add_team_passes(home_id, away_id, h_dom, h_trans, h_tiki, home_xg, True)
    add_team_passes(away_id, home_id, a_dom, a_trans, a_tiki, away_xg, False)
    add_recoveries(home_id, away_id, h_trans)
    add_recoveries(away_id, home_id, a_trans)

    return pd.DataFrame(rows)


def compute_event_layer_for_fixture(
    fixture_id: str,
    home_team_id: Any,
    away_team_id: Any,
    odds: Optional[Dict[str, Any]] = None,
    h_stats: Optional[Dict[str, Any]] = None,
    a_stats: Optional[Dict[str, Any]] = None,
    h_dom: float = 1.0,
    h_trans: float = 1.0,
    h_tiki: float = 1.0,
    a_dom: float = 1.0,
    a_trans: float = 1.0,
    a_tiki: float = 1.0,
    home_xg: float = 1.35,
    away_xg: float = 1.25,
    disable_synthetic: bool = False,
) -> Dict[str, Any]:
    """
    1) Fichier sous SYNDICATE_EVENTS_DIR si défini
    2) Sinon événements synthétiques depuis agrégats (si stats fournies et non désactivé)
    """
    if pd is None:
        return {"available": False, "reason": "pandas_not_installed"}

    df = load_events_from_disk(fixture_id)
    source = "disk" if df is not None and len(df) > 0 else None

    if df is None or len(df) == 0:
        if (
            disable_synthetic
            or os.getenv("SYNDICATE_SYNTHETIC_EVENTS", "0").lower() in ("0", "false", "no")
            or h_stats is None
            or a_stats is None
        ):
            return {"available": False, "reason": "no_event_data_or_synthetic_disabled"}
        df = synthetic_events_from_team_stats(
            home_team_id,
            away_team_id,
            h_stats,
            a_stats,
            h_dom,
            h_trans,
            h_tiki,
            a_dom,
            a_trans,
            a_tiki,
            home_xg,
            away_xg,
        )
        source = "synthetic"

    odds = odds or {}
    odds_1x2 = None
    if all(k in odds for k in ("home_win", "draw", "away_win")):
        try:
            odds_1x2 = {
                "home_win": float(odds["home_win"]),
                "draw": float(odds["draw"]),
                "away_win": float(odds["away_win"]),
            }
        except (TypeError, ValueError):
            odds_1x2 = None

    try:
        bundle = matchup_feature_bundle(df, home_team_id, away_team_id, odds_1x2=odds_1x2)
        bundle["data_source"] = source
        bundle["summary"] = (
            f"[{source}] Pression {bundle['pressure_home']:.2f} vs {bundle['pressure_away']:.2f} "
            f"(delta {bundle['edge_pressure']:+.2f})."
        )
        return bundle
    except Exception as e:
        return {"available": False, "reason": "compute_error", "error": str(e)}


def build_event_layer_for_match(match_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    À appeler depuis strategy_engine ou l’API si tu injectes des événements.

    Attendu dans match_data :
      - events_df : pandas.DataFrame OU events_records : list[dict]
      - home_team_id, away_team_id : identifiants alignés avec team_id / opponent_id dans les events
      - odds optionnel dans match_data["odds"] pour devig
      - ou event_layer pré-calculé dans match_data["event_layer"] → renvoyé tel quel
    """
    if pd is None:
        return {"available": False, "reason": "pandas_not_installed"}

    pre = match_data.get("event_layer")
    if isinstance(pre, dict) and pre.get("available") is True:
        return pre

    df = match_data.get("events_df")
    if df is None and match_data.get("events_records"):
        df = pd.DataFrame(match_data["events_records"])

    hid = match_data.get("home_team_id")
    aid = match_data.get("away_team_id")
    odds = match_data.get("odds") or {}
    odds_1x2 = None
    if all(k in odds for k in ("home_win", "draw", "away_win")):
        try:
            odds_1x2 = {
                "home_win": float(odds["home_win"]),
                "draw": float(odds["draw"]),
                "away_win": float(odds["away_win"]),
            }
        except (TypeError, ValueError):
            odds_1x2 = None

    if df is not None and len(df) > 0:
        if hid is None or aid is None:
            return {"available": False, "reason": "missing_home_team_id_or_away_team_id"}
        try:
            bundle = matchup_feature_bundle(df, hid, aid, odds_1x2=odds_1x2)
            bundle["data_source"] = "inline"
            bundle["summary"] = (
                f"Pression domicile {bundle['pressure_home']:.2f} vs extérieur {bundle['pressure_away']:.2f} "
                f"(delta {bundle['edge_pressure']:+.2f})."
            )
            return bundle
        except Exception as e:
            return {"available": False, "reason": "compute_error", "error": str(e)}

    fid = str(match_data.get("id") or match_data.get("match_info", {}).get("id") or "")
    if not fid or hid is None or aid is None:
        return {"available": False, "reason": "no_event_data"}

    return compute_event_layer_for_fixture(
        fixture_id=fid,
        home_team_id=hid,
        away_team_id=aid,
        odds=odds,
        h_stats=match_data.get("h_stats_for_events"),
        a_stats=match_data.get("a_stats_for_events"),
        h_dom=float(match_data.get("h_dom", 1.0) or 1.0),
        h_trans=float(match_data.get("h_trans", 1.0) or 1.0),
        h_tiki=float(match_data.get("h_tiki", 1.0) or 1.0),
        a_dom=float(match_data.get("a_dom", 1.0) or 1.0),
        a_trans=float(match_data.get("a_trans", 1.0) or 1.0),
        a_tiki=float(match_data.get("a_tiki", 1.0) or 1.0),
        home_xg=float(match_data.get("home_xg_event", 1.35) or 1.35),
        away_xg=float(match_data.get("away_xg_event", 1.25) or 1.25),
    )


def make_demo_dataframe() -> "pd.DataFrame":
    """Petit jeu factice pour smoke test."""
    _require_pandas()
    rows: List[Dict[str, Any]] = []
    for tid, oid in [(101, 202), (202, 101)]:
        for i in range(40):
            rows.append(
                {
                    "team_id": tid,
                    "opponent_id": oid,
                    "type": "pass" if i % 3 else "recovery",
                    "minute": i + 1,
                    "xt": np.random.random() * 0.05,
                    "is_line_break": i % 7 == 0,
                    "x": np.random.uniform(30, 90),
                    "y": np.random.uniform(20, 80),
                    "end_x": np.random.uniform(40, 95),
                    "end_y": np.random.uniform(25, 75),
                }
            )
        for i in range(5):
            rows.append(
                {
                    "team_id": tid,
                    "opponent_id": oid,
                    "type": "recovery",
                    "minute": 50 + i,
                    "seconds_to_final_third": float(np.random.uniform(3, 18)),
                    "x": 40,
                    "y": 50,
                    "end_x": 75,
                    "end_y": 52,
                }
            )
    df = pd.DataFrame(rows)
    m = df["type"] == "pass"
    df.loc[m, "zone"] = np.where(df.loc[m, "x"].astype(float) < 50, "central_defense", "wide")
    return df


if __name__ == "__main__":
    _require_pandas()
    demo = make_demo_dataframe()
    r = matchup_feature_bundle(
        demo,
        home_team_id=101,
        away_team_id=202,
        odds_1x2={"home_win": 2.1, "draw": 3.4, "away_win": 3.5},
    )
    print("Demo matchup_feature_bundle:", r)
