import json
from pathlib import Path
from streamlit.testing.v1 import AppTest
results={}
app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'frontend/streamlit_app.py'),default_timeout=30).run()
results['landing']=not app.exception
for view in ['scorer','history','resources','landing']:
 app.session_state['current_view']=view;app.run();results[view]=not app.exception
credentials=json.loads(Path('.local/test-account-1.json').read_text())
app.text_input(key='signin_email').set_value(credentials['email'])
app.text_input(key='signin_pw').set_value(credentials['password'])
next(b for b in app.button if b.label=='Sign in').click().run()
results['password_login_ui']=not app.exception and bool(app.session_state['access_token'])
app.session_state['current_view']='scorer';app.run();results['authenticated_scorer']=not app.exception
app.session_state['current_view']='history';app.run();results['authenticated_history']=not app.exception and len(app.expander)>0
from unittest.mock import patch
from types import SimpleNamespace
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from frontend.views import scorer
payload = Path('test_artifacts/fictional-resume.docx').read_bytes()
upload = SimpleNamespace(name='fictional-resume.docx', type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',getvalue=lambda:payload)
app.session_state['current_view']='scorer'
with patch.object(scorer,'_render_upload_area',return_value=(upload,None,'')):
 app.run()
 next(b for b in app.button if 'Analyze Resume' in b.label).click().run(timeout=120)
 results['analysis_button_live_api']=not app.exception and app.session_state['scorer_analysis']['ATS_score']>0
 next(b for b in app.button if 'Generate PDF Report' in b.label).click().run(timeout=60)
 results['report_button_live_api']=not app.exception and app.session_state['scorer_pdf_bytes'].startswith(b'%PDF-')
print(json.dumps(results,indent=2),flush=True)
Path('test_artifacts/ui-results.json').write_text(json.dumps(results,indent=2))
assert all(results.values())

