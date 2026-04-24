import json
import os
from datetime import datetime

class PreviewGenerator:
    @staticmethod
    def generate_preview(match_id, data_store):
        """
        Generates a professional executive summary for a match based on analyzed data.
        """
        match = data_store.get("analyzed_cache", {}).get(str(match_id))
        if not match:
            return None

        h_name = match.get("home_team")
        a_name = match.get("away_team")
        league = match.get("league")
        date_str = match.get("date")
        proba = match.get("proba", {})
        odds = match.get("odds", {})
        thoughts = match.get("ai_reasoning", [])
        tactical = match.get("tactical_dna", {})
        market_pressure = match.get("market_pressure", 0)
        steamer = match.get("steamer_data", {})

        # 1. Executive Summary
        favorite = h_name if proba.get("home_win", 0) > proba.get("away_win", 0) else a_name
        fav_prob = max(proba.get("home_win", 0), proba.get("away_win", 0)) * 100
        
        summary = f"{favorite} entre dans ce clash comme le favori statistique avec une probabilité de victoire de {fav_prob:.1f}%. "
        if steamer.get("sharp_action"):
            summary += "Le marché montre des signes clairs d'action 'Sharp' (argent professionnel), validant l'intérêt sur ce match. "
        
        # 2. Key Matchup Factors (Synthesized from AI Thoughts)
        factors = thoughts[:4] if thoughts else ["Analyse des données tactiques en cours..."]

        # 3. Tactical Outlook
        h_tactical = tactical.get("home", {}).get("macro_indexes", {})
        a_tactical = tactical.get("away", {}).get("macro_indexes", {})
        
        tactical_report = {
            h_name: PreviewGenerator._get_team_tactical_desc(h_name, h_tactical),
            a_name: PreviewGenerator._get_team_tactical_desc(a_name, a_tactical)
        }

        # 4. Prediction & Edge Analysis
        edge_msg = "Le marché semble correctement ajusté."
        syndicate = match.get("syndicate_report", {})
        
        # Priority 1: Elite Syndicate Signal
        if syndicate.get("decision") == "BET":
            edge_msg = f"🔥 ALERTE SYNDICAT : Opportunité Elite détectée sur {syndicate.get('best_pick')} (EV +{syndicate.get('ev')}%). Le modèle et le marché sont en harmonie."
            summary = f"🚨 RAPPORT PRIVILEGE : {summary} Les algorithmes de fond de couverture confirment un signal fort. "
        elif market_pressure > 0.08:
            edge_msg = f"L'IA détecte une sous-estimation du favori par le marché (Pression: {market_pressure*100:.1f}%). La cote actuelle présente une valeur mathématique."
        elif market_pressure < -0.08:
            edge_msg = "Le marché est gonflé par le volume public. Prudence recommandée sur le favori nominal."

        consensus = PreviewGenerator._get_market_consensus(proba, steamer)
        
        # Map Syndicate to legacy risk_management field for UI consistency
        risk_management = {}
        if syndicate.get("decision") == "BET":
            risk_management = {
                "stake_percent": syndicate.get("kelly_stake", 1.0),
                "stake_amount": (syndicate.get("kelly_stake", 1.0) / 100.0) * 1000.0,
                "edge": syndicate.get("ev", 0.0),
                "recommendation": f"ELITE: {syndicate.get('best_pick')}"
            }

        h_stats = match.get("h_stats", {})
        a_stats = match.get("a_stats", {})
        
        def norm(val, max_val):
            return min(100, max(0, (val / max_val) * 100))
            
        tactical_dimensions = [
            {
                "subject": "Attaque",
                "home": norm(h_stats.get("goals_scored", 1.5), 3.0),
                "away": norm(a_stats.get("goals_scored", 1.5), 3.0),
                "fullMark": 100
            },
            {
                "subject": "Défense",
                "home": norm(3.0 - h_stats.get("goals_conceded", 1.5), 3.0),
                "away": norm(3.0 - a_stats.get("goals_conceded", 1.5), 3.0),
                "fullMark": 100
            },
            {
                "subject": "Contrôle",
                "home": h_stats.get("possession", 50.0),
                "away": a_stats.get("possession", 50.0),
                "fullMark": 100
            },
            {
                "subject": "Intensité",
                "home": norm(h_stats.get("shots_on_target", 4.0), 8.0),
                "away": norm(a_stats.get("shots_on_target", 4.0), 8.0),
                "fullMark": 100
            },
            {
                "subject": "Dynamique",
                "home": h_stats.get("form", 0.5) * 100,
                "away": a_stats.get("form", 0.5) * 100,
                "fullMark": 100
            }
        ]

        report = {
            "title": f"Preview Analytics: {h_name} vs {a_name}",
            "meta": {
                "league": league,
                "date": date_str,
                "venue": "Stade Local" # Would need stadium data integration
            },
            "executive_summary": summary,
            "betting_odds": odds,
            "key_factors": factors,
            "tactical_outlook": tactical_report,
            "predicted_tactics": match.get("predicted_tactics", {}),
            "tactical_dimensions": tactical_dimensions,
            "risk_management": risk_management,
            "prediction_edge": {
                "ai_direction": favorite,
                "edge_commentary": edge_msg,
                "market_consensus": consensus,
                "risk_factor": "La variance des simulations reste le facteur principal dans ce type de confrontation."
            }
        }

        return report

    @staticmethod
    def _get_market_consensus(proba, steamer):
        """
        Determines if the professional market alignment validates the AI prediction.
        """
        if not steamer:
            return "NEUTRE (Pas de données syndicate)"
            
        p_h, p_d, p_a = proba.get("home_win", 0), proba.get("draw", 0), proba.get("away_win", 0)
        ai_pick = "home" if p_h > p_a and p_h > p_d else ("away" if p_a > p_h and p_a > p_d else "draw")
        
        drop_h = steamer.get("drop_home", 0)
        drop_a = steamer.get("drop_away", 0)
        
        if ai_pick == "home":
            if drop_h > 0.05: return "🟢 CONFIRMATION (Syndicats alignés sur le favori)"
            if drop_h < -0.05: return "🔴 DIVERGENCE (Argent Sharp contre le favori)"
        elif ai_pick == "away":
            if drop_a > 0.05: return "🟢 CONFIRMATION (Syndicats alignés sur l'outsider)"
            if drop_a < -0.05: return "🔴 DIVERGENCE (Le marché rejette l'outsider)"
            
        return "🟡 NEUTRE (Mouvements de marché marginaux)"

    @staticmethod
    def _get_team_tactical_desc(name, indexes):
        dom = indexes.get("domination", 1.0)
        trans = indexes.get("transition_danger", 1.0)
        tiki = indexes.get("tiki_taka_trap", 1.0)
        
        if dom > 1.3: return f"{name} devrait dominer la possession et presser haut pour forcer les erreurs."
        if trans > 1.3: return f"{name} s'appuiera probablement sur un bloc médian et la vitesse de ses ailiers en contre-attaque."
        if tiki > 1.3: return f"{name} risque de s'enfermer dans une possession stérile s'il ne trouve pas de verticalité."
        return f"{name} présente un profil équilibré sans asymétrie tactique majeure détectée."


