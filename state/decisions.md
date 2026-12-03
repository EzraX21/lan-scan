# Decisions

- 2026-12-03: GitHub 仓库 `EzraX21/lan-scan` 已创建并推送 `main`（public），topics：python / cli / lan / scanner / typer。
- 2026-12-03: 项目定名 `lan-scan`：仓库 `EzraX21/lan-scan`、包 `lan_scan`、命令 `lan-scan`；采用 `src/lan_scan/` + `uv_build`，MIT 许可证。
- 2026-12-03: 发布走 GitHub Release 单文件（PyInstaller），另提供 install.sh / install.ps1；不发布到 PyPI。
- 2026-12-03: 配置默认路径改为平台配置目录下的 `lan-scan` 目录，保留 `~/.lan-scanner.json` 读取兼容；环境变量统一为 `LAN_SCAN_*`。
- 2026-12-03: 依赖固定 `typer>=0.19,<0.20`，规避新版把 `--help`/`--version` 渲染成 `<bool>` 的回归。
- 2026-12-03: 扫描器通过 `Prober` Protocol 注入探测实现，测试不依赖真实网络。
- 2026-12-03: 移除压缩包自带的 `.venv/` 与无提交的 `.git/`，仓库由项目 keeper 管理。
