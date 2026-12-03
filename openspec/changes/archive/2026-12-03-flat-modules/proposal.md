# 改为根目录平铺模块，不再打包安装

Change: `flat-modules`

## Why

用户明确希望采用平铺式布局。pyscan 是一个单入口的小型 CLI 工具，不需要包目录、
editable install 或 wheel 构建；`pyscan/` 包和 `pyscan` 命令反而增加了层级和概念。

## What changes

- `pyscan/cli.py` → 根目录 `main.py`；`config.py`、`prober.py`、`scanner.py`
  移到根目录；删除 `pyscan/__init__.py`、`pyscan/__main__.py` 和包目录。
- 模块导入改为平铺导入：`from config import ...`、`from prober import ...`、
  `from scanner import ...`。
- `pyproject.toml` 去掉 build-system、hatch 配置和 `pyscan` console script；
  加 `[tool.uv] package = false`，只作为依赖清单。
- 测试改为导入 `main` / `config` / `prober` / `scanner`；pytest `pythonpath = ["."]`。
- README 命令改回 `python main.py` / `uv run python main.py`，删除安装 wheel 相关内容。

## Impact

- Affected specs: 无行为变化，不新增 capability spec。
- Affected code: 文件路径、导入语句、pyproject、README、测试。
- Risk and rollback: 低。只改变文件位置与运行方式，配置、探测、扫描和 CLI
  参数逻辑不变。回滚即恢复 `pyscan/` 包并还原 pyproject 的构建配置。

## Open questions

- 无。保留 `main` / `config` / `prober` / `scanner` 四个模块，不合并成单文件。
