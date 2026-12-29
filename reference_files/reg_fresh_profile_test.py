import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

FP = r"C:\Users\ccc\five-port-mcp"
sys.path.insert(0, FP)
import miora_register_email as reg  # noqa: E402

WS = pathlib.Path(r"C:\Users\ccc\WorkBuddy\2026-12-29-22-44-57")
CHROME = r"E:\软件\Chrome\App\chrome.exe"
UDD = r"C:\Users\ccc\AppData\Local\FivePortMCP\MioraManualChrome5"
EMAIL = "nuevqh16@moemail.app"
CDP = "http://127.0.0.1:9231"
STATE_FILE = str(WS / "miora_reg5_send_state.json")

# Fix 1: real countdown text is "21s 后重发"
reg.OTP_PROGRESS_JS = reg.OTP_PROGRESS_JS.replace(r"/\d+\s*后重发/", r"/\d+\s*s?\s*后重发/")
# DOM-ready is sufficient; hero videos keep document.readyState at 'interactive' for minutes
reg.LOGIN_BUTTON_PROBE_JS = reg.LOGIN_BUTTON_PROBE_JS.replace("document.readyState === 'complete'", "document.readyState !== 'loading'")
reg.LOGIN_PROBE_JS = reg.LOGIN_PROBE_JS.replace("document.readyState === 'complete'", "document.readyState !== 'loading'")

# Fix 2: detect real outcome via resource responseStatus of POST /api/auth/otp and non-/login path
reg.RESULT_PROBE_JS = r"""(function(){
  var t = (document.body && document.body.innerText || '');
  if (!window.__regStartAbs) window.__regStartAbs = Date.now();
  var riskReg = t.indexOf('当前注册存在风险') !== -1 || t.indexOf('RISK_REGISTER_REJECTED') !== -1;
  if (riskReg) return {risk_register: true, found: false, sub: null, isNewUser: null};
  var otpEntries = performance.getEntriesByType('resource').filter(function(e){
    return e.name.indexOf('/api/auth/otp') !== -1 && (performance.timeOrigin + e.responseEnd) >= (window.__regStartAbs - 3000);
  });
  if (otpEntries.length) {
    var last = otpEntries[otpEntries.length - 1];
    if (last.responseStatus === 403 || last.responseStatus === 429 || last.responseStatus === 400) {
      return {risk_register: true, found: false, sub: null, isNewUser: null, http_status: last.responseStatus};
    }
    if (last.responseStatus === 200 || last.responseStatus === 201) {
      var onLogin = location.pathname === '/login';
      if (!onLogin || localStorage.getItem('authToken')) {
        return {risk_register: false, found: true, sub: null, isNewUser: true, http_status: last.responseStatus};
      }
      return {risk_register: false, found: false, sub: null, isNewUser: null, http_200_waiting: true};
    }
  }
  return {risk_register: false, found: false, sub: null, isNewUser: null};
})()"""

# Start fresh isolated Chrome with CDP 9231
log = open(WS / "chrome-9231.log", "wb")
p = subprocess.Popen([
    CHROME,
    f"--user-data-dir={UDD}",
    "--remote-debugging-port=9231",
    "--remote-debugging-address=127.0.0.1",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-blink-features=AutomationControlled",
    "--lang=zh-CN",
    "https://miora.design/",
], cwd=r"E:\软件\Chrome\App", stdout=log, stderr=log)
print("spawned chrome 9231 pid:", p.pid, flush=True)

for i in range(30):
    try:
        with urllib.request.urlopen(CDP + "/json/version", timeout=2) as r:
            v = json.loads(r.read().decode())
            print("CDP 9231 ready:", v.get("Browser"), flush=True)
            break
    except Exception:
        time.sleep(1)
else:
    raise SystemExit("CDP 9231 not ready")

runner = reg.EmailRegisterRunner()

cfg_send = reg.EmailRegisterConfig(
    user_data_dir=UDD,
    email=EMAIL,
    cdp_url=CDP,
    send_only=True,
    send_state_file=STATE_FILE,
    code_ttl_s=600.0,
)
res_send = runner.run(cfg_send)
print("SEND RESULT:", json.dumps(res_send, ensure_ascii=False), flush=True)
if not res_send.get("ok"):
    raise SystemExit(2)

# Poll Moemail via web session for a NEW message (not previous id)
ck = (WS / ".moemail-web-cookie").read_text(encoding="utf-8").strip()
mb = json.loads((WS / "miora_new_mailbox.json").read_text(encoding="utf-8"))
eid = mb["id"]
prev_ids = {"31121f33-9a55-4d62-917c-82e082484fba"}

def moemail_get(path):
    r = urllib.request.Request(
        "https://moemail.app" + path,
        headers={"Cookie": f"__Secure-better-auth.session_token={ck}", "User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(r, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))

code = None
for i in range(20):
    lst = moemail_get(f"/api/emails/{eid}")
    for m in lst.get("messages", []):
        if m.get("id") in prev_ids:
            continue
        mid = m["id"]
        full = moemail_get(f"/api/emails/{eid}/{mid}")
        msg = full.get("message") or full
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (msg.get("content") or "") + " " + (msg.get("html") or "")))
        mcode = re.search(r"验证码是\s*(\d{6})", plain)
        cand = mcode.group(1) if mcode else None
        if not cand:
            cands = [c for c in re.findall(r"(?<!\d)(\d{6})(?!\d)", plain) if len(set(c)) > 1]
            cand = cands[0] if cands else None
        if cand:
            code = cand
            print(f"got NEW otp message id={mid} subject={m.get('subject')} (not printing code)", flush=True)
            (WS / "miora_otp2.txt").write_text(code, encoding="utf-8")
            break
    if code:
        break
    time.sleep(3)

if not code:
    print("NO OTP RECEIVED IN TIME", flush=True)
    raise SystemExit(3)

cfg_sub = reg.EmailRegisterConfig(
    user_data_dir=UDD,
    email=EMAIL,
    cdp_url=CDP,
    submit_only=True,
    code=code,
    send_state_file=STATE_FILE,
    code_ttl_s=600.0,
)
res_sub = runner.run(cfg_sub)
print("SUBMIT RESULT:", json.dumps(res_sub, ensure_ascii=False), flush=True)
(WS / "miora_reg5_result.json").write_text(json.dumps({"send": res_send, "submit": res_sub}, ensure_ascii=False, indent=2), encoding="utf-8")
