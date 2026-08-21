# 🚀 Ajaia Docs - Lightweight Collaborative Document Editor

A lightweight, modern, responsive collaborative document editor inspired by **Google Docs**, engineered for internal cross-functional teams at **Ajaia** to accelerate shared documentation and async co-creation.

---

## 🌟 Core Highlights

1. **Document Hub & WYSIWYG Editing Experience**:
   - Google Docs-inspired white canvas with drop shadow and typography formatting.
   - Rich-text capabilities: Headings (H1, H2, H3), Paragraphs, Font family & Size, Bold, Italic, Underline, Strikethrough, Text color, Highlight color, Alignments, Bulleted lists, Numbered lists, Task Checklists, Blockquotes, Code blocks, Dividers, Links, and Tables.
   - Dynamic **Document Outline** (Table of Contents) with smooth heading scroll.
   - Real-time Word count, Character count, and estimated Reading time.
   - Auto-save debouncing with instant visual sync indicators (*"Saving..."*, *"All changes saved"*).
   - Template gallery (*Blank*, *Project Specification*, *Meeting Notes*, *Sprint Retrospective*).

2. **Multi-Format File Ingestion & Attachments**:
   - Ingest `.docx` (Word documents), `.md` (Markdown), `.txt` (Plain text), and `.html` files.
   - Choose between **Creating a New Document** or **Inserting into the Current Cursor Position**.
   - Document attachment drawer: Upload files (images, PDFs, ZIPs), preview, download, and delete.

3. **Granular Role-Based Sharing & Permissions**:
   - Explicit ownership and access roles: **Owner**, **Editor**, and **Viewer**.
   - Interactive **Share Modal**: Add team members, update permissions dynamically, revoke access.
   - **General Access Link**: Toggle between *Restricted*, *Anyone with link (Viewer)*, and *Anyone with link (Editor)*.
   - Enforced backend access control: Read-only lock with banner and disabled toolbar when viewed as Viewer.
   - **One-Click Team Switcher**: Instant switching between seeded team members (*Alex Rivera*, *Sarah Chen*, *Elena Rostova*, *Marcus Vance*) to effortlessly demonstrate sharing and permission flows.

4. **Collaboration & Delight Features (Stretch Goals Included)**:
   - **Inline Threaded Comments**: Highlight any text passage in the document, post comments, reply, mark resolved, or delete.
   - **Version History & Checkpoints**: View chronological revision snapshots with author attribution and one-click rollback.
   - **Multi-Format Export**: Export any document as `.md`, `.html`, `.txt`, or print-ready PDF.
   - **Live Presence Avatars**: Real-time collaborator avatars displaying who is currently viewing the document.

---

## 🛠️ Tech Stack & Architecture

- **Backend**: Python 3.11+ / 3.14 with [FastAPI](https://fastapi.tiangolo.com/), Uvicorn, Pydantic v2.
- **Persistence**: SQLite with WAL mode, normalized relational schema (`documents`, `document_shares`, `document_versions`, `document_comments`, `attachments`, `users`).
- **File Parsers**: `python-docx` for Microsoft Word DOCX parsing and `markdown` for Markdown AST rendering.
- **Realtime**: WebSockets for presence broadcasting and sync notification.
- **Frontend**: Modern Vanilla SPA (zero external JS bundle weight, sub-50ms paint times) styled with responsive CSS and Google Docs layout specifications.
- **Testing**: `pytest` and `httpx` test suite covering CRUD, permissions, parsers, and comments.

---

## ⚡ Quickstart & Local Setup

### 1. Prerequisites
- Python 3.10, 3.11, 3.12, 3.13, or 3.14.

### 2. Clone / Navigate to Project
```bash
cd ajaia-docs