============================================================
Miora-Chrome*.cmd 启动器归档说明（D-06 修正）
============================================================

【编码要求（务必遵守）】
本目录下 5 个 .cmd 文件必须保持 **GBK（代码页 936 / ANSI）+ CRLF 换行**。
原因：批处理中包含中文路径 E:\软件\Chrome\App\chrome.exe；若存成 UTF-8，
cmd.exe 按 ANSI(GBK) 解析会把中文路径读乱码，exist 判断失效，浏览器无法拉起。
本目录内文件由 UTF-8 底稿转换为 GBK+CRLF 写回；如需再编辑，编辑器务必以
“ANSI/GBK”保存，且换行保持 CRLF，不要另存为 UTF-8。

【文件清单与 CDP 端口 / profile 目录】
1. Miora-Chrome.cmd
   - 无 CDP 端口（普通手动启动器，不带 --remote-debugging-port）
   - profile: %LOCALAPPDATA%\FivePortMCP\MioraManualChrome
   - 原本即含 --check 分支，本次仅补便携 Chrome 探测行。

2. Miora-Chrome-CDP.cmd
   - CDP 端口: 9222（127.0.0.1 回环）
   - profile: %LOCALAPPDATA%\FivePortMCP\MioraManualChrome
   - 本次补 --check 分支。

3. Miora-Chrome-Env2.cmd
   - CDP 端口: 9223（127.0.0.1 回环）
   - profile: %LOCALAPPDATA%\FivePortMCP\MioraManualChrome2
   - 本次补 --check 分支。

4. Miora-Chrome-Env3.cmd
   - CDP 端口: 9225（127.0.0.1 回环）
   - profile: %LOCALAPPDATA%\FivePortMCP\MioraManualChrome3
   - 本次补 --check 分支。

5. Miora-Chrome-Env4.cmd
   - CDP 端口: 9226（127.0.0.1 回环）
   - profile: %LOCALAPPDATA%\FivePortMCP\MioraManualChrome4
   - 本次补 --check 分支。

6. apply_launcher_patch.py
   - 确定性补丁脚本：原版 .cmd（GBK 读取）→ GBK+CRLF 修正版。
   - 运行: python apply_launcher_patch.py --src-dir <原版目录> --dst-dir <输出目录> [--check-only]
   - 实测: 对 launcher-originals 原版运行后，5 个 .cmd 与 C:\Users\ccc\five-port-mcp\
     下部署文件 5/5 逐字节一致；--check 全部 rc=0（--check 块插在 set "profile=..." 行之后、start 之前）。

【统一修正点】
- 新增便携 Chrome 探测行：
  if not defined browser if exist "E:\软件\Chrome\App\chrome.exe" set "browser=E:\软件\Chrome\App\chrome.exe"
- 4 个 Env/CDP 启动器统一补 --check 分支：
  echo Chrome found: %browser% (Check only, not started) + exit /b 0
- 原始 unified diff 见本目录 diffs\ 子目录（5 个 .cmd.diff）。

【diff 编码与回放说明】
- diffs\ 下 5 个 .cmd.diff 以 GBK 字节编码保存，以匹配 GBK 批处理文件中的中文路径。
- 连同上层 02_configs_and_trust\ 下 mcp.json.diff、config.toml.diff，共 7 个 diff
  均已对原始文件副本实测 git apply 回放，退出码 0（Applied patch cleanly）。

【运行时备注（实测）】
在本机 Git Bash 中经 cmd.exe /c call 执行时，start "" 曾出现无报错但进程未拉起
的情况；改用 Python subprocess.Popen 直接以 chrome.exe 路径加参数启动
（--user-data-dir / --remote-debugging-port / --remote-debugging-address=127.0.0.1
--no-first-run --no-default-browser-check --disable-blink-features=AutomationControlled
--lang=zh-CN）可稳定拉起（实测 9226、9231 均成功，Chrome/139.0.7258.155）。