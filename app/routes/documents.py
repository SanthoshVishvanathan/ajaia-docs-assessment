from fastapi import APIRouter, Depends, HTTPException, Query, Response
from app.database import get_db
from app.services.auth_service import get_current_user, check_document_access
from app.models import DocumentCreate, DocumentUpdate, VersionRestoreRequest
import uuid
from datetime import datetime, timezone
import re

router = APIRouter(prefix="/api/documents", tags=["Documents"])

def get_now():
    return datetime.now(timezone.utc).isoformat()

TEMPLATES = {
    'spec': {
        'title': '📋 Project Specification Template',
        'html': '''<h1>📋 Project Specification: [Project Name]</h1>
<p><strong>Owner:</strong> [Author Name] | <strong>Target Date:</strong> [Target Date] | <strong>Status:</strong> Draft</p>
<hr>
<h2>1. Problem Statement</h2>
<p>Describe the user or business problem we are solving. What is the friction point?</p>
<h2>2. Proposed Solution & Scope</h2>
<ul>
  <li><strong>P0:</strong> Core critical capability.</li>
  <li><strong>P1:</strong> High value workflow enhancement.</li>
  <li><strong>P2:</strong> Nice to have polish items.</li>
</ul>
<h2>3. Technical Architecture</h2>
<p>Outline system design, data models, and API touchpoints.</p>
<h2>4. Success Metrics</h2>
<ol>
  <li>Adoption rate across engineering teams &gt; 80%</li>
  <li>Sub-50ms document save and load latency</li>
</ol>'''
    },
    'meeting': {
        'title': '👥 Team Meeting Notes',
        'html': '''<h1>👥 Team Sync: [Team / Topic]</h1>
<p><strong>Date:</strong> ''' + datetime.now(timezone.utc).strftime('%B %d, %Y') + ''' | <strong>Attendees:</strong> Team Members</p>
<hr>
<h2>Agenda</h2>
<ul>
  <li>Sprint progress and velocity check</li>
  <li>Architecture review &amp; blocker unjamming</li>
  <li>Q3 Roadmap alignment</li>
</ul>
<h2>Key Decisions</h2>
<blockquote><p>All async document updates will trigger presence notifications to avoid editing collisions.</p></blockquote>
<h2>Action Items</h2>
<ul class="checklist">
  <li>[ ] Update test fixtures for permission matrix</li>
  <li>[ ] Deploy staging environment for team review</li>
</ul>'''
    },
    'retro': {
        'title': '🔄 Sprint Retrospective',
        'html': '''<h1>🔄 Sprint Retrospective - Sprint Review</h1>
<h2>🚀 What Went Well</h2>
<ul>
  <li>Clean execution on core full-stack features</li>
  <li>Smooth document sharing and permissions logic</li>
</ul>
<h2>⚠️ What Could Be Improved</h2>
<ul>
  <li>Earlier alignment on multi-format file parsers</li>
</ul>
<h2>💡 Key Takeaways</h2>
<p>Prioritize cohesive user flows over disjointed feature breadth.</p>'''
    }
}

