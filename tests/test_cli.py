from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lan_scan import cli
from lan_scan.config import DEFAULT_CONFIG

runner = CliRunner()


def test_help_lists_commands() -> None:
    result = runner.invoke(cli.app, ["--help"])
    assert result.exit_code == 0
    assert "config" in result.output
    assert "health" in result.output
    assert "scan" in result.output


def test_version_option() -> None:
    result = runner.invoke(cli.app, ["--version"])
    assert result.exit_code == 0
    assert "0.2.0" in result.output


def test_health_none_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))
    result = runner.invoke(cli.app, ["health", "--protocol", "none"])
    assert result.exit_code == 0
    assert "直连模式" in result.output


def test_scan_quiet_writes_json(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))

    class FakeScanner:
        def __init__(self, *args, **kwargs) -> None:
            self.args = args

        def run(self, ios_only: bool = False, on_step=None) -> list[dict[str, str]]:
            return [
                {
                    "ip": "192.168.1.2",
                    "type": "pc",
                    "os": "Windows",
                    "evidence": "TCP/445 SMB",
                }
            ]

    monkeypatch.setattr(cli, "LanScanner", FakeScanner)
    output = tmp_path / "nested" / "result.json"

    result = runner.invoke(
        cli.app,
        [
            "scan",
            "-s",
            "192.168.1",
            "--protocol",
            "none",
            "-q",
            "-o",
            str(output),
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(output.read_text(encoding="utf-8"))[0]["ip"] == "192.168.1.2"


def test_scan_full_ports_passes_flag_and_exports_open_ports(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))
    captured: dict[str, object] = {}

    class FakeScanner:
        def __init__(self, *args, **kwargs) -> None:
            captured["full_ports"] = kwargs.get("full_ports")

        def run(self, ios_only: bool = False, on_step=None) -> list[dict[str, object]]:
            return [
                {
                    "ip": "192.168.1.9",
                    "type": "unknown",
                    "os": "未识别服务",
                    "evidence": "TCP/8123 Home Assistant",
                    "open_ports": [
                        {"port": 8123, "service": "Home Assistant"},
                        {"port": 22, "service": "SSH"},
                    ],
                }
            ]

    monkeypatch.setattr(cli, "LanScanner", FakeScanner)
    output = tmp_path / "full.json"

    result = runner.invoke(
        cli.app,
        [
            "scan",
            "-s",
            "192.168.1",
            "--protocol",
            "none",
            "--full-ports",
            "-q",
            "-o",
            str(output),
        ],
    )

    assert result.exit_code == 0, result.output
    assert captured["full_ports"] is True
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload[0]["open_ports"][0] == {"port": 8123, "service": "Home Assistant"}


def test_scan_full_ports_renders_unknown_host_and_port_labels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))

    class FakeScanner:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def run(self, ios_only: bool = False, on_step=None) -> list[dict[str, object]]:
            return [
                {
                    "ip": "192.168.1.9",
                    "type": "unknown",
                    "os": "未识别服务",
                    "evidence": "TCP/8123 Home Assistant",
                    "open_ports": [
                        {"port": 22, "service": "SSH"},
                        {"port": 8123, "service": "Home Assistant"},
                    ],
                }
            ]

    monkeypatch.setattr(cli, "LanScanner", FakeScanner)
    result = runner.invoke(
        cli.app,
        ["scan", "-s", "192.168.1", "--protocol", "none", "--full-ports", "--style", "plain"],
    )

    assert result.exit_code == 0, result.output
    assert "未识别服务" in result.output
    assert "22/SSH" in result.output
    assert "8123/Home Assistant" in result.output


def test_scan_rejects_full_ports_with_ios_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))
    result = runner.invoke(
        cli.app,
        ["scan", "-s", "192.168.1", "--protocol", "none", "--full-ports", "--ios-only", "-q"],
    )

    assert result.exit_code != 0
    assert "不能同时使用" in result.output + (result.stderr or "")


def test_scan_rejects_invalid_subnet(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))
    result = runner.invoke(cli.app, ["scan", "-s", "not-a-subnet", "--protocol", "none", "-q"])
    assert result.exit_code != 0
    assert "无效网段" in result.output + (result.stderr or "")


def test_scan_does_not_silently_replace_zero_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))
    result = runner.invoke(
        cli.app, ["scan", "-s", "127.0.0", "--protocol", "none", "-p", "0", "-q"]
    )
    assert result.exit_code != 0
    assert "端口" in result.output + (result.stderr or "")


def test_config_command_writes_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    config_file = tmp_path / "lan-scan.json"
    monkeypatch.setenv("LAN_SCAN_CONFIG", str(config_file))
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))

    result = runner.invoke(cli.app, ["config"], input="192.168.1\nnone\n0.5\n10\nplain\n")

    assert result.exit_code == 0, result.output
    saved = json.loads(config_file.read_text(encoding="utf-8"))
    assert saved["subnet"] == "192.168.1"
    assert saved["proxy_protocol"] == "none"
    assert saved["timeout"] == 0.5
    assert saved["workers"] == 10
    assert saved["style"] == "plain"


class FakeStream:
    def __init__(self, encoding: str) -> None:
        self.encoding = encoding
        self.kwargs: dict[str, str] | None = None

    def reconfigure(self, **kwargs: str) -> None:
        self.kwargs = kwargs


def test_configure_stdio_switches_non_utf8_streams(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = FakeStream("cp1252")
    err = FakeStream("cp1252")
    monkeypatch.setattr(cli.sys, "stdout", out)
    monkeypatch.setattr(cli.sys, "stderr", err)

    cli._configure_stdio()

    assert out.kwargs == {"encoding": "utf-8", "errors": "replace"}
    assert err.kwargs == {"encoding": "utf-8", "errors": "replace"}


def test_configure_stdio_keeps_utf8_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    out = FakeStream("UTF-8")
    err = FakeStream("utf-8")
    monkeypatch.setattr(cli.sys, "stdout", out)
    monkeypatch.setattr(cli.sys, "stderr", err)

    cli._configure_stdio()

    assert out.kwargs is None
    assert err.kwargs is None


def test_scan_summary_panel_aligns_with_table(monkeypatch: pytest.MonkeyPatch) -> None:
    """汇总框必须和表格同宽，否则终端里两截边框会错位。"""
    monkeypatch.setattr(cli, "load_config", lambda: dict(DEFAULT_CONFIG))

    class FakeScanner:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def run(self, ios_only: bool = False, on_step=None) -> list[dict[str, str]]:
            return [
                {"ip": "192.168.1.2", "type": "pc", "os": "Windows", "evidence": "TCP/445 SMB"},
                {
                    "ip": "192.168.1.1",
                    "type": "router",
                    "os": "路由器 / Web",
                    "evidence": "HTTP/80",
                },
            ]

    monkeypatch.setattr(cli, "LanScanner", FakeScanner)
    result = runner.invoke(cli.app, ["scan", "-s", "192.168.1", "--protocol", "none"])
    assert result.exit_code == 0, result.output

    bottoms = [line for line in result.output.splitlines() if line.strip().startswith(("╰", "└"))]
    table_bottom = next(line for line in bottoms if "┴" in line)
    panel_bottom = next(line for line in bottoms if "┴" not in line)
    assert len(table_bottom) == len(panel_bottom), (
        f"表格宽 {len(table_bottom)}，汇总框宽 {len(panel_bottom)}"
    )
