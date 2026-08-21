import sqlite3
import os
import uuid
from datetime import datetime, timezone

DB_PATH = os.environ.get('DB_PATH', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ajaia_docs.db'))

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    conn = get_db()
    with conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                avatar TEXT NOT NULL,
                role TEXT NOT NULL,
                department TEXT NOT NULL
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content_html TEXT NOT NULL DEFAULT '',
                content_text TEXT NOT NULL DEFAULT '',
                owner_id TEXT NOT NULL,
                is_public INTEGER NOT NULL DEFAULT 0,
                public_role TEXT NOT NULL DEFAULT 'viewer',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users (id) ON DELETE CASCADE
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS document_shares (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'viewer',
                shared_at TEXT NOT NULL,
                UNIQUE(document_id, user_id),
                FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS document_versions (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                title TEXT NOT NULL,
                content_html TEXT NOT NULL,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                note TEXT DEFAULT '',
                FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE,
                FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE CASCADE
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS document_comments (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                selected_text TEXT NOT NULL DEFAULT '',
                comment_text TEXT NOT NULL,
                is_resolved INTEGER NOT NULL DEFAULT 0,
                parent_id TEXT DEFAULT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (parent_id) REFERENCES document_comments (id) ON DELETE CASCADE
            )
        ''')

        conn.execute('''
            CREATE TABLE IF NOT EXISTS attachments (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                original_name TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                content_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                uploaded_by TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE,
                FOREIGN KEY (uploaded_by) REFERENCES users (id) ON DELETE CASCADE
            )
        ''')

    seed_data(conn)
    conn.close()

def seed_data(conn):
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as count FROM users')
    if cursor.fetchone()['count'] == 0:
        users = [
            ('user_alex', 'Alex Rivera', 'alex@ajaia.internal', 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80', 'Engineering Lead', 'Engineering'),
            ('user_sarah', 'Sarah Chen', 'sarah@ajaia.internal', 'https://images.unsplash.com/photo-1580489944761-15a19d654956?w=150&auto=format&fit=crop&q=80', 'Product Manager', 'Product'),
            ('user_elena', 'Elena Rostova', 'elena@ajaia.internal', 'https://images.unsplash.com/photo-1517841905240-472988babdf9?w=150&auto=format&fit=crop&q=80', 'Staff Designer', 'Design'),
            ('user_marcus', 'Marcus Vance', 'marcus@ajaia.internal', 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80', 'Operations Director', 'Operations')
        ]
        cursor.executemany('INSERT INTO users (id, name, email, avatar, role, department) VALUES (?, ?, ?, ?, ?, ?)', users)

        now = datetime.now(timezone.utc).isoformat()
        
        # Sample Doc 1: PRD
        doc1_id = 'doc_prd_ajaia'
        doc1_html = """<h1>🚀 Product Requirements: Ajaia Collaborative Docs</h1>
<p><strong>Status:</strong> <span style="color: #059669; font-weight: bold;">Active Draft</span> | <strong>Author:</strong> Alex Rivera | <strong>Target Release:</strong> Q3</p>
<hr>
<h2>1. Executive Summary</h2>
<p>Ajaia Docs is our new internal document workspace built for lightning-fast collaborative writing, knowledge sharing, and structured project documentation across cross-functional teams.</p>
<h2>2. Core Functional Requirements</h2>
<ul>
  <li><strong>Rich Text Engine:</strong> Clean WYSIWYG editing with headings, lists, blockquotes, tables, and code snippets.</li>
  <li><strong>Multi-Format File Ingestion:</strong> Seamless import of existing <code>.docx</code>, <code>.md</code>, and <code>.txt</code> documents.</li>
  <li><strong>Granular Sharing:</strong> Role-based access control (<em>Owner</em>, <em>Editor</em>, <em>Viewer</em>) and public link sharing.</li>
  <li><strong>Inline Commenting:</strong> Highlighted contextual threads with resolve workflows.</li>
</ul>
<blockquote><p>"Moving fast on shared work requires tools that disappear into the background and allow seamless co-creation."</p></blockquote>
<h2>3. Milestones & Deliverables</h2>
<ol>
  <li>Architecture foundation & SQLite persistence layer</li>
  <li>Document editor canvas with Google Docs-inspired typography</li>
  <li>File upload dropzone and document attachment support</li>
  <li>Sharing permissions engine and user switcher</li>
</ol>
<p><em>Please review the draft and leave comments on the milestones section.</em></p>"""

        cursor.execute('''
            INSERT INTO documents (id, title, content_html, content_text, owner_id, is_public, public_role, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (doc1_id, '🚀 Product Requirements: Ajaia Collaborative Docs', doc1_html, 'Product Requirements: Ajaia Collaborative Docs Executive Summary Milestones', 'user_alex', 0, 'viewer', now, now))

        cursor.execute('INSERT INTO document_shares (id, document_id, user_id, role, shared_at) VALUES (?, ?, ?, ?, ?)',
                       (str(uuid.uuid4()), doc1_id, 'user_sarah', 'editor', now))
        cursor.execute('INSERT INTO document_shares (id, document_id, user_id, role, shared_at) VALUES (?, ?, ?, ?, ?)',
                       (str(uuid.uuid4()), doc1_id, 'user_elena', 'viewer', now))

        cursor.execute('INSERT INTO document_versions (id, document_id, title, content_html, created_by, created_at, note) VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (str(uuid.uuid4()), doc1_id, '🚀 Product Requirements: Ajaia Collaborative Docs', doc1_html, 'user_alex', now, 'Initial PRD draft'))

        cursor.execute('INSERT INTO document_comments (id, document_id, user_id, selected_text, comment_text, is_resolved, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (str(uuid.uuid4()), doc1_id, 'user_sarah', 'Milestones & Deliverables', 'Looks solid! Can we also include an automated test suite verification in Milestone 4?', 0, now))

        # Sample Doc 2: Design Specs
        doc2_id = 'doc_design_guide'
        doc2_html = """<h1>🎨 Ajaia Design System & Typography Specs</h1>
<p>This living document defines our typography scale, brand color tokens, and layout guidelines for internal productivity tools.</p>
<h2>1. Color Palette</h2>
<ul>
  <li><strong>Primary Blue:</strong> <code>#2563EB</code> (Actions, links, focused highlights)</li>
  <li><strong>Slate Neutral:</strong> <code>#0F172A</code> (High-contrast text)</li>
  <li><strong>Emerald Accent:</strong> <code>#10B981</code> (Success & saved states)</li>
  <li><strong>Amber Warning:</strong> <code>#F59E0B</code> (Draft & in-progress badges)</li>
</ul>
<h2>2. Typography Hierarchy</h2>
<p>We adopt clean system sans-serif font stacks for optimal legibility across high-density reading environments.</p>
<h3>Heading Scales</h3>
<p>H1: 28px SemiBold | H2: 22px SemiBold | H3: 18px Medium | Body: 15px Regular (Line-height: 1.6)</p>"""
        cursor.execute('''
            INSERT INTO documents (id, title, content_html, content_text, owner_id, is_public, public_role, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (doc2_id, '🎨 Ajaia Design System & Typography Specs', doc2_html, 'Ajaia Design System Typography Specs Color Palette', 'user_elena', 1, 'viewer', now, now))
        
        cursor.execute('INSERT INTO document_shares (id, document_id, user_id, role, shared_at) VALUES (?, ?, ?, ?, ?)',
                       (str(uuid.uuid4()), doc2_id, 'user_alex', 'editor', now))

        # Sample Doc 3: Sprint Retro
        doc3_id = 'doc_sprint_retro'
        doc3_html = """<h1>📋 Team Sprint Retrospective - Sprint 42</h1>
<h2>What Went Well</h2>
<ul>
  <li>Async collaboration reduced recurring sync meeting overhead by 35%.</li>
  <li>File import speed for markdown and docx is sub-100ms.</li>
  <li>Sharing permissions test coverage passed all edge cases.</li>
</ul>
<h2>Action Items</h2>
<ol>
  <li>Alex to finalize real-time presence indicators on top toolbar.</li>
  <li>Elena to polish document canvas drop shadow and print stylesheet.</li>
  <li>Sarah to prepare demo walkthrough video for team distribution.</li>
</ol>"""
        cursor.execute('''
            INSERT INTO documents (id, title, content_html, content_text, owner_id, is_public, public_role, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (doc3_id, '📋 Team Sprint Retrospective - Sprint 42', doc3_html, 'Team Sprint Retrospective What Went Well Action Items', 'user_sarah', 0, 'viewer', now, now))

        conn.commit()