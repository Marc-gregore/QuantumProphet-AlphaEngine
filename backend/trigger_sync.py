import sys
import os
import asyncio

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import sync_recent_results

if __name__ == "__main__":
    print("ðŸš€ Triggering Manual Sync of Recent Results...")
    sync_recent_results()
    print("âœ… Sync Complete!")

