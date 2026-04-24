import json
import os
import sys

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from telegram_alerts import notify_sharp_alert

def test_sharp_detection_logic():
    print("🧪 Testing Smart Money Detection Logic...")
    
    # Mock data
    h_name = "Real Madrid"
    a_name = "Liverpool"
    fix_id = "TEST_SHARP_1"
    
    p_home = 0.65 # AI thinks 65% win prob
    curr_h = 1.35 # Market odd (Implied 74%)
    open_h = 1.60 # Opening odd (Implied 62%)
    
    # Logic from main.py
    drop_h = (open_h - curr_h) / open_h
    is_sharp = False
    movement_type = "Steam Move"
    
    if drop_h > 0.08 and p_home > (1/curr_h):
        is_sharp = True
        movement_type = "Smart Money (Direct)"
    elif drop_h > 0.05 and p_home < 0.35 and curr_h < open_h:
        is_sharp = True
        movement_type = "Reverse Line Movement (Sharp)"

    print(f"Match: {h_name} vs {a_name}")
    print(f"Prob IA: {p_home*100:.1f}% | Cote Open: {open_h} | Cote Cur: {curr_h}")
    print(f"Drop detected: {drop_h*100:.1f}%")
    print(f"Is Sharp: {is_sharp} | Type: {movement_type}")
    
    if is_sharp:
        print("🚀 Success: Sharp movement correctly identified.")
        # We won't actually send a Telegram message to avoid spamming the user's real bot
        # but we verify the logic works.
    else:
        print("❌ Error: Logic failed to identify sharp movement.")

    # Test RLM
    print("\n🧪 Testing Reverse Line Movement (RLM)...")
    p_away = 0.20 # AI thinks only 20% win prob for underdog
    curr_a = 4.0 # Odd dropping from 6.0
    open_a = 6.0
    
    drop_a = (open_a - curr_a) / open_a
    is_sharp_rlm = False
    if drop_a > 0.05 and p_away < 0.35 and curr_a < open_a:
        is_sharp_rlm = True
        movement_type_rlm = "Reverse Line Movement (Sharp)"
        
    print(f"Underdog: {a_name} | Prob IA: {p_away*100:.1f}% | Open: {open_a} | Cur: {curr_a}")
    print(f"Is Sharp RLM: {is_sharp_rlm} | Type: {movement_type_rlm}")
    
    if is_sharp_rlm:
        print("🚀 Success: RLM correctly identified.")
    else:
        print("❌ Error: Logic failed to identify RLM.")

if __name__ == "__main__":
    test_sharp_detection_logic()

