# Changelog

本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)，格式参考
[Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [0.3.0] - 2026-12-25

### 新增

- `scan --full-ports` 全端口扫描：先扫描所有 `/24` 主机的常见高价值 TCP 端口，
  再为命中常见端口的主机补全 `1~65535` 的剩余端口。
- 常见端口覆盖 SSH（`22`、`2222`）、Docker API（`2375`、`2376`）、Portainer
  （`9000`、`9443`）、Proxmox（`8006`）、Web 面板（`80`、`443`、`8080`、`8443`、
  `8888`、`10000`）、常见容器应用、数据库和远程管理端口。
- 全端口结果新增 `open_ports` 字段及服务标签；终端表格和纯文本输出展示开放端口。
- 无协议识别结果但存在开放端口的主机使用 `type: "unknown"` 表示。

### 变更

- `--full-ports` 与 `--ios-only` 互斥；默认快速扫描行为保持不变。
- 全端口扫描使用有界任务提交，避免一次性创建大量并发任务占用内存。

## [0.2.0] - 2026-12-03

### 变更

- 项目更名为 `lan-scan`：包 `lan_scan`、命令 `lan-scan`、环境变量 `LAN_SCAN_*`。
- 重组为 `src/lan_scan/` 包，提供 `lan-scan` console script 与 `python -m lan_scan`。
- 配置默认路径改为平台配置目录（XDG / APPDATA）下的 `lan-scan` 目录，保留旧
  `~/.lan-scanner.json` 读取兼容；配置读写加入校验和 0600 权限。
- CLI 修复 `--port` / `--workers` / `--timeout` 传 `0` 时被默认值覆盖的问题；
  新增 `--version`；扫描输出目录自动创建并处理写入错误。
- 扫描器支持注入 prober；探测 socket 统一在 `finally` 中关闭。
- 修复 Windows 非 UTF-8 终端输出 emoji 时崩溃：启动时把 stdout/stderr 切到 UTF-8。
- 新增 pytest 测试、ruff 配置、CI、pre-commit、MIT 许可证和完整 README。
- 新增 PyInstaller 单文件构建与 `release.yml`：打 `v*` tag 时发布
  Linux x64 / Windows x64 / macOS arm64 产物及 SHA256。
- 新增 `install.sh` / `install.ps1` 一键安装脚本，支持指定版本、安装目录和仓库。
- README 添加终端演示 GIF（`docs/demo.gif`）。

### 移除

- 压缩包自带的 Windows `.venv/` 和没有提交的空 `.git/`。
- 根目录 `main.py` 脚本入口（改用 `lan-scan` 或 `python -m lan_scan`）。

## [0.1.0] - 2026-12-02

### 新增

- 初始版本：通过 SOCKS5 / HTTP 代理或直连扫描 `/24` 网段。
- 基于 62078 / 445 / 22 / 5000 / 80 / 8080 的协议握手识别 iOS、Windows、
  Mac/Linux 和路由器/Web 设备。
- `config`、`health`、`scan` 三个 Typer 命令，支持 rich/plain/quiet 和 JSON 导出。
