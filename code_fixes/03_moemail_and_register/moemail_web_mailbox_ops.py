"""MoeMail 免费网页接口建邮箱/查信/提取验证码（不消耗 API 月配额）。
配套 fix_moemail_web_cookie_extract.py 产出的 .moemail-web-cookie 使用。
注意：expiryTime 单位为毫秒（259200000=3天，0=永久）；验证码必须按上下文正则提取，避免误匹配 HTML/CSS 中的 111111。
"""
import json
import re
import urllib.request
from pathlib import Path

BASE = "https://moemail.app"

def _cookie() -> str:
    return Path(".moemail-web-cookie").read_text(encoding="utf-8").strip()

def api(method: str, path: str, body: dict | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Cookie": f"__Secure-better-auth.session_token={_cookie()}",
        "User-Agent": "Mozilla/5.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))

def list_emails():
    return api("GET", "/api/emails")

def create_email(domain: str = "moemail.app", expiry_ms: int = 259200000):
    return api("POST", "/api/emails/generate", {"name": None, "expiryTime": expiry_ms, "domain": domain})

def wait_new_otp(email_id: str, exclude_ids: set[str], timeout_s: int = 60) -> str:
    import time
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        lst = api("GET", f"/api/emails/{email_id}")
        for m in lst.get("messages", []):
            if m.get("id") in exclude_ids:
                continue
            full = api("GET", f"/api/emails/{email_id}/{m['id']}")
            msg = full.get("message") or full
            plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (msg.get("content") or "") + " " + (msg.get("html") or "")))
            mcode = re.search(r"验证码是\s*(\d{6})", plain)
            if mcode:
                return mcode.group(1)
        time.sleep(3)
    raise TimeoutError("No new OTP email within timeout")
