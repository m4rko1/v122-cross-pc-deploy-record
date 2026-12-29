r"""解决 MoeMail MCP API 月配额耗尽(50/50)后无法建邮箱/收信的问题。
从本机便携 Chrome (E:\软件\Chrome\Data) 读取 Better Auth 网页会话 Cookie，走免费网页接口（不计 API 配额）。
关键坑：该便携 Chrome 的 Local State `os_crypt.encrypted_key` base64 解码共 37 字节 = 'DPAPI'(5) + 32 字节明文 AES 密钥，
去掉前 5 字节后得到的是 32 字节明文密钥本身，对其再调 CryptUnprotectData 会报错 87。
Cookie v10 密文 = 'v10'(3) + nonce(12) + ciphertext+tag，AES-256-GCM 解密后前 32 字节为域哈希前缀，须取 dec[32:]。
"""
import base64
import json
import pathlib
import shutil
import sqlite3
import subprocess
import tempfile
import urllib.request

CHROME_DATA = pathlib.Path(r"E:\软件\Chrome\Data")
ck_path = pathlib.Path(".moemail-web-cookie")

ls = json.loads((CHROME_DATA / "Local State").read_text(encoding="utf-8"))
ek = base64.b64decode(ls["os_crypt"]["encrypted_key"])
assert ek[:5] == b"DPAPI"
key = ek[5:]
assert len(key) == 32

tmp = pathlib.Path(tempfile.gettempdir()) / "moemail_ck_extract.db"
shutil.copy2(CHROME_DATA / "Default" / "Network" / "Cookies", tmp)
con = sqlite3.connect(tmp)
rows = con.execute(
    "SELECT encrypted_value FROM cookies WHERE name='__Secure-better-auth.session_token' AND host_key LIKE '%moemail%'"
).fetchall()
con.close()
tmp.unlink(missing_ok=True)

node_code = r"""
const crypto = require('crypto');
const key = Buffer.from(process.argv[1], 'hex');
const raw = Buffer.from(process.argv[2], 'hex');
const nonce = raw.subarray(3, 15);
const ctTag = raw.subarray(15);
const tag = ctTag.subarray(ctTag.length - 16);
const ct = ctTag.subarray(0, ctTag.length - 16);
const d = crypto.createDecipheriv('aes-256-gcm', key, nonce);
d.setAuthTag(tag);
process.stdout.write(Buffer.concat([d.update(ct), d.final()]).toString('base64'));
"""

for (ev,) in rows:
    dec = base64.b64decode(subprocess.check_output(["node", "-e", node_code, key.hex(), bytes(ev).hex()]).decode())
    for cand_bytes in (dec, dec[32:]):
        try:
            c = cand_bytes.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if not all(32 <= ord(ch) < 127 for ch in c):
            continue
        req = urllib.request.Request(
            "https://moemail.app/api/auth/get-session",
            headers={"Cookie": f"__Secure-better-auth.session_token={c}", "User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            if resp.status == 200 and body.strip() not in ("null", "{}", ""):
                ck_path.write_text(c, encoding="utf-8")
                print("MoeMail web session cookie verified and saved to", ck_path.resolve())
                raise SystemExit(0)
raise SystemExit("No valid MoeMail session cookie found in portable Chrome")
