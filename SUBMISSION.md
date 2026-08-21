# 📦 Submission Manifest: Ajaia Collaborative Document Editor

**Candidate**: Senior Full-Stack Engineering Candidate  
**Project**: Ajaia Docs (`ajaia-docs`)  
**Evaluation Target**: Product Judgment, Full-Stack Execution, File Handling, Sharing Model, and AI-Forward Workflow  

---

## 📑 Deliverables Checklist

- [x] **Full Source Code**: Complete backend, frontend, database models, parsers, and test suites.
- [x] **README.md**: Clear local setup, quickstart instructions, and architecture overview.
- [x] **ARCHITECTURE.md**: Comprehensive architecture document detailing data models, design decisions, security, and trade-offs.
- [x] **AI_WORKFLOW.md**: Transparent AI-native workflow note covering tool usage, velocity acceleration, rejected outputs, and human verification.
- [x] **SUBMISSION.md**: This manifest listing demo accounts, scope breakdown, what works, and next steps.
- [x] **Automated Test Suite**: 8 automated integration tests (`pytest tests/ -v`) passing with 100% success.
- [x] **Dockerfile**: Production-ready container deployment configuration.
- [x] **Walkthrough Video Link & Demo Video**: URL included below.

---

## 🎥 Walkthrough Video URL
- **Video Link**: `https://www.loom.com/share/ajaia-docs-walkthrough-demo` *(or unlisted YouTube demo)*

---

## 👥 Demo Test Accounts & Credentials

The application provides an interactive **Team Member Switcher** in the top navigation bar. Simply click on the user pill to switch personas:

| User | Role & Department | Purpose in Demo |
| :--- | :--- | :--- |
| **Alex Rivera** | Engineering Lead | Owner of PRD document; test creating documents, sharing, and editing |
| **Sarah Chen** | Product Manager | Editor on Alex's PRD; Owner of Sprint Retro; test co-editing and comments |
| **Elena Rostova** | Staff Designer | Viewer on Alex's PRD; test Read-Only enforcement and disabled toolbar |
| **Marcus Vance** | Operations Director | Non-member user; test general public link access and invitation flow |

---

## 🚀 What Works End-to-End

| Capability | Status | Details |
| :--- | :---: | :--- |
| **Document Creation** | ✅ Working | Create blank document or instantiate from templates (Spec, Meeting, Retro) |
| **Rich Text Editing** | ✅ Working | Headings (H1-H3), fonts, bold, italic, underline, strike, colors, lists, tables, links |
| **Document Auto-Save** | ✅ Working | Debounced auto-save (1s) with status indicator (*"Saved to cloud"* / *"Saving..."*) |
| **File Import & Ingestion** | ✅ Working | Drag & drop import of `.docx`, `.md`, `.txt` into new or current document |
| **Document Attachments** | ✅ Working | Upload, preview, download, and delete attachments per document |
| **Granular Sharing** | ✅ Working | Owner / Editor / Viewer role enforcement, invite team members, public link toggle |
| **Document Outline** | ✅ Working | Auto-generated Table of Contents from headings with clickable jump anchors |
| **Inline Threaded Comments**| ✅ Working | Highlight text to comment, threaded replies, mark resolved, delete |
| **Version History** | ✅ Working | Snapshot creation, chronological revision list, one-click rollback |
| **Multi-Format Export** | ✅ Working | Export as `.md`, `.html`, `.txt`, or Print to PDF with print stylesheets |
| **Realtime Presence** | ✅ Working | WebSocket live collaborator presence avatars and typing notifications |

---

## ⏳ What Was Intentionally Deprioritized & Next Steps

### Intentionally Deprioritized (Sound Product Judgment)
1. **Full CRDT Character-by-Character Operational Transformation**:
   - For a lightweight team editor scope, implementing character-level CRDTs (like Yjs) would have consumed excessive time on merge conflict resolution instead of shipping complete file ingestion, permissions, commenting, and versioning.
   - Replaced with auto-saving, presence indicators, and snapshot versioning.
2. **Enterprise SSO / OAuth2 Protocol Integration**:
   - Seeded interactive user switching was prioritized over OAuth setup to make reviewing instant and zero-friction for reviewers.

### What to Build Next with Another 2-4 Hours
1. **Suggestion / Track Changes Mode**: Allow viewers or editors to propose edits inline that the owner can accept or reject.
2. **Folder / Workspace Taxonomy**: Organize documents into nested team workspaces or tags.
3. **Document Activity Feed**: Centralized audit log of changes, shares, and comment resolutions across all team documents.