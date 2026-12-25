# lan-scan

[![CI](https://github.com/EzraX21/lan-scan/actions/workflows/ci.yml/badge.svg)](https://github.com/EzraX21/lan-scan/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

跨代理局域网设备扫描与类型识别 CLI：通过 SOCKS5 / HTTP 代理或直连扫描 `/24`
网段，用协议握手特征区分手机、电脑和路由器，并支持优先探测常见端口的
`--full-ports` 全端口扫描，输出 Rich 表格、纯文本或 JSON。

> ⚠️ 仅用于你拥有或已获得明确授权的网络。未经授权的端口扫描可能违反法律或
> 网络使用政策。

## 🎬 演示

![lan-scan 终端演示](docs/demo.gif)

上面 4 步都是真机运行，扫的是本机所在的 `192.168.1.0/24`（254 个地址，5 秒左右扫完）：

1. `--version`：确认装的是哪个版本。
2. `health --protocol none`：直连模式不经过代理，先确认通道状态。
3. `scan -s 192.168.1`：并发扫描并做协议握手，识别出 2 台电脑（SSH banner）和 2 台网关 / Web 设备（HTTP Server 头），最后是分类汇总。
4. `-o lan-report.json`：同一份结果导出 JSON，`head` 出来看格式，方便接脚本或告警。

## ✨ 功能

- 扫描 `x.x.x.1` ~ `x.x.x.254`，默认 30 个并发线程，超时可调。
- 可选 `--full-ports` 全端口扫描：先扫描所有地址的常见高价值端口，再为已发现
  主机补齐 `1~65535` 的剩余 TCP 端口。
- 常见端口覆盖 SSH（`22`、`2222`）、Docker（`2375/2376/2377`）、Portainer
  （`9000/9443`）、Proxmox（`8006`）、Web 面板（`80/443/8080/8443/8888/10000`）、
  常见容器应用、数据库和远程管理端口。
- 支持 SOCKS5、HTTP 代理和直连（`none`）三种通道。
- 通过协议级握手识别设备，而不是只看 TCP 端口是否可连接：
  - `62078/tcp` lockdownd → iPhone / iPad
  - `445/tcp` SMB → Windows
  - `22/tcp` SSH Banner → Mac / Linux
  - `5000/80/8080/tcp` HTTP / AirPlay → Apple 设备、路由器或 Web 设备
- 全端口模式在 JSON 中返回带服务标签的 `open_ports`，终端结果增加开放端口列。
- `rich` 表格、`plain` 文本、`quiet` 静默三种输出方式，可导出 JSON。
- 平台化配置文件、环境变量覆盖、旧版配置兼容。
- 提供 `lan-scan` 命令与 `python -m lan_scan` 两种入口。

## 📦 安装

lan-scan 不发布到 PyPI。优先用 GitHub Release 的单文件程序；没有对应平台的产物时，
可以走源码安装。

### 方式一：一条命令安装（推荐）

Linux / macOS：

```bash
curl -fsSL https://raw.githubusercontent.com/EzraX21/lan-scan/main/install.sh | sh
```

Windows PowerShell：

```powershell
irm https://raw.githubusercontent.com/EzraX21/lan-scan/main/install.ps1 | iex
```

脚本做的事：识别系统和架构 → 从最新 Release 下载对应单文件 → 校验 SHA256 →
装到 `~/.local/bin`（Windows 是 `%LOCALAPPDATA%\lan-scan`）→ 提示把目录加进 PATH。

装指定版本 / 指定目录：

```bash
curl -fsSL https://raw.githubusercontent.com/EzraX21/lan-scan/main/install.sh \
  | sh -s -- --version v0.3.0 --dir ~/bin
```

> 安装脚本默认仓库是 `EzraX21/lan-scan`。如果实际仓库名不同，替换上面的 URL；
> `install.sh` 也可以用 `--repo owner/repo` 或 `LAN_SCAN_REPO` 覆盖。

### 方式二：手动下载

到 [Releases](https://github.com/EzraX21/lan-scan/releases) 下载对应平台的文件：

| 平台 | 文件 |
| :--- | :--- |
| Linux x86_64 | `lan-scan-linux-x64.tar.gz` |
| Windows x86_64 | `lan-scan-windows-x64.zip` |
| macOS Apple Silicon | `lan-scan-macos-arm64.tar.gz` |

每个文件旁边都有 `.sha256`，建议先核对再运行：

```bash
sha256sum -c lan-scan-linux-x64.tar.gz.sha256
tar -xzf lan-scan-linux-x64.tar.gz
./lan-scan --version
```

> 首次在 macOS 运行若提示「无法验证开发者」：右键 → 打开，或
> `xattr -d com.apple.quarantine ./lan-scan`（二进制没有签名）。
> Windows 的 SmartScreen 同理，点「更多信息 → 仍要运行」。

> Linux arm64 与 macOS Intel 暂不提供预编译产物，请用下面的源码安装。

### 方式三：从源码安装

需要 Python 3.10+：

```bash
uv tool install .
lan-scan --version
```

也可以：

```bash
pipx install .          # 或 pip install .
uv sync                 # 开发模式
uv run lan-scan --help
```

安装后也可以用 `python -m lan_scan` 运行：

```bash
python -m lan_scan --version
```

### 方式四：pip 安装到当前虚拟环境

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install .
lan-scan --version
```

## ⚙️ 配置

三步完成：保存代理/网段 → 检查代理通道 → 开始扫描。

```bash
# 1. 交互式保存（默认写到平台配置目录）
lan-scan config

# 2. 检查代理端口是否可连通
lan-scan health

# 3. 扫描
lan-scan scan -s 192.168.1
```

配置文件示例：

```json
{
  "subnet": "192.168.1",
  "proxy_protocol": "socks5",
  "proxy_host": "127.0.0.1",
  "proxy_port": 1080,
  "timeout": 0.8,
  "workers": 30,
  "style": "rich"
}
```

默认路径：

- Linux / macOS：`~/.config/lan-scan/config.json`（尊重 `XDG_CONFIG_HOME`）
- Windows：`%APPDATA%\lan-scan\config.json`
- 可用 `LAN_SCAN_CONFIG=/path/to/config.json` 覆盖。

也可以用环境变量：

```bash
export LAN_SCAN_PROTOCOL="socks5"
export LAN_SCAN_HOST="127.0.0.1"
export LAN_SCAN_PORT="1080"
export LAN_SCAN_SUBNET="192.168.1"
```

优先级：**命令行参数 > 环境变量 > 配置文件 > 默认值**。

## 🖥️ 常用命令

```bash
lan-scan --help
lan-scan --version

# 直连扫描
lan-scan scan -s 192.168.1 --protocol none

# 通过本地 SOCKS5 代理扫描
lan-scan scan -s 192.168.1 --protocol socks5 --host 127.0.0.1 -p 1080

# 只找 iOS 设备（更快）
lan-scan scan -s 192.168.1 --protocol none --ios-only

# 全端口扫描（常见端口优先，建议同时提高并发或降低超时）
lan-scan scan -s 192.168.1 --protocol none --full-ports -w 128 -t 0.4

# 纯文本输出
lan-scan scan -s 192.168.1 --protocol none --style plain

# 静默扫描并导出 JSON，适合脚本
lan-scan scan -s 192.168.1 --protocol none -q -o result.json
```

## 📋 `scan` 参数

| 选项 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `-s, --subnet` | 配置文件 | 目标网段，支持 `192.168.1`、`192.168.1.0/24` 或 `192.168.1.254`（统一按前三段扫描） |
| `--protocol` | 配置文件 | `socks5` / `http` / `none` |
| `--host` | 配置文件 | 代理地址 |
| `-p, --port` | 配置文件 | 代理端口 |
| `-w, --workers` | `30` | 并发线程数，1~256 |
| `-t, --timeout` | `0.8` | 单个探测的超时秒数，0~60 |
| `--ios-only` | 关闭 | 只探测 iOS 的 62078 端口；与 `--full-ports` 互斥 |
| `--full-ports` | 关闭 | 优先扫描常见端口，再补全已发现主机的 `1~65535` TCP 端口 |
| `--style` | 配置文件 | `rich` 表格或 `plain` 文本 |
| `-q, --quiet` | 关闭 | 不输出终端界面（仍可配合 `-o` 导出） |
| `-o, --output` | 无 | JSON 导出路径；父目录不存在时自动创建 |

## 🗂️ 配置文件与环境变量

| 配置项 | 环境变量 | 默认值 |
| :--- | :--- | :--- |
| `subnet` | `LAN_SCAN_SUBNET` | `192.168.223` |
| `proxy_protocol` | `LAN_SCAN_PROTOCOL` | `socks5` |
| `proxy_host` | `LAN_SCAN_HOST` | `127.0.0.1` |
| `proxy_port` | `LAN_SCAN_PORT` | `1080` |
| `timeout` | `LAN_SCAN_TIMEOUT` | `0.8` |
| `workers` | `LAN_SCAN_WORKERS` | `30` |
| `style` | `LAN_SCAN_STYLE` | `rich` |

兼容旧版本：主配置文件不存在时会读取 `~/.lan-scanner.json`。

## 📤 JSON 输出

```json
[
  {
    "ip": "192.168.1.23",
    "type": "phone",
    "os": "iOS (iPhone/iPad)",
    "evidence": "TCP/62078 lockdownd",
    "open_ports": [
      {"port": 62078, "service": "Apple lockdownd"}
    ]
  },
  {
    "ip": "192.168.1.40",
    "type": "pc",
    "os": "Windows",
    "evidence": "TCP/445 SMB",
    "open_ports": [
      {"port": 22, "service": "SSH"},
      {"port": 2375, "service": "Docker API"},
      {"port": 8080, "service": "HTTP / Web 面板"}
    ]
  }
]
```

`open_ports` 只在 `--full-ports` 模式出现，并按端口号升序排列；未知端口使用
`service: "TCP"`。`type` 取值：`phone`（手机/平板）、`pc`（电脑）、`router`
（路由器/Web 设备）、`unknown`（仅发现开放端口、尚未完成协议分类）。

## 🔒 安全与限制

- **授权**：只扫描你拥有或获授权的网络。端口扫描可能触发 IDS/IPS 告警。
- **配置权限**：配置文件以 0600 权限原子写入，尽量只允许当前用户读写。
- **识别是启发式的**：设备关闭服务、防火墙拦截、代理不允许目标端口时会漏报。
- 只响应 HTTP 的设备会被归为 `router`，即使它实际是 NAS、打印机或摄像头。
- 部分代理或中间设备可能伪造 TCP 握手；lan-scan 会尽量发送真实协议包，但
  无法完全消除误报。
- iOS 的 lockdownd 端口可能被系统关闭；`--ios-only` 只适用于可访问 62078 的设备。
- 默认模式扫描 254 个地址、每个地址最多 6 次探测；全端口模式先扫描所有地址的
  常见端口，再只对命中常见端口的主机扫描其余端口，因此无常见服务响应的地址不会
  被逐个做 65535 次连接。全端口扫描仍可能耗时较长，可降低 `-t` 或提高 `-w`
  （最高 256），并确认代理允许对应目标端口。
- 项目不进行登录、漏洞利用或凭证尝试。

## 📁 项目结构

```text
.
├── src/lan_scan/
│   ├── __init__.py      # 版本号
│   ├── __main__.py      # python -m lan_scan
│   ├── _entry.py        # console script 入口
│   ├── cli.py           # Typer 命令
│   ├── config.py        # 配置读取/校验/写入
│   ├── ports.py         # 常见端口优先级与服务标签
│   ├── prober.py        # 协议与端口探测
│   └── scanner.py       # 并发扫描调度
├── tests/
├── docs/demo.gif        # README 演示
├── packaging/launcher.py # PyInstaller 入口
├── lan-scan.spec          # PyInstaller 单文件配置
├── install.sh           # Linux / macOS 安装脚本
├── install.ps1          # Windows 安装脚本
├── .github/workflows/
│   ├── ci.yml
│   └── release.yml
├── .pre-commit-config.yaml
├── CHANGELOG.md
├── LICENSE
├── pyproject.toml
└── uv.lock
```

采用 `src/` layout：测试和安装都只使用构建后的包，避免从仓库根目录误导入。

## 🧪 开发与测试

```bash
uv sync --extra dev
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run lan-scan --help
```

安装 pre-commit 钩子：

```bash
uv tool install pre-commit
pre-commit install
pre-commit run --all-files
```

构建并检查 wheel：

```bash
uv build
uv venv /tmp/verify
uv pip install --python /tmp/verify/bin/python dist/*.whl
/tmp/verify/bin/lan-scan --version
```

构建当前平台的单文件程序（PyInstaller）：

```bash
uv sync --all-extras
uv run pyinstaller --clean --noconfirm lan-scan.spec
./dist/lan-scan --version
```

## 📝 更新日志

见 [CHANGELOG.md](CHANGELOG.md)。

## 📄 许可证

MIT，详见 [LICENSE](LICENSE)。
