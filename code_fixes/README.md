# code_fixes 修正代码归档索引

> 本目录归档 V122 跨机部署实测过程中产生的全部修正代码、补丁 diff、配置元数据与验证脚本。
> 所有文件均按 `reference_files/` 原文原样复制（逻辑内容未改动）；`.cmd` 启动器已按 **GBK(936) + CRLF** 编码写回为真实可用格式。
> 对应问题编号：D-xx（部署阶段）、R-xx（重启后端口/挂载）、P-xx（Moemail/Miora/3D 测试）。
> 安全红线：本归档不含任何明文 Cookie、JWT/Token、`sk-...` 密钥、`.pem` 私钥内容；`.meta.json` 仅含公钥与元数据。

## 目录总览

| 目录 | 用途 | 对应问题 |
| --- | --- | --- |
| `01_launchers_cmd/` | 5 个 Miora Chrome 启动器（含便携 Chrome 探测与 `--check` 分支），及 5 个 unified diff | D-06 |
| `02_configs_and_trust/` | 跨机目录映射、合并后的 MCP/Codex 配置 diff、签发身份元数据、信任哈希修复脚本 | D-01、D-04、D-05、R-01 |
| `03_moemail_and_register/` | MoeMail 网页会话 Cookie 提取、邮箱/收码脚本、注册外部 monkeypatch 包装脚本 | P-01、P-02、P-03 |
| `04_cdp_and_3d_tools/` | 零依赖 CDP 调试小工具、3D 资产轮询/API 片段、下载续传与二进制头校验脚本、Blender GLB 检查渲染脚本与统计 JSON | P-07、P-08、P-09、P-10 |
| `05_deploy_verification/` | 部署后在线 MCP 握手、GPT/Blender 桥、重启后端口复查脚本 | R-02、R-03、D-03 |

---

## 01_launchers_cmd/

> **编码注意**：5 个 `.cmd` 必须保持 **GBK（ANSI 936）+ CRLF**；含中文路径 `E:\软件\Chrome\App\chrome.exe`，存成 UTF-8 会乱码失效。详见本目录 `README.txt`。

| 文件 | 用途 | 对应问题 | 运行方法 / 注意事项 |
| --- | --- | --- | --- |
| `Miora-Chrome.cmd` | 普通手动启动器，无 CDP 端口；profile `MioraManualChrome` | D-06 | 命令行 `Miora-Chrome.cmd --check` 仅探测不弹浏览器；原本即含 `--check` 分支 |
| `Miora-Chrome-CDP.cmd` | CDP `9222`，profile `MioraManualChrome` | D-06 | `--check` 探测；带 `--remote-debugging-port=9222 --remote-debugging-address=127.0.0.1` |
| `Miora-Chrome-Env2.cmd` | CDP `9223`，profile `MioraManualChrome2` | D-06 | 同上；`--check` 分支为本次补 |
| `Miora-Chrome-Env3.cmd` | CDP `9225`，profile `MioraManualChrome3` | D-06 | 同上；`--check` 分支为本次补 |
| `Miora-Chrome-Env4.cmd` | CDP `9226`，profile `MioraManualChrome4` | D-06 | 同上；`--check` 分支为本次补 |
| `diffs/Miora-Chrome.cmd.diff` | 上述启动器 unified diff（原版 → 修正版），**GBK 字节编码**以匹配 GBK 批处理文件；已实测 `git apply` 回放 rc=0 | D-06 | 对照阅读；中文路径行在 diff 中以 GBK 字节保存 |
| `diffs/Miora-Chrome-CDP.cmd.diff` | 9222 启动器 diff（GBK 字节编码，git apply 实测 rc=0） | D-06 | 同上 |
| `diffs/Miora-Chrome-Env2.cmd.diff` | 9223 启动器 diff（GBK 字节编码，git apply 实测 rc=0） | D-06 | 同上 |
| `diffs/Miora-Chrome-Env3.cmd.diff` | 9225 启动器 diff（GBK 字节编码，git apply 实测 rc=0） | D-06 | 同上 |
| `diffs/Miora-Chrome-Env4.cmd.diff` | 9226 启动器 diff（GBK 字节编码，git apply 实测 rc=0） | D-06 | 同上 |
| `apply_launcher_patch.py` | 确定性补丁脚本：原版 `.cmd`（GBK 读取）→ GBK+CRLF 修正版 | D-06 | `python apply_launcher_patch.py --src-dir <原版目录> --dst-dir <输出目录> [--check-only]`；实测输出与部署目录 5/5 逐字节一致 |

运行时备注：Git Bash 中 `cmd.exe /c call ...` 偶发 `start ""` 未拉起浏览器；实测改用 Python `subprocess.Popen([chrome_path, ...], cwd=r'E:\软件\Chrome\App')` 带完整启动参数可稳定拉起（9226、9231 实测成功）。

