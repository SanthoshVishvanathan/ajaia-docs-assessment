from fastapi import APIRouter, Depends, HTTPException
from app.database import get_db
from app.services.auth_service import get_current_user, check_document_access
from app.models import DocumentShareCreate, DocumentPublicUpdate
import uuid
from datetime import datetime, timezone

router = APIRouter(prefix="/api/documents/{doc_id}", tags=["Sharing"])

def get_now():
    return datetime.now(timezone.utc).isoformat()

@router.get("/shares")
def get_shares(
    doc_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='viewer', conn=conn)
    doc = access['doc']
    
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, email, avatar, role, department FROM users WHERE id = ?', (doc['owner_id'],))
    owner = dict(cursor.fetchone())
    owner['share_role'] = 'owner'

    cursor.execute('''
        SELECT s.id as share_id, s.role as share_role, s.shared_at, u.id, u.name, u.email, u.avatar, u.role, u.department
        FROM document_shares s
        JOIN users u ON s.user_id = u.id
        WHERE s.document_id = ?
        ORDER BY s.shared_at ASC
    ''', (doc_id,))
    shares = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return {
        "document_id": doc_id,
        "is_public": bool(doc['is_public']),
        "public_role": doc['public_role'],
        "owner": owner,
        "collaborators": shares,
        "can_manage": access['can_manage']
    }

@router.post("/shares")
def add_or_update_share(
    doc_id: str,
    share_in: DocumentShareCreate,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='owner', conn=conn)
    if access['role'] != 'owner':
        conn.close()
        raise HTTPException(status_code=403, detail='Only the document owner can modify sharing permissions')

    if share_in.user_id == access['doc']['owner_id']:
        conn.close()
        raise HTTPException(status_code=400, detail='Owner already has full access')

    cursor = conn.cursor()
    now = get_now()
    
    cursor.execute('SELECT id FROM users WHERE id = ?', (share_in.user_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail='User not found')

    cursor.execute('''
        INSERT INTO document_shares (id, document_id, user_id, role, shared_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(document_id, user_id) DO UPDATE SET role = excluded.role, shared_at = excluded.shared_at
    ''', (str(uuid.uuid4()), doc_id, share_in.user_id, share_in.role, now))

    conn.commit()
    conn.close()
    return {"message": "Collaborator updated successfully", "user_id": share_in.user_id, "role": share_in.role}

@router.delete("/shares/{target_user_id}")
def remove_share(
    doc_id: str,
    target_user_id: str,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='owner', conn=conn)
    if access['role'] != 'owner':
        conn.close()
        raise HTTPException(status_code=403, detail='Only the document owner can remove collaborators')

    cursor = conn.cursor()
    cursor.execute('DELETE FROM document_shares WHERE document_id = ? AND user_id = ?', (doc_id, target_user_id))
    conn.commit()
    conn.close()
    return {"message": "Collaborator removed successfully"}

@router.put("/public")
def update_public_access(
    doc_id: str,
    pub_in: DocumentPublicUpdate,
    current_user: dict = Depends(get_current_user)
):
    conn = get_db()
    access = check_document_access(doc_id, current_user['id'], required_role='owner', conn=conn)
    if access['role'] != 'owner':
        conn.close()
        raise HTTPException(status_code=403, detail='Only the document owner can change public access')

    cursor = conn.cursor()
    cursor.execute('''
        UPDATE documents SET is_public = ?, public_role = ? WHERE id = ?
    ''', (1 if pub_in.is_public else 0, pub_in.public_role, doc_id))
    conn.commit()
    conn.close()
    return {"message": "Public access settings updated", "is_public": pub_in.is_public, "public_role": pub_in.public_role}