import os
import requests
import threading
from typing import Optional, List, Dict, Any

# False par défaut : pas de libellés Ultimate / Sniper / Classic (classement futur par taux de réussite).
ALERT_USE_SSI_TIERS = os.getenv("ALERT_USE_SSI_TIERS", "").lower() in ("1", "true", "yes")

def send_telegram_alert(message: str):
    """
    Sends an alert to the Telegram bot. Runs synchronously but meant to be 
    called in a background thread to avoid blocking the main API.
    """
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not token or not chat_id:
        print("⚠️ Telegram Config Missing. Alert not sent.")
        return
        
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    
    try:
        response = requests.post(url, json=payload, timeout=5)
        response.raise_for_status()
        print("✅ Telegram Alert Sent Successfully")
    except Exception as e:
        print(f"❌ Failed to send Telegram alert: {e}")

def notify_sharp_alert(match_data: dict, movement_type: str, drop_pct: float, ai_thoughts: Optional[List[str]] = None, source: str = "Odds API"):
    """
    Alerts when significant Sharp Money or Steam Move is detected.
    """
    try:
        home_team = match_data['home_team']
        away_team = match_data['away_team']
        
        icon = "🔥" if "SMART" in movement_type.upper() else "📉"
        
        text = (
            f"{icon} <b>ALERTE {movement_type.upper()} !</b> {icon}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
            f"📊 <b>Mouvement détecté:</b> -{drop_pct*100:.1f}%\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚠️ <i>L'algorithme détecte une entrée massive de parieurs professionnels sur ce match.</i>\n\n"
        )
        
        if ai_thoughts:
            text += "🧠 <b>ANALYSE IA :</b>\n"
            for t in ai_thoughts:
                text += f"▪️ {t}\n"
            text += "━━━━━━━━━━━━━━━━━━━━━━\n"

        source_icon = "⚡" if "Elite" in source else "🛡️"
        text += f"\n{source_icon} <b>SOURCE : {source.upper()}</b>\n"
        text += f"💰 <i>Suivez le flux des 'Sharps' via Sniper IA.</i>"

        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Sharp Alert Error: {e}")


def notify_lineup_proxy_alert(
    match_data: dict,
    h_xi: float,
    a_xi: float,
    prod: float,
    drop_pct: float,
    ai_thoughts: Optional[List[str]] = None,
):
    """
    Alerte fenêtre pré-coup d'envoi : chute estimée du lineup (proxy anticipation marché).
    """
    try:
        home_team = match_data.get("home_team", "Domicile")
        away_team = match_data.get("away_team", "Extérieur")
        text = (
            f"🚨 <b>ALERTE PROXY COMPOSITIONS (T-65)</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match :</b> {home_team} vs {away_team}\n"
            f"📐 <b>Facteurs XI :</b> domicile {h_xi:.2f} · extérieur {a_xi:.2f} "
            f"(produit {prod:.2f})\n"
        )
        if drop_pct and drop_pct > 0:
            text += f"📉 <b>Baisse produit vs scan précédent :</b> {drop_pct:.1f}%\n"
        text += "━━━━━━━━━━━━━━━━━━━━━━\n"
        if ai_thoughts:
            text += "🧠 <b>Contexte :</b>\n"
            for t in ai_thoughts:
                text += f"▪️ {t}\n"
        text += "\n<i>Anticiper un mouvement de cote avant le prochain scan quota.</i>"
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Lineup proxy alert error: {e}")


