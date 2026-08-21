const realtime = {
    socket: null,
    docId: null,
    typingTimeout: null,

    connect(docId, user) {
        this.disconnect();
        this.docId = docId;

        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/presence/${docId}`;

        try {
            this.socket = new WebSocket(wsUrl);

            this.socket.onopen = () => {
                this.socket.send(JSON.stringify({
                    type: 'join',
                    user: {
                        id: user.id,
                        name: user.name,
                        avatar: user.avatar,
                        role: user.role
                    }
                }));
            };

            this.socket.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    if (data.type === 'presence_update') {
                        this.renderPresence(data.users);
                    } else if (data.type === 'user_typing') {
                        editor.setSaveStatus('saving', `${data.user.name.split(' ')[0]} is typing...`);
                        clearTimeout(this.typingTimeout);
                        this.typingTimeout = setTimeout(() => {
                            editor.setSaveStatus('saved', 'All changes saved');
                        }, 2000);
                    } else if (data.type === 'doc_updated') {
                        app.showToast(`${data.user.name} saved changes to this document`);
                    }
                } catch (e) {
                    console.error('Error handling realtime message', e);
                }
            };

            this.socket.onerror = () => {};
            this.socket.onclose = () => {
                this.socket = null;
            };
        } catch (e) {
            console.warn('Realtime connection skipped:', e);
        }
    },

    disconnect() {
        if (this.socket) {
            this.socket.close();
            this.socket = null;
        }
    },

    renderPresence(users) {
        const bar = document.getElementById('presenceBar');
        if (!bar) return;

        bar.innerHTML = users.map(u => `
            <img src="${u.avatar}" class="presence-avatar" alt="${u.name}" title="${u.name} (${u.role}) is viewing">
        `).join('');
    },

    sendTyping() {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({ type: 'typing' }));
        }
    },

    sendContentSynced() {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({ type: 'content_synced' }));
        }
    }
};