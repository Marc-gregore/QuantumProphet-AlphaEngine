import numpy as np
import os

# ============================================================
# MONTE CARLO ENGINE - V3.0 (Pro Edition)
# Upgrades:
#   1. Dynamic Cryptographic Seed (os.urandom) per run
#   2. Hierarchical xG Noise (lambda sampled from Normal dist)
#   3. Dixon-Coles score correction for low-scoring outcomes
#   4. League-specific Rho factors
# ============================================================

NUM_SIMULATIONS = 100000

# League-specific correlation factors (Dixon-Coles Rho)
LEAGUE_RHOS = {
    39: 0.15,  # EPL
    140: 0.18, # La Liga
    135: 0.22, # Serie A
    61: 0.18,  # Ligue 1
    62: 0.25,  # Ligue 2
    78: 0.12,  # Bundesliga
    2: 0.10,   # UCL
}

# Dispersion factor (Alpha): Higher = more "over-dispersion" (more variance than Poisson)
# Football is naturally over-dispersed (alpha around 0.1 to 0.2)
DEFAULT_DISPERSION = 0.15


def run_monte_carlo_simulation(
    xg_home: float,
    xg_away: float,
    league_id: int = 0,
    h_rest_days: int = 7,
    a_rest_days: int = 7,
    h_dna: dict = None,
    a_dna: dict = None,
    num_simulations: int = NUM_SIMULATIONS
):
    """
    ULTIMATE Monte Carlo Engine - V4.0
    Statistically superior with Gamma-Poisson (Negative Binomial) over-dispersion.
    100% Vectorized for massive performance.
    """

    # â”€â”€ 0. Dynamic Seed â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    entropy = int.from_bytes(os.urandom(8), "big")
    rng = np.random.default_rng(entropy)

    # â”€â”€ 1. Fatigue Model â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    def fatigue_multiplier(days: int) -> float:
        if days <= 2: return 0.75
        if days == 3: return 0.88
        if days == 4: return 0.95
        return 1.0

    xg_home = max(0.05, xg_home * fatigue_multiplier(h_rest_days))
    xg_away = max(0.05, xg_away * fatigue_multiplier(a_rest_days))

    # â”€â”€ 2. Tactical Chaos (Dispersion Tuning) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    dispersion = DEFAULT_DISPERSION
    strategic_stability = 0.85

    if h_dna and a_dna:
        h_idx = h_dna.get("macro_indexes", h_dna.get("situational_profiles", {}).get("all", {}).get("macro_indexes", {}))
        a_idx = a_dna.get("macro_indexes", a_dna.get("situational_profiles", {}).get("all", {}).get("macro_indexes", {}))
        
        h_trans = h_idx.get("transition_danger", 0.1)
        a_trans = a_idx.get("transition_danger", 0.1)
        chaos_factor = (h_trans + a_trans) / 0.2
        
        # Chaos increases dispersion (finer tail)
        if chaos_factor > 1.4:
            dispersion *= 1.4
            strategic_stability -= 0.15
        elif chaos_factor < 0.7:
            dispersion *= 0.8
            strategic_stability += 0.05
        
        h_agg = h_idx.get("agressiveness", 1.0)
        a_agg = a_idx.get("agressiveness", 1.0)
        if (h_agg + a_agg) > 2.5:
            dispersion *= 1.15

    rho = LEAGUE_RHOS.get(league_id, 0.18)

    # â”€â”€ 3. Hierarchical Gamma-Poisson Sampling â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # A Gamma-Poisson mixture results in a Negative Binomial distribution,
    # which is the gold standard for over-dispersed goal data.
    def sample_gamma_lambdas(mean_xg, disp, n):
        # In Gamma(shape, scale) terms for compounding Poisson:
        # shape (k) = 1 / dispersion
        # scale (theta) = mean_xg * dispersion
        shape = 1.0 / max(0.01, disp)
        scale = mean_xg * disp
        return rng.gamma(shape=shape, scale=scale, size=n)

    lam_h_samples = sample_gamma_lambdas(xg_home, dispersion, num_simulations)
    lam_a_samples = sample_gamma_lambdas(xg_away, dispersion, num_simulations)

    # â”€â”€ 4. HT / 2H Split (Vectorized Bivariate Poisson Approximation) â”€â”€â”€â”€â”€â”€
    ht_weight = 0.42

    def simulate_bivariate_poisson(l_h, l_a, share, n):
        # Shared shock term for correlation
        shock = rng.poisson(lam=share, size=n)
        return rng.poisson(lam=np.maximum(0.01, l_h - share)) + shock, \
               rng.poisson(lam=np.maximum(0.01, l_a - share)) + shock

    h_ht, a_ht = simulate_bivariate_poisson(lam_h_samples * ht_weight, lam_a_samples * ht_weight, rho * 0.5, num_simulations)
    h_2h, a_2h = simulate_bivariate_poisson(lam_h_samples * (1 - ht_weight), lam_a_samples * (1 - ht_weight), rho * 0.5, num_simulations)

    home_goals = h_ht + h_2h
    away_goals = a_ht + a_2h

    # â”€â”€ 5. Dixon-Coles Correction (FULLY VECTORIZED) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # Instead of Python loop, we use boolean masking for (0,0), (0,1), (1,0), (1,1)
    mu_h = lam_h_samples
    mu_a = lam_a_samples
    r_fact = rho * 0.8

    dc_w = np.ones(num_simulations)
    # (0,0)
    dc_w[(home_goals == 0) & (away_goals == 0)] = 1.0 - (mu_h * mu_a * r_fact)[(home_goals == 0) & (away_goals == 0)]
    # (0,1)
    dc_w[(home_goals == 0) & (away_goals == 1)] = 1.0 + (mu_h * r_fact)[(home_goals == 0) & (away_goals == 1)]
    # (1,0)
    dc_w[(home_goals == 1) & (away_goals == 0)] = 1.0 + (mu_a * r_fact)[(home_goals == 1) & (away_goals == 0)]
    # (1,1)
    dc_w[(home_goals == 1) & (away_goals == 1)] = 1.0 - r_fact

    dc_w = np.clip(dc_w, 0.001, 5.0)
    dc_w /= dc_w.sum()

    # Resample with V4 weights
    indices = rng.choice(num_simulations, size=num_simulations, p=dc_w)
    home_goals = home_goals[indices]
    away_goals = away_goals[indices]
    h_ht = h_ht[indices]
    a_ht = a_ht[indices]

    # â”€â”€ 6. Red Card Disruption â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    rc_mask = rng.random(num_simulations) < 0.10
    h_rc = rc_mask & (rng.random(num_simulations) < 0.5)
    a_rc = rc_mask & ~h_rc
    
    home_goals = np.where(h_rc, np.maximum(0, home_goals - 1), home_goals)
    away_goals = np.where(h_rc, away_goals + rng.poisson(0.3, num_simulations), away_goals)
    away_goals = np.where(a_rc, np.maximum(0, away_goals - 1), away_goals)
    home_goals = np.where(a_rc, home_goals + rng.poisson(0.3, num_simulations), home_goals)

    # â”€â”€ 7. Core Probabilities â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    n = num_simulations
    p_1 = np.mean(home_goals > away_goals)
    p_x = np.mean(home_goals == away_goals)
    p_2 = np.mean(home_goals < away_goals)

    total_goals = home_goals + away_goals
    p_over_2_5 = np.mean(total_goals >= 3)
    p_btts = np.mean((home_goals > 0) & (away_goals > 0))

    # â”€â”€ 8. HT/FT (Vectorized Mapping) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    # Results: Home=2, Draw=1, Away=0
    ht_res_code = np.where(h_ht > a_ht, 2, np.where(h_ht == a_ht, 1, 0))
    ft_res_code = np.where(home_goals > away_goals, 2, np.where(home_goals == away_goals, 1, 0))
    
    # Combined code: ht*3 + ft (0-8)
    combo_code = ht_res_code * 3 + ft_res_code
    counts = np.bincount(combo_code, minlength=9)
    labels = ["2/2", "2/X", "2/1", "X/2", "X/X", "X/1", "1/2", "1/X", "1/1"]
    ht_ft_probs = {labels[i]: float(counts[i]/n) for i in range(9)}

    # Predicted Score (Mode)
    score_sum = home_goals * 100 + away_goals # Unique ID for "H-A"
    unique_scores, counts = np.unique(score_sum, return_counts=True)
    best_score_idx = np.argmax(counts)
    m = unique_scores[best_score_idx]
    predicted_score = f"{m // 100}-{m % 100}"

    # Categorical Scores
    scores_by_outcome = {}
    for code, label in [(2, "home"), (1, "draw"), (0, "away")]:
        mask = (ft_res_code == code)
        if not np.any(mask):
            scores_by_outcome[label] = {"default": "1-0" if label=="home" else "0-1", "under_2_5": "1-0", "over_2_5": "2-1"}
            continue
            
        c_h, c_a, c_t = home_goals[mask], away_goals[mask], total_goals[mask]
        s_id = c_h * 100 + c_a
        
        def get_mode(ids):
            u, cnt = np.unique(ids, return_counts=True)
            best = u[np.argmax(cnt)]
            return f"{best // 100}-{best % 100}"
            
        scores_by_outcome[label] = {"default": get_mode(s_id)}
        u25 = s_id[c_t < 3]
        scores_by_outcome[label]["under_2_5"] = get_mode(u25) if len(u25) > 0 else scores_by_outcome[label]["default"]
        o25 = s_id[c_t >= 3]
        scores_by_outcome[label]["over_2_5"] = get_mode(o25) if len(o25) > 0 else scores_by_outcome[label]["default"]

    # Chaos Index
    avg_total = np.mean(total_goals)
    std_total = np.std(total_goals)
    chaos_index = std_total / np.sqrt(avg_total) if avg_total > 0 else 1.0

    # --- 9. Score Probability Cloud (Top 15 scores) ---
    score_combined = home_goals * 100 + away_goals
    unique_scores, counts = np.unique(score_combined, return_counts=True)
    
    # Sort by frequency
    sorted_indices = np.argsort(counts)[::-1]
    top_scores_raw = unique_scores[sorted_indices[:15]]
    top_counts = counts[sorted_indices[:15]]
    
    score_cloud = {}
    for score_id, count in zip(top_scores_raw, top_counts):
        score_str = f"{score_id // 100}-{score_id % 100}"
        score_cloud[score_str] = float(count / n)

    return {
        "1x2": {"home": float(p_1), "draw": float(p_x), "away": float(p_2)},
        "goals": {
            "btts": float(p_btts),
            "over_1_5": float(np.mean(total_goals >= 2)),
            "over_2_5": float(p_over_2_5),
            "under_2_5": float(1.0 - p_over_2_5),
            "over_3_5": float(np.mean(total_goals >= 4)),
            "over_0_5": float(np.mean(total_goals >= 1)),
            "under_0_5": float(np.mean(total_goals == 0)),
            "clean_sheet_home": float(np.mean(away_goals == 0)),
            "clean_sheet_away": float(np.mean(home_goals == 0)),
            "over_4_5": float(np.mean(total_goals >= 5)),
            "under_4_5": float(np.mean(total_goals < 5)),
            "over_5_5": float(np.mean(total_goals >= 6)),
            "under_5_5": float(np.mean(total_goals < 6)),
        },
        "corners": {
            "expected_total": float(9.5 + (xg_home + xg_away) * 0.6),
            "over_9_5": float(np.mean(rng.poisson(9.5 + (xg_home+xg_away)*0.6, n) >= 10))
        },
        "ht_ft": ht_ft_probs,
        "half_time": {"home": float(np.mean(h_ht > a_ht)), "draw": float(np.mean(h_ht == a_ht)), "away": float(np.mean(h_ht < a_ht))},
        "predicted_score": predicted_score,
        "score_probability_cloud": score_cloud,
        "scores_by_outcome": scores_by_outcome,
        "advanced_metrics": {
            "chaos_index": float(chaos_index),
            "stability_score": float(1.0 / max(0.1, chaos_index)),
            "simulation_rho_used": float(rho),
            "dispersion_alpha": float(dispersion),
            "strategic_stability": float(strategic_stability)
        }
    }


def run_basketball_monte_carlo(home_exp: float, away_exp: float, std_dev: float = 12.0, num_simulations: int = NUM_SIMULATIONS):
    """
    ULTIMATE Basketball Monte Carlo - V1.0
    Uses Normal distribution (Gaussian) for points scoring.
    """
    rng = np.random.default_rng()
    
    h_scores = rng.normal(home_exp, std_dev, num_simulations)
    a_scores = rng.normal(away_exp, std_dev, num_simulations)
    
    h_win = np.mean(h_scores > a_scores)
    a_win = np.mean(h_scores < a_scores)
    
    total_points = h_scores + a_scores
    
    return {
        "1x2": {"home": float(h_win), "away": float(a_win)},
        "expected_scores": {
            "home": float(np.mean(h_scores)),
            "away": float(np.mean(a_scores)),
            "total": float(np.mean(total_points))
        },
        "variance": {
            "std_dev": float(std_dev),
            "total_std_dev": float(np.std(total_points))
        },
        "probabilities": {
            "over_210_5": float(np.mean(total_points > 210.5)),
            "home_minus_5_5": float(np.mean((h_scores - a_scores) > 5.5))
        }
    }

