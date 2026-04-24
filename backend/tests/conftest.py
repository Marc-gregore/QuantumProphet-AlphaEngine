"""Pytest : pas de threads réseau en arrière-plan, rate limit désactivé pour les tests."""

import os

os.environ["DISABLE_BACKGROUND_THREADS"] = "1"
os.environ["RATE_LIMIT_DISABLED"] = "1"
