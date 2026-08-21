# 🤖 AI-Native Workflow Note

## 1. AI Tools Utilized
- **Antigravity AI Pair Programmer**: Used as the primary architectural partner and full-stack coding assistant.
- **DeepMind Gemini 3.7 Flash**: High-velocity reasoning model utilized for rapid test scaffolding, parser regex construction, and CSS design system generation.

---

## 2. Where AI Materially Accelerated Delivery

1. **Rapid Multi-Format Ingestion Logic**:
   - AI generated the baseline `python-docx` AST run extractor and Markdown converter, saving ~1.5 hours of manual DOM and run traversal coding.
2. **Google Docs Visual System**:
   - AI generated the CSS variables, paper drop-shadow parameters, pagination typography hierarchy, and print media queries in minutes.
3. **Comprehensive Pytest Matrix**:
   - AI synthesized test cases covering document CRUD, granular access control violations (Viewer vs Editor), file uploads, and threaded comments.
4. **Database Migration & Seeding Scaffolding**:
   - Generated realistic seed accounts (Alex, Sarah, Elena, Marcus) with cross-shared documents, revision snapshots, and comments.

---

## 3. AI-Generated Outputs Changed, Refined, or Rejected

1. **Python 3.14 Datetime Deprecation**:
   - *Initial AI output*: Used legacy `datetime.utcnow()`.
   - *Human/Engineering refinement*: Refactored to `datetime.now(timezone.utc)` to comply with modern Python 3.14 strict timezone standards.
2. **Regex-Based HTML to Markdown Escaping**:
   - *Initial AI output*: Simplistic replacement `\1\n\n` caused octal byte interpretation when stringified.
   - *Human/Engineering refinement*: Replaced with robust regex match functions using `lambda m: f"# {m.group(1)}\n\n"`.
3. **Document Ingestion Title Resolution**:
   - *Initial AI output*: Plainly used filename as the title for uploaded Markdown files.
   - *Human/Engineering refinement*: Added intelligent heuristic parser to detect top-level `# Heading` inside Markdown content to use as the true document title.
4. **SQL Binding Parameter Count**:
   - *Initial AI output*: Hardcoded default parameters alongside bound tuples in database seeds.
   - *Human/Engineering refinement*: Cleaned up binding parameter tuples to ensure strict 1:1 SQLite parameter matching.

---

## 4. Verification Strategy & Engineering Quality

- **Automated Verification**: Pytest test suite (`pytest tests/ -v`) executing 8 end-to-end integration tests verifying every API endpoint and access restriction.
- **Permission Matrix Verification**: Verified that Viewer accounts cannot execute `PUT /api/documents/{id}` or modify sharing rights.
- **Cross-Browser UX Testing**: Verified drag-and-drop file ingestion, floating comment button positioning on text selection, and print stylesheet layout.