def notify_syndicate_move(match_data: dict, market: str, opening_odd: float, current_odd: float, drop_pct: float, ai_thoughts: Optional[List[str]] = None, source: str = "Odds API"):
    """
    Premium Alert for Large Syndicate Movements.
    Visualizes the flow of 'Smart Money' with a pressure bar.
    """
    try:
        home_team = match_data.get('home_team', 'Equipe A')
        away_team = match_data.get('away_team', 'Equipe B')
        
        # Calculate pressure bar (1 bar per 1.5% drop prob)
        pressure_val = min(10, int(drop_pct * 100 / 1.5)) 
        pressure_bar = "🔥" * pressure_val + "⚪" * (10 - pressure_val)
        
        # Trend and Urgency
        trend = "➡️" if current_odd < opening_odd else "↗️"
        urgency = "🚨 <b>MOUVEMENT MASSIF</b>" if pressure_val >= 7 else "🕵️‍♂️ <b>INTEL DÉTECTÉ</b>"

        text = (
            f"🕵️‍♂️ <b>SYNDICATE MOVE : {home_team} vs {away_team}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🎯 <b>Marché :</b> `{market}`\n"
            f"📈 <b>Cote :</b> `{current_odd:.2f}` (Initial: {opening_odd:.2f}) {trend}\n"
            f"🔥 <b>Var Prob :</b> `+{drop_pct*100:.1f}%`\n\n"
            f"📊 <b>PRESSION MARCHÉ :</b>\n"
            f"<code>[{pressure_bar}]</code> ({pressure_val}/10)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
        )
        
        if ai_thoughts:
            text += "🧠 <b>INTEL IA :</b>\n"
            for t in ai_thoughts[:3]:
                text += f"▪️ {t}\n"
            text += "━━━━━━━━━━━━━━━━━━━━━━\n"

        source_icon = "⚡" if "Elite" in source else "🛡️"
        text += (
            f"{urgency}\n"
            f"{source_icon} <b>SOURCE : {source.upper()}</b>\n"
            f"⚡ <i>Follow professional liquidity flow.</i>"
        )

        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Syndicate Alert Error: {e}")

def notify_confirmed_syndicate(match_data: dict, market: str, current_odd: float, drop_pct: float, ai_prob: float, ai_edge: float, ssi_score: int, ai_thoughts: List[str], source: str = "Odds API"):
    """
    ULTRA-CONFIRMATION: Syndicate move verified by AI Analysis.
    Highest tier alert for smart money follow.
    """
    try:
        home_team = match_data.get('home_team', 'Equipe A')
        away_team = match_data.get('away_team', 'Equipe B')
        
        # UI Elements
        pressure_val = min(10, int(drop_pct * 100 / 1.5)) 
        pressure_bar = "🔥" * pressure_val + "⚪" * (10 - pressure_val)
        
        text = (
            f"👑✅ <b>SYNDICAT CONFIRMÉ PAR L'IA</b> ✅👑\n"
            f"<i>Validation Triple Couche : Signal + Volume + Consensus</i>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🎯 <b>MARCHÉ :</b> `{market}`\n"
            f"📈 <b>Cote Actuelle :</b> `@{current_odd:.2f}`\n"
            f"📉 <b>Drop Liquidité :</b> `+{drop_pct*100:.1f}%`\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🧠 <b>ANALYSE SNIPER IA :</b>\n"
            f"📊 <b>Probabilité :</b> `{ai_prob*100:.1f}%`\n"
            f"🔥 <b>Edge Détecté :</b> `+{ai_edge*100:.1f}%`\n"
            f"🧬 <b>Synergie SSI :</b> `{ssi_score}/100`\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
        )
        
        if ai_thoughts:
            text += "📌 <b>NOTES DE VALIDATION :</b>\n"
            for t in ai_thoughts[:2]:
                text += f"▪️ {t}\n"
            text += "━━━━━━━━━━━━━━━━━━━━━━\n"

        source_icon = "⚡" if "Elite" in source else "🛡️"
        text += (
            f"✅ <b>STATUT : FEU VERT (CONFIRMED)</b>\n"
            f"{source_icon} <b>SOURCE : {source.upper()}</b>\n"
            f"💰 <i>Mise Recommandée : {min(3.0, 1.0 + ai_edge*10)}% Bankroll</i>"
        )

        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Confirmed Syndicate Alert Error: {e}")

