"""Live fictional-data integration checks. Never prints tokens or passwords.
Creates two confirmed development test users only on first run; never deletes records.
"""
import json, os, secrets, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx
from dotenv import load_dotenv
from docx import Document
from reportlab.pdfgen.canvas import Canvas
load_dotenv(Path(__file__).resolve().parents[1] / '.env')
ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / '.local'; LOCAL.mkdir(exist_ok=True)
OUT = ROOT / 'test_artifacts'; OUT.mkdir(exist_ok=True)
BASE = 'http://127.0.0.1:8000/api/v1'
URL = os.environ['SUPABASE_URL'].rstrip('/')
ANON = os.environ['SUPABASE_ANON_KEY']; ADMIN = os.environ['SUPABASE_KEY']
results = {}


def check(label, condition, details=None):
    results[label] = {'passed': bool(condition), 'details': details}
    print(label, 'PASS' if condition else 'FAIL', details or '', flush=True)
    (OUT / 'integration-results.json').write_text(json.dumps(results, indent=2))
    if not condition:
        raise AssertionError(label)


def account(index):
    path = LOCAL / f'test-account-{index}.json'
    if path.exists():
        return json.loads(path.read_text())
    credentials = {'email': f'ats.integration.{secrets.token_hex(6)}@example.com',
                   'password': secrets.token_urlsafe(30)}
    response = httpx.post(URL + '/auth/v1/admin/users',
                          headers={'apikey': ADMIN, 'Authorization': 'Bearer ' + ADMIN},
                          json={**credentials, 'email_confirm': True,
                                'user_metadata': {'purpose': 'ATS fictional integration test'}}, timeout=30)
    if response.status_code != 200:
        raise RuntimeError(f'Test user creation failed: HTTP {response.status_code}')
    path.write_text(json.dumps(credentials))
    return credentials


TEXT = '''Alex Example
alex.example@example.com | +91 9999999999 | https://github.com/alex-example
Professional Summary
Python developer building reliable machine learning and document processing services.
Skills
Python, SQL, FastAPI, Docker, Git, pandas, scikit-learn, PostgreSQL
Experience
Software Engineering Intern | Fictional Labs | June 2025 - August 2025
Developed Python REST APIs using FastAPI and PostgreSQL, reducing processing time by 30%.
Implemented automated tests and deployed Docker services for 200 fictional daily users.
Projects
Resume Search Engine
Built a Python and scikit-learn document search engine with pandas and SQL.
Designed FastAPI endpoints and Docker deployment; improved retrieval precision by 20%.
Education
BTech Computer Science | Example Institute | 2026
Certifications
Python Programming, Example Academy, 2025
'''
JD = 'Python backend developer. Required skills: Python, SQL, FastAPI, Docker, PostgreSQL. Preferred: Kubernetes. Build REST APIs, write automated tests and deploy services.'
(OUT / 'fictional-resume.txt').write_text(TEXT)
(OUT / 'fictional-job-description.txt').write_text(JD)
doc = Document()
for line in TEXT.splitlines(): doc.add_paragraph(line)
doc.save(OUT / 'fictional-resume.docx')
c = Canvas(str(OUT / 'fictional-resume.pdf'))
y = 800
for line in TEXT.splitlines():
    c.setFont('Helvetica', 10); c.drawString(40, y, line[:110]); y -= 19
c.save()

