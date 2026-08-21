from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from app.database import get_db
from app.services.auth_service import get_current_user, check_document_access
from app.services.parser import parse_docx_to_html, parse_markdown_to_html, parse_text_to_html
import os
import uuid
import re
from datetime import datetime, timezone

router = APIRouter(prefix="/api", tags=["Uploads"])

def get_now():
    return datetime.now(timezone.utc).isoformat()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/uploads/import")
async def import_file(
    file: UploadFile = File(...),
    create_document: bool = Form(default=False),
    current_user: dict = Depends(get_current_user)
):
    filename = file.filename or "uploaded_file"
    ext = os.path.splitext(filename)[1].lower()
    
    allowed = ['.docx', '.md', '.markdown', '.txt', '.html', '.htm']
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported file type. Supported types: {', '.join(allowed)}")

    content_bytes = await file.read()
    fallback_title = os.path.splitext(filename)[0].replace("_", " ").replace("-", " ").title()
    title = fallback_title
    
    if ext in ['.md', '.markdown']:
        text_str = content_bytes.decode('utf-8', errors='replace')
        h1_match = re.search(r'^\s*#\s+(.+)$', text_str, re.MULTILINE)
        if h1_match:
            title = h1_match.group(1).strip()
        html_content = parse_markdown_to_html(text_str)
        text_content = text_str
    elif ext == '.docx':
        html_content = parse_docx_to_html(content_bytes)
        h1_match = re.search(r'<h1>(.*?)</h1>', html_content)
        if h1_match:
            title = re.sub(r'<[^>]+>', '', h1_match.group(1)).strip()
        text_content = title
    elif ext in ['.html', '.htm']:
        html_content = content_bytes.decode('utf-8', errors='replace')
        text_content = title
    else:  # .txt
        text_str = content_bytes.decode('utf-8', errors='replace')
        first_line = text_str.strip().split('\n')[0][:50]
        if first_line:
            title = first_line
        html_content = parse_text_to_html(text_str)
        text_content = text_str

    if create_document:
        conn = get_db()
        cursor = conn.cursor()
        doc_id = f"doc_{uuid.uuid4().hex[:10]}"
        now = get_now()
        
        cursor.execute('''
            INSERT INTO documents (id, title, content_html, content_text, owner_id, is_public, public_role, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 0, 'viewer', ?, ?)
        ''', (doc_id, title, html_content, text_content[:500], current_user['id'], now, now))

        cursor.execute('''
            INSERT INTO document_versions (id, document_id, title, content_html, created_by, created_at, note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (str(uuid.uuid4()), doc_id, title, html_content, current_user['id'], now, f"Imported from {filename}"))

        conn.commit()
        conn.close()
        
        return {
            "document_id": doc_id,
            "title": title,
            "html": html_content,
            "message": f"Successfully imported and created document '{title}'"
        }

    return {
        "title": title,
        "html": html_content,
        "text": text_content,
        "filename": filename
    }

@router.post("/documents/{doc_id}/attachments")
async def upload_attachment(
    doc_id: str,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    check_document_access(doc_id, current_user['id'], required_role='editor', conn=conn)
    
    file_bytes = await file.read()
    size = len(file_bytes)
    orig_name = file.filename or "attachment"
    safe_filename = f"{uuid.uuid4().hex}_{orig_name}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)
    
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    attach_id = f"att_{uuid.uuid4().hex[:8]}"
    now = get_now()

    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO attachments (id, document_id, filename, original_name, file_size, content_type, file_path, uploaded_by, uploaded_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (attach_id, doc_id, safe_filename, orig_name, size, file.content_type or 'application/octet-stream', file_path, current_user['id'], now))
    
    conn.commit()
    conn.close()

    return {
        "id": attach_id,
        "filename": safe_filename,
        "original_name": orig_name,
        "file_size": size,
        "content_type": file.content_type,
        "url": f"/api/attachments/{attach_id}/download"
    }

@router.get("/documents/{doc_id}/attachments")
def list_attachments(
    doc_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.*, u.name as uploader_name, u.avatar as uploader_avatar
        FROM attachments a
        JOIN users u ON a.uploaded_by = u.id
        WHERE a.document_id = ?
        ORDER BY a.uploaded_at DESC
    ''', (doc_id,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    
    for r in rows:
        r['download_url'] = f"/api/attachments/{r['id']}/download"
    return rows

@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM attachments WHERE id = ?', (attachment_id,))
    row = cursor.fetchone()
    conn.close()
    if not row or not os.path.exists(row['file_path']):
        raise HTTPException(status_code=404, detail='Attachment not found')
    
    return FileResponse(row['file_path'], filename=row['original_name'], media_type=row['content_type'])

@router.delete("/attachments/{attachment_id}")
def delete_attachment(
    attachment_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM attachments WHERE id = ?', (attachment_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail='Attachment not found')

    check_document_access(row['document_id'], current_user['id'], required_role='editor', conn=conn)
    
    if os.path.exists(row['file_path']):
        try:
            os.remove(row['file_path'])
        except Exception:
            pass

    cursor.execute('DELETE FROM attachments WHERE id = ?', (attachment_id,))
    conn.commit()
    conn.close()
    return {"message": "Attachment deleted successfully"}