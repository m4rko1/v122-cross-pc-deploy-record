// Zero-dependency CDP helper: DOM.setFileInputFiles on a matching page.
// Usage: node cdp_set_file.mjs <port> <urlSubstr> <selector> <filePath>
const [port, urlSub, selector, filePath] = process.argv.slice(2);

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
  const doc = await send('DOM.getDocument', { depth: 1 });
  const q = await send('DOM.querySelector', { nodeId: doc.root.nodeId, selector });
  if (!q.nodeId) throw new Error('node not found: ' + selector);
  await send('DOM.setFileInputFiles', { files: [filePath], nodeId: q.nodeId });
  console.log(JSON.stringify({ ok: true, nodeId: q.nodeId, filePath }));
  ws.close();
}
main().catch(e => { console.error(String(e)); process.exit(1); });
