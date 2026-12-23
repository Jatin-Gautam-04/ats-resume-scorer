import os
import logging
import secrets
import time
import threading
from urllib.parse import urlencode
from supabase.lib.client_options import SyncClientOptions
from pathlib import Path
from typing import Any, Dict
import streamlit as st
from supabase import Client, create_client

logger = logging.getLogger('ats_resume_scorer')


try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / '.env')
except ImportError:
    pass


def _secret(key: str, section: str = 'supabase') -> str:
    """Read from env first, then fall back to st.secrets[section][key]."""
    val = os.getenv(key, '')
    if val:
        return val
    try:
        return st.secrets[section][key]
    except (KeyError, FileNotFoundError, AttributeError):
        return ''


SUPABASE_URL = _secret('SUPABASE_URL')
SUPABASE_ANON_KEY = _secret('SUPABASE_ANON_KEY')

OAUTH_REDIRECT_URL = (
    os.getenv('AUTH_REDIRECT_URL')
    or _secret('redirect_uri', 'google_oauth')
    or 'http://localhost:8501'
)


def _missing_config() -> str | None:
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        return 'Supabase is not configured — set SUPABASE_URL and SUPABASE_ANON_KEY in .env or .streamlit/secrets.toml'
    return None


def get_client() -> Client | None:
    """One auth client per browser session; never share user tokens globally."""
    if _missing_config():
        return None
    if '_supabase_client' not in st.session_state:
        st.session_state['_supabase_client'] = create_client(
            SUPABASE_URL, SUPABASE_ANON_KEY, options=SyncClientOptions(auto_refresh_token=False))
    return st.session_state['_supabase_client']


def _session_dict(session, user) -> Dict[str, Any]:
    return {
        'access_token':  session.access_token,
        'refresh_token': session.refresh_token,
        'user_id':       user.id,
        'email':         user.email,
    }


def sign_in_with_password(email: str, password: str) -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {'error': err}
    try:
        resp = get_client().auth.sign_in_with_password(
            {'email': email, 'password': password}
        )
        if not resp.session or not resp.user:
            return {'error': 'Invalid credentials'}
        return _session_dict(resp.session, resp.user)
    except Exception as exc:
        logger.warning(f'sign_in_with_password failed: {exc}')
        return {'error': _humanize(exc)}


def sign_up_with_password(email: str, password: str) -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {'error': err}
    try:
        client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY, options=SyncClientOptions(auto_refresh_token=False))
        flow = _remember_flow(client)
        resp = client.auth.sign_up({'email': email, 'password': password,
                                    'options': {'email_redirect_to': _redirect_for(flow)}})
        if resp.session and resp.user:
            return _session_dict(resp.session, resp.user)
        if resp.user:
            return {'pending_confirmation': True, 'email': email}
        return {'error': 'Sign-up failed'}
    except Exception as exc:
        logger.warning(f'sign_up failed: {exc}')
        return {'error': _humanize(exc)}


@st.cache_resource
def _pending_flows():
    # Single-process transient PKCE store: no user tokens and 15 minute TTL.
    return {}, threading.RLock()


def _redirect_for(flow):
    separator = '&' if '?' in OAUTH_REDIRECT_URL else '?'
    return OAUTH_REDIRECT_URL + separator + urlencode({'auth_flow': flow})


def _remember_flow(client):
    flows, lock = _pending_flows()
    flow = secrets.token_urlsafe(32)
    with lock:
        for key in list(flows):
            if flows[key][0] < time.monotonic():
                del flows[key]
        if len(flows) >= 1000:
            raise ValueError('Too many pending sign-ins. Please retry later.')
        flows[flow] = (time.monotonic() + 900, client)
    return flow


def google_oauth_url() -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {'error': err}
    cached = st.session_state.get('_oauth_link')
    if cached and cached[0] > time.monotonic():
        return {'url': cached[1]}
    try:
        client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY,
                               options=SyncClientOptions(auto_refresh_token=False))
        flow = _remember_flow(client)
        resp = client.auth.sign_in_with_oauth({
            'provider': 'google',
            'options': {'redirect_to': _redirect_for(flow)},
        })
        st.session_state['_oauth_link'] = (time.monotonic() + 840, resp.url)
        return {'url': resp.url}
    except Exception as exc:
        return {'error': _humanize(exc)}


def exchange_code_for_session(auth_code: str, flow: str = '') -> Dict[str, Any]:
    flows, lock = _pending_flows()
    with lock:
        pending = flows.pop(flow, None)
    if not pending or pending[0] < time.monotonic():
        return {'error': 'Sign-in link expired or server restarted. Start sign-in again.'}
    client = pending[1]
    try:
        resp = client.auth.exchange_code_for_session({'auth_code': auth_code})
        if not resp.session or not resp.user:
            return {'error': 'Sign-in returned no session'}
        st.session_state['_supabase_client'] = client
        st.session_state.pop('_oauth_link', None)
        return _session_dict(resp.session, resp.user)
    except Exception as exc:
        return {'error': _humanize(exc)}


def refresh_session(refresh_token: str) -> Dict[str, Any]:
    try:
        resp = get_client().auth.refresh_session(refresh_token)
        return _session_dict(resp.session, resp.user)
    except Exception as exc:
        return {'error': _humanize(exc)}


def sign_out() -> None:
    if _missing_config():
        return
    try:
        get_client().auth.sign_out()
        st.session_state.pop('_supabase_client', None)
        st.session_state.pop('_oauth_link', None)
    except Exception as exc:
        logger.warning(f'sign_out failed: {exc}')


def _humanize(exc: Exception) -> str:
    msg = str(exc)
    # supabase errors arrive as "<status>: {json blob}" — surface the human bit
    if 'invalid_grant' in msg.lower() or 'invalid login' in msg.lower():
        return 'Wrong email or password'
    if 'user already registered' in msg.lower() or 'already been registered' in msg.lower():
        return 'An account with this email already exists — try signing in'
    if 'password should be at least' in msg.lower():
        return 'Password too short (Supabase default is 6 characters)'
    return msg