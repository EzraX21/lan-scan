"""通过真实协议握手推断设备类型。

探测顺序与端口：

===========  ==========================  ==============================
端口          协议                        推断结果
===========  ==========================  ==============================
62078        lockdownd (iOS)             iPhone / iPad
445          SMB                         Windows 电脑
22           SSH                         Mac / Linux 电脑
5000/80/8080 HTTP / AirPlay              路由器、Web 设备或 Apple 设备
===========  ==========================  ==============================

识别结果是启发式的：设备关闭了对应服务、代理不允许目标端口、或服务被
防火墙拦截时，都可能无法识别。探测只发送最小的协议握手，不进行登录或漏洞利用。
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from typing import Any

import socks

DeviceInfo = dict[str, Any]

_PROTOCOL_MAP = {
    "socks5": socks.SOCKS5,
    "http": socks.HTTP,
    "none": None,
}


class DeviceProber:
    """通过 SOCKS5 / HTTP 代理或直连，向目标设备发送协议探测包。"""

    def __init__(self, protocol: str, host: str, port: int, timeout: float = 0.8):
        protocol = protocol.strip().lower()
        if protocol not in _PROTOCOL_MAP:
            raise ValueError(f"不支持的代理协议：{protocol!r}")
        if timeout <= 0:
            raise ValueError("探测超时时间必须大于 0")

        self.protocol = protocol
        self.proxy_type = _PROTOCOL_MAP[protocol]
        self.proxy_host = host
        self.proxy_port = port
        self.timeout = timeout

    def _create_socket(self) -> socks.socksocket:
        sock = socks.socksocket()
        if self.proxy_type is not None:
            sock.set_proxy(self.proxy_type, self.proxy_host, self.proxy_port)
        sock.settimeout(self.timeout)
        return sock

    @contextlib.contextmanager
    def _connection(self, ip: str, port: int) -> Iterator[socks.socksocket]:
        """建立连接并保证无论探测成功与否都关闭 socket。"""
        sock = self._create_socket()
        try:
            sock.connect((ip, port))
            yield sock
        finally:
            with contextlib.suppress(OSError):
                sock.close()

    def is_port_open(self, ip: str, port: int) -> bool:
        """通过当前通道探测 TCP 端口是否可连接。"""
        if not 1 <= int(port) <= 65535:
            raise ValueError(f"目标端口需在 1~65535 之间：{port!r}")
        try:
            with self._connection(ip, int(port)):
                return True
        except OSError:
            return False

    def check_ios(self, ip: str) -> bool:
        """探测 iOS 专属同步端口 62078 (lockdownd)。"""
        try:
            with self._connection(ip, 62078) as sock:
                sock.sendall(b"\x00\x00\x00\x04test")
                return bool(sock.recv(64))
        except OSError:
            return False

    def check_windows(self, ip: str) -> bool:
        """探测 Windows SMB (445) 协议握手响应。"""
        smb_negotiate = (
            b"\x00\x00\x00\x2f\xff\x53\x4d\x42\x72\x00\x00\x00\x00\x18\x53\xc8"
            b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xff\xff\xff\xfe"
            b"\x00\x00\x00\x00\x00\x0c\x00\x02\x4e\x54\x20\x4c\x4d\x20\x30\x2e"
            b"\x31\x32\x00"
        )
        try:
            with self._connection(ip, 445) as sock:
                sock.sendall(smb_negotiate)
                return b"SMB" in sock.recv(64)
        except OSError:
            return False

    def check_ssh(self, ip: str) -> str | None:
        """探测 SSH (22) 的 Banner，返回截断后的版本字符串。"""
        try:
            with self._connection(ip, 22) as sock:
                banner = sock.recv(64).decode("utf-8", errors="ignore").strip()
        except OSError:
            return None
        return banner[:24] if banner.startswith("SSH-") else None

    def check_http(self, ip: str, port: int) -> str | None:
        """探测 HTTP 服务响应头，返回 Server 字段或 ``HTTP/<port>``。"""
        request = (
            f"HEAD / HTTP/1.0\r\nHost: {ip}\r\nUser-Agent: lan-scan\r\nConnection: close\r\n\r\n"
        )
        try:
            with self._connection(ip, port) as sock:
                sock.sendall(request.encode("ascii"))
                response = sock.recv(1024).decode("utf-8", errors="ignore")
        except OSError:
            return None

        if "HTTP/" not in response:
            return None
        for line in response.splitlines():
            if line.lower().startswith("server:"):
                return line.split(":", 1)[1].strip()
        return f"HTTP/{port}"

    def identify(self, ip: str, ios_only: bool = False) -> DeviceInfo | None:
        """综合判断单个 IP 的设备类型；未识别时返回 ``None``。"""
        if self.check_ios(ip):
            return {
                "ip": ip,
                "type": "phone",
                "os": "iOS (iPhone/iPad)",
                "evidence": "TCP/62078 lockdownd",
            }

        if ios_only:
            return None

        if self.check_windows(ip):
            return {
                "ip": ip,
                "type": "pc",
                "os": "Windows",
                "evidence": "TCP/445 SMB",
            }

        ssh = self.check_ssh(ip)
        if ssh:
            return {
                "ip": ip,
                "type": "pc",
                "os": "Mac / Linux",
                "evidence": f"TCP/22 ({ssh})",
            }

        web = self.check_http(ip, 5000) or self.check_http(ip, 80) or self.check_http(ip, 8080)
        if web:
            if any(keyword in web.lower() for keyword in ("airplay", "airtunes")):
                return {
                    "ip": ip,
                    "type": "phone",
                    "os": "iOS / Apple",
                    "evidence": f"AirPlay ({web})",
                }
            return {
                "ip": ip,
                "type": "router",
                "os": "路由器 / Web设备",
                "evidence": web,
            }

        return None


__all__ = ["DeviceInfo", "DeviceProber"]
