import { spawn } from 'node:child_process';
import fs from 'node:fs';
const mcp = JSON.parse(fs.readFileSync('C:/Users/ccc/.workbuddy/mcp.json', 'utf8'));
const cfg = mcp.mcpServers['five-port-orchestrator'];
const child = spawn(cfg.command, cfg.args, {
  cwd: 'C:/Users/ccc/five-port-mcp', stdio: ['pipe','pipe','pipe'], windowsHide: true,
  env: { ...process.env, ...cfg.env },
});
let buf = ''; const pending = new Map(); let nextId = 1;
child.stdout.setEncoding('utf8');
child.stdout.on('data', c => {
  buf += c; let i;
  while ((i = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, i).trim(); buf = buf.slice(i+1);
    if (!line) continue;
    try { const m = JSON.parse(line); if (m.id !== undefined && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); clearTimeout(p.timer); p.resolve(m); } } catch {}
  }
});
child.stderr.on('data', () => {});
function rpc(method, params = {}, timeoutMs = 180000) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { if (pending.has(id)) { pending.delete(id); reject(new Error('timeout '+method)); } }, timeoutMs);
    pending.set(id, { resolve, timer });
    child.stdin.write(JSON.stringify({ jsonrpc:'2.0', id, method, params }) + '\n');
  });
}
function pt(r) { const t = (r.result?.content||[]).filter(c=>c.type==='text').map(c=>c.text).join('\n'); try { return JSON.parse(t); } catch { return t.slice(0,800); } }
try {
  await rpc('initialize', { protocolVersion:'2024-11-05', capabilities:{}, clientInfo:{name:'post-restart-check',version:'1'} }, 15000);
  child.stdin.write(JSON.stringify({ jsonrpc:'2.0', method:'notifications/initialized' }) + '\n');
  const st1 = pt(await rpc('tools/call', { name:'five_port_status', arguments:{} }, 90000));
  console.log('STATUS_BEFORE:', JSON.stringify(st1.ports.map(p=>({port:p.port,status:p.status,check:p.check,ok:p.ok}))));
  const gp = pt(await rpc('tools/call', { name:'gpt_exec', arguments:{ prompt:'只回复两个字：连通', cwd:'C:/Users/ccc/five-port-mcp' } }, 150000));
  console.log('GPT_EXEC:', JSON.stringify({ exitCode: gp.exitCode, ok: gp.ok ?? (gp.exitCode===0), answer: gp.answer || gp.result || gp.stdout, durationMs: gp.durationMs }).slice(0,400));
  const bs = pt(await rpc('tools/call', { name:'blender_bridge_start', arguments:{ confirm:true, background:true } }, 90000));
  console.log('BLENDER_START:', JSON.stringify(bs).slice(0,300));
  await new Promise(r=>setTimeout(r,4000));
  const sc = pt(await rpc('tools/call', { name:'blender_scene_info', arguments:{} }, 60000));
  console.log('BLENDER_SCENE:', JSON.stringify(sc).slice(0,400));
  const st2 = pt(await rpc('tools/call', { name:'five_port_status', arguments:{} }, 90000));
  console.log('STATUS_AFTER:', JSON.stringify(st2.ports.map(p=>({port:p.port,status:p.status,check:p.check,ok:p.ok}))));
} catch(e) { console.error('ERR', e.message); process.exitCode = 1; }
finally { child.kill('SIGKILL'); }
