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
let buf = '', stderr = '';
const pending = new Map();
let nextId = 1;
child.stdout.setEncoding('utf8');
child.stderr.setEncoding('utf8');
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
child.stderr.on('data', c => { stderr += c; });

function rpc(method, params = {}, timeoutMs = 60000) {
  const id = nextId++;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      if (pending.has(id)) { pending.delete(id); reject(new Error('timeout ' + method)); }
    }, timeoutMs);
    pending.set(id, { resolve, reject, timer });
    child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n');
  });
}
function parseToolText(res) {
  const texts = (res.result?.content || []).filter(c => c.type === 'text').map(c => c.text);
  const joined = texts.join('\n');
  try { return JSON.parse(joined); } catch { return joined.slice(0, 1500); }
}

try {
  const init = await rpc('initialize', { protocolVersion: '2024-11-05', capabilities: {}, clientInfo: { name: 'v122-live-verify', version: '1.0' } }, 15000);
  child.stdin.write(JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' }) + '\n');
  console.log('serverInfo:', JSON.stringify(init.result?.serverInfo));

  const list = await rpc('tools/list', {}, 20000);
  const names = list.result.tools.map(t => t.name);
  console.log('tools count:', names.length, 'first3:', names.slice(0,3).join(','), 'has governance_task_create:', names.includes('governance_task_create'));

  const status = parseToolText(await rpc('tools/call', { name: 'five_port_status', arguments: {} }, 90000));
  console.log('five_port_status:', JSON.stringify(status).slice(0, 3500));

  const projects = parseToolText(await rpc('tools/call', { name: 'miora_list_projects', arguments: {} }, 60000));
  const s = JSON.stringify(projects);
  console.log('miora_list_projects ok (snippet):', s.slice(0, 900));

  const overview = parseToolText(await rpc('tools/call', { name: 'five_port_overview', arguments: {} }, 20000));
  console.log('five_port_overview snippet:', JSON.stringify(overview).slice(0, 600));
} catch (e) {
  console.error('ERROR:', e.message, 'stderr tail:', stderr.slice(-1000));
  process.exitCode = 1;
} finally {
  child.kill('SIGKILL');
}
