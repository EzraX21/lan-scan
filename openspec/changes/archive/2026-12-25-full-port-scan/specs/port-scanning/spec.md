# Port Scanning

## ADDED Requirements

### Requirement: Prioritized full TCP port scanning

系统 SHALL 在用户启用 `--full-ports` 时，对 `/24` 网段先扫描常见高价值 TCP 端口，再对命中常见端口的主机扫描 `1~65535` 的剩余端口。

#### Scenario: Common ports are scanned first

- **WHEN** 用户运行 `lan-scan scan --full-ports`
- **THEN** 扫描器 SHALL 在补全其他端口之前完成所有目标地址的常见端口阶段
- **AND** 常见端口列表 SHALL 至少包含 `22`、`80`、`443`、`2375`、`2376`、`3000`、`8006`、`8080`、`9000`、`9090`、`9443` 和 `10000`

#### Scenario: Discovered hosts receive a full port scan

- **WHEN** 某主机在常见端口阶段至少有一个 TCP 端口开放
- **THEN** 扫描器 SHALL 探测该主机 `1~65535` 中尚未扫描的全部端口
- **AND** 结果中的 `open_ports` SHALL 按端口号升序排列并带有服务标签

### Requirement: Default scan compatibility

系统 SHALL 在未启用 `--full-ports` 时保持原有快速协议扫描行为，不额外执行全端口扫描。

#### Scenario: Default scan remains fast

- **WHEN** 用户未传入 `--full-ports`
- **THEN** 扫描器 SHALL 只执行原有设备协议识别流程
- **AND** JSON 结果 SHALL 不强制新增 `open_ports` 字段

### Requirement: Conflicting flags are rejected

系统 SHALL 拒绝同时启用 `--full-ports` 与 `--ios-only`。

#### Scenario: Incompatible options

- **WHEN** 用户同时传入 `--full-ports` 和 `--ios-only`
- **THEN** CLI SHALL 返回非零退出码并说明两个选项不能同时使用