## 02_configs_and_trust/

| 文件 | 用途 | 对应问题 | 运行方法 / 注意事项 |
| --- | --- | --- | --- |
| `deploy-map.ccc.json` | 包内归档前缀 → 本机目标目录映射表（five-port-mcp、doubao-mcp、codex-home 仅参考、Documents 归档等） | D-01 | 部署适配器读取；`codex-home/` 只还原到 `D:/sixport-v122/codex-home-reference/`，**绝不覆盖本机 `.codex`** |
| `mcp.json.current` | 本机合并后的完整 `mcp.json` 文件内容（含根键 `mcpServers`）：`five-port-orchestrator`（新 `server.mjs` 路径 + 新增 `FIVE_PORT_WORKSPACE`、`DOUBAO_MCP_SERVER` 环境键）与 `doubao-cli` | D-01 | **不要整文件覆盖** `~/.workbuddy/mcp.json`；手动合并，保留本机原有 `BLENDER_MCP_BLENDER_EXE`、`BLENDER_MCP_UVX`、`FIVE_PORT_LIVE_READ_PROBES=1` |
| `mcp.json.diff` | `five-port-orchestrator` args 路径与 env 键增删的 unified diff | D-01 | 对照旧部署 `2026-12-26-20-12-18` 路径 |
| `config.toml.diff` | Codex `config.toml` 中 `[mcp_servers.workbuddy-sync]` args 路径替换 diff | D-05 | 只替换路径片段，保留 `--sync-only` 参数与 TOML 单引号格式；本机 `custom` provider、`node_repl` 等配置保留不动；`experimental_bearer_token` 为私密 Token，归档中以 `<REDACTED>` 代替 |
| `gpt_ed25519.pem.meta.json` | gpt 签发私钥改后元数据：`os_username` 已由 `civi` 改为 `ccc`，含 `key_id`（公钥指纹）与 `public_key_pem`，**无私钥** | D-04 | 与私钥本体配套；ACL 已收紧为仅 `ccc` 完全控制 |
| `workbuddy_ed25519.pem.meta.json` | workbuddy 签发私钥改后元数据（同上，`os_username=ccc`） | D-04 | 同上 |
| `fix_trust_hash_approvals.py` | 按 `command | 排序后 args | 排序后 env 键名 | cwd` 公式重算 sha256 信任哈希，备份后删除旧 `five-port-orchestrator` 过期哈希键并写入新键，保留 `doubao-cli` 键 | R-01 | 运行：`python fix_trust_hash_approvals.py`；脚本内部以已知正常挂载的 `doubao-cli` 哈希反推校验公式；**写盘后当前运行中的 WorkBuddy 主进程内存不热加载**，需再重启一次 WorkBuddy 或在连接器管理 UI 对该连接器点一次「信任」 |

## 03_moemail_and_register/

| 文件 | 用途 | 对应问题 | 运行方法 / 注意事项 |
| --- | --- | --- | --- |
| `fix_moemail_web_cookie_extract.py` | 从便携 Chrome `E:\软件\Chrome\Data` 读取 Better Auth 会话 Cookie，走免费网页接口（不耗 API 月配额）；直接取 `encrypted_key[5:]` 的 32 字节作 AES-256-GCM 密钥，Cookie `v10` 密文 = `v10`(3)+nonce(12)+密文+16B tag，解密后取 `dec[32:]` | P-01 | 产出本地 Cookie 文件 `.moemail-web-cookie`，须 `icacls /inheritance:r /grant:r ccc:F` 收紧权限；**严禁打印明文 Cookie** |
| `moemail_web_mailbox_ops.py` | 网页接口建邮箱 / 列表 / 取新邮件 / 上下文正则提取 6 位验证码 | P-01 | 接口：`GET /api/emails`、`POST /api/emails/generate`（`expiryTime` 毫秒，0=永久）、`GET /api/emails/{id}`、`GET /api/emails/{id}/{mid}`；验证码正则 `验证码是\s*(\d{6})`，避免误匹配 `111111`/`555555` 样式值 |
| `reg_fresh_profile_test.py` | 注册流程外部包装脚本：import `miora_register_email` 后 **monkeypatch** 三处线上漂移（重发倒计时正则、`readyState` 判定、OTP 结果探针），并用全新干净 profile 走「发码 → 网页收码 → 提交」流程 | P-02、P-03 | **部署目录原文件 `miora_register_email.py` 未改动**（保持与 payload 一致以便哈希核对）；传 `--send-state-file` 时发码/提交两次调用必须同一文件路径；`--submit-only` 只校验 email / user_data_dir / cdp_port / TTL |

