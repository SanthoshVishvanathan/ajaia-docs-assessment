from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.services.auth_service import get_current_user, check_document_access
from app.models import CommentCreate
import uuid
from datetime import datetime, timezone

router = APIRouter(prefix="/api/documents/{doc_id}/comments", tags=["Comments"])

def get_now():
    return datetime.now(timezone.utc).isoformat()

@router.get("")
def get_comments(
    doc_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.*, u.name as user_name, u.avatar as user_avatar, u.role as user_role
        FROM document_comments c
        JOIN users u ON c.user_id = u.id
        WHERE c.document_id = ?
        ORDER BY c.created_at ASC
    ''', (doc_id,))
    all_comments = [dict(r) for r in cursor.fetchall()]
    conn.close()

    roots = []
    children_map = {}
    for c in all_comments:
        c['replies'] = []
        if c['parent_id']:
            children_map.setdefault(c['parent_id'], []).append(c)
        else:
            roots.append(c)

    for r in roots:
        r['replies'] = children_map.get(r['id'], [])

    return roots

@router.post("")
def add_comment(
    doc_id: str,
    comment_in: CommentCreate,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    
    comment_id = str(uuid.uuid4())
    now = get_now()
    
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO document_comments (id, document_id, user_id, selected_text, comment_text, is_resolved, parent_id, created_at)
        VALUES (?, ?, ?, ?, ?, 0, ?, ?)
    ''', (comment_id, doc_id, current_user['id'], comment_in.selected_text or '', comment_in.comment_text.strip(), comment_in.parent_id, now))
    
    conn.commit()
    conn.close()
    
    return {
        "id": comment_id,
        "document_id": doc_id,
        "user_id": current_user['id'],
        "user_name": current_user['name'],
        "user_avatar": current_user['avatar'],
        "selected_text": comment_in.selected_text,
        "comment_text": comment_in.comment_text,
        "is_resolved": 0,
        "parent_id": comment_in.parent_id,
        "created_at": now,
        "replies": []
    }

@router.put("/{comment_id}/resolve")
def resolve_comment(
    doc_id: str,
    comment_id: str,
    resolved: bool = True,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    check_document_access(doc_id, current_user['id'], required_role='editor', conn=conn)
    
    cursor = conn.cursor()
    cursor.execute('UPDATE document_comments SET is_resolved = ? WHERE id = ? AND document_id = ?', (1 if resolved else 0, comment_id, doc_id))
    conn.commit()
    conn.close()
    return {"message": "Comment status updated", "is_resolved": resolved}

@router.delete("/{comment_id}")
def delete_comment(
    doc_id: str,
    comment_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    
    cursor = conn.cursor()
    cursor.execute('SELECT user_id FROM document_comments WHERE id = ? AND document_id = ?', (comment_id, doc_id))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail='Comment not found')

    if row['user_id'] != current_user['id'] and access['role'] != 'owner':
        conn.close()
        raise HTTPException(status_code=403, detail='You can only delete your own comments or as the document owner')

    cursor.execute('DELETE FROM document_comments WHERE id = ? OR parent_id = ?', (comment_id, comment_id))
    conn.commit()
    conn.close()
    return {"message": "Comment deleted successfully"}