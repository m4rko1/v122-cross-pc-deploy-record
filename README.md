# V122 跨机部署问题与修正代码全记录

本仓库归档 `six-port-cross-machine-standalone-20261229_v122.zip` 在其他 Windows PC 上独立部署时遇到的全部问题、根因分析、修正后代码与验证结果。

## 目录结构

- `V122跨机部署问题与修正代码全记录.md`：主记录文档（终审版，含 D-01~06、R-01~04、P-01~10 共 20 个问题小节及审核返修记录）
- `code_fixes/`：按类别整理的 36 个修正代码、配置、diff 与验证脚本
  - `01_launchers_cmd/`：5 个便携 Chrome 启动器（GBK + CRLF）、diff 与自动补丁脚本
  - `02_configs_and_trust/`：MCP 配置、信任哈希修复脚本、`config.toml` 路径修正 diff 等
  - `03_moemail_and_register/`：MoeMail 网页会话 Cookie 提取、免配额邮箱操作与注册测试脚本
  - `04_cdp_and_3d_tools/`：CDP 控制脚本、GLB 断点续传下载与头校验、Blender 后台检查渲染脚本
  - `05_deploy_verification/`：部署后端口语法与端口连通性检查脚本
- `FACTS_VERIFIED.md`：已核实事实底稿
- `reference_files/`：原始参考文件与修改前后对照素材

## 安全说明

所有文档与代码均已扫描脱敏，不包含真实 Cookie、JWT、`authToken`、API Bearer Token 或私钥明文。
