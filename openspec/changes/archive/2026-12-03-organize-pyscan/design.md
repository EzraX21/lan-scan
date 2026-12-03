# Design — organize-pyscan

> 后续经历 `flat-modules` / `reference-architecture` 两次调整，最终为 `src/pyscan/` 包；本文保留当时的 src layout 记录。

## Approach

采用 `src/` layout + hatchling 构建后端：

- `src/pyscan/` 作为唯一可导入包，避免在仓库根目录直接 import 造成路径污染。
- 用 `[project.scripts]` 暴露 `pyscan` 命令，同时保留 `python -m pyscan`。
- 保留标准库 + PySocks + Typer + Rich 的依赖组合，不引入扫描框架。
- Typer 固定为 `>=0.19,<0.20`：实测 0.20+ 会把 `--help` / `--version` 渲染成
  `--help <bool>`，影响 CLI 可读性。

被否决的方案：

- 继续扁平 4 文件：无法安装、测试时导入路径脆弱。
- 引入 `click` 替换 Typer：收益低，破坏现有 CLI 风格。

## Data and interfaces

```
pyscan/
├── pyproject.toml
├── README.md
├── .gitignore
├── .python-version
├── uv.lock
├── src/pyscan/
│   ├── __init__.py      # __version__
│   ├── __main__.py      # python -m pyscan
│   ├── cli.py           # Typer app
│   ├── config.py        # 配置路径 / 读取 / 原子写入 / 校验
│   ├── prober.py        # DeviceProber 协议探测
│   └── scanner.py       # LanScanner 并发调度
└── tests/
    ├── test_config.py
    ├── test_prober.py
    ├── test_scanner.py
    └── test_cli.py
```

关键接口：

- `pyscan.cli:app` — Typer 应用，命令 `config`、`health`、`scan`。
- `pyscan.config` — `DEFAULT_CONFIG`、`PROTOCOLS`、`STYLES`、`default_config_path()`、`load_config(path=None)`、`save_config(cfg, path=None)`、`normalize_subnet(value)`。
- `pyscan.prober.DeviceProber` — `identify(ip, ios_only=False) -> dict[str, str] | None`；探测 TCP/62078、445、22、5000、80、8080。
- `pyscan.scanner.LanScanner` — `run(ios_only=False, on_step=None) -> list[dict[str, str]]`；构造函数可注入 prober 以便测试。

配置：

- 默认路径：Linux/macOS `~/.config/pyscan/config.json`（尊重 `XDG_CONFIG_HOME`），Windows `%APPDATA%\pyscan\config.json`。
- `PYSCAN_CONFIG` 覆盖路径；`PYSCAN_*` 覆盖配置项，旧 `LAN_SCAN_*` 作为后备。
- 旧版 `~/.lan-scanner.json` 在主路径不存在时作为兼容读取来源。
- 所有值在加载和保存时校验：网段、协议、端口、超时、线程数、输出风格；配置文件权限 0600。

## Verification

1. `uv sync --extra dev` 安装运行与开发依赖，并安装当前包。
2. `uv run pytest -q`：配置、探测、扫描、CLI 共 54 个测试全绿。
3. `uv run ruff check .` 通过。
4. `uv run pyscan --help`、`uv run pyscan --version` 与 `uv run pyscan health --protocol none` 正常。
5. `uv run pyscan scan -s 127.0.0 -t 0.05 -w 128 --protocol none -q -o /tmp/pyscan.json` 扫描本机回环地址并产出合法 JSON。
6. `uv build` 生成 wheel/sdist；检查 wheel 包含 `pyscan` 包与 `pyscan = pyscan.cli:app` 入口点。
