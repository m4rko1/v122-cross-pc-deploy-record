// Real trusted mouse click at coordinates (or center of found text element) via CDP Input domain.
// Usage: node cdp_real_click.mjs <port> <urlSubstr> <x> <y>   OR   ... --text "<exactText>"
const [port, urlSub, a, b] = process.argv.slice(2);
const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = list.find(t => t.type === 'page' && t.url.includes(urlSub));
if (!page) throw new Error('page not found');
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
let id = 0;
const pending = new Map();
ws.onmessage = ev => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const { res, rej } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) rej(new Error(JSON.stringify(msg.error))); else res(msg.result);
  }
};
const send = (method, params = {}) => new Promise((res, rej) => {
  const mid = ++id;
  pending.set(mid, { res, rej });
  ws.send(JSON.stringify({ id: mid, method, params }));
});
let x, y;
if (a === '--text') {
  const expr = `(() => {
    const els = Array.from(document.querySelectorAll('button, div, span, li, [role="option"], [role="menuitem"]'));
    const matches = els.filter(e => (e.innerText||'').trim() === ${JSON.stringify(b)});
    matches.sort((p,q) => (p.getBoundingClientRect().width*p.getBoundingClientRect().height) - (q.getBoundingClientRect().width*q.getBoundingClientRect().height));
    for (const m of matches) {
      const r = m.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return {x: r.left + r.width/2, y: r.top + r.height/2, w: r.width, h: r.height};
    }
    return null;
  })()`;
  const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true });
  if (!r.result.value) { console.log(JSON.stringify({ok:false, err:'text not found: '+b})); process.exit(1); }
  x = r.result.value.x; y = r.result.value.y;
} else {
  x = +a; y = +b;
}
await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y });
await send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
await new Promise(r => setTimeout(r, 60));
await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1 });
console.log(JSON.stringify({ok: true, x, y}));
ws.close();
