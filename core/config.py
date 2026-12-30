"""App settings: shop and users. (NME Simple — main shop only.)

Real settings come from Streamlit secrets (.streamlit/secrets.toml locally,
or the "Secrets" box on Streamlit Community Cloud). If no secrets are set,
the app runs in DEMO mode with sample logins and local files.
"""
from __future__ import annotations

import streamlit as st

APP_NAME = "নিউ মুকুল ইলেকট্রনিক্স"
APP_NAME_EN = "New Mukul Electronics"
OWNER = "Md Abdul Matin"

DEMO_SHOPS = {
    "shop1": {"name": "মূল দোকান", "name_en": "Main shop"},
}

# Demo password for every user is 1234 (bcrypt hash below). Never use in real life.
_DEMO_HASH = "$2b$12$R4q4g46yZ/Wim0.N/TFxbuUDR5jOzrHstXfyWqLih5eC2dtp/VBse"
DEMO_USERS = {
    "matin": {"name": "মো. আব্দুল মতিন", "role": "admin", "shop": "shop1", "password_hash": _DEMO_HASH},
    "arif": {"name": "আরিফ", "role": "staff", "shop": "shop1", "password_hash": _DEMO_HASH},
    "shakib": {"name": "শাকিব", "role": "staff", "shop": "shop1", "password_hash": _DEMO_HASH},
}

# Things that exist from day one (created automatically if missing).
SEED_PARTIES = {}   # simple app: no retailers or suppliers

CATEGORIES = [
    "সিলিং ফ্যান", "টেবিল ফ্যান", "স্ট্যান্ড ফ্যান", "চার্জার ফ্যান",
    "ওয়াল ফ্যান", "এগজস্ট ফ্যান", "রেগুলেটর", "ক্যাপাসিটর", "ব্যাটারি", "অন্যান্য",
]
# Extra words so search works in both English and Bangla typing.
CATEGORY_EN = {
    "সিলিং ফ্যান": "ceiling fan", "টেবিল ফ্যান": "table fan", "স্ট্যান্ড ফ্যান": "stand fan",
    "চার্জার ফ্যান": "charger rechargeable fan", "ওয়াল ফ্যান": "wall fan",
    "এগজস্ট ফ্যান": "exhaust fan", "রেগুলেটর": "regulator", "ক্যাপাসিটর": "capacitor",
    "ব্যাটারি": "battery", "অন্যান্য": "other",
}
BRAND_BN = {
    "walton": "ওয়ালটন", "vision": "ভিশন", "gfc": "জিএফসি", "jamuna": "যমুনা", "brb": "বিআরবি",
    "super star": "সুপার স্টার", "miyako": "মিয়াকো",
}
DEFAULT_BRANDS = ["Walton", "Vision", "GFC", "Jamuna", "BRB", "Super Star", "Miyako"]
DEFAULT_SIZES = ["৪৮\"", "৫৬\"", "১২\"", "১৪\"", "১৬\"", "১৮\"", "২০\""]
EXPENSE_CATS = ["চা-নাস্তা", "যাতায়াত", "বিদ্যুৎ বিল", "বেতন", "ভাড়া", "অন্যান্য"]
METHODS = ["ক্যাশ", "বিকাশ", "নগদ", "ব্যাংক"]
OPENING = "পুরনো বাকি"   # method used for balances carried over from the paper khata

SESSION_TIMEOUT_MIN = 20   # stays logged in (also after reload / new tab) until 20 min of no use
MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15


def _secrets():
    try:
        return st.secrets
    except Exception:
        return {}


def is_demo() -> bool:
    try:
        s = _secrets()
        return not ("users" in s and "shops" in s and "gcp_service_account" in s)
    except Exception:
        return True


def shops() -> dict:
    """Only one shop in the simple app: the first one in secrets, else the demo one."""
    s = _secrets()
    try:
        if "shops" in s:
            for k, v in s["shops"].items():
                return {k: {"name": v.get("name", k), "name_en": v.get("name_en", v.get("name", k))}}
    except Exception:
        pass
    return DEMO_SHOPS


def main_shop() -> str:
    return list(shops())[0]


def users() -> dict:
    s = _secrets()
    try:
        if "users" in s:
            return {k: dict(v) for k, v in s["users"].items()}
    except Exception:
        pass
    return DEMO_USERS


def products_shop() -> str:
    s = _secrets()
    try:
        return s.get("products_shop", main_shop())
    except Exception:
        return main_shop()
