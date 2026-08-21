from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class UserOut(BaseModel):
    id: str
    name: str
    email: str
    avatar: str
    role: str
    department: str

class DocumentCreate(BaseModel):
    title: str = 'Untitled Document'
    content_html: Optional[str] = '<p></p>'
    content_text: Optional[str] = ''
    template: Optional[str] = None

class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    create_version: Optional[bool] = False
    version_note: Optional[str] = ''

class DocumentShareCreate(BaseModel):
    user_id: str
    role: str = 'viewer'  # 'viewer' | 'editor'

class DocumentPublicUpdate(BaseModel):
    is_public: bool
    public_role: str = 'viewer'

class CommentCreate(BaseModel):
    selected_text: Optional[str] = ''
    comment_text: str
    parent_id: Optional[str] = None

class VersionRestoreRequest(BaseModel):
    version_id: str