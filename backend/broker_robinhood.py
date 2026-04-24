import robin_stocks.robinhood as rh
import pyotp
import os
import time
from dotenv import load_dotenv

load_dotenv()

class RobinhoodBroker:
    """
    Automated Broker interface for Robinhood.
    Supports MFA via TOTP and paper trading simulation.
    """
    
    def __init__(self, paper_mode=True):
        self.paper_mode = paper_mode
        self.is_logged_in = False
        self.username = os.getenv("RH_USERNAME")
        self.password = os.getenv("RH_PASSWORD")
        self.totp_secret = os.getenv("RH_TOTP_SECRET")
        
    def login(self):
        """
        Authenticates with Robinhood using MFA (TOTP).
        """
        if self.paper_mode:
            print("📝 [Broker] PAPER MODE: Skipping real authentication.")
            self.is_logged_in = True
            return True
            
        if not all([self.username, self.password, self.totp_secret]):
            print("❌ [Broker] Error: Missing RH credentials in .env")
            return False
            
        try:
            totp = pyotp.TOTP(self.totp_secret).now()
            res = rh.login(self.username, self.password, mfa_code=totp)
            self.is_logged_in = True
            print("✅ [Broker] Successfully logged into Robinhood.")
            return True
        except Exception as e:
            print(f"❌ [Broker] Login failed: {e}")
            return False

    def get_buying_power(self):
        """
        Returns the current available cash for trading.
        """
        if self.paper_mode:
            return 1000.0 # Virtual demo bankroll
            
        if not self.is_logged_in:
            if not self.login(): return 0.0
            
        try:
            profile = rh.build_user_profile()
            return float(profile.get('buying_power', 0.0))
        except Exception as e:
            print(f"⚠️ [Broker] Could not fetch buying power: {e}")
            return 0.0

    def place_order(self, symbol, amount_usd, side="buy"):
        """
        Places a market order.
        Note: Robinhood 'ValueBet' logic usually maps to top-tier stocks or crypto
        if used as a wealth creation vehicle.
        """
        print(f"🚀 [Broker] Attempting {side} for ${amount_usd} of {symbol}...")
        
        if self.paper_mode:
            print(f"📝 [Broker] PAPER TRADE SUCCESS: {side} {symbol} for ${amount_usd}")
            return {"status": "success", "id": "paper_trade_" + str(int(time.time()))}
            
        try:
            if side == "buy":
                # Placing fractional market order by dollar amount
                res = rh.orders.order_buy_fractional_by_price(symbol, amount_usd)
            else:
                res = rh.orders.order_sell_fractional_by_price(symbol, amount_usd)
                
            if 'id' in res:
                print(f"✅ [Broker] Order placed successfully: {res['id']}")
                return {"status": "success", "id": res['id']}
            else:
                print(f"❌ [Broker] Order failed: {res}")
                return {"status": "error", "message": str(res)}
        except Exception as e:
            print(f"❌ [Broker] Exception during order: {e}")
            return {"status": "error", "message": str(e)}

    def logout(self):
        if not self.paper_mode:
            rh.logout()
            print("🚪 [Broker] Logged out.")

if __name__ == "__main__":
    # Connectivity Test (Paper Mode)
    broker = RobinhoodBroker(paper_mode=True)
    if broker.login():
        bp = broker.get_buying_power()
        print(f"Buying Power: ${bp}")
        broker.place_order("AAPL", 50.0)

