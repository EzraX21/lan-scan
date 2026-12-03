from __future__ import annotations

import pytest

from lan_scan.prober import DeviceProber
from lan_scan.scanner import LanScanner


class FakeProber:
    def __init__(self, devices: dict[str, dict[str, str]] | None = None):
        self.devices = devices or {}
        self.calls: list[tuple[str, bool]] = []

    def identify(self, ip: str, ios_only: bool = False) -> dict[str, str] | None:
        self.calls.append((ip, ios_only))
        return self.devices.get(ip)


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


def device(ip: str) -> dict[str, str]:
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


def test_run_passes_ios_only_flag() -> None:
    fake = FakeProber()
    scanner = make_scanner(fake)

    assert scanner.run(ios_only=True) == []
    assert {flag for _, flag in fake.calls} == {True}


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
