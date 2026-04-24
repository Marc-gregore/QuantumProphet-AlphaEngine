"""
Réaligne pick / odd des fiches historiques sur le favori 1X2 (ai_probabilities),
comme _resolve_pick_for_history quand il n'y a pas de value positive.

- Ne modifie pas les entrées déjà réglées (success / final_score renseignés).
- Sauvegarde .bak avant écriture.
"""
from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timezone

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
HISTORY_FILE = os.path.join(BACKEND_DIR, "predictions_history.json")


def _normalize_pick(p: object) -> str | None:
    if p is None:
        return None
    s = str(p).strip().lower().replace(" ", "_")
    if s in ("home_win", "home", "h", "1"):
        return "home_win"
    if s in ("away_win", "away", "a", "2"):
        return "away_win"
    if s in ("draw", "x", "nul", "match_nul"):
        return "draw"
    if s in ("home_win",):
        return "home_win"
    return None


def _favorite_1x2(probs: dict) -> str | None:
    order = ("home_win", "draw", "away_win")
    best_k, best_v = None, -1.0
    for k in order:
        try:
            v = float(probs.get(k) or 0.0)
        except (TypeError, ValueError):
            v = 0.0
        if v > best_v + 1e-12:
            best_k, best_v = k, v
    return best_k


def _implied_odd(prob: float) -> float:
    p = max(0.02, min(0.95, float(prob)))
    return round(min(30.0, max(1.02, 0.95 / p)), 2)


def migrate() -> tuple[int, int, int]:
    if not os.path.isfile(HISTORY_FILE):
        print(f"Fichier absent: {HISTORY_FILE}")
        return 0, 0, 0

    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        history = json.load(f)

    if not isinstance(history, list):
        print("Format inattendu: racine doit être une liste.")
        return 0, 0, 0

    skipped_settled = 0
    updated = 0
    unchanged = 0

    for item in history:
        if not isinstance(item, dict):
            continue

        if item.get("success") is not None or item.get("final_score") not in (None, ""):
            skipped_settled += 1
            continue

        probs = item.get("ai_probabilities")
        if not isinstance(probs, dict):
            unchanged += 1
            continue

        fav = _favorite_1x2(probs)
        if not fav:
            unchanged += 1
            continue

        cur = _normalize_pick(item.get("pick"))
        if cur is None and item.get("pick"):
            cur = str(item.get("pick"))

        if cur == fav:
            unchanged += 1
            continue

        try:
            p_sel = float(probs.get(fav) or 0.33)
        except (TypeError, ValueError):
            p_sel = 0.33

        item["pick"] = fav
        item["odd"] = _implied_odd(p_sel)
        item["pick_migrated"] = True
        item["pick_migration_note"] = (
            "Aligné sur max(ai_probabilities) — cote implicite 0.95/p (historique sans book complet)."
        )
        item["pick_migrated_at"] = datetime.now(timezone.utc).isoformat()
        updated += 1

    bak = HISTORY_FILE + ".bak"
    shutil.copy2(HISTORY_FILE, bak)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4, ensure_ascii=False)

    return updated, unchanged, skipped_settled


if __name__ == "__main__":
    u, n, s = migrate()
    print(f"Mis à jour: {u} | Inchangés: {n} | Réglés ignorés: {s}")
    print(f"Sauvegarde: {HISTORY_FILE}.bak")
