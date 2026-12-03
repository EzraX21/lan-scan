# Design — rename-lan-scan

## Approach

统一命名：

| 位置 | 新名字 |
| :--- | :--- |
| GitHub 仓库 | `EzraX21/lan-scan` |
| 发行包 / `pyproject.name` | `lan-scan` |
| Python 包 | `lan_scan` |
| 命令 | `lan-scan` |
| 模块入口 | `python -m lan_scan` |
| 环境变量 | `LAN_SCAN_*` |
| 配置目录 | `~/.config/lan-scan/config.json`（Windows `%APPDATA%\lan-scan\config.json`） |
| 安装目录 | `~/.local/bin` / `%LOCALAPPDATA%\lan-scan` |
| Release 产物 | `lan-scan-linux-x64.tar.gz` 等 |

不保留 `pyscan` 兼容别名：项目尚未正式发布，保留双名字只会增加长期负担。

## Data and interfaces

- `src/lan_scan/`：`__init__.py`、`__main__.py`、`_entry.py`、`cli.py`、
  `config.py`、`prober.py`、`scanner.py`。
- `pyproject.toml`：
  - `name = "lan-scan"`
  - `[project.scripts] lan-scan = "lan_scan._entry:main"`
  - `[tool.uv.build-backend] module-name = "lan_scan"`
- `lan-scan.spec`：PyInstaller 输出 `lan-scan`。
- 安装脚本：`install.sh` / `install.ps1` 默认 `EzraX21/lan-scan`，
  环境变量 `LAN_SCAN_*`。
- GitHub：创建 public 仓库，description 为项目简介，topics 包含 python / cli /
  lan / scanner / typer。

## Verification

1. `uv lock` + `uv sync --all-extras`，确认包名是 `lan-scan`。
2. `uv run pytest -q`：54 个测试全绿。
3. `uv run ruff check src tests packaging` 与 format 检查。
4. `uv run lan-scan --version`、`python -m lan_scan --version`。
5. `uv build`，检查 wheel 内有 `lan_scan/`、LICENSE 和 `lan-scan` 入口。
6. `uv run pyinstaller --clean --noconfirm lan-scan.spec`，运行 `dist/lan-scan`。
7. 用本地假 Release 跑 `install.sh`，确认下载、校验、安装。
8. `gh repo create EzraX21/lan-scan --public` + push `main`，设置 topics。
