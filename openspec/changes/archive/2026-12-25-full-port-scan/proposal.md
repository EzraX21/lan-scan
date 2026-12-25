# 增加全端口扫描

Change: `full-port-scan`

## Why

现有扫描只探测 6 个固定端口，无法发现 Docker 管理接口、常见自托管 Web 面板、数据库和自定义服务。用户需要在不破坏默认快速扫描体验的前提下，对局域网设备执行全端口 TCP 扫描，并优先看到 SSH、Docker 应用和网页面板等常见端口。

## What changes

- `scan` 新增 `--full-ports` 可选开关；默认行为保持不变。
- 全端口模式先扫描所有 `/24` 主机的常见高价值 TCP 端口，再对至少命中一个常见端口的主机扫描 `1~65535` 中剩余端口。
- 常见端口覆盖 SSH、SMB、Apple 服务、Docker API、常见容器应用、自托管 Web 面板、数据库和远程管理端口。
- 全端口模式输出开放端口及服务标签；无法完成协议分类但存在开放端口的主机标记为 `unknown`。
- JSON 结果新增 `open_ports` 字段，格式为 `{"port": 端口号, "service": "服务名"}` 列表。
- 更新 CLI 帮助、README、项目约束、测试和变更日志。
- `--full-ports` 与 `--ios-only` 互斥，避免语义冲突。

## Impact

- Affected specs: `port-scanning`（新增）。
- Affected code: `src/lan_scan/ports.py`、`prober.py`、`scanner.py`、`cli.py`、`README.md`、`openspec/project.md`、测试。
- 行为兼容：默认扫描仍只做原有协议探测，JSON 结构不变。
- 性能与风险：全端口扫描连接数明显增加；只在主机命中常见端口后扩展扫描，仍可能耗时较长，文档会明确提示并发、超时和授权要求。

## Open questions

- 无。采用“常见端口优先 + 对已发现主机补全全端口”的折中策略，避免对 254 个无响应地址逐一发起 65535 次连接。
