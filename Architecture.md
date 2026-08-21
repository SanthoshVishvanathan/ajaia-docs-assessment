# Ajaia Docs — Architecture Note

## Overview

Ajaia Docs is a lightweight full-stack collaborative document editor.

The application consists of a browser-based frontend, a FastAPI backend, and SQLite-based persistence.

## Architecture

Browser
    |
    v
FastAPI Backend
    |
    +---- Documents
    |
    +---- Users
    |
    +---- Sharing
    |
    +---- File Uploads
    |
    +---- Comments
    |
    +---- Realtime
    |
    v
SQLite Database

## Frontend

The frontend is implemented using HTML, CSS, and JavaScript.

It provides:

- Document Hub
- Document editor
- Search and filtering
- Sharing interface
- File upload
- Document history
- Comments
- Collaboration indicators

## Backend

FastAPI provides the API layer and separates application functionality into modules for:

- Users
- Documents
- Sharing
- Uploads
- Comments
- Realtime functionality

## Persistence

SQLite is used for the assessment implementation because it keeps the architecture lightweight and easy to run locally.

## File Processing

Supported DOCX, Markdown, and TXT files are parsed and converted into editable document content.

## Access Control

Documents have an owner and can be shared with Editor or Viewer permissions.

Permissions are enforced by the backend rather than only being represented in the UI.

## Testing

Automated integration tests cover important workflows including:

- Documents
- Sharing
- File uploads
- Comments

## Deployment

The application is deployed as a FastAPI web service.

The production service uses:

uvicorn app.main:app --host 0.0.0.0 --port $PORT

## Key Trade-offs

The implementation intentionally avoids enterprise-grade authentication and full conflict-free real-time collaboration.

The goal was to deliver a reliable core product slice within the assessment timebox.

## Future Improvements

With additional development time:

1. Production authentication
2. PostgreSQL-based persistence
3. Object storage for uploaded files
4. Advanced real-time collaboration
5. Improved search and document organization
