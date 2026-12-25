# 发布 v0.3.0

Change: `release-v0.3.0`

## Why

全端口扫描功能已经合入 `main`，需要发布为新的次版本 `0.3.0`，并通过 `v0.3.0` 标签触发 GitHub Release 构建。

## What changes

- `pyproject.toml`、`src/lan_scan/__init__.py` 和 `uv.lock` 的版本更新为 `0.3.0`。
- `CHANGELOG.md` 将 `Unreleased` 归档为 `[0.3.0] - 2026-12-25`。
- CLI 版本测试和安装示例更新为 `0.3.0`。
- 创建带注释标签 `v0.3.0` 并推送到 GitHub。

## Impact

- Affected specs: 无行为变化，仅版本与发行元数据。
- Affected code: 版本号、锁文件、测试、文档。
- Release: 推送 `v0.3.0` 后由 `.github/workflows/release.yml` 构建三平台产物。
