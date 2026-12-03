"""配置的读取、校验与持久化。

配置优先级：环境变量 > 配置文件 > 默认值。

支持的源：

- ``PYSCAN_CONFIG`` 指定配置文件路径；
- Linux/macOS 默认 ``~/.config/pyscan/config.json``（尊重 ``XDG_CONFIG_HOME``）；
- Windows 默认 ``%APPDATA%\\pyscan\\config.json``；
- 旧版 ``~/.lan-scanner.json`` 在默认路径不存在时自动读取；
- 旧版 ``LAN_SCAN_*`` 环境变量作为新 ``PYSCAN_*`` 的后备。
"""

from __future__ import annotations

import json
import os
import stat
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

APP_NAME: Final = "pyscan"
PROTOCOLS: Final = frozenset({"socks5", "http", "none"})
STYLES: Final = frozenset({"rich", "plain"})

DEFAULT_CONFIG: Final[dict[str, Any]] = {
    "subnet": "192.168.223",
    "proxy_protocol": "socks5",
    "proxy_host": "127.0.0.1",
    "proxy_port": 1080,
    "timeout": 0.8,
    "workers": 30,
    "style": "rich",
}

_ENV_VARS: Final[dict[str, tuple[str, ...]]] = {
    "subnet": ("PYSCAN_SUBNET", "LAN_SCAN_SUBNET"),
    "proxy_protocol": ("PYSCAN_PROTOCOL", "LAN_SCAN_PROTOCOL"),
    "proxy_host": ("PYSCAN_HOST", "LAN_SCAN_HOST"),
    "proxy_port": ("PYSCAN_PORT", "LAN_SCAN_PORT"),
    "timeout": ("PYSCAN_TIMEOUT", "LAN_SCAN_TIMEOUT"),
    "workers": ("PYSCAN_WORKERS", "LAN_SCAN_WORKERS"),
    "style": ("PYSCAN_STYLE", "LAN_SCAN_STYLE"),
}


def default_config_path() -> Path:
    """返回当前平台的默认配置文件路径。"""
    override = os.environ.get("PYSCAN_CONFIG")
    if override:
        return Path(override).expanduser()

    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home())
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return base / APP_NAME / "config.json"


def legacy_config_path() -> Path:
    """旧版本使用的配置文件路径，仅用于兼容读取。"""
    return Path.home() / ".lan-scanner.json"


def normalize_subnet(value: str) -> str:
    """把 ``192.168.1`` / ``192.168.1.0/24`` / ``192.168.1.254`` 统一为前三段。

    ``scanner`` 固定扫描 /24 网段的 1~254 地址，因此第四段只作为定位信息，
    不会用于改变扫描范围。
    """
    text = str(value).strip().rstrip(".")
    if text.endswith("/24"):
        text = text[:-3].rstrip(".")
    if not text:
        raise ValueError("网段不能为空，请使用类似 192.168.1 的格式")

    parts = text.split(".")
    if len(parts) == 4:
        parts = parts[:3]
    if len(parts) != 3:
        raise ValueError(f"无效网段：{value!r}，请使用类似 192.168.1 的前三段格式")

    octets: list[int] = []
    for part in parts:
        if not part.isdigit() or not 0 <= int(part) <= 255:
            raise ValueError(f"无效网段：{value!r}，每个网段值需在 0~255 之间")
        octets.append(int(part))
    return ".".join(str(octet) for octet in octets)


def _normalize_value(key: str, value: Any) -> Any:
    """校验并转换单个配置值；无效时抛出 ``ValueError``。"""
    if key == "subnet":
        return normalize_subnet(str(value))
    if key == "proxy_protocol":
        protocol = str(value).strip().lower()
        if protocol not in PROTOCOLS:
            raise ValueError(f"不支持的代理协议：{value!r}")
        return protocol
    if key == "proxy_host":
        if value is None:
            raise ValueError("代理地址不能为空")
        host = str(value).strip()
        if not host:
            raise ValueError("代理地址不能为空")
        return host
    if key == "proxy_port":
        port = int(value)
        if not 1 <= port <= 65535:
            raise ValueError(f"代理端口需在 1~65535 之间：{value!r}")
        return port
    if key == "timeout":
        timeout = float(value)
        if not 0 < timeout <= 60:
            raise ValueError(f"超时时间需在 0~60 秒之间：{value!r}")
        return timeout
    if key == "workers":
        workers = int(value)
        if not 1 <= workers <= 256:
            raise ValueError(f"线程数需在 1~256 之间：{value!r}")
        return workers
    if key == "style":
        style = str(value).strip().lower()
        if style not in STYLES:
            raise ValueError(f"不支持的输出风格：{value!r}")
        return style
    raise KeyError(key)


def _valid_items(raw: Mapping[str, Any]) -> dict[str, Any]:
    """从任意映射中挑出合法配置项，忽略缺失或无效的值。"""
    cleaned: dict[str, Any] = {}
    for key in DEFAULT_CONFIG:
        if key not in raw:
            continue
        try:
            cleaned[key] = _normalize_value(key, raw[key])
        except (TypeError, ValueError):
            continue
    return cleaned


def _env_overrides() -> dict[str, Any]:
    """读取环境变量覆盖项，无效值忽略。"""
    overrides: dict[str, Any] = {}
    for key, names in _ENV_VARS.items():
        raw = next((os.environ[name] for name in names if os.environ.get(name)), None)
        if raw is None:
            continue
        try:
            overrides[key] = _normalize_value(key, raw)
        except (TypeError, ValueError):
            continue
    return overrides


def load_config(path: Path | str | None = None) -> dict[str, Any]:
    """加载配置。

    ``path`` 为 ``None`` 时使用平台默认路径，并在默认文件不存在时回退到旧版
    ``~/.lan-scanner.json``；显式传入路径时只读取该文件。
    """
    config_path = Path(path).expanduser() if path is not None else default_config_path()
    config = dict(DEFAULT_CONFIG)

    source = config_path
    if path is None and not source.exists():
        legacy = legacy_config_path()
        if legacy.exists():
            source = legacy

    if source.exists():
        try:
            raw = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = None
        if isinstance(raw, dict):
            config.update(_valid_items(raw))

    config.update(_env_overrides())
    return config


def save_config(config: Mapping[str, Any], path: Path | str | None = None) -> Path:
    """校验并以原子方式写入配置文件，返回实际写入路径。

    文件权限会尽量设置为仅当前用户可读写（0600）。配置目录不存在时自动创建。
    """
    config_path = Path(path).expanduser() if path is not None else default_config_path()
    payload = {
        key: _normalize_value(key, config.get(key, DEFAULT_CONFIG[key])) for key in DEFAULT_CONFIG
    }

    config_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{config_path.name}.", suffix=".tmp", dir=config_path.parent
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.chmod(tmp_path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
        os.replace(tmp_path, config_path)
    finally:
        tmp_path.unlink(missing_ok=True)
    return config_path


__all__ = [
    "APP_NAME",
    "DEFAULT_CONFIG",
    "PROTOCOLS",
    "STYLES",
    "default_config_path",
    "legacy_config_path",
    "load_config",
    "normalize_subnet",
    "save_config",
]
