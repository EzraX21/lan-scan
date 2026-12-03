# Design — reference-architecture

## Approach

采用参考项目的核心架构，但不复制它的发布脚本和单文件打包：

```
pyscan/
├── src/pyscan/
│   ├── __init__.py      # __version__
│   ├── __main__.py      # python -m pyscan -> _entry.main
│   ├── _entry.py        # console script -> cli.app
│   ├── cli.py
│   ├── config.py
│   ├── prober.py
│   └── scanner.py
├── tests/
├── .github/workflows/ci.yml
├── .pre-commit-config.yaml
├── CHANGELOG.md
├── LICENSE
├── README.md
├── pyproject.toml
└── uv.lock
```

入口拆成 `_entry.py` 与 `__main__.py`：

- `pyscan` console script → `pyscan._entry:main`
- `python -m pyscan` → `pyscan.__main__` → `_entry.main`
- `cli.py` 只负责 Typer app，不执行 `app()`，方便测试导入。

构建后端使用 `uv_build`（与参考项目一致）：

```toml
[build-system]
requires = ["uv_build>=0.13.10,<0.14.0"]
build-backend = "uv_build"

[tool.uv.build-backend]
module-root = "src"
module-name = "pyscan"
```

如果当前 uv 环境无法使用 `uv_build`，退回已验证的 hatchling，但保持同样的
`src/pyscan` 布局和 console script。

## Data and interfaces

- `pyscan.__init__.__version__ = "0.2.0"`，与 pyproject 的 `version` 保持一致。
- `pyscan.cli.app` — Typer 应用，命令 `config`、`health`、`scan`。
- `pyscan.config` — `DEFAULT_CONFIG`、`PROTOCOLS`、`STYLES`、
  `default_config_path()`、`load_config()`、`save_config()`、`normalize_subnet()`。
- `pyscan.prober.DeviceProber` — `identify(ip, ios_only=False)`。
- `pyscan.scanner.LanScanner` — `run(ios_only=False, on_step=None)`。
- 测试导入恢复为 `from pyscan import cli`、`from pyscan.prober import ...`。
- 配置路径、env 变量、JSON 格式和 CLI 参数保持 0.2.0 行为。

## README

参考 `gotify-client-cli` 的信息组织：

1. 标题、简短定位、Python/License 徽章、授权提示。
2. 演示（终端输出代码块）。
3. 功能列表。
4. 安装（`uv tool install .` / `pipx` / `uv sync` / `pip`）。
5. 配置（`config`、`health`）。
6. 常用命令。
7. `scan` 参数表。
8. 配置文件与 env 变量。
9. JSON 输出。
10. 安全与识别限制。
11. 项目结构。
12. 开发与测试。
13. 更新日志与 MIT 许可证。

## Verification

1. `uv lock` + `uv sync --extra dev`。
2. `uv run pytest -q`：54 个测试全绿。
3. `uv run ruff check .`、`uv run ruff format --check .`。
4. `uv run pyscan --version`、`uv run pyscan health --protocol none`。
5. `uv run pyscan scan -s 127.0.0 -t 0.05 -w 128 --protocol none -q -o <tmp>`。
6. `uv build`；在干净 venv 安装 wheel，验证 `pyscan --version` 与
   `python -m pyscan --version`。
7. 压缩包解压后从零 `uv sync --extra dev` 并跑测试。
