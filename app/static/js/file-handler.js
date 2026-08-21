const fileHandler = {
    isUploading: false,

    init() {
        const dropZone = document.getElementById('fileDropZone');
        if (!dropZone) return;

        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                dropZone.style.borderColor = '#2563eb';
                dropZone.style.background = '#dbeafe';
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, (e) => {
                e.preventDefault();
                dropZone.style.borderColor = '#3b82f6';
                dropZone.style.background = '#eff6ff';
            }, false);
        });

        dropZone.addEventListener('drop', (e) => {
            const dt = e.dataTransfer;
            const files = dt.files;
            if (files.length > 0) {
                this.handleFileSelect(files[0]);
            }
        });
    },

    openImportModal(isGlobal = false) {
        const modal = document.getElementById('importModal');
        const optGroup = document.getElementById('importOptionsGroup');
        if (isGlobal || !app.currentDoc) {
            optGroup.style.display = 'none';
            document.getElementById('importAsNewRadio').checked = true;
        } else {
            optGroup.style.display = 'block';
        }
        modal.classList.add('active');
        this.init();
    },

    closeImportModal() {
        document.getElementById('importModal').classList.remove('active');
    },

    async handleFileSelect(file) {
        if (!file) return;
        this.closeImportModal();
        const createAsNew = document.getElementById('importAsNewRadio').checked || !app.currentDoc;

        const formData = new FormData();
        formData.append('file', file);
        formData.append('create_document', createAsNew ? 'true' : 'false');

        try {
            app.showToast(`Importing ${file.name}...`);
            const res = await fetch('/api/uploads/import', {
                method: 'POST',
                headers: { 'x-user-id': app.currentUser.id },
                body: formData
            });

            if (!res.ok) {
                const err = await res.json().catch(() => ({ detail: 'Import failed' }));
                throw new Error(err.detail);
            }

            const data = await res.json();
            if (createAsNew && data.document_id) {
                app.showToast(`Document "${data.title}" created from file!`);
                await app.openDocument(data.document_id);
            } else if (!createAsNew && app.currentDoc) {
                editor.exec('insertHTML', data.html);
                app.showToast(`Imported content from ${file.name}`);
            }
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async loadAttachments(docId) {
        try {
            const attachments = await app.api(`/api/documents/${docId}/attachments`);
            document.getElementById('attachCountBadge').innerText = attachments.length;
            const listEl = document.getElementById('attachmentsList');
            if (attachments.length === 0) {
                listEl.innerHTML = '<p style="font-size:0.85rem; color:var(--text-muted); text-align:center;">No attachments uploaded yet.</p>';
                return;
            }

            listEl.innerHTML = attachments.map(a => {
                const sizeKb = Math.round(a.file_size / 1024);
                return `
                    <div class="comment-card" style="display:flex; align-items:center; justify-content:space-between; gap:0.5rem;">
                        <div style="display:flex; align-items:center; gap:0.5rem; overflow:hidden;">
                            <i class="fa-solid fa-file" style="font-size:1.25rem; color:var(--primary);"></i>
                            <div style="overflow:hidden;">
                                <div style="font-size:0.825rem; font-weight:600; text-overflow:ellipsis; overflow:hidden; white-space:nowrap;">${app.escapeHtml(a.original_name)}</div>
                                <div style="font-size:0.7rem; color:var(--text-muted);">${sizeKb} KB &bull; ${a.uploader_name}</div>
                            </div>
                        </div>
                        <div style="display:flex; gap:0.3rem;">
                            <a href="${a.download_url}" download class="btn btn-secondary btn-sm" title="Download"><i class="fa-solid fa-download"></i></a>
                            ${app.currentDoc.can_edit ? `
                                <button class="btn btn-secondary btn-sm" style="color:var(--danger);" onclick="fileHandler.deleteAttachment('${a.id}')" title="Delete"><i class="fa-solid fa-trash"></i></button>
                            ` : ''}
                        </div>
                    </div>
                `;
            }).join('');
        } catch (e) {
            console.error('Error loading attachments', e);
        }
    },

    async handleAttachmentUpload(file) {
        if (!file || !app.currentDoc) return;
        const formData = new FormData();
        formData.append('file', file);

        try {
            app.showToast(`Uploading attachment ${file.name}...`);
            const res = await fetch(`/api/documents/${app.currentDoc.id}/attachments`, {
                method: 'POST',
                headers: { 'x-user-id': app.currentUser.id },
                body: formData
            });

            if (!res.ok) {
                const err = await res.json().catch(() => ({ detail: 'Upload failed' }));
                throw new Error(err.detail);
            }

            app.showToast('Attachment uploaded successfully');
            await this.loadAttachments(app.currentDoc.id);
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async deleteAttachment(attachmentId) {
        if (!confirm('Delete this attachment?')) return;
        try {
            await app.api(`/api/attachments/${attachmentId}`, { method: 'DELETE' });
            app.showToast('Attachment deleted');
            await this.loadAttachments(app.currentDoc.id);
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    }
};