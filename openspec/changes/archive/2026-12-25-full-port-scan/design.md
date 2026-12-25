# Design — full-port-scan

## Approach

将端口知识从协议探测逻辑中拆到 `ports.py`，由扫描器分两阶段调度：

1. **常见端口阶段**：对 `/24` 的 254 个地址扫描 `COMMON_PORTS`。这些端口包含原有协议端口、SSH 备用端口、Docker API、常见容器应用、网页面板、数据库和远程管理端口。
2. **补全阶段**：仅对第一阶段至少命中一个开放端口的主机，扫描 `1~65535` 中未包含在 `COMMON_PORTS` 的端口。

这样既能优先发现高价值服务，也避免对没有常见服务响应的 254 个地址逐个发起 65535 次连接。扫描任务采用有界提交（最多约 `2 * workers` 个未完成任务），避免一次性创建上千万个 Future。

## Data and interfaces

- `ports.py`
  - `COMMON_PORTS: tuple[int, ...]`：按优先级排列且去重的常见 TCP 端口。
  - `ALL_PORTS: tuple[int, ...]`：`1..65535`。
  - `port_service(port: int) -> str`：返回常见端口服务标签，未知端口返回 `TCP`。
- `DeviceProber.is_port_open(ip: str, port: int) -> bool`：通过现有直连/代理 socket 完成 TCP 连接探测，异常视为关闭。
- `LanScanner(..., full_ports: bool = False)`：
  - `False`：完全保持现有 `identify` 扫描流程。
  - `True`：执行两阶段端口扫描，再对命中常见协议端口的主机调用 `identify`；无协议分类但存在开放端口时返回 `type="unknown"`。
- 全端口结果在原有字段基础上附加：
  ```json
  "open_ports": [
    {"port": 22, "service": "SSH"},
    {"port": 8080, "service": "HTTP / Web 面板"}
  ]
  ```
- CLI：`lan-scan scan --full-ports`。与 `--ios-only` 同时使用时返回参数错误。

## Verification

1. 单元测试覆盖端口优先级、去重、服务标签、端口连接探测和全端口调度顺序。
2. CLI 测试覆盖 `--full-ports` 参数传递、互斥校验和开放端口输出。
3. `python -m uv run pytest -q`、ruff 检查与格式检查全部通过。
4. 用本地临时 TCP 监听端口做直连端口探测冒烟测试，确认开放/关闭端口判断正确。
