"""Start the private API and serve the existing Streamlit UI on one host."""

import atexit
import os
from pathlib import Path
import runpy
import subprocess
import sys
from threading import Lock
import time
from urllib.error import URLError
from urllib.request import urlopen

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


ROOT = Path(__file__).resolve().parents[1]
BACKEND_PORT = 18761
BACKEND_URL = f"http://127.0.0.1:{BACKEND_PORT}"
RUNTIME_SETTINGS = (
    "SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_KEY", "SUPABASE_JWT_SECRET",
    "GROQ_API_KEY", "GROQ_MODEL", "AUTH_REDIRECT_URL", "SENTENCE_TRANSFORMER_MODEL",
)


@st.cache_resource
def backend_state():
    return Lock(), []


def stop_backend(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def start_backend():
    lock, processes = backend_state()
    with lock:
        if not processes or processes[0].poll() is not None:
            os.environ["BACKEND_URL"] = BACKEND_URL
            # Load root-level Streamlit secrets before spawning the API.
            try:
                for name in RUNTIME_SETTINGS:
                    value = st.secrets.get(name)
                    if isinstance(value, str) and value:
                        os.environ[name] = value
            except StreamlitSecretNotFoundError:
                pass
            process = subprocess.Popen(
                [
                    sys.executable, "-m", "uvicorn", "backend.main:app",
                    "--host", "127.0.0.1", "--port", str(BACKEND_PORT), "--workers", "1",
                ],
                cwd=ROOT,
            )
            processes[:] = [process]
            atexit.register(stop_backend, process)
        return processes[0]


def wait_for_backend(process):
    deadline = time.monotonic() + 120
    while process.poll() is None and time.monotonic() < deadline:
        try:
            with urlopen(f"{BACKEND_URL}/api/v1/health", timeout=1) as response:
                return response.status == 200
        except (URLError, TimeoutError):
            time.sleep(0.5)
    return False


try:
    ready = wait_for_backend(start_backend())
except OSError:
    ready = False

if not ready:
    st.error("The analysis service could not start. Check the deployment logs and retry.")
    st.stop()

runpy.run_path(str(ROOT / "frontend" / "streamlit_app.py"), run_name="__main__")
