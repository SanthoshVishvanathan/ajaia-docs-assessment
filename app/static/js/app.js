const app = {
    currentUser: null,
    usersList: [],
    currentDoc: null,
    currentFilter: 'all',
    searchQuery: '',
    activeDrawer: null,

    async init() {
        await this.loadUsers();
        await this.loadDocuments();
        this.setupSearch();
        this.setupKeyboardShortcuts();

        const urlParams = new URLSearchParams(window.location.search);
        const docId = urlParams.get('doc');
        if (docId) {
            await this.openDocument(docId);
        }
    },

    async api(url, options = {}) {
        options.headers = options.headers || {};
        if (this.currentUser) {
            options.headers['x-user-id'] = this.currentUser.id;
        }
        const res = await fetch(url, options);
        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: 'API Error' }));
            throw new Error(err.detail || 'Request failed');
        }
        return res.json();
    },

    async loadUsers() {
        try {
            this.usersList = await this.api('/api/users');
            const savedUserId = localStorage.getItem('ajaia_user_id') || 'user_alex';
            this.currentUser = this.usersList.find(u => u.id === savedUserId) || this.usersList[0];
            this.renderUserUI();
        } catch (e) {
            console.error('Failed to load users', e);
        }
    },

    renderUserUI() {
        if (!this.currentUser) return;
        document.getElementById('currentAvatar').src = this.currentUser.avatar;
        document.getElementById('currentUserName').innerText = this.currentUser.name;
        document.getElementById('currentUserRole').innerText = this.currentUser.role;

        const listEl = document.getElementById('userOptionsList');
        listEl.innerHTML = this.usersList.map(u => `
            <div class="user-option ${u.id === this.currentUser.id ? 'active' : ''}" onclick="app.switchUser('${u.id}')">
                <img src="${u.avatar}" class="user-avatar" alt="${u.name}">
                <div class="user-info">
                    <span class="user-name">${u.name} ${u.id === this.currentUser.id ? '✓' : ''}</span>
                    <span class="user-role-tag">${u.role} &bull; ${u.department}</span>
                </div>
            </div>
        `).join('');
    },

    async switchUser(userId) {
        this.currentUser = this.usersList.find(u => u.id === userId);
        localStorage.setItem('ajaia_user_id', userId);
        this.renderUserUI();
        this.toggleUserMenu(false);
        this.showToast(`Switched active user to ${this.currentUser.name}`);

        if (this.currentDoc) {
            await this.openDocument(this.currentDoc.id);
        } else {
            await this.loadDocuments();
        }
    },

    toggleUserMenu(force) {
        const menu = document.getElementById('userDropdown');
        if (typeof force === 'boolean') {
            menu.classList.toggle('active', force);
        } else {
            menu.classList.toggle('active');
        }
    },

    showHub() {
        this.currentDoc = null;
        if (realtime) realtime.disconnect();
        window.history.pushState({}, '', '/');
        document.getElementById('hubView').style.display = 'block';
        document.getElementById('editorView').style.display = 'none';
        this.loadDocuments();
    },

    showEditor() {
        document.getElementById('hubView').style.display = 'none';
        document.getElementById('editorView').style.display = 'flex';
    },

    async loadDocuments() {
        try {
            const docs = await this.api(`/api/documents?filter=${this.currentFilter}&search=${encodeURIComponent(this.searchQuery)}`);
            this.renderDocGrid(docs);
        } catch (e) {
            this.showToast(e.message, 'error');
        }
    },

    renderDocGrid(docs) {
        const grid = document.getElementById('docGrid');
        const countLabel = document.getElementById('docCountLabel');
        countLabel.innerText = `${docs.length} ${docs.length === 1 ? 'document' : 'documents'}`;

        if (docs.length === 0) {
            grid.innerHTML = `
                <div style="grid-column: 1 / -1; text-align: center; padding: 4rem 1rem; color: var(--text-muted);">
                    <i class="fa-regular fa-folder-open" style="font-size: 3rem; margin-bottom: 1rem; color: var(--text-subtle);"></i>
                    <p style="font-size: 1.1rem; font-weight: 600; margin-bottom: 0.5rem;">No documents found</p>
                    <p style="font-size: 0.9rem;">Create a new document from the templates above or import an existing file.</p>
                </div>
            `;
            return;
        }

        grid.innerHTML = docs.map(doc => {
            const timeAgo = this.formatDate(doc.updated_at);
            const isOwner = doc.owner_id === this.currentUser.id;
            return `
                <div class="doc-card" onclick="app.openDocument('${doc.id}')">
                    <div class="doc-card-top">
                        <div class="doc-card-title">${this.escapeHtml(doc.title)}</div>
                        <span class="role-badge ${doc.user_role}">${doc.user_role}</span>
                    </div>
                    <div class="doc-card-preview">${this.stripHtml(doc.content_html) || 'Empty document'}</div>
                    <div class="doc-card-footer">
                        <div class="doc-owner-meta" title="Owner: ${doc.owner_name}">
                            <img src="${doc.owner_avatar}" class="doc-owner-img" alt="${doc.owner_name}">
                            <span>${doc.owner_name.split(' ')[0]} &bull; ${timeAgo}</span>
                        </div>
                        <div class="doc-card-stats">
                            ${doc.share_count > 0 ? `<span title="${doc.share_count} collaborators"><i class="fa-solid fa-user-group"></i> ${doc.share_count}</span>` : ''}
                            ${doc.active_comments_count > 0 ? `<span style="color: var(--primary);" title="${doc.active_comments_count} active comments"><i class="fa-solid fa-comment"></i> ${doc.active_comments_count}</span>` : ''}
                            ${isOwner ? `
                                <button class="tool-btn" style="color: var(--danger); padding: 0.2rem;" onclick="event.stopPropagation(); app.deleteDocument('${doc.id}')" title="Delete Document">
                                    <i class="fa-solid fa-trash-can"></i>
                                </button>
                            ` : ''}
                        </div>
                    </div>
                </div>
            `;
        }).join('');
    },

    setFilter(filterType, btnEl) {
        this.currentFilter = filterType;
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        if (btnEl) btnEl.classList.add('active');
        this.loadDocuments();
    },

    setupSearch() {
        const input = document.getElementById('hubSearchInput');
        let debounceTimer;
        input.addEventListener('input', (e) => {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => {
                this.searchQuery = e.target.value;
                this.loadDocuments();
            }, 250);
        });
    },

    async createNewDocument(templateKey) {
        try {
            const newDoc = await this.api('/api/documents', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ template: templateKey })
            });
            this.showToast('Document created!');
            await this.openDocument(newDoc.id);
        } catch (e) {
            this.showToast(e.message, 'error');
        }
    },

    async openDocument(docId) {
        try {
            const doc = await this.api(`/api/documents/${docId}`);
            this.currentDoc = doc;
            window.history.pushState({}, '', `/?doc=${docId}`);
            this.showEditor();
            editor.loadDocument(doc);
            if (realtime) realtime.connect(docId, this.currentUser);
            if (comments) comments.loadComments(docId);
            if (fileHandler) fileHandler.loadAttachments(docId);
        } catch (e) {
            this.showToast(e.message, 'error');
            this.showHub();
        }
    },

    async deleteDocument(docId) {
        if (!confirm('Are you sure you want to delete this document? This action cannot be undone.')) return;
        try {
            await this.api(`/api/documents/${docId}`, { method: 'DELETE' });
            this.showToast('Document deleted');
            this.loadDocuments();
        } catch (e) {
            this.showToast(e.message, 'error');
        }
    },

    toggleDrawer(drawerName) {
        const drawer = document.getElementById(`${drawerName}Drawer`);
        const isOpen = drawer.classList.contains('active');
        this.closeDrawers();
        if (!isOpen) {
            drawer.classList.add('active');
            this.activeDrawer = drawerName;
            if (drawerName === 'versions') editor.loadVersions();
        }
    },

    closeDrawers() {
        document.querySelectorAll('.side-drawer').forEach(d => d.classList.remove('active'));
        this.activeDrawer = null;
    },

    toggleOutline() {
        const panel = document.getElementById('outlinePanel');
        panel.classList.toggle('active');
    },

    toggleExportDropdown() {
        const dd = document.getElementById('exportDropdown');
        dd.classList.toggle('active');
    },

    showToast(message, type = 'info') {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = 'toast';
        const icon = type === 'error' ? '<i class="fa-solid fa-circle-exclamation" style="color: #ef4444;"></i>' : '<i class="fa-solid fa-circle-check" style="color: #10b981;"></i>';
        toast.innerHTML = `${icon} <span>${message}</span>`;
        container.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(10px)';
            toast.style.transition = 'all 0.2s ease';
            setTimeout(() => toast.remove(), 200);
        }, 3000);
    },

    escapeHtml(str) {
        if (!str) return '';
        const p = document.createElement('p');
        p.textContent = str;
        return p.innerHTML;
    },

    stripHtml(html) {
        const tmp = document.createElement('div');
        tmp.innerHTML = html || '';
        return tmp.textContent || tmp.innerText || '';
    },

    formatDate(isoStr) {
        if (!isoStr) return '';
        const d = new Date(isoStr);
        const now = new Date();
        const diffMs = now - d;
        const diffMins = Math.floor(diffMs / 60000);
        if (diffMins < 1) return 'just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        const diffHours = Math.floor(diffMins / 60);
        if (diffHours < 24) return `${diffHours}h ago`;
        return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    },

    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 's') {
                e.preventDefault();
                if (app.currentDoc && editor) {
                    editor.saveDocument(true);
                }
            }
        });

        document.addEventListener('click', (e) => {
            if (!e.target.closest('.user-switcher-container')) {
                this.toggleUserMenu(false);
            }
            if (!e.target.closest('#exportDropdown') && !e.target.closest('button[onclick*="toggleExportDropdown"]')) {
                const dd = document.getElementById('exportDropdown');
                if (dd) dd.classList.remove('active');
            }
        });
    }
};

window.addEventListener('DOMContentLoaded', () => app.init());