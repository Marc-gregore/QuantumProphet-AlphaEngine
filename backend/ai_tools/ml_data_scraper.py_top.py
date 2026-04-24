import os
import json
import time
import requests
from datetime import datetime, timedelta
import csv
from dotenv import load_dotenv
import elo_engine
from .proxy_manager import proxy_manager

# Load environment variables
load_dotenv()

# ==========================================
# 1. AI FUSE SYSTEM & API KEYS
# ==========================================
API_KEYS_ENV = os.getenv("API_FOOTBALL_KEYS", os.getenv("API_FOOTBALL_KEY", "d9dd87f2483861486fc588d85ec3a7f6"))
API_FOOTBALL_KEYS = [k.strip() for k in API_KEYS_ENV.split(",") if k.strip()]
CURRENT_KEY_INDEX = 0

def rotate_key():
    global CURRENT_KEY_INDEX
    if not API_FOOTBALL_KEYS: return
    CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(API_FOOTBALL_KEYS)
    print(f"🔄 ML API Limit! Rotation Key: {CURRENT_KEY_INDEX}")

def eject_current_key():
    global CURRENT_KEY_INDEX
    if not API_FOOTBALL_KEYS: return
    banned_key = API_FOOTBALL_KEYS.pop(CURRENT_KEY_INDEX)
    print(f"🚫 ML SCRAPER - CLÉ BANNI/INVALIDE ÉJECTÉE : {banned_key[:6]}***")
    if not API_FOOTBALL_KEYS:
        print("🚨 CRITIQUE: Le Scraper n'a plus aucune clé API valide.")
        return
    CURRENT_KEY_INDEX = CURRENT_KEY_INDEX % len(API_FOOTBALL_KEYS)

def safe_api_call(url, params=None):
    global CURRENT_KEY_INDEX
    attempts = 0
    max_attempts = len(API_FOOTBALL_KEYS) if API_FOOTBALL_KEYS else 1
    
    while attempts < max_attempts:
        if not API_FOOTBALL_KEYS:
            print("❌ ML Scraper: Plus de clé API dispo.")
            return []
            
        headers = {
            'x-apisports-key': API_FOOTBALL_KEYS[CURRENT_KEY_INDEX],
            'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/437.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/437.36",
            'Accept': "application/json"
        }
        
        proxy = proxy_manager.get_proxy()
        
        try:
            r = requests.get(url, headers=headers, params=params, proxies=proxy, timeout=15)
            
            if r.status_code in [401, 403]:
                eject_current_key()
                if proxy: proxy_manager.report_status(proxy["http"], False)
                attempts += 1
                time.sleep(1)
                continue
                
            if r.status_code == 200:
                if proxy: proxy_manager.report_status(proxy["http"], True)
                data = r.json()
                if data and data.get("errors") and isinstance(data["errors"], dict):
                    if "requests" in data["errors"] or "rateLimit" in data["errors"]:
                        rotate_key()
                        attempts += 1
                        time.sleep(1)
                        continue
                    elif "token" in data["errors"] or "key" in data["errors"]:
                        eject_current_key()
                        attempts += 1
                        time.sleep(1)
                        continue
                if "response" in data:
                    return data["response"]
            
            if proxy: proxy_manager.report_status(proxy["http"], False)
            return []
        except Exception as e:
            if proxy: proxy_manager.report_status(proxy["http"], False)
            print(f"Request Error to {url}: {e}")
            attempts += 1
            time.sleep(1)
            
    return []

# ==========================================
# 2. ML SCRAPER LOGIC & AUTO-PURGE
# ==========================================

CSV_FILENAME = "ml_dataset.csv"
PURGE_MONTHS = 6  # Keep only the last 6 months of data

TOP_LEAGUES = [39, 140, 135, 78, 61] # Extended leagues
