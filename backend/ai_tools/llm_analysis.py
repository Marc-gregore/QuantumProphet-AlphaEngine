import os
import logging
from openai import OpenAI
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load .env from backend root
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(base_dir, ".env")
load_dotenv(env_path)

from ai_tools.arsenal_config import arsenal

def get_tactical_summary(match_data):
    """
    Generates a 2-3 sentence tactical summary for a football match.
    Uses Claude (Anthropic) if available, otherwise falls back to GPT-4o-mini,
    then to a rule-based summary.
    """
    h_name = match_data.get("h_name", "Home")
    a_name = match_data.get("a_name", "Away")
    p_h = match_data.get("p_home", 0.33)
    p_d = match_data.get("p_draw", 0.33)
    p_a = match_data.get("p_away", 0.33)
    dna = match_data.get("tactical_dna", {}) # {h_style, a_style, flow}
    dominance = match_data.get("dominance", "Ã‰quilibrÃ©e")
    league = match_data.get("league", "Inconnue")
    
    # Rule-based fallback summary
    fallback_summary = f"Analyse: {h_name} vs {a_name}. Équilibre des forces {dominance}. Match prévu avec une intensité tactique notable."

    # Select the best available engine
    claude = arsenal.claude_client
    gpt = arsenal.openai_client

    if not claude and not gpt:
        return fallback_summary

    try:
        system_prompt = (
            "Tu es un expert analyste tactique de football professionnel. "
            "Ton but est de fournir une analyse extrêmement concise (2-3 phrases maximum) "
            "en Français, basée sur les probabilités IA, le DNA tactique et l'historique H2H (Face-à-Face). "
            "Prends en compte les éventuels effets de 'bête noire' ou de domination historique si les H2H sont fournis. "
            "Sois percutant, analytique et professionnel."
        )
        
        h2h_list = match_data.get("h2h_results", [])
        h2h_str = ", ".join(h2h_list) if h2h_list else "Aucune donnée récente"

        user_prompt = (
            f"Match: {h_name} vs {a_name} ({league})\n"
            f"Probabilités IA: {h_name} {p_h:.1%}, Nul {p_d:.1%}, {a_name} {p_a:.1%}\n"
            f"Dominance Terrain: {dominance}\n"
            f"DNA Tactique: {h_name} -> {dna.get('h_style', 'Standard')}, {a_name} -> {dna.get('a_style', 'Standard')}\n"
            f"Flux de jeu attendu: {dna.get('flow', 'Inconnu')}\n"
            f"Derniers H2H: {h2h_str}\n\n"
            "Fournis un résumé tactique court et précis en Français incluant la dimension historique si pertinente."
        )

        if claude:
            # Claude 3.5 Sonnet logic
            response = claude.messages.create(
                model="claude-3-5-sonnet-20240620",
                max_tokens=200,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            summary = response.content[0].text.strip()
        else:
            # GPT-4o-mini logic
            response = gpt.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=150,
                temperature=0.7
            )
            summary = response.choices[0].message.content.strip()

        return summary

    except Exception as e:
        logger.error(f"[FAIL] LLM Analysis failed: {e}")
        return fallback_summary

