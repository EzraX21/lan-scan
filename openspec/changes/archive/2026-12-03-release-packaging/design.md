# Design — release-packaging

## Approach

沿用参考项目的发布模型：

- GitHub Release 存放单文件可执行程序，不发布到 PyPI。
- 打 `v*` tag 触发构建；产物带 `.sha256`。
- 安装脚本负责平台识别、下载、校验、安装和 PATH 提示。
- 源码安装仍然保留，作为不支持的平台（Linux arm64、macOS Intel）和开发者的退路。

## Data and interfaces

```
pyscan.spec                    # PyInstaller 单文件配置
packaging/launcher.py          # PyInstaller 入口，调用 pyscan._entry.main
install.sh                     # Linux / macOS 一键安装
install.ps1                    # Windows 一键安装
.github/workflows/release.yml  # tag -> 三平台产物 -> Release
```

产物命名：

| 平台 | 文件 | 解压后 |
| :--- | :--- | :--- |
| Linux x86_64 | `pyscan-linux-x64.tar.gz` | `pyscan` |
| Windows x86_64 | `pyscan-windows-x64.zip` | `pyscan.exe` |
| macOS Apple Silicon | `pyscan-macos-arm64.tar.gz` | `pyscan` |

安装脚本参数：

- `install.sh --version v0.2.0 --dir ~/bin`，env `PYSCAN_VERSION` /
  `PYSCAN_INSTALL_DIR` / `PYSCAN_REPO`。
- `install.ps1 -Version v0.2.0 -InstallDir ... -Repo ...`。

GitHub 仓库默认 `EzraX21/pyscan`；release workflow 使用 `${{ github.repository }}`。

## Verification

1. `uv sync --all-extras`（或 `--extra packaging`）安装 PyInstaller。
2. 本机构建单文件：`uv run pyinstaller --onefile --clean --noconfirm --name pyscan packaging/launcher.py`，
   运行 `dist/pyscan --version` 与 `dist/pyscan health --protocol none`。
3. `bash -n install.sh`、`sh install.sh --help`；`pre-commit validate-config`。
4. 用 Python `yaml.safe_load` 校验 `.github/workflows/*.yml`。
5. 重新 `uv build`，确认 wheel 仍包含包、LICENSE、console script。
6. README 的源码安装、`uv tool install`、`pip install` 命令保持可用。
