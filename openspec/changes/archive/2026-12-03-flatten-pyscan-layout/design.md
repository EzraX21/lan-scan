# Design — flatten-pyscan-layout

> 后续变更最终回到 `src/pyscan/` 包；本文保留当时的根目录 `pyscan/` 包记录。

## Approach

把包放到仓库根目录：`pyscan/`。这是单 CLI 项目最常见的布局，安装、`python -m pyscan`
和测试导入都不会受影响。

没有选择“把模块散落回根目录 + main.py”的原因：

- `[project.scripts]` 指向 `pyscan.cli:app`，需要一个稳定的包名。
- 测试和外部脚本使用 `from pyscan.prober import DeviceProber`，保留包名更稳。
- 根目录只多一个 `pyscan/` 目录，不会比 `src/pyscan/` 更乱。

## Data and interfaces

```
pyscan/
├── pyproject.toml
├── README.md
├── uv.lock
├── pyscan/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── config.py
│   ├── prober.py
│   └── scanner.py
└── tests/
    └── test_*.py
```

配置变更：

- `[tool.hatch.build.targets.wheel] packages = ["pyscan"]`
- `[tool.pytest.ini_options] pythonpath = ["."]`
- 其余依赖、入口点、ruff 配置不变。

## Verification

1. `uv sync --extra dev` 重新安装 editable 包。
2. `uv run pytest -q` 仍为 54 个测试全绿。
3. `uv run ruff check .` 与 `uv run ruff format --check .` 通过。
4. `uv run pyscan --version`、`uv run pyscan health --protocol none` 正常。
5. `uv run pyscan scan -s 127.0.0 -t 0.05 -w 128 --protocol none -q -o <tmp>` 输出合法 JSON。
6. `uv build` 的 wheel 中包含根目录 `pyscan/` 包和 `pyscan = pyscan.cli:app` 入口。
