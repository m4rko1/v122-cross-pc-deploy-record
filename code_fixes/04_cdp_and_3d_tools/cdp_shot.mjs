// Zero-dependency CDP screenshot helper.
// Usage: node cdp_shot.mjs <port> <urlSubstr> <outPngPath> [clipX clipY clipW clipH]
import fs from 'node:fs';
const [port, urlSub, outPath, cx, cy, cw, ch] = process.argv.slice(2);

async function main() {
  const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const page = list.find(t => t.type === 'page' && t.url.includes(urlSub));
  if (!page) throw new Error('page not found for ' + urlSub);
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
  const params = { format: 'png' };
  if (cx !== undefined) {
    params.clip = { x: +cx, y: +cy, width: +cw, height: +ch, scale: 1 };
  }
  const r = await send('Page.captureScreenshot', params);
  fs.writeFileSync(outPath, Buffer.from(r.data, 'base64'));
  console.log(JSON.stringify({ ok: true, outPath, bytes: Buffer.from(r.data, 'base64').length }));
  ws.close();
}
main().catch(e => { console.error(String(e)); process.exit(1); });