with httpx.Client(timeout=180) as client:
    response = client.get(BASE + '/health')
    check('backend_models', response.status_code == 200 and response.json().get('nlp_loaded') and response.json().get('embedder_loaded'))
    check('streamlit_health', client.get('http://127.0.0.1:8501/_stcore/health').status_code == 200)
    users = []
    for i in [1,2]:
        response = client.post(URL + '/auth/v1/token?grant_type=password', headers={'apikey': ANON}, json=account(i))
        check(f'password_login_user_{i}', response.status_code == 200)
        data = response.json(); users.append((data['user']['id'], data['access_token'], data['refresh_token']))
    headers = {'Authorization': 'Bearer ' + users[0][1]}
    other = {'Authorization': 'Bearer ' + users[1][1]}
    response = client.get(BASE + '/history')
    check('unauthenticated_blocked', response.status_code == 401)
    response = client.get(BASE + '/history', headers={'Authorization': 'Bearer invalid'})
    check('invalid_token_blocked', response.status_code == 401)
    timings = []
    for ext in ['pdf','docx']:
        payload = (OUT / f'fictional-resume.{ext}').read_bytes()
        start = time.monotonic()
        def analyze():
            return client.post(BASE + '/analyze-resume', headers=headers,
                               files={'resume': (f'fictional-resume.{ext}', payload)}, data={'job_description': JD})
        with ThreadPoolExecutor() as pool:
            future = pool.submit(analyze)
            time.sleep(0.5)
            health_start = time.monotonic()
            health = client.get(BASE + '/health', timeout=5)
            health_time = time.monotonic()-health_start
            response = future.result()
        elapsed = round(time.monotonic()-start,2)
        if response.status_code != 200:
            print('Analysis failure detail:', response.text[:800])
        check(ext + '_upload', response.status_code == 200, {'seconds': elapsed})
        check(ext + '_concurrent_health', health.status_code == 200 and health_time < 3, {'seconds':round(health_time,3)})
        data = response.json()
        check(ext + '_real_analysis', 0 < data['ATS_score'] <= 100 and bool(data['skills']) and bool(data['detailed_feedback']) and bool(data['jd_comparison']),
              {'score':data['ATS_score'],'jd_match':data['keyword_match'], 'feedback_items':len(data['detailed_feedback'])})
        check(ext + '_history_save', not data.get('warnings'), data.get('warnings'))
        (OUT / f'{ext}-analysis.json').write_text(json.dumps(data, indent=2))
        report = client.post(BASE + '/generate-pdf', headers=headers, json=data)
        check(ext + '_pdf_report', report.status_code == 200 and report.content.startswith(b'%PDF-'))
        (OUT / f'{ext}-report.pdf').write_bytes(report.content)
    response = client.get(BASE + '/history', headers=headers)
    check('history_retrieval', response.status_code == 200 and len(response.json()) >= 2)
    rows = response.json(); latest = rows[0]['id']
    check('history_user_scope', all(row['user_id'] == users[0][0] for row in rows))
    report = client.get(BASE + f'/history/{latest}/pdf', headers=headers)
    check('history_pdf', report.status_code == 200 and report.content.startswith(b'%PDF-'))
    response = client.get(BASE + f'/history/{latest}/pdf', headers=other)
    check('cross_user_history_pdf_blocked', response.status_code == 404)
    other_history = client.get(BASE + '/history', headers=other)
    check('cross_user_api_history_isolation', other_history.status_code == 200 and all(row['user_id'] == users[1][0] for row in other_history.json()))
    rls_headers = {'apikey':ANON, **other}
    response = client.get(URL + '/rest/v1/analyses', headers=rls_headers,
                          params={'id':f'eq.{latest}','select':'id,user_id'})
    check('direct_rls_select_isolation', response.status_code == 200 and response.json() == [])
    response = client.post(URL + '/rest/v1/analyses', headers=rls_headers,
                           json={'user_id':users[0][0], 'filename':'should-not-be-inserted.pdf','ats_score':1,'analysis_result':{}})
    check('direct_rls_cross_user_insert_blocked', response.status_code in [401,403])
    response = client.get(URL + '/rest/v1/analyses', headers={'apikey':ANON},params={'id':f'eq.{latest}','select':'id'})
    check('anonymous_rls_with_known_record', response.status_code in [401,403] or (response.status_code == 200 and response.json()==[]))
    response = client.post(URL + '/auth/v1/token?grant_type=refresh_token', headers={'apikey':ANON},json={'refresh_token':users[0][2]})
    check('token_refresh', response.status_code == 200 and bool(response.json().get('access_token')))
    for name, payload in [('empty.pdf',b''), ('fake.pdf',b'not a pdf'), ('legacy.doc',b'fake')]:
        response = client.post(BASE + '/analyze-resume',headers=headers,files={'resume':(name,payload)})
        check('reject_'+name,response.status_code == 422)
print('Integration checks complete. Fictional test records retained; no existing records deleted.')
