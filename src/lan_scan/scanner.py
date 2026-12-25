"""局域网 /24 网段的并发扫描调度。"""

from __future__ import annotations

import socket
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from typing import Protocol

from .config import normalize_subnet
from .ports import ALL_PORTS, COMMON_PORTS, port_service
from .prober import DeviceInfo, DeviceProber

_IDENTIFY_PORTS = frozenset({62078, 445, 22, 5000, 80, 8080})


class Prober(Protocol):
    """扫描器依赖的最小探测接口，便于测试时替换。"""

    def identify(self, ip: str, ios_only: bool = False) -> DeviceInfo | None: ...

    def is_port_open(self, ip: str, port: int) -> bool: ...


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
        full_ports: bool = False,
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
        self.full_ports = bool(full_ports)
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

    def _ips(self) -> list[str]:
        return [f"{self.subnet}.{index}" for index in range(1, 255)]

    def _probe_port(self, ip: str, port: int) -> tuple[str, int] | None:
        try:
            if self.prober.is_port_open(ip, port):
                return ip, port
        except (OSError, ValueError):
            return None
        return None

    def _scan_port_pairs(self, pairs: Iterable[tuple[str, int]]) -> dict[str, list[int]]:
        """以有界队列并发探测 ``(ip, port)``，避免全端口任务一次性占满内存。"""
        found: dict[str, list[int]] = {}
        iterator = iter(pairs)
        max_pending = max(self.workers * 2, 1)
        pending: set[Future[tuple[str, int] | None]] = set()
        executor = ThreadPoolExecutor(max_workers=self.workers)

        def refill() -> None:
            while len(pending) < max_pending:
                try:
                    ip, port = next(iterator)
                except StopIteration:
                    return
                pending.add(executor.submit(self._probe_port, ip, port))

        try:
            refill()
            while pending:
                done, pending = wait(pending, return_when=FIRST_COMPLETED)
                for future in done:
                    item = future.result()
                    if item is not None:
                        found.setdefault(item[0], []).append(item[1])
                refill()
        finally:
            for future in pending:
                future.cancel()
            executor.shutdown(wait=True, cancel_futures=True)
        return found

    @staticmethod
    def _priority_pairs(ips: list[str]) -> Iterator[tuple[str, int]]:
        for port in COMMON_PORTS:
            for ip in ips:
                yield ip, port

    @staticmethod
    def _remaining_pairs(ips: list[str]) -> Iterator[tuple[str, int]]:
        common = frozenset(COMMON_PORTS)
        for port in ALL_PORTS:
            if port in common:
                continue
            for ip in ips:
                yield ip, port

    @staticmethod
    def _sort_key(item: DeviceInfo) -> int:
        return int(str(item["ip"]).rsplit(".", 1)[-1])

    def _unknown_device(self, ip: str, ports: list[int]) -> DeviceInfo:
        port_set = set(ports)
        preferred = next((port for port in COMMON_PORTS if port in port_set), ports[0])
        service = port_service(preferred)
        evidence = f"TCP/{preferred}" if service == "TCP" else f"TCP/{preferred} {service}"
        if len(ports) > 1:
            evidence += f" (+{len(ports) - 1})"
        return {
            "ip": ip,
            "type": "unknown",
            "os": "未识别服务",
            "evidence": evidence,
        }

    def _run_full_ports(
        self,
        on_step: Callable[[], None] | None = None,
    ) -> list[DeviceInfo]:
        ips = self._ips()
        priority_open = self._scan_port_pairs(self._priority_pairs(ips))
        if not priority_open:
            return []

        discovered = sorted(priority_open, key=lambda ip: int(ip.rsplit(".", 1)[-1]))
        remaining_open = self._scan_port_pairs(self._remaining_pairs(discovered))

        open_by_ip: dict[str, list[int]] = {}
        for ip in discovered:
            ports = set(priority_open.get(ip, []))
            ports.update(remaining_open.get(ip, []))
            open_by_ip[ip] = sorted(ports)

        def build_device(ip: str) -> DeviceInfo:
            ports = open_by_ip[ip]
            info: DeviceInfo | None = None
            if not _IDENTIFY_PORTS.isdisjoint(ports):
                try:
                    info = self.prober.identify(ip)
                except OSError:
                    info = None
            if info is None:
                info = self._unknown_device(ip, ports)
            else:
                info = dict(info)
            info["open_ports"] = [{"port": port, "service": port_service(port)} for port in ports]
            if on_step is not None:
                on_step()
            return info

        with ThreadPoolExecutor(max_workers=min(self.workers, len(discovered))) as executor:
            results = list(executor.map(build_device, discovered))
        results.sort(key=self._sort_key)
        return results

    def _run_identify(
        self,
        ios_only: bool,
        on_step: Callable[[], None] | None,
    ) -> list[DeviceInfo]:
        ips = self._ips()

        def scan_one(ip: str) -> DeviceInfo | None:
            try:
                return self.prober.identify(ip, ios_only=ios_only)
            finally:
                if on_step is not None:
                    on_step()

        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            results = [item for item in executor.map(scan_one, ips) if item is not None]

        results.sort(key=self._sort_key)
        return results

    def run(
        self,
        ios_only: bool = False,
        on_step: Callable[[], None] | None = None,
    ) -> list[DeviceInfo]:
        """并发扫描 ``x.x.x.1`` 到 ``x.x.x.254``，按 IP 升序返回识别结果。

        默认只执行协议识别；``full_ports=True`` 时先扫描常见端口，再为已发现
        主机补齐其余端口。
        """
        if self.full_ports:
            if ios_only:
                raise ValueError("--full-ports 与 --ios-only 不能同时使用")
            return self._run_full_ports(on_step=on_step)
        return self._run_identify(ios_only, on_step)


__all__ = ["LanScanner", "Prober"]