def notify_syndicate_combo(match_data: dict, side_pick: str, total_pick: str, opening_odd: float, current_odd: float, combo_odd: float, ai_thoughts: Optional[List[str]] = None):
    """
    Syndicate Combo Alert: Same Game Parlay.
    Combines Syndicate market movement with AI value on totals.
    """
    try:
        home_team = match_data.get('home_team', 'Equipe A')
        away_team = match_data.get('away_team', 'Equipe B')
        
        text = (
            f"🚀 <b>SYNDICAT COMBO : SAME GAME PARLAY</b> 🚀\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"✅ <b>SÉLECTION 1 :</b> {side_pick} (Smart Money)\n"
            f"✅ <b>SÉLECTION 2 :</b> {total_pick} (Value IA)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📉 <b>CHUTE DÉTECTÉE :</b> {opening_odd:.2f} ➡️ {current_odd:.2f}\n"
            f"💎 <b>COTE COMBO TOTAL : @{combo_odd:.2f}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
        )
        
        if ai_thoughts:
            text += "🧠 <b>ANALYSE DE SYNERGIE :</b>\n"
            for t in ai_thoughts:
                text += f"▪️ {t}\n"
            text += "━━━━━━━━━━━━━━━━━━━━━━\n"

        text += (
            f"🔥 <i>L'IA confirme la correlation entre le flux monétaire et le scénario de buts.</i>\n"
            f"💰 <i>Mise Conseillée : 1.5% Bankroll</i>"
        )
        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Syndicate Combo Alert Error: {e}")

def notify_surebet(surebet):
    """
    Sends a specialized notification for a Surebet (arbitrage opportunity).
    Explicitly labels outcomes for clarity (Victoire/Match Nul).
    """
    try:
        # Try to extract team names from "Team A vs Team B"
        match_str = surebet.get('match', 'Match Inconnu')
        if ' vs ' in match_str:
            home_t, away_t = match_str.split(' vs ')
        else:
            home_t, away_t = "Domicile", "Extérieur"

        msg = (
            f"🚀 <b>SUREBET DÉTECTÉ (PROFIT GARANTI)</b> 🚀\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏟️ <b>MATCH :</b> {match_str}\n"
            f"🏆 <b>LIGUE :</b> {surebet.get('league', 'N/A')}\n"
            f"💰 <b>PROFIT : +{surebet['profit']:.2f}%</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📊 <b>CONSIGNES DE MISE (POUR 100€) :</b>\n"
            f"🏠 <b>Victoire {home_t} (1) :</b> @{surebet['outcomes']['home']['odds']} ({surebet['outcomes']['home']['bookie']}) ➡️ <b>{surebet['outcomes']['home']['stake']:.2f}€</b>\n"
            f"⚖️ <b>Match Nul (X) :</b> @{surebet['outcomes']['draw']['odds']} ({surebet['outcomes']['draw']['bookie']}) ➡️ <b>{surebet['outcomes']['draw']['stake']:.2f}€</b>\n"
            f"✈️ <b>Victoire {away_t} (2) :</b> @{surebet['outcomes']['away']['odds']} ({surebet['outcomes']['away']['bookie']}) ➡️ <b>{surebet['outcomes']['away']['stake']:.2f}€</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚠️ <i>Misez exactement les montants indiqués pour garantir le profit.</i>"
        )
        threading.Thread(target=send_telegram_alert, args=(msg,)).start()
    except Exception as e:
        print(f"Error in notify_surebet: {e}")

def notify_ultimate_elite(match_data: dict, ssi_score: int, pick: str, total: Optional[dict], ai_thoughts: List[str]):
    """
    The 'Ultimate Elite' Alert for SSI > 92.
    Maximum confidence tier for 90%+ Win Rate target.
    """
    try:
        home_team = match_data['teams']['home']['name']
        away_team = match_data['teams']['away']['name']
        
        pick_label = pick
        if pick == "DOMICILE": pick_label = f"🏠 {home_team} (DOMICILE)"
        elif pick == "EXTÉRIEUR": pick_label = f"🚀 {away_team} (EXTÉRIEUR)"
        elif pick == "NUL": pick_label = "🤝 MATCH NUL"
        
        text = (
            f"👑💎 <b>ULTIMATE ELITE : SNIPER V32</b> 💎👑\n"
            f"<i>Indice de Synergie : {ssi_score}/100 🔥🔥🔥</i>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
            f"📅 <b>Kick-off:</b> {match_data['fixture']['date']}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🚀 <b>SIGNAL : {pick_label}</b> 🚀\n"
        )
        
        if total:
            text += f"➕ <b>EXTRA VALUE : {total['label']}</b>\n"
            
        text += (
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🧠 <b>ANALYSE DE FUSION ELITE :</b>\n"
        )
        for t in ai_thoughts[:4]:
            text += f"▪️ {t}\n"
            
        text += (
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 <b>CONFIANCE : ABSOLUE (90%+)</b>\n"
            f"💡 <i>Mise Recommandée : 3.5% Bankroll</i>\n"
            f"⚠️ <i>Signal rare. Exécution prioritaire recommandée.</i>"
        )
        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Ultimate Elite Alert Error: {e}")

