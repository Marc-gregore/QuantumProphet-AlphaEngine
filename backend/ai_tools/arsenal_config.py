import os
import logging
from anthropic import Anthropic
from openai import OpenAI
from supabase import create_client, Client
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load .env
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(base_dir, ".env")
load_dotenv(env_path)

from .proxy_manager import proxy_manager

class ArsenalConfig:
    """
    Central hub for Deep Intel Arsenal: Claude, Supabase, Manus and Proxy.
    """
    def __init__(self):
        self.proxy_manager = proxy_manager
        # 1. Claude Integration
        self.claude_client = None
        self.claude_key = os.getenv("ANTHROPIC_API_KEY")
        if self.claude_key and not self.claude_key.endswith("placeholder"):
            try:
                self.claude_client = Anthropic(api_key=self.claude_key.strip())
                logger.info("[ARSENAL] Claude Client initialized.")
            except Exception as e:
                logger.error(f"[ARSENAL] Failed to initialize Claude: {e}")

        # 2. Supabase Integration
        self.supabase_client = None
        self.sb_url = os.getenv("SUPABASE_URL")
        self.sb_key = os.getenv("SUPABASE_KEY")
        if self.sb_url and self.sb_key and not self.sb_url.endswith("supabase.co"):
            try:
                self.supabase_client: Client = create_client(self.sb_url, self.sb_key)
                logger.info("[ARSENAL] Supabase Client initialized.")
            except Exception as e:
                logger.error(f"[ARSENAL] Failed to initialize Supabase: {e}")

        # 3. Manus AI Integration (OpenAI Compatible)
        self.manus_client = None
        self.manus_key = os.getenv("MANUS_API_KEY")
        if self.manus_key and not self.manus_key.endswith("placeholder"):
            try:
                self.manus_client = OpenAI(
                    base_url="https://api.manus.im",
                    api_key="manus-placeholder",
                    default_headers={"API_KEY": self.manus_key.strip()}
                )
                logger.info("[ARSENAL] Manus AI Agent initialized.")
            except Exception as e:
                logger.error(f"[ARSENAL] Failed to initialize Manus: {e}")

        # 4. Standard OpenAI (Fallback)
        self.openai_client = None
        self.openai_key = os.getenv("OPENAI_API_KEY")
        if self.openai_key and self.openai_key.startswith("sk-"):
            self.openai_client = OpenAI(api_key=self.openai_key.strip())
            logger.info("[ARSENAL] OpenAI Client ready.")

# Singleton instance
arsenal = ArsenalConfig()
