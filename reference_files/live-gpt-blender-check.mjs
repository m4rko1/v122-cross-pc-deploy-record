import { spawn } from 'node:child_process';
import fs from 'node:fs';

const mcp = JSON.parse(fs.readFileSync('C:/Users/ccc/.workbuddy/mcp.json', 'utf8'));
const cfg = mcp.mcpServers['five-port-orchestrator'];
const child = spawn(cfg.command, cfg.args, {
  cwd: 'C:/Users/ccc/five-port-mcp',
  stdio: ['pipe', 'pipe', 'pipe'],
  windowsHide: true,
  env: { ...process.env, ...cfg.env },
});
let buf = '';
const pending = new Map();
let nextId = 1;
child.stdout.setEncoding('utf8');
child.stdout.on('data', chunk => {
  buf += chunk;
  let idx;
  while ((idx = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, idx).trim();
    buf = buf.slice(idx + 1);
    if (!line) continue;
    try {
      const msg = JSON.parse(line);
      if (msg.id !== undefined && pending.has(msg.id)) {
        const p = pending.get(msg.id);
        pending.delete(msg.id);
        clearTimeout(p.timer);
        p.resolve(msg);
      }
    } catch {}
  }
});
child.stderr.on('data', () => {});
function rpc(method, params = {}, timeoutMs = 180000) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { if (pending.has(id)) { pending.delete(id); reject(new Error('timeout ' + method)); } }, timeoutMs);
    pending.set(id, { resolve, timer });
    child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n');
  });
}
function parseToolText(res) {
  const texts = (res.result?.content || []).filter(c => c.type === 'text').map(c => c.text);
  try { return JSON.parse(texts.join('\n')); } catch { return texts.join('\n').slice(0, 1000); }
}
try {
  await rpc('initialize', { protocolVersion: '2024-11-05', capabilities: {}, clientInfo: { name: 'v122-verify2', version: '1.0' } }, 15000);
  child.stdin.write(JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' }) + '\n');
  const list = await rpc('tools/list', {}, 20000);
  const gptTool = list.result.tools.find(t => t.name === 'gpt_exec');
  console.log('gpt_exec schema props:', Object.keys(gptTool?.inputSchema?.properties || {}), 'required:', gptTool?.inputSchema?.required);

  const bs = parseToolText(await rpc('tools/call', { name: 'blender_bridge_start', arguments: { confirm: true, background: true } }, 90000));
  console.log('blender_bridge_start:', JSON.stringify(bs).slice(0, 600));
  await new Promise(r => setTimeout(r, 4000));
  const scene = parseToolText(await rpc('tools/call', { name: 'blender_scene_info', arguments: {} }, 60000));
  console.log('blender_scene_info:', JSON.stringify(scene).slice(0, 600));

  // gpt_exec minimal read-only probe inside new workspace
  const args = gptTool?.inputSchema?.required?.includes('prompt') ? { prompt: '只回复两个字：连通', cwd: 'C:/Users/ccc/five-port-mcp' } : { task: '只回复两个字：连通', cwd: 'C:/Users/ccc/five-port-mcp' };
  if (gptTool?.inputSchema?.required?.includes('action')) args.action = 'run';
  const gp = parseToolText(await rpc('tools/call', { name: 'gpt_exec', arguments: args }, 150000));
  console.log('gpt_exec result:', JSON.stringify(gp).slice(0, 1200));

  const st = parseToolText(await rpc('tools/call', { name: 'five_port_status', arguments: {} }, 90000));
  console.log('final port summary:', JSON.stringify((st.ports || []).map(p => ({ port: p.port, status: p.status, ok: p.ok, check: p.check }))));
} catch (e) {
  console.error('ERR:', e.message);
  process.exitCode = 1;
} finally {
  child.kill('SIGKILL');
}
