const editor = {
    editorEl: null,
    titleInput: null,
    saveTimer: null,
    isSaving: false,
    lastSavedContent: '',
    lastSavedTitle: '',

    init() {
        this.editorEl = document.getElementById('documentEditor');
        this.titleInput = document.getElementById('editorDocTitle');

        this.editorEl.addEventListener('input', () => {
            this.handleContentChange();
            this.updateStats();
            this.updateOutline();
            if (realtime) realtime.sendTyping();
        });

        this.titleInput.addEventListener('input', () => {
            this.handleContentChange();
        });

        document.addEventListener('selectionchange', () => {
            if (document.activeElement === this.editorEl) {
                this.updateToolbarState();
                if (comments) comments.handleSelectionChange();
            }
        });
    },

    loadDocument(doc) {
        if (!this.editorEl) this.init();
        this.titleInput.value = doc.title;
        this.editorEl.innerHTML = doc.content_html || '<p></p>';
        this.lastSavedContent = this.editorEl.innerHTML;
        this.lastSavedTitle = doc.title;

        const canEdit = doc.can_edit;
        this.editorEl.setAttribute('contenteditable', canEdit ? 'true' : 'false');
        document.getElementById('editorToolbar').style.opacity = canEdit ? '1' : '0.5';
        document.querySelectorAll('#editorToolbar button, #editorToolbar select, #editorToolbar input').forEach(el => {
            el.disabled = !canEdit;
        });

        const readonlyBanner = document.getElementById('readOnlyBanner');
        readonlyBanner.style.display = canEdit ? 'none' : 'flex';

        this.setSaveStatus('saved', 'All changes saved');
        this.updateStats();
        this.updateOutline();
    },

    handleContentChange() {
        if (!app.currentDoc || !app.currentDoc.can_edit) return;
        this.setSaveStatus('saving', 'Saving changes...');
        clearTimeout(this.saveTimer);
        this.saveTimer = setTimeout(() => {
            this.saveDocument(false);
        }, 1000);
    },

    async saveDocument(isManual = false) {
        if (!app.currentDoc || !app.currentDoc.can_edit) return;
        const currentHtml = this.editorEl.innerHTML;
        const currentTitle = this.titleInput.value.trim() || 'Untitled Document';
        const currentText = this.editorEl.innerText;

        if (!isManual && currentHtml === this.lastSavedContent && currentTitle === this.lastSavedTitle) {
            this.setSaveStatus('saved', 'All changes saved');
            return;
        }

        try {
            this.isSaving = true;
            await app.api(`/api/documents/${app.currentDoc.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    title: currentTitle,
                    content_html: currentHtml,
                    content_text: currentText,
                    create_version: isManual,
                    version_note: isManual ? 'Manual save checkpoint' : ''
                })
            });

            this.lastSavedContent = currentHtml;
            this.lastSavedTitle = currentTitle;
            this.setSaveStatus('saved', 'All changes saved');
            if (isManual) app.showToast('Document saved successfully');
            if (realtime) realtime.sendContentSynced();
        } catch (e) {
            this.setSaveStatus('error', 'Error saving changes');
            app.showToast(e.message, 'error');
        } finally {
            this.isSaving = false;
        }
    },

    setSaveStatus(state, message) {
        const el = document.getElementById('saveStatus');
        el.className = `save-status ${state}`;
        const icon = state === 'saved' ? '<i class="fa-solid fa-cloud-check"></i>' :
                     state === 'saving' ? '<i class="fa-solid fa-arrows-rotate fa-spin"></i>' :
                     '<i class="fa-solid fa-circle-exclamation"></i>';
        el.innerHTML = `${icon} <span>${message}</span>`;
    },

    exec(command, value = null) {
        if (!app.currentDoc || !app.currentDoc.can_edit) return;
        document.execCommand(command, false, value);
        this.editorEl.focus();
        this.handleContentChange();
        this.updateToolbarState();
    },

    setFormatBlock(tag) {
        this.exec('formatBlock', `<${tag}>`);
    },

    setFontFamily(font) {
        this.exec('fontName', font);
    },

    setFontSize(size) {
        this.exec('fontSize', size);
    },

    setTextColor(color) {
        this.exec('foreColor', color);
    },

    setHighlightColor(color) {
        this.exec('hiliteColor', color);
    },

    insertLink() {
        const url = prompt('Enter web link URL (https://...):');
        if (url) {
            this.exec('createLink', url);
        }
    },

    insertImagePrompt() {
        const url = prompt('Enter Image URL:');
        if (url) {
            this.exec('insertImage', url);
        }
    },

    insertTable() {
        const tableHtml = `
            <table border="1" style="border-collapse: collapse; width: 100%; margin: 12px 0;">
                <tr>
                    <th style="padding: 8px; border: 1px solid #cbd5e1; background: #f8fafc;">Header 1</th>
                    <th style="padding: 8px; border: 1px solid #cbd5e1; background: #f8fafc;">Header 2</th>
                    <th style="padding: 8px; border: 1px solid #cbd5e1; background: #f8fafc;">Header 3</th>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #cbd5e1;">Data 1</td>
                    <td style="padding: 8px; border: 1px solid #cbd5e1;">Data 2</td>
                    <td style="padding: 8px; border: 1px solid #cbd5e1;">Data 3</td>
                </tr>
            </table>
            <p></p>
        `;
        this.exec('insertHTML', tableHtml);
    },

    insertChecklist() {
        const checkHtml = `
            <ul style="list-style: none; padding-left: 0.5rem;">
                <li style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.35rem;">
                    <input type="checkbox" onchange="this.nextElementSibling.style.textDecoration = this.checked ? 'line-through' : 'none'">
                    <span>Action item description</span>
                </li>
            </ul>
            <p></p>
        `;
        this.exec('insertHTML', checkHtml);
    },

    updateToolbarState() {
        const boldActive = document.queryCommandState('bold');
        const italicActive = document.queryCommandState('italic');
        const underlineActive = document.queryCommandState('underline');
        const strikeActive = document.queryCommandState('strikeThrough');

        document.getElementById('btnBold').classList.toggle('active', boldActive);
        document.getElementById('btnItalic').classList.toggle('active', italicActive);
        document.getElementById('btnUnderline').classList.toggle('active', underlineActive);
        document.getElementById('btnStrike').classList.toggle('active', strikeActive);
    },

    updateOutline() {
        const outlineList = document.getElementById('outlineList');
        const headings = this.editorEl.querySelectorAll('h1, h2, h3');
        if (headings.length === 0) {
            outlineList.innerHTML = '<li style="font-size: 0.8rem; color: var(--text-subtle); padding: 0.5rem 0;">Headings you add to the document will appear here.</li>';
            return;
        }

        outlineList.innerHTML = Array.from(headings).map((h, i) => {
            const tag = h.tagName.toLowerCase();
            const text = h.innerText.trim() || `Untitled Heading ${i + 1}`;
            const headingId = `heading_${i}`;
            h.id = headingId;
            return `<li class="outline-item ${tag}" onclick="editor.scrollToHeading('${headingId}')">${app.escapeHtml(text)}</li>`;
        }).join('');
    },

    scrollToHeading(headingId) {
        const target = document.getElementById(headingId);
        if (target) {
            target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    },

    updateStats() {
        const text = this.editorEl.innerText || '';
        const words = text.trim() ? text.trim().split(/\\s+/).length : 0;
        const chars = text.length;
        const readMins = Math.max(1, Math.ceil(words / 200));

        document.getElementById('wordStats').innerText = `${words} words • ${chars} characters`;
        document.getElementById('readingTime').innerText = `Reading time: ~${readMins} min`;
    },

    async exportAs(format) {
        if (!app.currentDoc) return;
        window.location.href = `/api/documents/${app.currentDoc.id}/export/${format}?x-user-id=${app.currentUser.id}`;
        app.showToast(`Exported as .${format}`);
    },

    async loadVersions() {
        if (!app.currentDoc) return;
        try {
            const versions = await app.api(`/api/documents/${app.currentDoc.id}/versions`);
            const listEl = document.getElementById('versionsList');
            if (versions.length === 0) {
                listEl.innerHTML = '<p style="font-size:0.85rem; color:var(--text-muted);">No version snapshots yet.</p>';
                return;
            }

            listEl.innerHTML = versions.map(v => `
                <div class="comment-card">
                    <div class="comment-author-row">
                        <div class="comment-author-info">
                            <img src="${v.author_avatar}" class="comment-avatar" alt="${v.author_name}">
                            <span class="comment-author-name">${v.author_name}</span>
                        </div>
                        <span class="comment-date">${app.formatDate(v.created_at)}</span>
                    </div>
                    <div style="font-size:0.825rem; font-weight:600; margin-bottom:0.25rem;">${app.escapeHtml(v.title)}</div>
                    <div style="font-size:0.75rem; color:var(--text-muted); margin-bottom:0.6rem;">${app.escapeHtml(v.note || 'Snapshot')}</div>
                    ${app.currentDoc.can_edit ? `
                        <button class="btn btn-secondary btn-sm" style="width:100%;" onclick="editor.restoreVersion('${v.id}')">
                            <i class="fa-solid fa-rotate-left"></i> Restore This Version
                        </button>
                    ` : ''}
                </div>
            `).join('');
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async createManualSnapshot() {
        const note = prompt('Enter a label or note for this version snapshot:');
        if (note === null) return;
        try {
            await app.api(`/api/documents/${app.currentDoc.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    create_version: true,
                    version_note: note || 'Manual snapshot'
                })
            });
            app.showToast('Version snapshot created!');
            this.loadVersions();
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async restoreVersion(versionId) {
        if (!confirm('Are you sure you want to restore this version? Your current draft will be overwritten.')) return;
        try {
            await app.api(`/api/documents/${app.currentDoc.id}/versions/restore`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ version_id: versionId })
            });
            app.showToast('Document restored successfully');
            await app.openDocument(app.currentDoc.id);
            this.loadVersions();
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    }
};