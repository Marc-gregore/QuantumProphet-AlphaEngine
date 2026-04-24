#!/usr/bin/env python3
"""
Backtest sur predictions_history.json.

Par défaut : agrégat global uniquement (pas de tiers SSI). Le classement par
taux de réussite pourra remplacer les tiers plus tard.

Option --ssi-tiers (ou FICHES_BACKTEST_USE_SSI_TIERS=1) : ventilation historique
classique / elite / premium (ancienne logique alignée sur main.py).
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from result_checker import determine_success  # noqa: E402

HISTORY_FILE = os.path.join(BASE_DIR, "predictions_history.json")
REPORT_DIR = os.path.join(BASE_DIR, "reports")
REPORT_JSON = os.path.join(REPORT_DIR, "fiches_tier_backtest.json")

# Seuils alignés sur backend/main.py (analyze_match)
PREMIUM_SSI_MIN = 92
PREMIUM_EDGE_MIN = 0.12
ELITE_SSI_MIN = 85
CLASSIC_EDGE_MIN = 0.05
CLASSIC_PROB_MIN = 0.55

DEFAULT_STAKE = 1.0  # mise unitaire pour comparer les tiers


def _norm_prob_key(pick: str) -> Optional[str]:
    if not pick:
        return None
    p = pick.strip().lower().replace(" ", "_")
    if p in ("home", "1", "domicile"):
        return "home_win"
    if p in ("away", "2", "exterieur", "extérieur"):
        return "away_win"
    if p in ("draw", "nul", "x"):
        return "draw"
    if p in ("home_win", "away_win", "draw"):
        return p
    if "over" in p or "under" in p:
        return p
    return p


def _pick_edge_and_prob(item: Dict[str, Any]) -> Tuple[float, float, Optional[str]]:
    probs = item.get("ai_probabilities") or {}
    if not isinstance(probs, dict):
        return 0.0, 0.0, None
    pk = _norm_prob_key(str(item.get("pick", "")))
    if not pk or pk not in probs:
        return 0.0, 0.0, pk
    try:
        p = float(probs[pk])
    except (TypeError, ValueError):
        return 0.0, 0.0, pk
    try:
        odd = float(item.get("odd") or 0)
    except (TypeError, ValueError):
        odd = 0.0
    edge = p * odd - 1.0 if odd > 0 else -1.0
    return edge, p, pk


def _quality_tier(ssi: int, edge: float) -> str:
    if ssi > PREMIUM_SSI_MIN and edge > PREMIUM_EDGE_MIN:
        return "premium"
    if ssi > ELITE_SSI_MIN:
        return "elite"
    return "classique"


def _telegram_bucket(ssi: int, edge: float, p_pick: float) -> Optional[str]:
    """Priorité Telegram comme dans main.py : ultimate > sniper elite > classique."""
    if ssi > PREMIUM_SSI_MIN and edge > PREMIUM_EDGE_MIN:
        return "premium"
    if ssi > ELITE_SSI_MIN:
        return "elite"
    if edge >= CLASSIC_EDGE_MIN and p_pick >= CLASSIC_PROB_MIN:
        return "classique"
    return None


def _parse_score(final_score: Optional[str]) -> Optional[Tuple[int, int]]:
    if not final_score or "-" not in str(final_score):
        return None
    try:
        a, b = str(final_score).replace(" ", "").split("-", 1)
        return int(a), int(b)
    except Exception:
        return None


def _success_for_item(item: Dict[str, Any]) -> Optional[bool]:
    if item.get("success") is not None:
        return bool(item["success"])
    sc = _parse_score(item.get("final_score"))
    if not sc:
        return None
    gh, ga = sc
    return determine_success(str(item.get("pick", "")), gh, ga)


def _pnl(success: bool, odd: float, stake: float) -> float:
    if success:
        return stake * (odd - 1.0)
    return -stake


@dataclass
class TierStats:
    total: int = 0
    finished: int = 0
    wins: int = 0
    losses: int = 0
    pnl_flat: float = 0.0
    sum_edge: float = 0.0
    sum_ssi: float = 0.0

    def record(self, finished: bool, win: Optional[bool], edge: float, ssi: int, odd: float, stake: float) -> None:
        self.total += 1
        self.sum_edge += edge
        self.sum_ssi += float(ssi)
        if not finished or win is None:
            return
        self.finished += 1
        if win:
            self.wins += 1
        else:
            self.losses += 1
        self.pnl_flat += _pnl(win, odd, stake)

    def to_dict(self) -> Dict[str, Any]:
        fin = self.finished
        wr = round(100.0 * self.wins / fin, 2) if fin else None
        roi = round(100.0 * self.pnl_flat / (fin * DEFAULT_STAKE), 2) if fin else None
        return {
            "fiches_total": self.total,
            "matchs_termines": fin,
            "wins": self.wins,
            "losses": self.losses,
            "taux_reussite_pct": wr,
            "pnl_mise_unitaire": round(self.pnl_flat, 4),
            "roi_pct_mise_unitaire": roi,
            "edge_moyen": round(self.sum_edge / self.total, 5) if self.total else None,
            "ssi_moyen": round(self.sum_ssi / self.total, 2) if self.total else None,
        }


def run_backtest(
    history_path: str = HISTORY_FILE,
    stake: float = DEFAULT_STAKE,
    use_ssi_tiers: Optional[bool] = None,
) -> Dict[str, Any]:
    if not os.path.exists(history_path):
        raise FileNotFoundError(history_path)

    if use_ssi_tiers is None:
        use_ssi_tiers = os.getenv("FICHES_BACKTEST_USE_SSI_TIERS", "").lower() in ("1", "true", "yes")

    with open(history_path, "r", encoding="utf-8") as f:
        history: List[Dict[str, Any]] = json.load(f)

    by_tier_all: Dict[str, TierStats] = defaultdict(TierStats)
    by_tier_alerts: Dict[str, TierStats] = defaultdict(TierStats)
    agg_all = TierStats()
    agg_alerts = TierStats()

    pending = 0
    for item in history:
        ssi = int(item.get("ssi_score") or 0)
        edge, p_pick, _ = _pick_edge_and_prob(item)
        tier = _quality_tier(ssi, edge)
        tel = _telegram_bucket(ssi, edge, p_pick)

        try:
            odd = float(item.get("odd") or 0)
        except (TypeError, ValueError):
            odd = 0.0

        st = float(item.get("stake") or stake)
        if st <= 0:
            st = stake

        status = item.get("status")
        finished = status == "finished"
        if not finished:
            pending += 1

        win = _success_for_item(item) if finished else None

        agg_all.record(finished, win, edge, ssi, odd, st)
        if tel:
            agg_alerts.record(finished, win, edge, ssi, odd, st)

        if use_ssi_tiers:
            by_tier_all[tier].record(finished, win, edge, ssi, odd, st)
            if tel:
                by_tier_alerts[tel].record(finished, win, edge, ssi, odd, st)

    order = ("premium", "elite", "classique")

    def pack(m: Dict[str, TierStats]) -> Dict[str, Any]:
        return {k: m.get(k, TierStats()).to_dict() for k in order}

    resume = {
        "lignes_history": len(history),
        "fiches_encore_pending": pending,
    }

    if not use_ssi_tiers:
        report: Dict[str, Any] = {
            "source": history_path,
            "classification": "aggregate_pending_success_rate",
            "message": "Pas de ventilation SSI ; classement futur par taux de réussite.",
            "regles": {
                "note": "Utiliser --ssi-tiers pour l’ancien découpage premium / elite / classique.",
            },
            "resume_global": resume,
            "toutes_fiches": agg_all.to_dict(),
            "alertes_telegram_theoriques": agg_alerts.to_dict(),
        }
    else:
        report = {
            "source": history_path,
            "classification": "by_ssi_tiers_legacy",
            "regles": {
                "premium": f"SSI > {PREMIUM_SSI_MIN} et edge > {PREMIUM_EDGE_MIN:.0%} sur le pick",
                "elite": f"SSI > {ELITE_SSI_MIN} (hors premium)",
                "classique": "Reste des fiches",
                "alertes_classique": f"edge >= {CLASSIC_EDGE_MIN:.0%} et P(pick) >= {CLASSIC_PROB_MIN:.0%}, seulement si pas déjà elite/premium",
            },
            "resume_global": resume,
            "toutes_fiches_par_tier_qualite": pack(by_tier_all),
            "sous_ensemble_alertes_telegram_theorique": pack(by_tier_alerts),
        }

    os.makedirs(REPORT_DIR, exist_ok=True)
    with open(REPORT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    return report


def _print_one_block(title: str, d: Dict[str, Any]) -> None:
    print(title)
    print(f"  Fiches : {d['fiches_total']} | Terminés : {d['matchs_termines']} | W/L : {d['wins']}/{d['losses']}")
    tr = d["taux_reussite_pct"]
    roi = d["roi_pct_mise_unitaire"]
    print(
        f"  Taux : {tr if tr is not None else 'n/a'}% | "
        f"PnL (mise unitaire) : {d['pnl_mise_unitaire']} | "
        f"ROI : {roi if roi is not None else 'n/a'}%"
    )
    print(f"  Edge moyen : {d['edge_moyen']} | SSI moyen : {d['ssi_moyen']}")
    print()


def _print_report(report: Dict[str, Any]) -> None:
    mode = report.get("classification", "")
    title = "=== Backtest fiches & alertes (agrégat, TR à venir) ===\n" if mode == "aggregate_pending_success_rate" else "=== Backtest fiches & alertes (tiers SSI) ===\n"
    print(title)
    g = report["resume_global"]
    print(f"Historique : {g['lignes_history']} lignes | En attente : {g['fiches_encore_pending']}\n")
    if message := report.get("message"):
        print(f"{message}\n")
    print("Règles :")
    for k, v in report["regles"].items():
        print(f"  • {k}: {v}")
    print()

    if mode == "aggregate_pending_success_rate":
        _print_one_block("— Toutes les fiches (global) —", report["toutes_fiches"])
        _print_one_block("— Sous-ensemble « alertes Telegram théoriques » (global) —", report["alertes_telegram_theoriques"])
    else:

        def block(title: str, data: Dict[str, Any]) -> None:
            print(title)
            for tier in ("premium", "elite", "classique"):
                if tier not in data:
                    continue
                d = data[tier]
                print(f"  [{tier.upper()}]")
                print(f"    Fiches : {d['fiches_total']} | Terminés : {d['matchs_termines']} | W/L : {d['wins']}/{d['losses']}")
                tr = d["taux_reussite_pct"]
                roi = d["roi_pct_mise_unitaire"]
                print(
                    f"    Taux : {tr if tr is not None else 'n/a'}% | "
                    f"PnL (mise unitaire) : {d['pnl_mise_unitaire']} | "
                    f"ROI : {roi if roi is not None else 'n/a'}%"
                )
                print(f"    Edge moyen : {d['edge_moyen']} | SSI moyen : {d['ssi_moyen']}")
            print()

        block("— Toutes les fiches (par qualité de signal) —", report["toutes_fiches_par_tier_qualite"])
        block("— Sous-ensemble « alertes Telegram théoriques » —", report["sous_ensemble_alertes_telegram_theorique"])
    print(f"Rapport JSON : {REPORT_JSON}")


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Backtest fiches / alertes (agrégat par défaut ; tiers SSI en option).")
    ap.add_argument("history", nargs="?", default=HISTORY_FILE, help="Chemin vers predictions_history.json")
    ap.add_argument(
        "--refresh",
        action="store_true",
        help="Mettre à jour les scores via API-Football (result_checker) avant le backtest.",
    )
    ap.add_argument(
        "--ssi-tiers",
        action="store_true",
        help="Ventiler premium / elite / classique (ancienne logique SSI). Sinon : agrégat global uniquement.",
    )
    ap.add_argument(
        "--telegram",
        action="store_true",
        help="Après le backtest, envoyer un résumé HTML sur Telegram (TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID dans .env).",
    )
    args = ap.parse_args()

    if args.refresh:
        from result_checker import check_and_update_results

        print("Mise à jour des résultats (API-Football)…")
        check_and_update_results(dry_run=False)
        print()

    r = run_backtest(history_path=args.history, use_ssi_tiers=args.ssi_tiers)
    _print_report(r)

    if args.telegram:
        try:
            from dotenv import load_dotenv

            load_dotenv(os.path.join(BASE_DIR, ".env"))
        except ImportError:
            pass
        from telegram_alerts import send_telegram_alert

        g = r["resume_global"]
        lines = [
            "<b>Backtest fiches et alertes</b>",
            f"Historique {g['lignes_history']} lignes, en attente {g['fiches_encore_pending']}",
        ]
        if r.get("classification") == "aggregate_pending_success_rate":
            lines.append("(Agrégat global — pas de tiers SSI ; classement TR à venir)")
            lines += ["", "<b>Toutes fiches (global)</b>"]
            d = r["toutes_fiches"]
            lines.append(
                f"n={d['fiches_total']} termines={d['matchs_termines']} "
                f"W/L {d['wins']}/{d['losses']} TR {d['taux_reussite_pct']} ROI {d['roi_pct_mise_unitaire']}%"
            )
            lines += ["", "<b>Alertes Telegram theoriques (global)</b>"]
            d = r["alertes_telegram_theoriques"]
            lines.append(
                f"n={d['fiches_total']} termines={d['matchs_termines']} "
                f"W/L {d['wins']}/{d['losses']} TR {d['taux_reussite_pct']} ROI {d['roi_pct_mise_unitaire']}%"
            )
        else:
            lines += ["", "<b>Toutes fiches (tiers SSI)</b>"]
            for tier in ("premium", "elite", "classique"):
                d = r["toutes_fiches_par_tier_qualite"].get(tier, {})
                if not d.get("fiches_total"):
                    continue
                lines.append(
                    f"  [{tier}] n={d['fiches_total']} termines={d['matchs_termines']} "
                    f"W/L {d['wins']}/{d['losses']} TR {d['taux_reussite_pct']} ROI {d['roi_pct_mise_unitaire']}%"
                )
            lines += ["", "<b>Alertes Telegram theoriques (tiers)</b>"]
            for tier in ("premium", "elite", "classique"):
                d = r["sous_ensemble_alertes_telegram_theorique"].get(tier, {})
                if not d.get("fiches_total"):
                    continue
                lines.append(
                    f"  [{tier}] n={d['fiches_total']} termines={d['matchs_termines']} "
                    f"W/L {d['wins']}/{d['losses']} TR {d['taux_reussite_pct']} ROI {d['roi_pct_mise_unitaire']}%"
                )
        lines += ["", f"JSON: {REPORT_JSON}"]
        send_telegram_alert("\n".join(lines))
    if r.get("classification") == "aggregate_pending_success_rate":
        fin = r["toutes_fiches"].get("matchs_termines", 0)
    else:
        fin = sum(v.get("matchs_termines", 0) for v in r["toutes_fiches_par_tier_qualite"].values())
    if fin == 0:
        print(
            "\n(i) Aucun match « finished » dans l’historique : pas de taux de réussite ni de ROI. "
            "Lance `python result_checker.py` (ou ce script avec `--refresh`) après les matchs."
        )
