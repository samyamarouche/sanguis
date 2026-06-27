class GameSocket {
  constructor() {
    this.ws = null;
    this.handlers = {};
    this.sessionId = localStorage.getItem('sanguis_session') || null;
    this.roomCode = localStorage.getItem('sanguis_room') || null;
  }

  on(type, fn) {
    this.handlers[type] = fn;
  }

  connect(onOpen) {
    this._onOpen = onOpen;
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    const url = `${proto}://${location.host}/ws?token=${encodeURIComponent(API.token)}`;
    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      if (this._onOpen) this._onOpen();
    };

    this.ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.yourPlayerId) {
        localStorage.setItem('sanguis_player_id', msg.yourPlayerId);
      }
      if (
        msg.sessionId &&
        (msg.type === 'ROOM_CREATED' ||
          msg.type === 'ROOM_JOINED' ||
          msg.type === 'GAME_STARTED')
      ) {
        this.sessionId = msg.sessionId;
        localStorage.setItem('sanguis_session', msg.sessionId);
      }
      if (msg.code) {
        this.roomCode = msg.code;
        localStorage.setItem('sanguis_room', msg.code);
      }
      const handler = this.handlers[msg.type] || this.handlers['*'];
      if (handler) handler(msg);
    };

    this.ws.onclose = () => {
      if (this.handlers.close) this.handlers.close();
    };
  }

  send(type, payload = {}) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    this.ws.send(JSON.stringify({ type, ...payload }));
  }

  createRoom(maxPlayers = 4) {
    this.send('CREATE_ROOM', { maxPlayers });
  }

  joinRoom(code) {
    this.send('JOIN_ROOM', { code: code.toUpperCase() });
  }

  startGame() {
    this.send('START_GAME');
  }

  dispatch(action) {
    this.send('DISPATCH', { action });
  }

  leaveRoom() {
    this.send('LEAVE_ROOM');
    this.sessionId = null;
    this.roomCode = null;
    localStorage.removeItem('sanguis_session');
    localStorage.removeItem('sanguis_room');
  }

  reconnectToRoom() {
    if (this.roomCode && this.sessionId) {
      this.send('RECONNECT', {
        code: this.roomCode,
        sessionId: this.sessionId,
      });
    }
  }
}

const gameSocket = new GameSocket();
