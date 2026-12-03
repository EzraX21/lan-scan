# 添加单文件发布与一键安装脚本

Change: `release-packaging`

## Why

参考项目 `gotify-client-cli` 通过 GitHub Release 提供各平台单文件程序和一行安装
命令，用户不需要装 Python。pyscan 目前只能从源码 `uv tool install` / `pip install`，
对不熟悉 Python 的用户门槛较高。补齐发布链路后，Linux / Windows / macOS 用户
可以直接下载或一行命令安装。

## What changes

- 新增 `packaging/launcher.py` 与 `pyscan.spec`，用 PyInstaller 构建单文件
  `pyscan` / `pyscan.exe`。
- 新增 `.github/workflows/release.yml`：推送 `v*` tag 时构建
  `linux-x64` / `windows-x64` / `macos-arm64` 三个产物，生成 SHA256 并上传 Release。
- 新增 `install.sh` 与 `install.ps1`：识别平台/架构、下载对应产物、校验 SHA256、
  安装到 `~/.local/bin` / `%LOCALAPPDATA%\pyscan`，并提示 PATH。
- `pyproject.toml` 增加 `packaging` extra（PyInstaller）；README 增加一键安装、
  手动下载、平台支持和校验说明；CHANGELOG 记录发布方式。

## Impact

- Affected specs: 无行为变化，不新增 capability spec。
- Affected code: `packaging/`、`pyscan.spec`、安装脚本、release workflow、README。
- Risk and rollback: 中低。PyInstaller 在三个平台构建，跨平台逻辑无法在本机全部
  验证；本机验证 Linux 单文件、shell 语法和 YAML。回滚即删除新增文件和 README
  安装段落。
- 仓库地址：安装脚本默认 `EzraX21/pyscan`，可用 `PYSCAN_REPO` 覆盖；release
  workflow 使用 `${{ github.repository }}`，不依赖固定仓库名。

## Open questions

- 无。若实际 GitHub 仓库不是 `EzraX21/pyscan`，只需改安装脚本里的 `REPO` 默认值。
