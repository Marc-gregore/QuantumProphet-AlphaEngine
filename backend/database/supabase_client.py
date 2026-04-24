import logging
from ai_tools.arsenal_config import arsenal

logger = logging.getLogger(__name__)

class SupabaseManager:
    """
    Manager for Supabase operations (Persistence Cloud).
    """
    def __init__(self):
        self.client = arsenal.supabase_client

    def is_active(self):
        return self.client is not None

    def store_alpha_signal(self, signal_data):
        """
        Stores a high-conviction Alpha Predator signal in the cloud.
        """
        if not self.is_active():
            return False
        
        try:
            # Table 'alpha_signals' must exist in Supabase
            response = self.client.table("alpha_signals").insert(signal_data).execute()
            return response
        except Exception as e:
            logger.error(f"[SUPABASE] Error storing signal: {e}")
            return False

    def get_latest_signals(self, limit=10):
        if not self.is_active():
            return []
        
        try:
            response = self.client.table("alpha_signals").select("*").order("created_at", desc=True).limit(limit).execute()
            return response.data
        except Exception as e:
            logger.error(f"[SUPABASE] Error fetching signals: {e}")
            return []

# Singleton instance
db_cloud = SupabaseManager()
