// Usage: node cdp_eval.mjs <port> <matchSubstr> [timeoutMs]  — reads JS expression from stdin
import http from 'node:http';
const [port, matchSubstr = 'miora.design', timeoutMs = '20000'] = process.argv.slice(2);
const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
const page = list.find(t => t.type === 'page' && (t.url || '').includes(matchSubstr)) || list.find(t => t.type === 'page');
if (!page) { console.error('no page target'); process.exit(1); }
let expr = '';
process.stdin.setEncoding('utf8');
for await (const ch of process.stdin) expr += ch;
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
const timer = setTimeout(() => { console.error('CDP eval timeout'); process.exit(2); }, Number(timeoutMs));
ws.onmessage = (ev) => {
  const m = JSON.parse(ev.data);
  if (m.id === 1) {
    clearTimeout(timer);
    console.log(JSON.stringify(m.result, null, 2));
    ws.close();
    process.exit(0);
  }
};
ws.send(JSON.stringify({ id: 1, method: 'Runtime.evaluate', params: { expression: expr, returnByValue: true, awaitPromise: true } }));
