# Design — release-v0.3.0

## Approach

将当前 `Unreleased` 功能正式发布为 `0.3.0`：

1. 同步 `pyproject.toml`、`__init__.py`、`uv.lock` 的版本号。
2. 更新 `CHANGELOG.md` 发布日期和 CLI 版本断言。
3. 运行 pytest、ruff 和版本命令验证。
4. 提交版本变更，创建带注释标签 `v0.3.0`，推送 `main` 和标签。

## Verification

1. `python -m lan_scan --version` 输出 `lan-scan 0.3.0`。
2. pytest、ruff 和格式检查通过。
3. `git tag -v` / `git show v0.3.0` 确认标签指向版本提交。
