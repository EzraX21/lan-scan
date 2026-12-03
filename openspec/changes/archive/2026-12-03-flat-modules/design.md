# Design — flat-modules

## Approach

采用根目录平铺模块，`pyproject.toml` 只保留项目元数据、依赖和工具配置，
不再作为可安装包：

```
.
├── main.py
├── config.py
├── prober.py
├── scanner.py
├── pyproject.toml
├── uv.lock
├── README.md
└── tests/
```

保留四个模块而不是合并成单文件：`config` / `prober` / `scanner` 的边界已经清晰，
测试也可以分别覆盖。删除 `pyscan` console script 和 wheel 构建，运行方式回到
`python main.py`。

## Data and interfaces

- `main.py` — Typer `app`，直接运行 `python main.py <command>`；`__version__ = "0.2.0"`。
- `config.py` / `prober.py` / `scanner.py` — 与上一版逻辑相同，只改导入方式。
- `pyproject.toml`：
  - 删除 `[build-system]`、`[project.scripts]`、`[tool.hatch.build.*]`；
  - 增加 `[tool.uv] package = false`；
  - pytest 保持 `pythonpath = ["."]`。
- 测试导入：`import main as cli`、`import config`、`from prober import DeviceProber`、
  `from scanner import LanScanner`。

## Verification

1. `uv lock` / `uv sync --extra dev` 正常工作，项目本身不作为包安装。
2. `uv run pytest -q` 仍为 54 个测试全绿。
3. `uv run ruff check .` 与 `uv run ruff format --check .` 通过。
4. `uv run python main.py --version`、`--help`、`health --protocol none` 正常。
5. `uv run python main.py scan -s 127.0.0 -t 0.05 -w 128 --protocol none -q -o <tmp>`
   输出合法 JSON。
6. 重新生成便携压缩包，确认压缩包内是根目录平铺结构。
