# Decisions

- 2026-12-03: 最终采用 `src/pyscan/` 包 + `pyscan` console script + `uv_build`，MIT 许可证；参考 gotify-client-cli 的工程做法。
- 2026-12-03: 发布走 GitHub Release 单文件（PyInstaller），另提供 install.sh / install.ps1；不发布到 PyPI。
- 2026-12-03: 配置默认路径改为平台配置目录，保留 `~/.lan-scanner.json` 读取兼容和 `LAN_SCAN_*` 环境变量后备。
- 2026-12-03: 依赖固定 `typer>=0.19,<0.20`，规避新版把 `--help`/`--version` 渲染成 `<bool>` 的回归。
- 2026-12-03: 扫描器通过 `Prober` Protocol 注入探测实现，测试不依赖真实网络。
- 2026-12-03: 移除压缩包自带的 `.venv/` 与无提交的 `.git/`，仓库由项目 keeper 管理。
