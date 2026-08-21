const comments = {
    selectedText: '',
    selectedRange: null,

    handleSelectionChange() {
        const selection = window.getSelection();
        const btn = document.getElementById('floatingCommentBtn');
        if (!selection || selection.isCollapsed || !selection.toString().trim()) {
            btn.style.display = 'none';
            return;
        }

        const text = selection.toString().trim();
        if (text.length > 0) {
            this.selectedText = text;
            this.selectedRange = selection.getRangeAt(0).cloneRange();
            const rect = this.selectedRange.getBoundingClientRect();
            btn.style.display = 'flex';
            btn.style.top = `${rect.top + window.scrollY - 10}px`;
            btn.style.left = `${rect.left + (rect.width / 2)}px`;
        }
    },

    openCommentFromSelection() {
        const btn = document.getElementById('floatingCommentBtn');
        btn.style.display = 'none';
        app.toggleDrawer('comments');
        const input = document.getElementById('newCommentInput');
        input.placeholder = `Comment on "${this.selectedText.substring(0, 30)}..."`;
        input.focus();
    },

    async loadComments(docId) {
        try {
            const list = await app.api(`/api/documents/${docId}/comments`);
            const unresolvedCount = list.filter(c => !c.is_resolved).length;
            document.getElementById('commentsCountBadge').innerText = unresolvedCount;
            document.getElementById('commentsCountText').innerText = unresolvedCount;
            this.renderComments(list);
        } catch (e) {
            console.error('Failed to load comments', e);
        }
    },

    renderComments(threads) {
        const listEl = document.getElementById('commentsList');
        if (threads.length === 0) {
            listEl.innerHTML = '<p style="font-size:0.85rem; color:var(--text-muted); text-align:center;">No comments on this document yet.</p>';
            return;
        }

        listEl.innerHTML = threads.map(c => `
            <div class="comment-card ${c.is_resolved ? 'resolved' : ''}">
                ${c.selected_text ? `<div class="comment-quote">"${app.escapeHtml(c.selected_text)}"</div>` : ''}
                <div class="comment-author-row">
                    <div class="comment-author-info">
                        <img src="${c.user_avatar}" class="comment-avatar" alt="${c.user_name}">
                        <span class="comment-author-name">${c.user_name}</span>
                    </div>
                    <span class="comment-date">${app.formatDate(c.created_at)}</span>
                </div>
                <div class="comment-body">${app.escapeHtml(c.comment_text)}</div>
                
                ${c.replies && c.replies.length > 0 ? `
                    <div style="border-left: 2px solid #e2e8f0; padding-left: 0.6rem; margin: 0.5rem 0;">
                        ${c.replies.map(r => `
                            <div style="font-size: 0.8rem; margin-bottom: 0.35rem;">
                                <strong>${r.user_name}:</strong> ${app.escapeHtml(r.comment_text)}
                            </div>
                        `).join('')}
                    </div>
                ` : ''}

                <div class="comment-actions">
                    <button class="btn btn-secondary btn-sm" onclick="comments.promptReply('${c.id}')"><i class="fa-solid fa-reply"></i> Reply</button>
                    ${app.currentDoc.can_edit ? `
                        <button class="btn btn-secondary btn-sm" onclick="comments.toggleResolve('${c.id}', ${!c.is_resolved})">
                            <i class="fa-solid fa-check"></i> ${c.is_resolved ? 'Reopen' : 'Resolve'}
                        </button>
                    ` : ''}
                    ${c.user_id === app.currentUser.id || app.currentDoc.owner_id === app.currentUser.id ? `
                        <button class="btn btn-secondary btn-sm" style="color: var(--danger);" onclick="comments.deleteComment('${c.id}')"><i class="fa-solid fa-trash"></i></button>
                    ` : ''}
                </div>
            </div>
        `).join('');
    },

    async submitNewComment() {
        const input = document.getElementById('newCommentInput');
        const text = input.value.trim();
        if (!text || !app.currentDoc) return;

        try {
            await app.api(`/api/documents/${app.currentDoc.id}/comments`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    selected_text: this.selectedText || '',
                    comment_text: text
                })
            });

            input.value = '';
            input.placeholder = 'Add a document comment...';
            this.selectedText = '';
            app.showToast('Comment posted');
            await this.loadComments(app.currentDoc.id);
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async promptReply(parentId) {
        const replyText = prompt('Enter your reply:');
        if (!replyText || !replyText.trim()) return;

        try {
            await app.api(`/api/documents/${app.currentDoc.id}/comments`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    parent_id: parentId,
                    comment_text: replyText.trim()
                })
            });
            app.showToast('Reply added');
            await this.loadComments(app.currentDoc.id);
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async toggleResolve(commentId, resolved) {
        try {
            await app.api(`/api/documents/${app.currentDoc.id}/comments/${commentId}/resolve?resolved=${resolved}`, {
                method: 'PUT'
            });
            app.showToast(resolved ? 'Comment resolved' : 'Comment reopened');
            await this.loadComments(app.currentDoc.id);
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    },

    async deleteComment(commentId) {
        if (!confirm('Delete this comment?')) return;
        try {
            await app.api(`/api/documents/${app.currentDoc.id}/comments/${commentId}`, {
                method: 'DELETE'
            });
            app.showToast('Comment deleted');
            await this.loadComments(app.currentDoc.id);
        } catch (e) {
            app.showToast(e.message, 'error');
        }
    }
};