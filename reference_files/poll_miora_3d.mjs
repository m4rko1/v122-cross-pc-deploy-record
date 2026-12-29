import fs from 'node:fs';
const port = 9226;
const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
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

const JOB_ID = 'd9z3xw7zwk3gbuy0fv8h';
const deadline = Date.now() + 15 * 60 * 1000;
while (Date.now() < deadline) {
  const r = await send('Runtime.evaluate', {
    expression: `(async () => {
      const tok = localStorage.getItem('authToken');
      const h = {'Authorization': 'Bearer ' + tok};
      const res = await fetch('/api/ai/y3/asset-list?type=textured,white_model&order=TimeDESC', {headers: h});
      const j = await res.json();
      const running = (j.data?.running || []).filter(x => x.jobId === '${JOB_ID}');
      const assets = (j.data?.assets || []).filter(x => x.jobId === '${JOB_ID}' || (x.options?.runIds || []).includes('qvSD2Qek4Lwx2KGX03l5NBXtJrdU3x7ddtlV') || JSON.stringify(x).includes('qvSD2Qek4Lwx2KGX03l5NBXtJrdU3x7ddtlV'));
      return {runningCount: running.length, running, assetsCount: assets.length, assets, allAssetsCount: (j.data?.assets || []).length};
    })()`,
    awaitPromise: true,
    returnByValue: true
  });
  const val = r.result?.value || {};
  const ts = new Date().toISOString();
  console.log(ts, 'running=', val.runningCount, 'matchedAssets=', val.assetsCount, 'allAssets=', val.allAssetsCount);
  if (val.assetsCount > 0) {
    fs.writeFileSync('miora_3d_result_asset.json', JSON.stringify(val.assets, null, 2));
    console.log('SAVED_ASSET', JSON.stringify(val.assets[0]).slice(0, 2000));
    break;
  }
  if (val.runningCount === 0 && val.assetsCount === 0 && val.allAssetsCount >= 0) {
    // Could have failed and disappeared from running; check more times before giving up
    await new Promise(res => setTimeout(res, 10000));
    console.log('running vanished without matched asset, rechecking...');
    break;
  }
  await new Promise(res => setTimeout(res, 25000));
}
ws.close();
