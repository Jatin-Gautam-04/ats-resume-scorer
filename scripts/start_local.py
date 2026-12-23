"""Launch local services using this checkout's interpreter; reuse healthy instances."""
from pathlib import Path
import argparse, json, os, socket, subprocess, sys, time, urllib.request, webbrowser
ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / 'logs'; LOGS.mkdir(exist_ok=True)


def ready(url):
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            if response.status != 200: return False
            if '/api/' in url:
                data = json.load(response)
                return data.get('status') == 'healthy' and data.get('nlp_loaded') and data.get('embedder_loaded')
            return response.read().strip() == b'ok'
    except Exception:
        return False


def start(port, name, args, health):
    if ready(health):
        print(f'{name} already running on port {port}.', flush=True)
        return
    with socket.socket() as connection:
        occupied = connection.connect_ex(('127.0.0.1', port)) == 0
    if not occupied:
        flags = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == 'nt' else 0
        with open(LOGS / f'{name}.stdout.log', 'ab') as stdout, open(LOGS / f'{name}.stderr.log', 'ab') as stderr:
            subprocess.Popen([sys.executable, *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                             stdout=stdout, stderr=stderr, creationflags=flags,
                             start_new_session=os.name != 'nt')
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if ready(health):
            print(f'{name} ready on port {port}.', flush=True)
            return
        time.sleep(1)
    raise RuntimeError(f'{name} did not become ready. Check {LOGS}; port {port} may be occupied.')


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--no-browser', action='store_true'); args = parser.parse_args()
    os.chdir(ROOT)
    start(8000, 'backend', ['-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000'],
          'http://127.0.0.1:8000/api/v1/health')
    start(8501, 'frontend', ['-m','streamlit','run','frontend/streamlit_app.py','--server.address','127.0.0.1',
                            '--server.port','8501','--server.headless','true','--browser.gatherUsageStats','false'],
          'http://127.0.0.1:8501/_stcore/health')
    print('Open http://localhost:8501', flush=True)
    if not args.no_browser: webbrowser.open('http://localhost:8501')


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print(f'Startup failed: {exc}', file=sys.stderr); sys.exit(1)