def notify_sniper_elite(match_data: dict, ssi_score: int, pick: str, total: Optional[dict], ai_thoughts: List[str]):
    """
    The 'Golden Ticket' Alert for SSI > 85.
    Ultra-Selective / Ultra-Confident signal.
    """
    try:
        home_team = match_data['teams']['home']['name']
        away_team = match_data['teams']['away']['name']
        
        # UI Elements for the Golden Ticket
        stars = "⭐" * (ssi_score // 20)
        
        pick_label = pick
        if pick == "DOMICILE": pick_label = f"🏠 {home_team} (DOMICILE)"
        elif pick == "EXTÉRIEUR": pick_label = f"🚀 {away_team} (EXTÉRIEUR)"
        elif pick == "NUL": pick_label = "🤝 MATCH NUL"
        
        text = (
            f"🏆🥇 <b>SNIPER ELITE : GOLDEN TICKET</b> 🥇🏆\n"
            f"<i>Indice de Synergie : {ssi_score}/100 {stars}</i>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
            f"📅 <b>Kick-off:</b> {match_data['fixture']['date']}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔥 <b>SIGNAL : {pick_label}</b>\n"
        )
        
        if total:
            text += f"➕ <b>CORRÉLATION : {total['label']}</b>\n"
            
        text += (
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🧠 <b>POURQUOI CE SIGNAL EST ELITE ?</b>\n"
        )
        for t in ai_thoughts[:3]: # Keep it concise
            text += f"✔️ {t}\n"
            
        text += (
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 <b>CONFIANCE : MAXIMALE (80-90% WIN)</b>\n"
            f"💡 <i>Mise Conseillée : {3.0 if ssi_score > 90 else 2.0}% Bankroll</i>\n"
        )
        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Sniper Elite Alert Error: {e}")

def notify_sniper_goals(
    match_data: dict,
    gsi_score: int,
    total_rec: dict,
    ai_thoughts: List[str],
    neutral_branding: bool = False,
):
    """
    High-confidence Over/Under alert using GSI.
    Si neutral_branding=True, pas de libellé « Elite / Sniper » (en attendant le classement par TR).
    """
    try:
        home_team = match_data['teams']['home']['name']
        away_team = match_data['teams']['away']['name']
        
        icon = "🔥⚽" if "Over" in total_rec['label'] else "🧱🛡️"
        stars = "⚡" * (gsi_score // 20)
        title = (
            f"🎯🥅 <b>SIGNAL BUTS (VALUE)</b> 🥅🎯\n"
            f"<i>Indice GSI : {gsi_score}/100 {stars}</i>\n"
            if neutral_branding
            else (
                f"🎯🥅 <b>SNIPER GOALS : ELITE TARGET</b> 🥅🎯\n"
                f"<i>Indice GSI : {gsi_score}/100 {stars}</i>\n"
            )
        )
        
        text = title + (
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"{icon} <b>SIGNAL BUTS : {total_rec['label']}</b>\n"
            f"📊 <b>Cote :</b> {total_rec['odd']} | <b>Edge :</b> {total_rec['edge']*100:.1f}%\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🧠 <b>ANALYSE STRATÉGIQUE :</b>\n"
        )
        
        # Filter thoughts related to goals
        goal_thoughts = [t for t in ai_thoughts if any(x in t.lower() for x in ["but", "over", "under", "marché", "chaos", "fusion"])]
        for t in goal_thoughts[:3]:
            text += f"▪️ {t}\n"
            
        text += (
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 <b>CONFIANCE : HAUTE</b>\n"
            f"💡 <i>Mise Recommandée : 1.5% Bankroll</i>\n"
        )
        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Sniper Goals Alert Error: {e}")

def notify_live_sniper(match_data: dict, current_score: str, elapsed: int, ai_prob_not_lose: float, thoughts: Optional[List[str]] = None):
    """
    Specialized alert for LIVE matches where an underdog is performing better than expected,
    and the market potentially hasn't adjusted (Live Sniper).
    """
    try:
        home_team = match_data['teams']['home']['name']
        away_team = match_data['teams']['away']['name']
        
        text = (
            f"🎯 <b>LIVE SNIPER DETECTÉ !</b> 🎯\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
            f"⏳ <b>Minute:</b> {elapsed}' | <b>Score:</b> {current_score}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💡 <b>Prono IA (In-Play):</b> Double Chance Underdog\n"
            f"📊 <b>Proba IA 'Ne Pas Perdre':</b> {ai_prob_not_lose*100:.1f}%\n"
            f"⚠️ <i>L'IA détecte une anomalie : La cote du favori est 'collante' (ne baisse pas assez) malgré le score.</i>\n\n"
        )
        
        if thoughts:
            text += "🧠 <b>ANALYSE LIVE :</b>\n"
            for t in thoughts:
                text += f"▪️ {t}\n"
            text += "━━━━━━━━━━━━━━━━━━━━━━\n"

        text += f"\n💰 <i>Opportunité Live Détectée via Markov Simul.</i>"
        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Live Sniper Alert Error: {e}")

def notify_valuebet_async(match_data: dict, prob_cache: dict, edge: float, recommended_stake_pct: float, pick: str, mc_results: Optional[Dict[Any, Any]] = None, tier: str = "classic", ai_thoughts: Optional[List[str]] = None, is_final: bool = False, consistent_score: Optional[str] = None, recommended_total: Optional[Dict[Any, Any]] = None, ssi_score: int = 60, source: str = "Odds API"):
    """
    Formats the message and triggers the background thread.
    Now includes Markov Live Engine analysis if available, with dedicated tier templates.
    """
    try:
        home_team = match_data['teams']['home']['name']
        away_team = match_data['teams']['away']['name']
        fixture_time = match_data['fixture']['date']
        
        # Determine odds context (support both normalized keys and legacy Home/Away/Draw)
        odds_dict = match_data.get('_best_odds', {}) or {}
        target_odd = 0.0
        if pick == "HOME":
            target_odd = float(
                odds_dict.get("home_win")
                or odds_dict.get("Home")
                or odds_dict.get("home")
                or 0
            )
        elif pick == "AWAY":
            target_odd = float(
                odds_dict.get("away_win")
                or odds_dict.get("Away")
                or odds_dict.get("away")
                or 0
            )
        else:
            target_odd = float(
                odds_dict.get("draw")
                or odds_dict.get("Draw")
                or 0
            )
        
        target_prob = 0
        if pick == "HOME": target_prob = prob_cache.get('home_win', 0)
        elif pick == "AWAY": target_prob = prob_cache.get('away_win', 0)
        elif pick == "DRAW": target_prob = prob_cache.get('draw', 0)
        
        header = "🟢 <b>PRÉ-ALERTE IA</b> 🟢"
        if is_final:
            header = "🚀💎 <b>FEU VERT FINAL : SNIPER</b> 💎🚀\n<i>(Compositions Officielles Confirmées)</i>"

        # Categorical Score Integration
        score_line = consistent_score if consistent_score else (mc_results.get("predicted_score", "1-1") if mc_results else "1-1")

        # Build the text based on Tier
        if tier == "premium":
            text = (
                f"{header}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
                f"📅 <b>Heure:</b> {fixture_time}\n"
                f"🎯 <b>Score Projeté:</b> {score_line}\n"
                f"🧬 <b>Synergie IA:</b> {ssi_score}/100\n"
            )
            if mc_results and "advanced_metrics" in mc_results:
                text += (
                    f"⌛ <b>Scénario Live Engine:</b> L'IA a simulé 10 000 multivers.\n"
                    f"Pression d'attaque moyenne: {mc_results['advanced_metrics']['avg_h_goals']:.1f} vs {mc_results['advanced_metrics']['avg_a_goals']:.1f} xG.\n"
                )
            text += (
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"💰 <b>Pari Recommandé:</b> {pick} WIN\n"
                f"📊 <b>Probabilité Mathématique:</b> {target_prob*100:.1f}%\n"
                f"📈 <b>Cote Bookmaker:</b> {target_odd:.2f}\n"
                f"🔥 <b>AVANTAGE (EDGE):</b> +{edge*100:.1f}%\n"
            )
            
        elif tier == "semi-premium":
            text = (
                f"{header.replace('SNIPER', 'DEEP INTEL')}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
                f"📅 <b>Heure:</b> {fixture_time}\n"
                f"🎯 <b>Score Projeté:</b> {score_line}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"💰 <b>Pari Recommandé:</b> {pick} WIN\n"
                f"📊 <b>Probabilité IA:</b> {target_prob*100:.1f}%\n"
                f"📈 <b>Cote Bookmaker:</b> {target_odd:.2f}\n"
                f"🔥 <b>EDGE:</b> +{edge*100:.1f}%\n"
            )
            
        elif tier == "giant_killer":
            text = (
                f"👹 <b>PIÈGE IA : GIANT KILLER</b> 👹\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🏟️ <b>Terrain:</b> {home_team} vs {away_team}\n"
                f"📅 <b>Kick-off:</b> {fixture_time}\n"
                f"🎯 <b>Score Projeté:</b> {score_line}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🔥 <b>PRONO CHOC :</b> {pick if pick else 'Valeur Détectée'}\n"
                f"📊 <b>Probabilité IA:</b> {target_prob*100:.1f}%\n"
                f"📈 <b>Cote Outsider:</b> {target_odd:.2f}\n"
                f"💎 <b>EDGE MASSIF:</b> +{edge*100:.1f}%\n"
            )

        elif tier == "unclassified":
            # Pas de rang « premium/elite » : signal brut ; futur classement par taux de réussite.
            text = (
                f"📌 <b>SIGNAL VALEUR (non classé)</b>\n"
                f"<i>Classement par taux de réussite à venir — pas de tier SSI pour l’instant.</i>\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
                f"📅 <b>Heure:</b> {fixture_time}\n"
                f"🎯 <b>Score Projeté:</b> {score_line}\n"
                f"🧬 <b>Indice synergie (info):</b> {ssi_score}/100\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
            )
            if pick:
                text += (
                    f"💰 <b>Pari recommandé:</b> {pick} WIN\n"
                    f"📊 <b>Probabilité IA:</b> {target_prob*100:.1f}%\n"
                    f"📈 <b>Cote:</b> {target_odd:.2f}\n"
                    f"🔥 <b>EDGE:</b> +{edge*100:.1f}%\n"
                )
            
        else: # classic
            text = (
                f"{header.replace('SNIPER', 'RADAR IA')}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"⚽ <b>Match:</b> {home_team} vs {away_team}\n"
                f"📅 <b>Heure:</b> {fixture_time}\n"
                f"🎯 <b>Score Projeté:</b> {score_line}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
            )
            if pick:
                text += (
                    f"💰 <b>Pari Recommandé:</b> {pick} WIN\n"
                    f"📊 <b>Probabilité IA:</b> {target_prob*100:.1f}%\n"
                    f"📈 <b>Cote Bookmaker:</b> {target_odd:.2f}\n"
                    f"🔥 <b>EDGE:</b> +{edge*100:.1f}%\n"
                )

        # TOTAL RECOMMANDÉ (Dynamic Over/Under/BTTS)
        if recommended_total and recommended_total.get("edge", 0) > 2.0:
            text += (
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"⭐ <b>VALUE TOTAL: {recommended_total['label']}</b> ⭐\n"
                f"📊 <b>Proba:</b> {recommended_total['prob']*100:.1f}% | <b>Cote:</b> {recommended_total['odd']:.2f}\n"
                f"🔥 <b>Avantage Stat:</b> +{recommended_total['edge']:.1f}%\n"
            )

        # Add AI Thoughts section if present
        if ai_thoughts:
            text += "\n🧠 <b>AI THOUGHTS (ANALYSE) :</b>\n"
            for thought in ai_thoughts:
                text += f"▪️ {thought}\n"
            text += "━━━━━━━━━━━━━━━━━━━━━━\n"

        source_icon = "⚡" if "Elite" in source else "🛡️"
        if tier in ["premium", "semi-premium"]:
            text += f"\n💡 <i>Mise Kelly Sécurisée: {recommended_stake_pct*100:.2f}%</i>\n"
            text += f"{source_icon} <b>SOURCE : {source.upper()}</b>\n"
        elif tier == "unclassified":
            text += f"\n💡 <i>Mise indicielle: {recommended_stake_pct*100:.2f}% bankroll (classement TR à calibrer).</i>\n"
            text += f"{source_icon} <b>SOURCE : {source.upper()}</b>\n"
        elif tier == "classic":
            text += f"\n💡 <i>Rejoignez le réseau Premium pour des signaux sécurisés.</i>\n"
            text += f"{source_icon} <b>SOURCE : {source.upper()}</b>\n"

        
        t = threading.Thread(target=send_telegram_alert, args=(text,))
        t.start()
    except Exception as e:
        print(f"Telegram formatting error: {e}")

def send_daily_slip(analyzed_cache: dict):
    """
    Scans the cache for matches happening today and creates optimized combinatorial tickets
    using the Portfolio Optimizer.
    """
    from datetime import datetime, timezone
    from portfolio_optimizer import optimize_portfolio
    
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    portfolios = optimize_portfolio(analyzed_cache)
    
    if not portfolios:
        print("Aucun combiné optimisé trouvé pour aujourd'hui.")
        return
        
    text = (
        f"🏆 <b>ALGORITHME DE PORTEFEUILLE (COMBINÉS)</b> 🏆\n"
        f"📅 {today_str}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )
    
    for i, combo in enumerate(portfolios, 1):
        num_legs = len(combo['legs'])
        text += f"<b>🎟️ TICKET {i} ({num_legs} Matchs)</b>\n"
        for leg in combo['legs']:
            text += f"▪ {leg['home']} - {leg['away']} | <b>{leg['pick']}</b> (@{leg['odds']:.2f})\n"
            
        text += (
            f"📈 <b>Cote Totale:</b> @{combo['combo_odds']:.2f}\n"
            f"💎 <b>EV Combiné:</b> +{combo['combo_ev']:.2f}%\n"
            f"💰 <b>Mise (Kelly):</b> {combo['suggested_stake']:.2f}% Bankroll\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
        )
        
    text += f"<i>*Stratégie générée par IA Mathématique (Fractional Kelly)</i>"
    if any(c.get("edge_fill_fallback") for c in portfolios):
        text += "\n<i>⚠️ Au moins un ticket Équilibre/Value : picks sous le seuil EV — remplissage « meilleur edge dispo ».</i>"

    threading.Thread(target=send_telegram_alert, args=(text,)).start()


def send_weekly_combo_slip(analyzed_cache: dict, lookahead_days: Optional[int] = None):
    """
    Nouvelle alerte Telegram : mêmes 3 profils (Très safe / Équilibre / Value) que le quotidien,
    mais sur une fenêtre de jours glissants (défaut 7). N’altère pas send_daily_slip.

    Env: WEEKLY_COMBO_LOOKAHEAD_DAYS (défaut 7) si lookahead_days est None.
    """
    from datetime import datetime, timezone

    if lookahead_days is None:
        try:
            lookahead_days = int(os.getenv("WEEKLY_COMBO_LOOKAHEAD_DAYS", "7"))
        except ValueError:
            lookahead_days = 7
    lookahead_days = max(1, min(int(lookahead_days), 14))

    from portfolio_optimizer import optimize_portfolio

    portfolios = optimize_portfolio(analyzed_cache, lookahead_days=lookahead_days)

    if not portfolios:
        print(f"Aucun combiné optimisé pour la fenêtre {lookahead_days}j.")
        return

    now = datetime.now(timezone.utc)
    start = now.strftime("%Y-%m-%d")
    from datetime import timedelta as _td

    end_str = (now + _td(days=lookahead_days)).strftime("%Y-%m-%d")

    text = (
        f"📆 <b>CARNET COMBINÉS SEMAINE</b>\n"
        f"<i>Nouvelle alerte — préparation {lookahead_days} jours (UTC)</i>\n"
        f"🗓️ Du <b>{start}</b> au <b>{end_str}</b> — généré {now.strftime('%Y-%m-%d %H:%M')} UTC\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )

    for i, combo in enumerate(portfolios, 1):
        num_legs = len(combo["legs"])
        text += f"<b>🎟️ SEMAINE — Ticket {i} ({num_legs} matchs)</b>\n"
        for leg in combo["legs"]:
            ds = leg.get("date_short") or ""
            ds_prefix = f"{ds} · " if ds else ""
            text += (
                f"▪ {ds_prefix}{leg['home']} - {leg['away']} | <b>{leg['pick']}</b> (@{leg['odds']:.2f})\n"
            )
        text += (
            f"📈 <b>Cote totale:</b> @{combo['combo_odds']:.2f}\n"
            f"💎 <b>EV combiné:</b> +{combo['combo_ev']:.2f}%\n"
            f"💰 <b>Mise (indicative):</b> {combo['suggested_stake']:.2f}% bankroll\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
        )

    text += (
        "<i>Même moteur que l’alerte journalière, fenêtre élargie. "
        "Ne remplace pas l’alerte du jour.</i>"
    )
    if any(c.get("edge_fill_fallback") for c in portfolios):
        text += "\n<i>⚠️ Au moins un ticket Équilibre/Value : picks sous le seuil EV — remplissage.</i>"
    threading.Thread(target=send_telegram_alert, args=(text,)).start()

def notify_alpha_predator_alert(match_data: dict, market: str, current_odd: float, z_score: float, velocity: float, explanation: str):
    """
    🚨 ALPHA PREDATOR ALERT 🚨
    High-intensity syndicate movement with NO PUBLIC EXPLANATION.
    """
    try:
        home_team = match_data.get('home_team', 'Equipe A')
        away_team = match_data.get('away_team', 'Equipe B')
        
        # Urgency based on Z-Score magnitude
        urgency = "🔴 <b>CRITICAL ASYMMETRY</b>" if z_score < -4 else "🚨 <b>SYNDICATE ANOMALY</b>"
        
        text = (
            f"🚨 <b>ALPHA PREDATOR : {home_team} vs {away_team}</b> 🚨\n"
            f"<i>Move Indice : {abs(z_score):.1f}σ (Sigma Deviation)</i>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🎯 <b>MARCHÉ :</b> `{market}`\n"
            f"📈 <b>Cote :</b> `{current_odd:.2f}`\n"
            f"📊 <b>VÉLOCITÉ :</b> `{velocity:.1f}% / update`\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🔍 <b>VÉRIFICATION CONTEXTUELLE :</b>\n"
            f"▪️ Statut : <code>PURE SYNDICATE</code>\n"
            f"▪️ News : <i>{explanation}</i> (Silence Radio)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"{urgency}\n"
            f"⚡ <b>ALPHA : INFORMED MONEY DETECTED</b>\n"
            f"💰 <i>Mise Recommandée : {min(4.0, 1.5 + abs(z_score)*0.5)}% Bankroll</i>"
        )
        
        threading.Thread(target=send_telegram_alert, args=(text,)).start()
    except Exception as e:
        print(f"Alpha Predator Alert Error: {e}")

def notify_alpha_combo(combos: List[Dict[str, Any]]):
    """
    Sends the Best Alpha Combos (Pure Syndicate Mix).
    """
    if not combos: return
    
    text = (
        f"🦅 <b>ALPHA-PREDATOR : BLACK SWAN COMBOS</b> 🦅\n"
        f"<i>Filtering out 95% of market noise - Pure Syndicate Activity Only</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )
    
    for i, combo in enumerate(combos, 1):
        text += f"<b>🎟️ ALPHA {combo['type']} (Avg Z: {combo['avg_z']})</b>\n"
        for pick in combo['picks']:
            text += f"▪ {pick['match']} | <b>{pick['market']}</b> (@{pick['velocity']:.1f}% Velocity)\n"
            
        text += f"📉 <b>Statût :</b> <code>PURE ALPHA</code> (Zero News Explanation)\n"
        text += f"━━━━━━━━━━━━━━━━━━━━━━\n"
        
    text += f"⚡ <i>Ces combinés exploitent exclusivement l'asymétrie d'information.</i>"
    
    threading.Thread(target=send_telegram_alert, args=(text,)).start()
