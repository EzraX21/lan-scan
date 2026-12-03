"""console script 入口：``lan-scan`` 与 ``python -m lan_scan`` 都从这里进。"""

from __future__ import annotations

from .cli import app


def main() -> None:
    app()
