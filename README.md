# 🚀 pyscan

轻量级 **跨代理局域网设备扫描与类型识别** 命令行工具。适合通过 SOCKS5 / HTTP
代理桥接访问目标路由器内网的场景：扫描 `/24` 网段，按协议握手特征区分手机、
电脑与路由器，并输出终端表格或 JSON。

> ⚠️ 仅用于你拥有或已获得明确授权的网络。未经授权的端口扫描可能违反法律或
> 网络使用政策。

## 功能

- 扫描 `x.x.x.1` ~ `x.x.x.254`，默认 30 个并发线程，超时可调。
- 支持 SOCKS5、HTTP 代理和直连（`none`）三种通道。
- 通过协议级握手识别设备，而不是只看 TCP 端口是否可连接：
  - `62078/tcp` lockdownd → iPhone / iPad
  - `445/tcp` SMB → Windows
  - `22/tcp` SSH Banner → Mac / Linux
  - `5000/80/8080/tcp` HTTP / AirPlay → Apple 设备、路由器或 Web 设备
- `rich` 表格、`plain` 文本、`quiet` 静默三种输出方式，可导出 JSON。
- 平台化配置文件、环境变量覆盖、旧版配置兼容。
- `pyscan` 命令与 `python -m pyscan` 两种入口。

## 环境要求

- Python 3.10+
- 依赖：`pysocks`、`typer`、`rich`（开发依赖：`pytest`、`ruff`）

## 安装

### 使用 uv（推荐）

```bash
uv sync
uv run pyscan --help
```

### 使用 pip

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
pyscan --help
```

## 快速开始

```bash
# 1. 交互式写入配置
pyscan config

# 2. 检查代理通道
pyscan health

# 3. 扫描（示例：通过本地 SOCKS5 代理扫描 192.168.1.0/24）
pyscan scan -s 192.168.1 --protocol socks5 --host 127.0.0.1 -p 1080
```

直连模式：

```bash
pyscan scan -s 192.168.1 --protocol none
```

只找 iOS 设备（更快）：

```bash
pyscan scan -s 192.168.1 --protocol none --ios-only
```

导出 JSON：

```bash
pyscan scan -s 192.168.1 --protocol none -q -o result.json
```

`python -m pyscan` 与 `pyscan` 等价：

```bash
python -m pyscan --help
```

## 命令与参数

### `pyscan config`

交互式配置目标网段、代理协议、代理地址、端口、超时、线程数和输出风格。

### `pyscan health`

检查代理端口是否可连通。直连模式直接返回成功。

| 选项 | 说明 |
| --- | --- |
| `--protocol` | 临时指定 `socks5` / `http` / `none` |
| `--host` | 临时指定代理地址 |
| `-p, --port` | 临时指定代理端口 |

### `pyscan scan`

| 选项 | 默认值 | 说明 |
| --- | --- | --- |
| `-s, --subnet` | 配置文件 | 目标网段，支持 `192.168.1`、`192.168.1.0/24` 或 `192.168.1.254`（统一按前三段扫描） |
| `--protocol` | 配置文件 | `socks5` / `http` / `none` |
| `--host` | 配置文件 | 代理地址 |
| `-p, --port` | 配置文件 | 代理端口 |
| `-w, --workers` | `30` | 并发线程数，1~256 |
| `-t, --timeout` | `0.8` | 单个探测的超时秒数，0~60 |
| `--ios-only` | 关闭 | 只探测 iOS 的 62078 端口 |
| `--style` | 配置文件 | `rich` 表格或 `plain` 文本 |
| `-q, --quiet` | 关闭 | 不输出终端界面（仍可配合 `-o` 导出） |
| `-o, --output` | 无 | JSON 导出路径；父目录不存在时自动创建 |

## 配置文件

默认路径：

- Linux / macOS：`~/.config/pyscan/config.json`（尊重 `XDG_CONFIG_HOME`）
- Windows：`%APPDATA%\pyscan\config.json`
- 可用 `PYSCAN_CONFIG=/path/to/config.json` 覆盖。

优先级：**环境变量 > 配置文件 > 默认值**。

| 配置项 | 环境变量 | 默认值 |
| --- | --- | --- |
| `subnet` | `PYSCAN_SUBNET` | `192.168.223` |
| `proxy_protocol` | `PYSCAN_PROTOCOL` | `socks5` |
| `proxy_host` | `PYSCAN_HOST` | `127.0.0.1` |
| `proxy_port` | `PYSCAN_PORT` | `1080` |
| `timeout` | `PYSCAN_TIMEOUT` | `0.8` |
| `workers` | `PYSCAN_WORKERS` | `30` |
| `style` | `PYSCAN_STYLE` | `rich` |

兼容旧版本：主配置文件不存在时会读取 `~/.lan-scanner.json`；`LAN_SCAN_*`
环境变量作为 `PYSCAN_*` 的后备。

示例：

```bash
PYSCAN_SUBNET=10.0.0 PYSCAN_PROTOCOL=http PYSCAN_PORT=8080 \
  pyscan scan -q -o scan.json
```

## JSON 输出

```json
[
  {
    "ip": "192.168.1.23",
    "type": "phone",
    "os": "iOS (iPhone/iPad)",
    "evidence": "TCP/62078 lockdownd"
  },
  {
    "ip": "192.168.1.40",
    "type": "router",
    "os": "路由器 / Web设备",
    "evidence": "nginx/1.18.0"
  }
]
```

`type` 取值：`phone`（手机/平板）、`pc`（电脑）、`router`（路由器/Web 设备）。

## 识别原理与限制

识别是**启发式**的，不能保证 100% 准确：

- 设备关闭了对应服务、防火墙拦截、代理不允许访问目标端口时，会漏报。
- 只响应 HTTP 的设备会被归为 `router`，即使它实际是 NAS、打印机或摄像头。
- 部分代理或中间设备可能伪造 TCP 握手；pyscan 会尽量发送真实协议包，但
  无法完全消除误报。
- iOS 的 lockdownd 端口可能被系统关闭；`--ios-only` 只适用于可访问 62078 的设备。
- 扫描 254 个地址、每个地址最多 6 次探测，最坏情况下耗时较长，可降低
  `-t` 或提高 `-w`。

## 项目结构

```text
.
├── pyproject.toml
├── README.md
├── uv.lock
├── src/pyscan/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── config.py
│   ├── prober.py
│   └── scanner.py
└── tests/
    ├── test_cli.py
    ├── test_config.py
    ├── test_prober.py
    └── test_scanner.py
```

## 开发

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
uv build
```

运行单测或只跑某个文件：

```bash
uv run pytest -q
uv run pytest tests/test_prober.py -q
```

## 从旧版本迁移

- 旧版 `python main.py <command>` 改为 `pyscan <command>` 或
  `python -m pyscan <command>`。
- 源码从根目录的 `main.py` / `config.py` / `prober.py` / `scanner.py`
  移入 `src/pyscan/`，自定义脚本请改为 `from pyscan.prober import DeviceProber`
  这类导入。
- 配置默认路径从 `~/.lan-scanner.json` 改为平台配置目录；旧文件会被自动读取，
  下次保存时写入新路径。
- 旧版 `LAN_SCAN_*` 环境变量仍然可用，推荐逐步换成 `PYSCAN_*`。
