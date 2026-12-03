"""console script 入口：``pyscan`` 与 ``python -m pyscan`` 都从这里进。"""

from __future__ import annotations

from .cli import app


def main() -> None:
    app()
