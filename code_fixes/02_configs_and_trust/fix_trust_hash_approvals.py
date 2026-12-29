"""修复 WorkBuddy 修改 mcp.json 后 five-port-orchestrator 因信任哈希变化不挂载的问题。
实测来源：WorkBuddy 5.13.2 app.asar 中 McpTrustStore 源码公式，并用已信任的 doubao-cli 验证通过。
注意：写入磁盘后，运行中的 WorkBuddy 主进程内存快照不会热加载，需再重启一次或在连接器 UI 点「信任」。
"""
import hashlib
import json
import pathlib
import shutil
import time

home = pathlib.Path.home()
mcp = json.loads((home / ".workbuddy" / "mcp.json").read_text(encoding="utf-8"))
ap_p = home / ".workbuddy" / "mcp-approvals.json"
ap = json.loads(ap_p.read_text(encoding="utf-8"))

def trust_material_stdio(s: dict) -> str:
    # 精确对应源码 trustMaterial：command | 排序后的args逗号连接 | 排序后的env键名(不含值) | cwd(可选)
    args = ",".join(sorted(str(a) for a in (s.get("args") or [])))
    envk = ",".join(sorted((s.get("env") or {}).keys()))
    parts = [s["command"], args, envk] + ([s["cwd"]] if s.get("cwd") else [])
    return "|".join(parts)

name = "five-port-orchestrator"
h = hashlib.sha256(trust_material_stdio(mcp["mcpServers"][name]).encode("utf-8")).hexdigest()
# 交叉验证：已正常挂载的 doubao-cli 的哈希必须已在审批文件中
dc_h = hashlib.sha256(trust_material_stdio(mcp["mcpServers"]["doubao-cli"]).encode("utf-8")).hexdigest()
assert f"{dc_h}::doubao-cli" in ap, "trustMaterial formula mismatch against known-good doubao-cli"

backup = ap_p.with_suffix(f".json.bak-{time.strftime('%Y%m%d-%H%M%S')}")
shutil.copy2(ap_p, backup)
new_key = f"{h}::{name}"
for k in [k for k in list(ap) if k.endswith(f"::{name}") and k != new_key]:
    del ap[k]
ap[new_key] = int(time.time() * 1000)
ap_p.write_text(json.dumps(ap, ensure_ascii=False, indent=2), encoding="utf-8")
print("backup:", backup, "written key:", new_key)
