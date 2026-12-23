"""Server-managed history: caller identity comes only from verified JWTs.

All queries require user_id. Service credentials never leave this backend.
RLS continues to deny direct client access under the existing database setup.
"""
from typing import Dict, List
import httpx
from backend.core.config import SUPABASE_URL, SUPABASE_KEY


def _headers(token: str) -> dict:
    if not SUPABASE_URL or not SUPABASE_KEY or not token:
        raise RuntimeError('Database authentication is not configured')
    return {'apikey': SUPABASE_KEY, 'Authorization': f'Bearer {SUPABASE_KEY}',
            'Content-Type': 'application/json', 'Prefer': 'return=representation'}


async def save_analysis(user_id: str, filename: str, analysis_result: Dict, token: str) -> str | None:
    doc = {'user_id': user_id, 'filename': filename,
           'ats_score': analysis_result.get('ats_score', 0),
           'keyword_match': analysis_result.get('keyword_match', 0),
           'missing_keywords': analysis_result.get('missing_keywords', []),
           'analysis_result': analysis_result}
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(f'{SUPABASE_URL.rstrip("/")}/rest/v1/analyses',
                                     headers=_headers(token), json=doc)
        response.raise_for_status()
        rows = response.json()
        return str(rows[0]['id']) if rows else None


async def get_user_history(user_id: str, token: str) -> List[Dict]:
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(f'{SUPABASE_URL.rstrip("/")}/rest/v1/analyses',
                                    headers=_headers(token),
                                    params={'user_id': f'eq.{user_id}', 'order': 'created_at.desc', 'limit': 100})
        response.raise_for_status()
        rows = response.json()
        for row in rows:
            row['id'] = str(row['id'])
        return rows


async def delete_analysis(analysis_id: str, user_id: str, token: str) -> bool:
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.delete(f'{SUPABASE_URL.rstrip("/")}/rest/v1/analyses',
                                       headers=_headers(token),
                                       params={'id': f'eq.{analysis_id}', 'user_id': f'eq.{user_id}'})
        response.raise_for_status()
        return bool(response.json())
