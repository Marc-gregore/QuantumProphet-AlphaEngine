import math

def generate_match_prognostic(h_name, a_name, xg_home, xg_away, mc_results, p_home, p_draw, p_away, exact_score=None, recommended_total=None):
    """
    Generates a short analytical text predicting the match narrative 
    based on expected goals, probabilities, and Monte Carlo exact score.
    """
    # Identify favorites
    if p_home > p_away and p_home > 0.45:
        favorite = h_name
        underdog = a_name
        fav_xg = xg_home
        und_xg = xg_away
        fav_prob = p_home
    elif p_away > p_home and p_away > 0.45:
        favorite = a_name
        underdog = h_name
        fav_xg = xg_away
        und_xg = xg_home
        fav_prob = p_away
    else:
        favorite = None
        
    if exact_score is None:
        exact_score = mc_results.get("predicted_score", "1-1")
        
    advanced = mc_results.get("advanced_metrics", {})
    upset_prob = advanced.get("underdog_upset_probability", 0) * 100
    
    red_home = advanced.get("red_card_simulated_impact_home", 0)
    red_away = advanced.get("red_card_simulated_impact_away", 0)
    red_card_risk = max(red_home, red_away) * 100
    
    metrics = mc_results.get("advanced_metrics", {})
    stability = metrics.get("strategic_stability_score", 0.85)
    noise = metrics.get("xg_noise_factor", 0.12)
    
    # Ensure stability/noise are valid numbers (robustness fix)
    if not isinstance(stability, (int, float)): stability = 0.85
    if not isinstance(noise, (int, float)): noise = 0.12
    
    if favorite:
        narrative = f"L'IA favorise nettement {favorite} avec {math.floor(fav_prob*100)}% de chances de victoire (xG projeté: {round(fav_xg, 2)} contre {round(und_xg, 2)}). "
        narrative += f"Le score le plus probable est de {exact_score}. "
        if underdog and upset_prob > 20:
            narrative += f"Attention : {underdog} conserve {round(upset_prob, 1)}% de probabilité de surprise."
    else:
        num_draw = math.floor(p_draw*100)
        narrative = f"Rencontre équilibrée entre {h_name} (xG: {round(xg_home, 2)}) et {a_name} (xG: {round(xg_away, 2)}). "
        narrative += f"Probabilité de nul à {num_draw}%, score projeté {exact_score}. "
        
    # --- STRATEGIC INSIGHT ---
    if stability < 0.75:
        narrative += " 🛡️ Scénario Tactique : Match à haute intensité et transitions rapides détecté, ce qui augmente l'imprévisibilité."
    elif stability >= 0.90:
        narrative += " 🔒 Scénario Tactique : Gros verrouillage tactique attendu. Les entraîneurs devraient privilégier le contrôle."

    if recommended_total and (recommended_total.get("edge", 0) > 0.02 or recommended_total.get("adjusted_edge", 0) > 0.02):
        narrative += f" 💎 Validation Stratégique : L'IA valide le marché {recommended_total['label']} comme la meilleure option réaliste."
        
    if red_card_risk >= 7:
        narrative += " ⚠️ Risque de carton rouge élevé simulé."
        
    return narrative

def generate_post_mortem_failure(fixture_id, predicted_winner, actual_winner, xg_diff):
    """
    Generates an excuse/post-mortem for why the AI failed a prediction, 
    designed to be powered by actual match events (placeholder implementation for frontend parsing).
    """
    # Ce point sera étendu avec l'API Sports Endpoint "Events" pour récupérer les vrais cartons rouges
    if abs(xg_diff) > 1.0:
        return f"Autopsie : Le modèle prédisait {predicted_winner} vainqueur avec certitude, mais le football reste imprévisible. Des événements disruptifs (carton rouge, contre-performance majeure) ont inversé l'ascendant statistique."
    return f"Autopsie : Match très serré. {predicted_winner} n'a pas réussi à matérialiser son léger avantage statistique face à {actual_winner}."

