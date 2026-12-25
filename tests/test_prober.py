from __future__ import annotations

import pytest

from lan_scan.prober import DeviceProber


class FakeSocket:
    def __init__(
        self,
        chunks: tuple[bytes, ...] = (),
        error: OSError | None = None,
        connect_error: OSError | None = None,
    ):
        self.chunks = list(chunks)
        self.error = error
        self.connect_error = connect_error
        self.sent = b""
        self.closed = False
        self.connected_to: tuple[str, int] | None = None

    def connect(self, address: tuple[str, int]) -> None:
        if self.connect_error is not None:
            raise self.connect_error
        self.connected_to = address

    def sendall(self, data: bytes) -> None:
        self.sent += data

    def recv(self, size: int) -> bytes:
        if self.error is not None:
            raise self.error
        return self.chunks.pop(0) if self.chunks else b""

    def close(self) -> None:
        self.closed = True


def make_prober(monkeypatch: pytest.MonkeyPatch, sock: FakeSocket) -> DeviceProber:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    monkeypatch.setattr(prober, "_create_socket", lambda: sock)
    return prober


def test_is_port_open_reports_connection_success_and_closes_socket(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sock = FakeSocket()
    prober = make_prober(monkeypatch, sock)

    assert prober.is_port_open("10.0.0.1", 2375) is True
    assert sock.connected_to == ("10.0.0.1", 2375)
    assert sock.closed is True


def test_is_port_open_returns_false_when_connection_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sock = FakeSocket(connect_error=OSError("connection refused"))
    prober = make_prober(monkeypatch, sock)

    assert prober.is_port_open("10.0.0.1", 8080) is False
    assert sock.closed is True


def test_is_port_open_rejects_invalid_port() -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    with pytest.raises(ValueError):
        prober.is_port_open("10.0.0.1", 0)


def test_check_ios_detects_response_and_closes_socket(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sock = FakeSocket((b"\x00\x00\x00\x04test",))
    prober = make_prober(monkeypatch, sock)

    assert prober.check_ios("10.0.0.1") is True
    assert sock.sent == b"\x00\x00\x00\x04test"
    assert sock.closed is True
    assert sock.connected_to == ("10.0.0.1", 62078)


def test_check_ios_returns_false_for_empty_or_failed_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    empty = FakeSocket()
    assert make_prober(monkeypatch, empty).check_ios("10.0.0.1") is False
    assert empty.closed is True

    failed = FakeSocket(error=OSError("connection refused"))
    assert make_prober(monkeypatch, failed).check_ios("10.0.0.1") is False
    assert failed.closed is True


def test_check_windows_sends_smb_negotiate(monkeypatch: pytest.MonkeyPatch) -> None:
    sock = FakeSocket((b"\x00\x00\x00\x2f\xffSMBr",))
    prober = make_prober(monkeypatch, sock)

    assert prober.check_windows("10.0.0.2") is True
    assert sock.sent.startswith(b"\x00\x00\x00\x2f\xffSMB")
    assert sock.connected_to == ("10.0.0.2", 445)


def test_check_windows_rejects_non_smb_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sock = FakeSocket((b"HTTP/1.0 400 Bad Request\r\n\r\n",))
    assert make_prober(monkeypatch, sock).check_windows("10.0.0.2") is False


def test_check_ssh_returns_truncated_banner(monkeypatch: pytest.MonkeyPatch) -> None:
    sock = FakeSocket((b"SSH-2.0-OpenSSH_9.6\r\n",))
    prober = make_prober(monkeypatch, sock)

    banner = prober.check_ssh("10.0.0.3")
    assert banner is not None
    assert banner.startswith("SSH-2.0-OpenSSH")
    assert len(banner) <= 24


def test_check_ssh_returns_none_for_other_banner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sock = FakeSocket((b"NOT-SSH\r\n",))
    assert make_prober(monkeypatch, sock).check_ssh("10.0.0.3") is None


def test_check_http_returns_server_header(monkeypatch: pytest.MonkeyPatch) -> None:
    sock = FakeSocket((b"HTTP/1.0 200 OK\r\nServer: nginx/1.18.0\r\n\r\n",))
    prober = make_prober(monkeypatch, sock)

    assert prober.check_http("10.0.0.4", 80) == "nginx/1.18.0"
    assert b"HEAD / HTTP/1.0" in sock.sent


def test_check_http_falls_back_to_port_label(monkeypatch: pytest.MonkeyPatch) -> None:
    sock = FakeSocket((b"HTTP/1.0 200 OK\r\n\r\n",))
    assert make_prober(monkeypatch, sock).check_http("10.0.0.4", 8080) == "HTTP/8080"


def test_check_http_returns_none_for_non_http_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sock = FakeSocket((b"SSH-2.0-OpenSSH\r\n",))
    assert make_prober(monkeypatch, sock).check_http("10.0.0.4", 80) is None


def test_identify_prefers_ios(monkeypatch: pytest.MonkeyPatch) -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    calls: list[str] = []
    monkeypatch.setattr(prober, "check_ios", lambda ip: calls.append("ios") or True)
    monkeypatch.setattr(prober, "check_windows", lambda ip: calls.append("windows") or True)

    info = prober.identify("10.0.0.5")
    assert info is not None
    assert info["type"] == "phone"
    assert "62078" in info["evidence"]
    assert calls == ["ios"]


def test_identify_ios_only_skips_other_probes(monkeypatch: pytest.MonkeyPatch) -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    calls: list[str] = []
    monkeypatch.setattr(prober, "check_ios", lambda ip: calls.append("ios") or False)
    monkeypatch.setattr(prober, "check_windows", lambda ip: calls.append("windows") or True)

    assert prober.identify("10.0.0.5", ios_only=True) is None
    assert calls == ["ios"]


def test_identify_detects_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    monkeypatch.setattr(prober, "check_ios", lambda ip: False)
    monkeypatch.setattr(prober, "check_windows", lambda ip: True)
    monkeypatch.setattr(prober, "check_ssh", lambda ip: pytest.fail("不应继续探测 SSH"))

    info = prober.identify("10.0.0.6")
    assert info == {
        "ip": "10.0.0.6",
        "type": "pc",
        "os": "Windows",
        "evidence": "TCP/445 SMB",
    }


def test_identify_detects_ssh_host(monkeypatch: pytest.MonkeyPatch) -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    monkeypatch.setattr(prober, "check_ios", lambda ip: False)
    monkeypatch.setattr(prober, "check_windows", lambda ip: False)
    monkeypatch.setattr(prober, "check_ssh", lambda ip: "SSH-2.0-OpenSSH_9.6")

    info = prober.identify("10.0.0.7")
    assert info is not None
    assert info["os"] == "Mac / Linux"
    assert "SSH-2.0" in info["evidence"]


def test_identify_detects_airplay_device(monkeypatch: pytest.MonkeyPatch) -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    monkeypatch.setattr(prober, "check_ios", lambda ip: False)
    monkeypatch.setattr(prober, "check_windows", lambda ip: False)
    monkeypatch.setattr(prober, "check_ssh", lambda ip: None)
    monkeypatch.setattr(
        prober,
        "check_http",
        lambda ip, port: "AirTunes/220.68" if port == 5000 else None,
    )

    info = prober.identify("10.0.0.8")
    assert info is not None
    assert info["type"] == "phone"
    assert info["os"] == "iOS / Apple"


def test_identify_detects_web_device(monkeypatch: pytest.MonkeyPatch) -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    monkeypatch.setattr(prober, "check_ios", lambda ip: False)
    monkeypatch.setattr(prober, "check_windows", lambda ip: False)
    monkeypatch.setattr(prober, "check_ssh", lambda ip: None)
    monkeypatch.setattr(prober, "check_http", lambda ip, port: "nginx" if port == 80 else None)

    info = prober.identify("10.0.0.9")
    assert info is not None
    assert info["type"] == "router"
    assert info["evidence"] == "nginx"


def test_identify_returns_none_when_nothing_matches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prober = DeviceProber("none", "127.0.0.1", 1080)
    monkeypatch.setattr(prober, "check_ios", lambda ip: False)
    monkeypatch.setattr(prober, "check_windows", lambda ip: False)
    monkeypatch.setattr(prober, "check_ssh", lambda ip: None)
    monkeypatch.setattr(prober, "check_http", lambda ip, port: None)

    assert prober.identify("10.0.0.10") is None


def test_invalid_protocol_or_timeout_is_rejected() -> None:
    with pytest.raises(ValueError):
        DeviceProber("ftp", "127.0.0.1", 1080)
    with pytest.raises(ValueError):
        DeviceProber("none", "127.0.0.1", 1080, timeout=0)
