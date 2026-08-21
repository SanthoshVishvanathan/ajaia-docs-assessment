const sharing = {
    sharesData: null,

    async openShareModal() {
        if (!app.currentDoc) return;
        document.getElementById('shareModalDocTitle').innerText = app.currentDoc.title;
        document.getElementById('shareLinkInput').value = `${window.location.origin}/?doc=${app.currentDoc.id}`;
        document.getElementById('shareModal').classList.add('active');
        await this.loadShares();
    },

    closeShareModal() {
        document.getElementById('shareModal').classList.remove('active');
    },

    async loadShares() {
        try {
            this.sharesData = await app.api(`/api/documents/${app.currentDoc.id}/shares`);
            this.renderShares();
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    renderShares() {
        const data = this.sharesData;
        const isOwner = app.currentDoc.owner_id === app.currentUser.id;

        const pubSelect = document.getElementById('publicAccessSelect');
        if (data.is_public) {
            pubSelect.value = data.public_role;
        } else {
            pubSelect.value = 'restricted';
        }
        pubSelect.disabled = !isOwner;

        const inviteSelect = document.getElementById('inviteUserSelect');
        const existingIds = new Set([data.owner.id, ...data.collaborators.map(c => c.id)]);
        const availableUsers = app.usersList.filter(u => !existingIds.has(u.id));

        const addSection = document.getElementById('addCollaboratorSection');
        addSection.style.display = isOwner ? 'block' : 'none';

        if (availableUsers.length === 0) {
            inviteSelect.innerHTML = '<option value="">All team members added</option>';
            inviteSelect.disabled = true;
        } else {
            inviteSelect.disabled = false;
            inviteSelect.innerHTML = availableUsers.map(u => `
                <option value="${u.id}">${u.name} (${u.role})</option>
            `).join('');
        }

        const listEl = document.getElementById('collaboratorsList');
        let html = `
            <div class="user-option" style="cursor: default; padding: 0.5rem 0;">
                <img src="${data.owner.avatar}" class="user-avatar" alt="${data.owner.name}">
                <div class="user-info" style="flex:1;">
                    <span class="user-name">${data.owner.name} ${data.owner.id === app.currentUser.id ? '(You)' : ''}</span>
                    <span class="user-role-tag">${data.owner.email}</span>
                </div>
                <span class="role-badge owner">Owner</span>
            </div>
        `;

        html += data.collaborators.map(c => `
            <div class="user-option" style="cursor: default; padding: 0.5rem 0;">
                <img src="${c.avatar}" class="user-avatar" alt="${c.name}">
                <div class="user-info" style="flex:1;">
                    <span class="user-name">${c.name} ${c.id === app.currentUser.id ? '(You)' : ''}</span>
                    <span class="user-role-tag">${c.email}</span>
                </div>
                ${isOwner ? `
                    <select class="tool-select" onchange="sharing.changeRole('${c.id}', this.value)" style="margin-right: 0.5rem; background: var(--bg-subtle);">
                        <option value="viewer" ${c.share_role === 'viewer' ? 'selected' : ''}>Viewer</option>
                        <option value="editor" ${c.share_role === 'editor' ? 'selected' : ''}>Editor</option>
                        <option value="remove" style="color: red;">Remove Access</option>
                    </select>
                ` : `
                    <span class="role-badge ${c.share_role}">${c.share_role}</span>
                `}
            </div>
        `).join('');

        listEl.innerHTML = html;
    },

    async inviteUser() {
        const select = document.getElementById('inviteUserSelect');
        const userId = select.value;
        const role = document.getElementById('inviteRoleSelect').value;
        if (!userId) return;

        try {
            await app.api(`/api/documents/${app.currentDoc.id}/shares`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ user_id: userId, role: role })
            });
            app.showToast('Collaborator added');
            await this.loadShares();
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async changeRole(userId, newRole) {
        try {
            if (newRole === 'remove') {
                await app.api(`/api/documents/${app.currentDoc.id}/shares/${userId}`, { method: 'DELETE' });
                app.showToast('Collaborator removed');
            } else {
                await app.api(`/api/documents/${app.currentDoc.id}/shares`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ user_id: userId, role: newRole })
                });
                app.showToast('Role updated');
            }
            await this.loadShares();
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async updatePublicAccess(val) {
        try {
            const isPublic = val !== 'restricted';
            const publicRole = isPublic ? val : 'viewer';
            await app.api(`/api/documents/${app.currentDoc.id}/public`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ is_public: isPublic, public_role: publicRole })
            });
            app.showToast('General access updated');
            await this.loadShares();
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    copyShareLink() {
        const input = document.getElementById('shareLinkInput');
        navigator.clipboard.writeText(input.value).then(() => {
            app.showToast('Link copied to clipboard!');
        }).catch(() => {
            input.select();
            document.execCommand('copy');
            app.showToast('Link copied!');
        });
    }
};