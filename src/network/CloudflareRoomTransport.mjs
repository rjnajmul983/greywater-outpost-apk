/** Mobile browser WebSocket transport. The server remains authoritative. */
export class CloudflareRoomTransport extends EventTarget {
  constructor({ endpoint, playerId, protocols = [] }) {
    super(); this.endpoint = endpoint; this.playerId = playerId; this.protocols = protocols;
    this.socket = null; this.seq = 0; this.connected = false;
  }
  connect() {
    if (this.socket && this.socket.readyState <= WebSocket.OPEN) return Promise.resolve();
    const url = new URL(this.endpoint);
    url.searchParams.set('playerId', this.playerId);
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(url, this.protocols); this.socket = ws;
      ws.addEventListener('open', () => { this.connected = true; this.dispatchEvent(new Event('connected')); resolve(); }, { once: true });
      ws.addEventListener('message', e => {
        let data; try { data = JSON.parse(e.data); } catch { return; }
        this.dispatchEvent(new MessageEvent('state', { data }));
      });
      ws.addEventListener('close', () => { this.connected = false; this.dispatchEvent(new Event('disconnected')); });
      ws.addEventListener('error', () => { if (!this.connected) reject(new Error('Cloudflare match connection failed')); });
    });
  }
  sendInput(input) {
    if (!this.connected || this.socket?.readyState !== WebSocket.OPEN) return false;
    const message = { ...input, v: 1, type: 'input', seq: ++this.seq };
    // Never send transforms, health, ammo or client-claimed hit results.
    delete message.x; delete message.y; delete message.z; delete message.health; delete message.ammo; delete message.hit;
    this.socket.send(JSON.stringify(message)); return true;
  }
  close() { this.socket?.close(1000, 'client_exit'); this.socket = null; this.connected = false; }
}
