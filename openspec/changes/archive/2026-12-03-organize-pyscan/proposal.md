# 整理 pyscan 项目结构与工程配置

> 后续经历 `flat-modules` / `reference-architecture` 两次调整，最终为 `src/pyscan/` 包；本文保留当时的 src layout 记录。

Change: `organize-pyscan`

## Why

pyscan 目前只是四个平铺脚本：模块靠同级目录导入，只能 `python main.py` 运行；
压缩包带入了 18 MB 的 Windows 虚拟环境和没有任何提交的空 `.git`；
`pyproject.toml` 缺少构建后端与命令行入口，README 仅 14 行，
配置、扫描和探测逻辑没有测试保护。功能可用，但难以安装、测试和继续维护。

## What changes

- 迁移到 `src/pyscan/` 包结构，新增 `__init__.py`、`__main__.py` 和 `cli.py`。
- 提供 `pyscan` console script 与 `python -m pyscan`，版本号提升到 0.2.0。
- 配置模块平台化默认路径（XDG / APPDATA），支持 `PYSCAN_CONFIG`、`PYSCAN_*`，
  保留旧 `~/.lan-scanner.json` 和 `LAN_SCAN_*` 兼容；读写时做类型与范围校验，
  原子写入并设置 0600 权限。
- CLI 修复用 `or` 取值导致 `0` 被忽略的问题；新增 `--version`；扫描输出目录
  自动创建；网段输入统一校验。
- 扫描器支持注入 prober；结果收集改为 `executor.map`，回调放入 `finally`。
- 探测 socket 统一在 `finally` 中关闭，异常处理收窄到 `OSError`，补充启发式
  识别限制的说明。
- 新增 pytest 测试，覆盖配置、探测、扫描调度和 CLI。
- 补齐 hatchling 构建、`uv.lock`、扩展 `.gitignore`，重写中文 README。
- 清理 `.venv/`、空 `.git/` 和旧 `main.py` 入口。

## Impact

- Affected specs: `pyscan-cli`（新增能力规格）
- Affected code: `src/pyscan/`、`tests/`、`pyproject.toml`、`README.md`、
  `.gitignore`、`uv.lock`
- Risk and rollback: 低。CLI 参数与输出格式基本不变；`python main.py` 改为
  `pyscan` / `python -m pyscan`，README 提供迁移说明。回滚即恢复原四个脚本。

## Open questions

- 无。默认保留现有中文界面和启发式识别规则，不改变扫描范围与端口集合。
