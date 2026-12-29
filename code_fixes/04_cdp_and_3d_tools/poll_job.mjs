import fs from 'node:fs';
const [jobId, outJson] = process.argv.slice(2);
const list = await (await fetch('http://127.0.0.1:9226/json/list')).json();
const page = list.find(t => t.type === 'page' && t.url.includes('miora.design'));
if (!page) throw new Error('miora page not found');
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

const deadline = Date.now() + 15 * 60 * 1000;
let sawRunning = false;
while (Date.now() < deadline) {
  const r = await send('Runtime.evaluate', {
    expression: `(async () => {
      const tok = localStorage.getItem('authToken');
      const h = {'Authorization': 'Bearer ' + tok};
      const res = await fetch('/api/ai/y3/asset-list?type=textured,white_model&order=TimeDESC', {headers: h});
      const j = await res.json();
      const running = (j.data?.running || []).filter(x => x.jobId === '${jobId}');
      const all = j.data?.assets || [];
      const assets = all.filter(x => x.jobId === '${jobId}');
      const top = all[0] || null;
      return {runningCount: running.length, assetsCount: assets.length, assets, top};
    })()`,
    awaitPromise: true,
    returnByValue: true
  });
  const val = r.result?.value || {};
  if (val.runningCount > 0) sawRunning = true;
  console.log(new Date().toISOString(), 'running=', val.runningCount, 'matched=', val.assetsCount);
  if (val.assetsCount > 0) {
    fs.writeFileSync(outJson, JSON.stringify(val.assets[0], null, 2));
    console.log('SAVED', JSON.stringify(val.assets[0]).slice(0, 1200));
    break;
  }
  // if running disappeared after having been seen, give 20s grace then use newest asset if created after start
  if (sawRunning && val.runningCount === 0) {
    await new Promise(res => setTimeout(res, 15000));
    continue;
  }
  await new Promise(res => setTimeout(res, 20000));
}
ws.close();
