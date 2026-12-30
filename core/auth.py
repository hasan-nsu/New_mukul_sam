"""Login, lock after too many wrong passwords, automatic logout.

Staying logged in: after login the browser keeps a small signed ticket (cookie
"nme_auth"). A reload or a new tab reads it, so nobody has to log in again —
until 20 minutes pass with no use, or someone presses লগআউট. The ticket is
signed with a secret only the server knows, and it stops working when that
user's password changes.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets as _secrets_mod
import threading
import time

import bcrypt
import streamlit as st

from . import config
from .ui import t, app_name


@st.cache_resource
def _attempts():
    return {"lock": threading.Lock(), "fails": {}, "locked_until": {}}


def _is_locked(user: str) -> float:
    reg = _attempts()
    until = reg["locked_until"].get(user, 0)
    return max(0.0, until - time.time())


def _register_fail(user: str):
    reg = _attempts()
    with reg["lock"]:
        n = reg["fails"].get(user, 0) + 1
        reg["fails"][user] = n
        if n >= config.MAX_FAILED_LOGINS:
            reg["locked_until"][user] = time.time() + config.LOCK_MINUTES * 60
            reg["fails"][user] = 0


def _register_ok(user: str):
    reg = _attempts()
    with reg["lock"]:
        reg["fails"].pop(user, None)
        reg["locked_until"].pop(user, None)


def check_password(user: str, password: str) -> bool:
    u = config.users().get(user)
    if not u or not password:
        return False
    try:
        return bcrypt.checkpw(password.encode(), str(u["password_hash"]).encode())
    except Exception:
        return False


# --------------------------------------------------------------------------
# the signed "stay logged in" ticket
# --------------------------------------------------------------------------
COOKIE = "nme_auth"


@st.cache_resource
def _demo_secret() -> str:
    return _secrets_mod.token_hex(32)     # demo: new secret when the server restarts (then log in again)


def _secret() -> bytes:
    try:
        s = st.secrets
        if "auth_secret" in s:
            return str(s["auth_secret"]).encode()
        if "gcp_service_account" in s:      # real setup: no extra secret needed
            return hashlib.sha256(str(s["gcp_service_account"].get("private_key", "")).encode()).digest()
    except Exception:
        pass
    return _demo_secret().encode()


def _sign(user: str, exp: int) -> str:
    u = config.users().get(user, {})
    msg = f"{user}|{exp}|{u.get('password_hash', '')}".encode()
    return hmac.new(_secret(), msg, hashlib.sha256).hexdigest()[:40]


def ticket(user: str) -> str:
    """Valid for 20 minutes from now (rounded to the minute, so the page script runs at most once a minute)."""
    exp = int(time.time() // 60 * 60) + config.SESSION_TIMEOUT_MIN * 60
    return f"{user}.{exp}.{_sign(user, exp)}"


def _from_ticket():
    try:
        raw = st.context.cookies.get(COOKIE, "")
    except Exception:
        return None
    try:
        user, exp, sig = str(raw).split(".")
        exp = int(exp)
    except Exception:
        return None
    if user not in config.users() or exp < time.time():
        return None
    return user if hmac.compare_digest(sig, _sign(user, exp)) else None


def current_user():
    a = st.session_state.get("auth")
    if not a and not st.session_state.get("_no_ticket"):
        user = _from_ticket()           # reload / new tab: the browser still has a valid ticket
        if user:
            a = st.session_state["auth"] = {"user": user, "last": time.time()}
    if not a:
        return None
    if time.time() - a["last"] > config.SESSION_TIMEOUT_MIN * 60:
        st.session_state.pop("auth", None)
        st.session_state["_timeout"] = True
        st.session_state["_no_ticket"] = True
        return None
    a["last"] = time.time()
    st.session_state["_ticket"] = ticket(a["user"])     # the page script refreshes the cookie
    return a["user"]


def logout():
    keep = {"lang": st.session_state.get("lang", "bn")}
    st.session_state.clear()
    st.session_state.update(keep)
    st.session_state["_no_ticket"] = True      # this tab: don't log in again from the old cookie


def _clear_cookie():
    js = ("<script>try{window.parent.document.cookie='" + COOKIE +
          "=; Max-Age=0; path=/; SameSite=Lax';}catch(e){}</script>")
    with st.container(key="nm_js_clear"):
        if hasattr(st, "iframe"):
            st.iframe(js, height=1)
        else:
            import streamlit.components.v1 as components
            components.html(js, height=0)


def login_screen():
    users = config.users()
    if st.session_state.get("_no_ticket"):
        _clear_cookie()
    _, mid0, _ = st.columns([1, 1.6, 1])
    with mid0.container(key="login_card"):
        from .ui import LOGO_SVG
        big = LOGO_SVG.replace('width="42" height="42"', 'width="76" height="76"')
        st.markdown(f"<div style='display:flex;justify-content:center;margin-top:.2rem;filter:drop-shadow(0 8px 16px rgba(242,163,58,.35))'>{big}</div>"
                    f"<h1 style='text-align:center;margin:.3rem 0 0;font-family:Inter;letter-spacing:.08em;color:#0E4D4A'>NME</h1>"
                    f"<h3 style='text-align:center;margin:0;color:#0E4D4A'>{app_name()}</h3>", unsafe_allow_html=True)
        st.markdown(f"<p style='text-align:center' class='nm-muted'>{t('দোকানের হিসাব', 'Shop accounts')}</p>",
                    unsafe_allow_html=True)
        lang = st.segmented_control(" ", ["বাংলা", "English"],
                                    default="English" if st.session_state.get("lang") == "en" else "বাংলা",
                                    key="login_lang", label_visibility="collapsed")
        st.session_state["lang"] = "en" if lang == "English" else "bn"

        if st.session_state.pop("_timeout", False):
            st.info(t("অনেকক্ষণ ব্যবহার না করায় লগআউট হয়েছে। আবার লগইন করুন।",
                      "You were logged out after a period of no use. Please log in again."))
        if config.is_demo():
            st.warning(t("🧪 ডেমো মোড — সব পাসওয়ার্ড: 1234। আসল ডেটা Google Sheet-এ যাবে না।",
                         "🧪 Demo mode — every password is 1234. Nothing goes to Google Sheets."))

        st.markdown(f"**{t('আপনি কে?', 'Who are you?')}**")
        cols = st.columns(len(users))
        sel = st.session_state.get("login_user")
        for i, (k, u) in enumerate(users.items()):
            if cols[i].button(u.get("name", k), key=f"lu_{k}", width="stretch",
                              type="primary" if sel == k else "secondary"):
                st.session_state["login_user"] = k
                st.rerun()
        if not sel:
            return
        with st.form("login_form", clear_on_submit=True):
            pw = st.text_input(t("পাসওয়ার্ড", "Password"), type="password")
            ok = st.form_submit_button(t("🔓 লগইন", "🔓 Log in"), type="primary", width="stretch")
        if ok:
            wait = _is_locked(sel)
            if wait > 0:
                st.error(t(f"অনেকবার ভুল পাসওয়ার্ড। {int(wait // 60) + 1} মিনিট পরে চেষ্টা করুন।",
                           f"Too many wrong passwords. Try again in {int(wait // 60) + 1} minutes."))
            elif check_password(sel, pw):
                _register_ok(sel)
                st.session_state["auth"] = {"user": sel, "last": time.time()}
                st.session_state.pop("login_user", None)
                st.session_state.pop("_no_ticket", None)
                st.rerun()
            else:
                _register_fail(sel)
                st.error(t("❌ পাসওয়ার্ড ভুল।", "❌ Wrong password."))
