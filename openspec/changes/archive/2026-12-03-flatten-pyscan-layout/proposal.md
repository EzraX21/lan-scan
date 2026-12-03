# 去掉 src layout，改为根目录 pyscan 包

> 后续变更最终回到 `src/pyscan/` 包；本文保留当时的根目录 `pyscan/` 包记录。

Change: `flatten-pyscan-layout`

## Why

pyscan 是单命令 CLI 工具，不是供多个项目复用的库。`src/` layout 会多出一层
目录，让路径、文档和排查都变复杂，但对这个规模的项目没有实际收益。用户明确
反馈不需要 `src`。

## What changes

- 把 `src/pyscan/` 移到仓库根目录的 `pyscan/`。
- `pyproject.toml` 的 wheel 包路径改为 `packages = ["pyscan"]`；pytest 的
  `pythonpath` 从 `src` 改为 `.`。
- 同步更新 README、`openspec/project.md` 和目录说明。
- 不改变模块接口、CLI 行为、测试逻辑和配置格式。

## Impact

- Affected specs: 无行为变化，不新增 capability spec。
- Affected code: 文件路径与构建配置；`import pyscan.*` 保持不变。
- Risk and rollback: 低。保留根目录包结构而不是把模块散落回根目录，因此
  `pyscan` 入口、`python -m pyscan`、editable install 和测试仍然成立。
  回滚即把 `pyscan/` 移回 `src/` 并还原两处配置。

## Open questions

- 无。
