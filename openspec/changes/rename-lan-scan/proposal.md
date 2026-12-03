# 重命名为 lan-scan 并创建 GitHub 仓库

Change: `rename-lan-scan`

## Why

`pyscan` 太泛，仓库、发行包和命令都没有直接表达“扫描局域网设备”的用途。
统一改名为 `lan-scan`：

- GitHub 仓库、发行包、命令都使用同一个名字；
- Python 包使用合法的 `lan_scan`；
- 与已有的 `LAN_SCAN_*` 环境变量、旧 `~/.lan-scanner.json` 配置自然衔接；
- 比 `pyscan-cli` 更短、更描述性，也比 `lan-device-scanner` 更好输入。

同时把仓库首次发布到 GitHub（`EzraX21/lan-scan`，public），让安装脚本中的
默认仓库地址真实可用。

## What changes

- 包目录 `src/pyscan/` → `src/lan_scan/`；导入、测试、PyInstaller launcher 同步。
- 命令 `pyscan` → `lan-scan`；`python -m pyscan` → `python -m lan_scan`。
- 发行包名 `pyscan` → `lan-scan`；版本保持 0.2.0（首次发布前重命名，不单独升版本）。
- 环境变量 `PYSCAN_*` → `LAN_SCAN_*`；`PYSCAN_CONFIG` → `LAN_SCAN_CONFIG`。
- 配置目录 `~/.config/pyscan/` → `~/.config/lan-scan/`；旧
  `~/.lan-scanner.json` 继续兼容读取。
- 安装脚本、PyInstaller spec、Release 产物、CI、README、CHANGELOG、LICENSE
  全部使用 `lan-scan` / `lan-scan-*`。
- 创建 GitHub 仓库 `EzraX21/lan-scan`，设置 remote 并推送 `main`。

## Impact

- Affected specs: 无行为变化，仅命名与发行元数据。
- Affected code: 包路径、导入、pyproject、脚本、文档、测试导入。
- Risk and rollback: 中低。纯重命名，逻辑不变；重新跑测试、wheel、单文件和
  安装脚本即可验证。回滚即反向改名并删除 GitHub 仓库。
- 旧 `pyscan` 命名不作为兼容别名保留：项目尚未发布，没有外部用户。

## Open questions

- 无。已确认 `EzraX21/lan-scan` 当前不存在，可直接创建。
