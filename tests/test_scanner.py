from __future__ import annotations

import pytest

from lan_scan import scanner as scanner_module
from lan_scan.prober import DeviceProber
from lan_scan.scanner import LanScanner


class FakeProber:
    def __init__(
        self,
        devices: dict[str, dict[str, object]] | None = None,
        open_ports: set[tuple[str, int]] | None = None,
    ):
        self.devices = devices or {}
        self.open_ports = open_ports or set()
        self.calls: list[tuple[str, bool]] = []
        self.port_calls: list[tuple[str, int]] = []

    def identify(self, ip: str, ios_only: bool = False) -> dict[str, object] | None:
        self.calls.append((ip, ios_only))
        return self.devices.get(ip)

    def is_port_open(self, ip: str, port: int) -> bool:
        self.port_calls.append((ip, port))
        return (ip, port) in self.open_ports


def make_scanner(prober: FakeProber | None = None, **kwargs) -> LanScanner:
    options = {
        "subnet": "10.0.0",
        "protocol": "none",
        "host": "127.0.0.1",
        "port": 1080,
        "timeout": 0.1,
        "workers": 4,
        "prober": prober,
    }
    options.update(kwargs)
    return LanScanner(**options)


def device(ip: str) -> dict[str, object]:
    return {"ip": ip, "type": "pc", "os": "Linux", "evidence": "TCP/22"}


def test_run_scans_254_addresses_and_sorts_results() -> None:
    fake = FakeProber({"10.0.0.3": device("10.0.0.3"), "10.0.0.1": device("10.0.0.1")})
    scanner = make_scanner(fake)
    steps: list[int] = []

    results = scanner.run(on_step=lambda: steps.append(1))

    assert [item["ip"] for item in results] == ["10.0.0.1", "10.0.0.3"]
    assert {ip for ip, _ in fake.calls} == {f"10.0.0.{index}" for index in range(1, 255)}
    assert len(fake.calls) == 254
    assert len(steps) == 254
    assert fake.port_calls == []


def test_run_passes_ios_only_flag() -> None:
    fake = FakeProber()
    scanner = make_scanner(fake)

    assert scanner.run(ios_only=True) == []
    assert {flag for _, flag in fake.calls} == {True}


def test_full_ports_scans_common_ports_first_and_completes_discovered_hosts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(scanner_module, "COMMON_PORTS", (22, 80))
    monkeypatch.setattr(scanner_module, "ALL_PORTS", tuple(range(1, 101)))
    fake = FakeProber(
        devices={"10.0.0.2": device("10.0.0.2")},
        open_ports={("10.0.0.2", 22), ("10.0.0.2", 7), ("10.0.0.3", 3)},
    )
    scanner = make_scanner(fake, workers=1, full_ports=True)
    steps: list[int] = []

    results = scanner.run(on_step=lambda: steps.append(1))

    assert len(results) == 1
    assert results[0]["ip"] == "10.0.0.2"
    assert results[0]["open_ports"] == [
        {"port": 7, "service": "TCP"},
        {"port": 22, "service": "SSH"},
    ]
    assert fake.port_calls[:254] == [(f"10.0.0.{index}", 22) for index in range(1, 255)]
    assert fake.port_calls[254:508] == [(f"10.0.0.{index}", 80) for index in range(1, 255)]
    assert [pair for pair in fake.port_calls if pair[0] == "10.0.0.3"] == [
        ("10.0.0.3", 22),
        ("10.0.0.3", 80),
    ]
    assert len(fake.port_calls) == 508 + 98
    assert steps == [1]


def test_full_ports_marks_host_with_open_port_as_unknown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(scanner_module, "COMMON_PORTS", (5,))
    monkeypatch.setattr(scanner_module, "ALL_PORTS", tuple(range(1, 7)))
    fake = FakeProber(open_ports={("10.0.0.2", port) for port in range(1, 7)})
    scanner = make_scanner(fake, workers=1, full_ports=True)

    results = scanner.run()

    assert results == [
        {
            "ip": "10.0.0.2",
            "type": "unknown",
            "os": "未识别服务",
            "evidence": "TCP/5 (+5)",
            "open_ports": [
                {"port": 1, "service": "TCP"},
                {"port": 2, "service": "TCP"},
                {"port": 3, "service": "TCP"},
                {"port": 4, "service": "TCP"},
                {"port": 5, "service": "TCP"},
                {"port": 6, "service": "TCP"},
            ],
        }
    ]
    assert fake.calls == []


def test_full_ports_skips_remaining_scan_when_no_common_port_is_open(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(scanner_module, "COMMON_PORTS", (22, 80))
    monkeypatch.setattr(scanner_module, "ALL_PORTS", tuple(range(1, 101)))
    fake = FakeProber(open_ports={("10.0.0.2", 7)})
    scanner = make_scanner(fake, workers=1, full_ports=True)

    assert scanner.run() == []
    assert len(fake.port_calls) == 508


def test_full_ports_rejects_ios_only() -> None:
    scanner = make_scanner(FakeProber(), full_ports=True)
    with pytest.raises(ValueError, match="不能同时使用"):
        scanner.run(ios_only=True)


def test_check_proxy_health_none_mode() -> None:
    scanner = make_scanner()
    ok, message = scanner.check_proxy_health()
    assert ok is True
    assert "直连模式" in message


def test_prober_can_be_injected() -> None:
    fake = FakeProber()
    scanner = make_scanner(fake)
    assert scanner.prober is fake


def test_real_prober_is_created_by_default() -> None:
    scanner = LanScanner("10.0.0", "none", "127.0.0.1", 1080, prober=None)
    assert isinstance(scanner.prober, DeviceProber)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"subnet": "not-a-subnet"},
        {"protocol": "ftp"},
        {"port": 0},
        {"port": 65536},
        {"timeout": 0},
        {"workers": 0},
        {"workers": 257},
    ],
)
def test_invalid_parameters_raise_value_error(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        make_scanner(**kwargs)
