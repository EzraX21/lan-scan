"""局域网 /24 网段的并发扫描调度。"""

from __future__ import annotations

import socket
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

from .config import normalize_subnet
from .prober import DeviceInfo, DeviceProber


class Prober(Protocol):
    """扫描器依赖的最小探测接口，便于测试时替换。"""

    def identify(self, ip: str, ios_only: bool = False) -> DeviceInfo | None: ...


class LanScanner:
    """多线程扫描 /24 网段并汇总识别结果。"""

    def __init__(
        self,
        subnet: str,
        protocol: str,
        host: str,
        port: int,
        timeout: float = 0.8,
        workers: int = 30,
        prober: Prober | None = None,
    ):
        protocol = protocol.strip().lower()
        if protocol not in {"socks5", "http", "none"}:
            raise ValueError(f"不支持的代理协议：{protocol!r}")
        if not 1 <= int(port) <= 65535:
            raise ValueError(f"代理端口需在 1~65535 之间：{port!r}")
        if timeout <= 0:
            raise ValueError("探测超时时间必须大于 0")
        if not 1 <= int(workers) <= 256:
            raise ValueError(f"线程数需在 1~256 之间：{workers!r}")

        self.subnet = normalize_subnet(subnet)
        self.protocol = protocol
        self.host = host
        self.port = int(port)
        self.timeout = float(timeout)
        self.workers = int(workers)
        self.prober: Prober = (
            prober if prober is not None else DeviceProber(protocol, host, self.port, self.timeout)
        )

    def check_proxy_health(self) -> tuple[bool, str]:
        """检查代理端口是否可连通；直连模式直接返回成功。"""
        if self.protocol == "none":
            return True, "当前为直连模式 (none)，无需代理通道"

        try:
            with socket.create_connection((self.host, self.port), timeout=1.5):
                return True, f"代理通道在线 ({self.protocol.upper()}://{self.host}:{self.port})"
        except OSError as exc:
            return False, f"代理通道不可达 ({self.host}:{self.port}): {exc}"

    def run(
        self,
        ios_only: bool = False,
        on_step: Callable[[], None] | None = None,
    ) -> list[DeviceInfo]:
        """并发扫描 ``x.x.x.1`` 到 ``x.x.x.254``，按 IP 升序返回识别结果。"""
        ips = [f"{self.subnet}.{index}" for index in range(1, 255)]

        def scan_one(ip: str) -> DeviceInfo | None:
            try:
                return self.prober.identify(ip, ios_only=ios_only)
            finally:
                if on_step is not None:
                    on_step()

        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            results = [item for item in executor.map(scan_one, ips) if item is not None]

        results.sort(key=lambda item: int(item["ip"].rsplit(".", 1)[-1]))
        return results


__all__ = ["LanScanner", "Prober"]