## 04_cdp_and_3d_tools/

> 均为零第三方依赖（Node 22 内置 `fetch` + `WebSocket`），通过 Chrome DevTools Protocol 连接本机回环 CDP 端口。

| 文件 | 用途 | 对应问题 | 运行方法 |
| --- | --- | --- | --- |
| `cdp_eval.mjs` | 在匹配页面上下文执行 JS 表达式并回传 `returnByValue` 结果 | P-08、P-07 | `node cdp_eval.mjs <port> <urlSubstr> [timeoutMs]`，JS 表达式从 stdin 读取 |
| `cdp_set_file.mjs` | `DOM.setFileInputFiles` 向 `input[type=file]` 注入本地文件 | P-08 | `node cdp_set_file.mjs <port> <urlSubstr> <selector> <filePath>` |
| `cdp_real_click.mjs` | `Input.dispatchMouseEvent` 发送真实受信鼠标事件（`mouseMoved`→`mousePressed`→`mouseReleased`），打开 Radix 类自定义下拉 | P-08 | `node cdp_real_click.mjs <port> <urlSubstr> <x> <y>` 或 `... --text "<exactText>"` |
| `cdp_shot.mjs` | `Page.captureScreenshot` 截图（支持 clip 区域） | P-08 | `node cdp_shot.mjs <port> <urlSubstr> <outPngPath> [clipX clipY clipW clipH]` |
| `poll_job.mjs` | 按 `jobId` 轮询 `/api/ai/y3/asset-list?type=textured,white_model&order=TimeDESC`，任务完成后落盘资产 JSON | P-07 | `node poll_job.mjs <jobId> <outJson>`（固定连接 9226） |
| `poll_miora_3d.mjs` | 固定 `jobId` 的资产轮询脚本（v1 实验期使用） | P-07、P-10 | `node poll_miora_3d.mjs`（9226，结果写 `miora_3d_result_asset.json`） |
| `miora_page_api_snippets.js` | 页面上下文 API 片段：积分/任务看板、3D 资产列表、`use-credit-store` chunk 取签名 URL | P-06、P-07 | 在已登录页面 `Runtime.evaluate`（`awaitPromise:true`）中调用；chunk 哈希随前端发版变化，需从 `performance.getEntriesByType('resource')` 找最新 `use-credit-store-*.js` |
| `download_and_verify_glb.py` | curl 断点续传到 `.part`（`-C -` + `--retry 3 --retry-all-errors`，最多 4 次）+ GLB 二进制头完整性校验（`<4sII` magic/version/长度）+ 首 chunk JSON 统计 + `PK\x03\x04` 伪 `.obj` ZIP 识别；不含 Blender 渲染 | P-09 | `python download_and_verify_glb.py --url <签名URL> --dest <文件> [--kind glb|obj]`；离线校验 `python download_and_verify_glb.py --verify-only <file>` |
| `inspect_and_render_glb.py` | Blender 后台导入 GLB：统计网格/顶点/三角面/贴图/包围盒，Cycles CPU 24 samples + denoise 四视角渲染（不含下载续传/头校验代码） | P-10 | `blender.exe --background --factory-startup --python inspect_and_render_glb.py -- <glb> <outdir> <stats.json>` |
| `tripo_blender_inspect_stats.json` | Tripo 3.1 最终产物 GLB 的真实 Blender 统计输出（1 网格、785,810 顶点、1,452,866 三角面、3 张 2048×2048 PBR 贴图、包围盒 `0.592×0.589×1.000`） | P-10 | 只读统计结果，供核对；非脚本 |

## 05_deploy_verification/

| 文件 | 用途 | 对应问题 | 运行方法 / 注意事项 |
| --- | --- | --- | --- |
| `live-mcp-check.mjs` | 按 `mcp.json` 参数手动拉起 `server.mjs`，完成 MCP stdio `initialize` 握手、`tools/list`（核对 53 个工具）、`five_port_status`、`miora_list_projects`、`five_port_overview` | D-03、R-01 | `node live-mcp-check.mjs`；用于连接器未挂载时单独验证子进程握手是否正常 |
| `live-gpt-blender-check.mjs` | `gpt_exec` 只读推理探针 + `blender_bridge_start` / `blender_scene_info` 复查 | R-02、R-03 | `node live-gpt-blender-check.mjs`；`gpt_exec` 探针提示词为「只回复两个字：连通」 |
| `post-restart-port-check.mjs` | 重启 WorkBuddy 后复查：`five_port_status`、`gpt_exec`、Blender 桥拉起与场景信息、复查后状态汇总 | R-02、R-03 | `node post-restart-port-check.mjs` |
