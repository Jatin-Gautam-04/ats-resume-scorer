import io
from pathlib import Path
from unittest.mock import Mock, patch
import pytest
from docx import Document
from backend.services import groq_parser as gp
from backend.services.resume_parser import validate_file, parse_resume_file, FileValidationError


def test_magic_never_imported():
    assert 'import magic' not in Path('backend/services/resume_parser.py').read_text(encoding='utf-8')


@pytest.mark.parametrize('data,name', [(b'', 'empty.pdf'), (b'garbage', 'fake.pdf'), (b'%PDF-1.7', 'renamed.docx'), (b'legacy','old.doc')])
def test_invalid_uploads(data, name):
    valid, message, kind = validate_file(data, name)
    assert not valid and message and kind is None
    with pytest.raises(FileValidationError): parse_resume_file(data, name)


def test_docx_content_and_size():
    doc = Document(); doc.add_paragraph('Alex Example - Python SQL FastAPI')
    output = io.BytesIO(); doc.save(output)
    text, metadata = parse_resume_file(output.getvalue(), 'resume.DOCX')
    assert 'Python SQL' in text and metadata['file_type'] == 'docx'
    assert not validate_file(b'x'*(5*1024*1024+1),'big.pdf')[0]


@pytest.mark.parametrize('text', ['null','[]','42','"text"','broken',''])
def test_groq_requires_object(text):
    assert gp._try_parse_json(text) is None


def test_valid_json_no_retry():
    with patch.object(gp, '_get_client'), patch.object(gp, '_call_groq', return_value='{"skills":["Python"]}') as call:
        assert gp.parse_resume('fictional')['skills'] == ['Python']
        assert call.call_count == 1


def test_invalid_json_retried():
    with patch.object(gp, '_get_client'), patch.object(gp, '_call_groq', side_effect=['bad','{"skills":["SQL"]}']) as call:
        assert gp.parse_resume('fictional')['skills'] == ['SQL']
        assert call.call_count == 2


def test_failed_retry_does_not_expose_resume():
    with patch.object(gp, '_get_client'), patch.object(gp, '_call_groq', return_value='PRIVATE RESUME TEXT'):
        with pytest.raises(ValueError) as exc: gp.parse_resume('fictional')
        assert 'PRIVATE' not in str(exc.value)


def test_malformed_fields_normalized():
    parsed = gp._validate_resume_result({'skills':[None,'Python',{}], 'projects':[None,{'description':None,'technologies':42}], 'experience':['bad', {'duration_months':None}], 'professional_summary':5})
    assert parsed['skills'] == ['Python']
    assert parsed['projects'][0]['technologies'] == []
    assert parsed['experience'][0]['duration_months'] == 0
    assert parsed['professional_summary'] == ''


def test_pdf_no_remote_fetch_or_html_interpretation():
    from backend.services.pdf_export import generate_combined_pdf
    import PyPDF2
    data = generate_combined_pdf({'summary':'<h1>ATS Test</h1><p>Score 72/100 &lt;b&gt;literal&lt;/b&gt;</p><img src="http://invalid.local/x">'})
    reader = PyPDF2.PdfReader(io.BytesIO(data))
    text = '\n'.join(page.extract_text() for page in reader.pages)
    assert '72/100' in text and '<b>literal</b>' in text


def test_moderate_feedback_visible():
    from frontend.components.detailed_feedback import _group_by_severity
    grouped = _group_by_severity([{'severity_level':'Moderate','issue_title':'JD gaps'}])
    assert grouped['medium'][0]['issue_title'] == 'JD gaps'


def test_database_scope_and_numeric_ids():
    import asyncio
    from backend.database import supabase_db as db
    seen=[]
    class FakeClient:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def get(self,url,**kwargs):
            seen.append(kwargs)
            return Mock(raise_for_status=Mock(),json=lambda:[{'id':42,'user_id':'owner'}])
        async def delete(self,url,**kwargs):
            seen.append(kwargs)
            return Mock(raise_for_status=Mock(),json=lambda:[])
    with patch.object(db.httpx,'AsyncClient',FakeClient), patch.object(db,'SUPABASE_URL','https://example.invalid'),patch.object(db,'SUPABASE_KEY','test-only-key'):
        rows=asyncio.run(db.get_user_history('owner','token'))
        assert rows[0]['id']=='42'
        assert seen[0]['params']['user_id']=='eq.owner'
        assert not asyncio.run(db.delete_analysis('42','other','token'))
        assert seen[1]['params']=={'id':'eq.42','user_id':'eq.other'}


def test_history_failure_is_not_empty_success():
    import asyncio
    from backend.database import supabase_db as db
    import httpx
    class FakeClient:
        def __init__(self,**kwargs): pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,*args,**kwargs):raise httpx.ConnectError('offline')
    with patch.object(db.httpx,'AsyncClient',FakeClient),patch.object(db,'SUPABASE_URL','https://example.invalid'),patch.object(db,'SUPABASE_KEY','test-only-key'):
        with pytest.raises(httpx.ConnectError): asyncio.run(db.get_user_history('owner','token'))
