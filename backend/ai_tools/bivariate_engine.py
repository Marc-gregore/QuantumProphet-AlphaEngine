import math
from typing import Dict, List, Tuple

class BivariateEngine:
    """
    Mathematical Engine for Exact Score Probability.
    Uses a standard Bivariate Poisson distribution but applies the Dixon-Coles 
    adjustment factor (rho) to correct for the interdependence of low scores 
    (especially 0-0 and 1-1 which are under-represented in independent Poisson).
    """

    @staticmethod
    def _poisson_probability(lmbda: float, k: int) -> float:
        """Calculate the independent Poisson probability mass function."""
        if lmbda <= 0 or k < 0:
            return 0.0
        return (math.exp(-lmbda) * (lmbda ** k)) / math.factorial(k)

    @staticmethod
    def _dixon_coles_adjustment(x: int, y: int, lmbda_x: float, lmbda_y: float, rho: float) -> float:
        """
        Calculate the Dixon-Coles adjustment factor (tau).
        This only modifies low-scoring outcomes (0-0, 0-1, 1-0, 1-1).
        """
        if x == 0 and y == 0:
            return 1.0 - (lmbda_x * lmbda_y * rho)
        elif x == 0 and y == 1:
            return 1.0 + (lmbda_x * rho)
        elif x == 1 and y == 0:
            return 1.0 + (lmbda_y * rho)
        elif x == 1 and y == 1:
            return 1.0 - rho
        else:
            return 1.0

    @classmethod
    def calculate_exact_score_matrix(
        cls, xg_home: float, xg_away: float, rho: float = -0.05, max_goals: int = 5
    ) -> Dict[str, float]:
        """
        Generates a matrix of probabilities for exact scores from 0-0 up to max_goals-max_goals.
        Scores beyond max_goals are aggregated into the "Other" category.
        
        Args:
            xg_home: Expected goals for the home team.
            xg_away: Expected goals for the away team.
            rho: Dixon-Coles correlation adjustment. Very low scoring leagues have higher negative rho.
                 Typical values range from -0.1 to 0.1 but normally negative to boost 0-0 and 1-1.
            max_goals: Maximum goals per team to compute explicitly.
            
        Returns:
            Dict mapping scores (e.g. "2-1") to their decimal probabilities.
        """
        matrix: Dict[str, float] = {}
        total_prob_calculated = 0.0
        
        # Guard against zero or NaN
        xg_home = max(0.01, float(xg_home))
        xg_away = max(0.01, float(xg_away))

        for h in range(max_goals + 1):
            for a in range(max_goals + 1):
                # 1. Independent Poisson Joint Probability: P(X=h) * P(Y=a)
                indep_prob = cls._poisson_probability(xg_home, h) * cls._poisson_probability(xg_away, a)
                
                # 2. Apply Dixon-Coles adjustment factor tau
                # Important: The standard formula for Tau in literature usually uses positive Rho,
                # but we structure it to ensure probabilities don't go negative.
                tau = cls._dixon_coles_adjustment(h, a, xg_home, xg_away, rho)
                
                final_prob = max(0.0, indep_prob * tau)
                
                # Store
                score_str = f"{h}-{a}"
                matrix[score_str] = final_prob
                total_prob_calculated += final_prob

        # Any residual probability remaining is bundled into "Other"
        residual = max(0.0, 1.0 - total_prob_calculated)
        if residual > 0:
            matrix["Other"] = residual

        # Normalize the matrix to strictly sum to 1.0
        # (Dixon-Coles adjustment can sometimes very slightly unbalance the sum if Rho is large)
        current_sum = sum(matrix.values())
        if current_sum > 0:
            for k in matrix:
                matrix[k] /= current_sum

        return matrix

    @classmethod
    def get_top_scores(cls, matrix: Dict[str, float], top_n: int = 3) -> List[Tuple[str, float]]:
        """
        Returns the top N most probable scores from the matrix, sorted descending by probability.
        Will not usually return "Other" unless it is incredibly high.
        """
        # Filter out "Other" for visual clarity unless it's the only option
        filtered_matrix = {k: v for k, v in matrix.items() if k != "Other"}
        
        # Sort by probability descending
        sorted_scores = sorted(filtered_matrix.items(), key=lambda item: item[1], reverse=True)
        
        return sorted_scores[:top_n]

