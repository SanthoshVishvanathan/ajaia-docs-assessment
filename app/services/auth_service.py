from fastapi import Header, HTTPException
from app.database import get_db
import sqlite3

def get_current_user(x_user_id: str = Header(default='user_alex')):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (x_user_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {
            'id': 'user_alex',
            'name': 'Alex Rivera',
            'email': 'alex@ajaia.internal',
            'avatar': 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80',
            'role': 'Engineering Lead',
            'department': 'Engineering'
        }
    return dict(row)

def check_document_access(document_id: str, user_id: str, required_role: str = 'viewer', conn: sqlite3.Connection = None):
    should_close = False
    if conn is None:
        conn = get_db()
        should_close = True

    cursor = conn.cursor()
    cursor.execute('SELECT * FROM documents WHERE id = ?', (document_id,))
    doc = cursor.fetchone()

    if not doc:
        if should_close:
            conn.close()
        raise HTTPException(status_code=404, detail='Document not found')

    doc_dict = dict(doc)

    # 1. Owner has full permissions
    if doc_dict['owner_id'] == user_id:
        if should_close:
            conn.close()
        return {'doc': doc_dict, 'role': 'owner', 'can_edit': True, 'can_manage': True}

    # 2. Check explicit share
    cursor.execute('SELECT role FROM document_shares WHERE document_id = ? AND user_id = ?', (document_id, user_id))
    share = cursor.fetchone()

    if share:
        share_role = share['role']
        if required_role == 'editor' and share_role != 'editor':
            if should_close:
                conn.close()
            raise HTTPException(status_code=403, detail='Read-only access: editor permissions required')
        if should_close:
            conn.close()
        return {'doc': doc_dict, 'role': share_role, 'can_edit': (share_role == 'editor'), 'can_manage': False}

    # 3. Check public link access
    if doc_dict['is_public']:
        pub_role = doc_dict['public_role']
        if required_role == 'editor' and pub_role != 'editor':
            if should_close:
                conn.close()
            raise HTTPException(status_code=403, detail='Read-only access via public link')
        if should_close:
            conn.close()
        return {'doc': doc_dict, 'role': pub_role, 'can_edit': (pub_role == 'editor'), 'can_manage': False}

    if should_close:
        conn.close()
    raise HTTPException(status_code=403, detail='You do not have access to this document')