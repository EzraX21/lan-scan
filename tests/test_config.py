from __future__ import annotations

import json
import os
import stat

import pytest

from lan_scan import config


def clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for names in config._ENV_VARS.values():
        for name in names:
            monkeypatch.delenv(name, raising=False)


def test_normalize_subnet_variants() -> None:
    assert config.normalize_subnet("192.168.1") == "192.168.1"
    assert config.normalize_subnet("192.168.1.") == "192.168.1"
    assert config.normalize_subnet("192.168.1.0/24") == "192.168.1"
    assert config.normalize_subnet("192.168.1.254") == "192.168.1"
    assert config.normalize_subnet(" 10.0.0 ") == "10.0.0"
    assert config.normalize_subnet("192.168.01") == "192.168.1"


@pytest.mark.parametrize(
    "value",
    ["", "192.168", "192.168.1.2.3", "192.168.256", "abc.def.ghi", "1.2.+3"],
)
def test_normalize_subnet_rejects_invalid(value: str) -> None:
    with pytest.raises(ValueError):
        config.normalize_subnet(value)


def test_load_config_uses_defaults_for_missing_file(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clear_env(monkeypatch)
    assert config.load_config(tmp_path / "missing.json") == config.DEFAULT_CONFIG


def test_save_and_load_roundtrip(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    clear_env(monkeypatch)
    path = tmp_path / "nested" / "config.json"
    expected = {
        "subnet": "10.0.0",
        "proxy_protocol": "none",
        "proxy_host": "127.0.0.1",
        "proxy_port": 8080,
        "timeout": 0.3,
        "workers": 8,
        "style": "plain",
    }
    assert config.save_config(expected, path) == path
    assert json.loads(path.read_text(encoding="utf-8")) == expected
    assert config.load_config(path) == expected


def test_load_config_ignores_invalid_file_values(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    clear_env(monkeypatch)
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "subnet": "bad",
                "proxy_protocol": "ftp",
                "proxy_port": 70000,
                "timeout": "fast",
                "workers": -1,
                "style": "fancy",
            }
        ),
        encoding="utf-8",
    )
    loaded = config.load_config(path)
    assert loaded["subnet"] == config.DEFAULT_CONFIG["subnet"]
    assert loaded["proxy_protocol"] == config.DEFAULT_CONFIG["proxy_protocol"]
    assert loaded["proxy_port"] == config.DEFAULT_CONFIG["proxy_port"]
    assert loaded["timeout"] == config.DEFAULT_CONFIG["timeout"]
    assert loaded["workers"] == config.DEFAULT_CONFIG["workers"]
    assert loaded["style"] == config.DEFAULT_CONFIG["style"]


def test_environment_overrides_file(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    clear_env(monkeypatch)
    path = tmp_path / "config.json"
    config.save_config({"workers": 4, "subnet": "192.168.1"}, path)

    monkeypatch.setenv("LAN_SCAN_SUBNET", "10.1.2")
    monkeypatch.setenv("LAN_SCAN_PROTOCOL", "HTTP")
    monkeypatch.setenv("LAN_SCAN_PORT", "1081")
    monkeypatch.setenv("LAN_SCAN_TIMEOUT", "0.5")
    monkeypatch.setenv("LAN_SCAN_WORKERS", "12")
    monkeypatch.setenv("LAN_SCAN_STYLE", "plain")

    loaded = config.load_config(path)
    assert loaded["subnet"] == "10.1.2"
    assert loaded["proxy_protocol"] == "http"
    assert loaded["proxy_port"] == 1081
    assert loaded["timeout"] == 0.5
    assert loaded["workers"] == 12
    assert loaded["style"] == "plain"


def test_environment_values_apply_without_file(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("LAN_SCAN_WORKERS", "9")
    monkeypatch.setenv("LAN_SCAN_SUBNET", "172.16.0")
    loaded = config.load_config(tmp_path / "missing.json")
    assert loaded["workers"] == 9
    assert loaded["subnet"] == "172.16.0"


def test_invalid_environment_values_are_ignored(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    clear_env(monkeypatch)
    monkeypatch.setenv("LAN_SCAN_PORT", "not-a-port")
    monkeypatch.setenv("LAN_SCAN_WORKERS", "9999")
    loaded = config.load_config(tmp_path / "missing.json")
    assert loaded["proxy_port"] == config.DEFAULT_CONFIG["proxy_port"]
    assert loaded["workers"] == config.DEFAULT_CONFIG["workers"]


def test_default_config_path_respects_xdg(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if os.name == "nt":
        pytest.skip("XDG_CONFIG_HOME 仅适用于类 Unix 平台")
    monkeypatch.delenv("LAN_SCAN_CONFIG", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert config.default_config_path() == tmp_path / "lan-scan" / "config.json"


def test_lan_scan_config_overrides_default_path(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tmp_path / "custom" / "lan-scan.json"
    monkeypatch.setenv("LAN_SCAN_CONFIG", str(target))
    assert config.default_config_path() == target


def test_legacy_config_file_is_read_as_fallback(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if os.name == "nt":
        pytest.skip("旧版路径的行为在类 Unix 平台上测试")
    clear_env(monkeypatch)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.delenv("LAN_SCAN_CONFIG", raising=False)
    (home / ".lan-scanner.json").write_text(
        json.dumps({"workers": 7, "subnet": "10.9.8"}), encoding="utf-8"
    )

    loaded = config.load_config()
    assert loaded["workers"] == 7
    assert loaded["subnet"] == "10.9.8"


def test_save_config_sets_private_permissions(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    if os.name == "nt":
        pytest.skip("Windows 不支持 POSIX 文件权限")
    clear_env(monkeypatch)
    path = config.save_config(config.DEFAULT_CONFIG, tmp_path / "config.json")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_save_config_rejects_invalid_values(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    clear_env(monkeypatch)
    path = tmp_path / "config.json"
    with pytest.raises(ValueError):
        config.save_config({"workers": 0}, path)
    assert not path.exists()