@router.get("")
def list_documents(
    filter_type: str = Query(default='all', alias='filter'),
    search: str = Query(default=''),
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    cursor = conn.cursor()
    user_id = current_user['id']
    
    query = '''
        SELECT DISTINCT d.*, u.name as owner_name, u.avatar as owner_avatar, u.email as owner_email,
               (SELECT COUNT(*) FROM document_shares ds WHERE ds.document_id = d.id) as share_count,
               (SELECT COUNT(*) FROM document_comments dc WHERE dc.document_id = d.id AND dc.is_resolved = 0) as active_comments_count
        FROM documents d
        JOIN users u ON d.owner_id = u.id
        LEFT JOIN document_shares s ON d.id = s.document_id AND s.user_id = ?
        WHERE (d.owner_id = ? OR s.user_id = ? OR d.is_public = 1)
    '''
    params = [user_id, user_id, user_id]

    if search.strip():
        query += " AND (d.title LIKE ? OR d.content_text LIKE ?)"
        term = f"%{search.strip()}%"
        params.extend([term, term])

    query += " ORDER BY d.updated_at DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    results = []
    for r in rows:
        item = dict(r)
        if item['owner_id'] == user_id:
            item['user_role'] = 'owner'
        else:
            cursor.execute('SELECT role FROM document_shares WHERE document_id = ? AND user_id = ?', (item['id'], user_id))
            share = cursor.fetchone()
            if share:
                item['user_role'] = share['role']
            elif item['is_public']:
                item['user_role'] = item['public_role']
            else:
                item['user_role'] = 'viewer'
        
        if filter_type == 'owned' and item['user_role'] != 'owner':
            continue
        if filter_type == 'shared' and item['user_role'] == 'owner':
            continue
            
        results.append(item)

    conn.close()
    return results

@router.post("", status_code=201)
def create_document(
    doc_in: DocumentCreate,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    cursor = conn.cursor()
    
    doc_id = f"doc_{uuid.uuid4().hex[:10]}"
    now = get_now()
    
    title = doc_in.title
    content_html = doc_in.content_html or '<p></p>'
    
    if doc_in.template and doc_in.template in TEMPLATES:
        t = TEMPLATES[doc_in.template]
        title = t['title']
        content_html = t['html']
    
    content_text = doc_in.content_text or title

    cursor.execute('''
        INSERT INTO documents (id, title, content_html, content_text, owner_id, is_public, public_role, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 0, 'viewer', ?, ?)
    ''', (doc_id, title, content_html, content_text, current_user['id'], now, now))

    version_id = str(uuid.uuid4())
    cursor.execute('''
        INSERT INTO document_versions (id, document_id, title, content_html, created_by, created_at, note)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (version_id, doc_id, title, content_html, current_user['id'], now, 'Created document'))

    conn.commit()
    
    cursor.execute('SELECT * FROM documents WHERE id = ?', (doc_id,))
    doc = dict(cursor.fetchone())
    doc['owner_name'] = current_user['name']
    doc['owner_avatar'] = current_user['avatar']
    doc['user_role'] = 'owner'
    conn.close()
    return doc

@router.get("/{doc_id}")
def get_document(
    doc_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    doc = access['doc']
    
    cursor = conn.cursor()
    cursor.execute('SELECT name, avatar, email FROM users WHERE id = ?', (doc['owner_id'],))
    owner = cursor.fetchone()
    doc['owner_name'] = owner['name'] if owner else 'Unknown'
    doc['owner_avatar'] = owner['avatar'] if owner else ''
    doc['owner_email'] = owner['email'] if owner else ''
    doc['user_role'] = access['role']
    doc['can_edit'] = access['can_edit']
    doc['can_manage'] = access['can_manage']
    
    conn.close()
    return doc

@router.put("/{doc_id}")
def update_document(
    doc_id: str,
    doc_update: DocumentUpdate,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='editor', conn=conn)
    
    cursor = conn.cursor()
    now = get_now()
    
    fields = []
    values = []
    
    if doc_update.title is not None:
        fields.append("title = ?")
        values.append(doc_update.title.strip() or 'Untitled Document')
    if doc_update.content_html is not None:
        fields.append("content_html = ?")
        values.append(doc_update.content_html)
    if doc_update.content_text is not None:
        fields.append("content_text = ?")
        values.append(doc_update.content_text)
        
    if not fields:
        conn.close()
        return access['doc']

    fields.append("updated_at = ?")
    values.append(now)
    values.append(doc_id)

    query = f"UPDATE documents SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)

    if doc_update.create_version:
        cursor.execute('SELECT title, content_html FROM documents WHERE id = ?', (doc_id,))
        current_doc = cursor.fetchone()
        version_id = str(uuid.uuid4())
        cursor.execute('''
            INSERT INTO document_versions (id, document_id, title, content_html, created_by, created_at, note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (version_id, doc_id, current_doc['title'], current_doc['content_html'], current_user['id'], now, doc_update.version_note or 'Manual checkpoint'))

    conn.commit()
    
    cursor.execute('SELECT * FROM documents WHERE id = ?', (doc_id,))
    updated_doc = dict(cursor.fetchone())
    updated_doc['user_role'] = access['role']
    conn.close()
    return updated_doc

@router.delete("/{doc_id}")
def delete_document(
    doc_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='owner', conn=conn)
    if access['role'] != 'owner':
        conn.close()
        raise HTTPException(status_code=403, detail='Only the document owner can delete this document')
    
    cursor = conn.cursor()
    cursor.execute('DELETE FROM documents WHERE id = ?', (doc_id,))
    conn.commit()
    conn.close()
    return {"message": "Document deleted successfully", "id": doc_id}

@router.get("/{doc_id}/versions")
def get_versions(
    doc_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    
    cursor = conn.cursor()
    cursor.execute('''
        SELECT v.*, u.name as author_name, u.avatar as author_avatar
        FROM document_versions v
        JOIN users u ON v.created_by = u.id
        WHERE v.document_id = ?
        ORDER BY v.created_at DESC
    ''', (doc_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/{doc_id}/versions/restore")
def restore_version(
    doc_id: str,
    req: VersionRestoreRequest,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='editor', conn=conn)
    
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM document_versions WHERE id = ? AND document_id = ?', (req.version_id, doc_id))
    version = cursor.fetchone()
    if not version:
        conn.close()
        raise HTTPException(status_code=404, detail='Version not found')

    now = get_now()
    cursor.execute('''
        UPDATE documents SET title = ?, content_html = ?, updated_at = ? WHERE id = ?
    ''', (version['title'], version['content_html'], now, doc_id))

    cursor.execute('''
        INSERT INTO document_versions (id, document_id, title, content_html, created_by, created_at, note)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (str(uuid.uuid4()), doc_id, version['title'], version['content_html'], current_user['id'], now, f"Restored from {version['created_at'][:19]}"))

    conn.commit()
    conn.close()
    return {"message": "Document restored successfully"}

def html_to_markdown(html_str: str) -> str:
    md = html_str
    md = re.sub(r'<h1>(.*?)</h1>', lambda m: f"# {m.group(1)}\n\n", md)
    md = re.sub(r'<h2>(.*?)</h2>', lambda m: f"## {m.group(1)}\n\n", md)
    md = re.sub(r'<h3>(.*?)</h3>', lambda m: f"### {m.group(1)}\n\n", md)
    md = re.sub(r'<strong>(.*?)</strong>', lambda m: f"**{m.group(1)}**", md)
    md = re.sub(r'<em>(.*?)</em>', lambda m: f"*{m.group(1)}*", md)
    md = re.sub(r'<u>(.*?)</u>', lambda m: f"_{m.group(1)}_", md)
    md = re.sub(r'<code>(.*?)</code>', lambda m: f"`{m.group(1)}`", md)
    md = re.sub(r'<blockquote><p>(.*?)</p></blockquote>', lambda m: f"> {m.group(1)}\n\n", md)
    md = re.sub(r'<li>(.*?)</li>', lambda m: f"- {m.group(1)}\n", md)
    md = re.sub(r'<ul>|</ul>|<ol>|</ol>', '', md)
    md = re.sub(r'<p>(.*?)</p>', lambda m: f"{m.group(1)}\n\n", md)
    md = re.sub(r'<hr/?>', '---\n\n', md)
    md = re.sub(r'<br/?>', '\n', md)
    md = re.sub(r'<[^>]+>', '', md)
    return md.strip() + "\n"

@router.get("/{doc_id}/export/{export_format}")
def export_document(
    doc_id: str,
    export_format: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    doc = access['doc']
    conn.close()

    title_slug = "".join([c if c.isalnum() else "_" for c in doc['title']]).strip("_") or "document"
    
    if export_format == "html":
        full_html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{doc['title']}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; max-width: 800px; margin: 40px auto; padding: 20px; color: #1e293b; }}
        h1, h2, h3 {{ color: #0f172a; }}
        blockquote {{ border-left: 4px solid #3b82f6; margin: 16px 0; padding: 8px 16px; background: #f8fafc; }}
        pre, code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 4px; font-family: monospace; }}
        table {{ width: 100%; border-collapse: collapse; margin: 16px 0; }}
        th, td {{ border: 1px solid #cbd5e1; padding: 8px 12px; }}
        th {{ background: #f8fafc; }}
    </style>
</head>
<body>
    {doc['content_html']}
</body>
</html>'''
        return Response(content=full_html, media_type="text/html", headers={"Content-Disposition": f'attachment; filename="{title_slug}.html"'})
    
    elif export_format == "md":
        md = html_to_markdown(doc['content_html'])
        return Response(content=md, media_type="text/markdown", headers={"Content-Disposition": f'attachment; filename="{title_slug}.md"'})

    elif export_format == "txt":
        clean_text = re.sub(r'<[^>]+>', ' ', doc['content_html'])
        clean_text = re.sub(r'\s+', ' ', clean_text).strip()
        return Response(content=clean_text, media_type="text/plain", headers={"Content-Disposition": f'attachment; filename="{title_slug}.txt"'})

    raise HTTPException(status_code=400, detail="Supported export formats: html, md, txt")