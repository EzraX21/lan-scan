# lan-scan — project context

## Why

lan-scan 解决的是「只能通过 SOCKS5/HTTP 代理访问目标路由器内网」时的设备发现与
类型识别问题：用户需要快速知道 `192.168.x.0/24` 里有哪些设备、分别是手机、
电脑还是路由器。直接扫描通常只能看到代理的 TCP 假应答，因此项目用真实协议
握手（lockdownd / SMB / SSH / HTTP）做二次确认。

## What

- 扫描 `/24` 网段 `1~254` 地址，支持 SOCKS5、HTTP 和直连。
- 默认按 62078 / 445 / 22 / 5000 / 80 / 8080 的协议特征识别设备；
- `--full-ports` 先扫描常见高价值 TCP 端口（SSH、Docker、Web 面板、数据库等），
  再为已发现主机补齐 `1~65535` 的剩余端口。
- CLI 提供 `config`、`health`、`scan` 三个命令，输出 rich 表格、plain 文本或 JSON。
- 配置支持平台默认路径、环境变量覆盖和旧版配置兼容。
- GitHub Release 提供 Linux x64 / Windows x64 / macOS arm64 单文件程序，
  `install.sh` / `install.ps1` 负责下载、校验和安装。

## Constraints

- Python 3.10+；依赖限定为 PySocks、Typer、Rich 和标准库。
- Typer 固定在 0.19.x：0.20+ 会把 `--help` / `--version` 渲染成 `<bool>`。
- 扫描范围固定为 /24，不实现任意 CIDR 或任意端口范围参数；全端口模式固定覆盖
  `1~65535` TCP 端口。
- 识别是启发式的，不承诺 100% 准确；不进行登录、漏洞利用或凭证尝试。
- 预编译产物只覆盖 Linux x64、Windows x64、macOS arm64；其他平台走源码安装。

## Conventions

- `src/lan_scan/` 包 + `lan-scan` console script + `python -m lan_scan`；构建使用 `uv_build`，CI 与 pre-commit 随仓库提供。
- 测试使用 pytest，覆盖纯逻辑与 CLI 冒烟；不依赖真实局域网。
- 代码风格由 ruff 约束（line-length 100，py310，E/F/I/UP/B）。
- 中文 CLI 文案与 README 保持一致；文档中的命令必须可直接复制运行。
