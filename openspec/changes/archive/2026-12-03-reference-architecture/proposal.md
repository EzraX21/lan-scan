# 参考 gotify-client-cli 完善包结构与 README

Change: `reference-architecture`

## Why

用户提供了 `gotify-client-cli` 作为参考。它展示了一个成熟 Python CLI 的工程做法：
`src/` 包、console script、`uv_build`、CI、CHANGELOG、pre-commit 和 MIT 许可证。

用户问“哪种更好更 Python”。对需要安装、发布和持续维护的命令行工具，`src/`
包 + console script 是更标准的做法；根目录平铺更适合一次性脚本。pyscan 已经有
配置、探测、扫描、测试和依赖锁，按包结构组织更利于后续扩展。

## What changes

- 恢复 `src/pyscan/` 包：`cli.py`、`config.py`、`prober.py`、`scanner.py`，
  新增 `__init__.py`、`__main__.py`、`_entry.py`。
- 提供 `pyscan` console script，同时支持 `python -m pyscan`。
- `pyproject.toml` 使用 `uv_build`，补充 MIT 许可证、classifiers、开发依赖；
  保留 Typer `>=0.19,<0.20` 和现有依赖。
- 参考参考项目的 README 结构重写文档：徽章、功能、安装、配置、命令、参数、
  安全/限制、结构、开发、更新日志、许可证。
- 新增 `LICENSE`（MIT）、`CHANGELOG.md`、`.github/workflows/ci.yml`、
  `.pre-commit-config.yaml`。
- 保留配置、探测、扫描和 CLI 行为；只调整布局、入口和工程配置。

## Impact

- Affected specs: `pyscan-cli`（新增能力规格可后续补）
- Affected code: 源码路径、导入、pyproject、README、测试导入
- Risk and rollback: 低。功能逻辑不变；回滚即恢复根目录平铺模块和
  `package = false` 的 pyproject。
- 取代此前的 `flat-modules` 决定；`flat-modules` 保留为历史记录。

## Open questions

- 无。许可证已确认使用 MIT，版权人写为 `pyscan contributors`。
