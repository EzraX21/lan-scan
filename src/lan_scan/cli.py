"""lan-scan 命令入口。"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import typer
from rich import box
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

from . import __version__
from .config import (
    PROTOCOLS,
    STYLES,
    default_config_path,
    load_config,
    normalize_subnet,
    save_config,
)
from .scanner import LanScanner


def _configure_stdio() -> None:
    """把非 UTF-8 的 stdout/stderr 切到 UTF-8，避免 Windows 终端输出 emoji 时崩溃。"""
    for stream in (sys.stdout, sys.stderr):
        if stream is None:
            continue
        encoding = (getattr(stream, "encoding", "") or "").lower().replace("-", "")
        if encoding.startswith("utf"):
            continue
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass


_configure_stdio()


def _format_open_ports(device: dict[str, Any], limit: int = 8) -> str:
    """把 open_ports 压缩成适合终端展示的文本。"""
    raw = device.get("open_ports")
    if not isinstance(raw, list) or not raw:
        return "-"

    labels: list[str] = []
    for item in raw[:limit]:
        if isinstance(item, dict):
            port = item.get("port", "?")
            service = str(item.get("service", "TCP"))
            labels.append(f"{port}/{service}" if service != "TCP" else str(port))
        else:
            labels.append(str(item))
    if len(raw) > limit:
        labels.append(f"... (+{len(raw) - limit})")
    return ", ".join(labels)


app = typer.Typer(
    name="lan-scan",
    help="🚀 跨代理局域网设备扫描与类型识别命令行工具",
    add_completion=False,
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"lan-scan {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        help="显示版本并退出",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """跨代理局域网设备扫描与类型识别命令行工具。"""


def _prompt_subnet(default: str) -> str:
    while True:
        raw = typer.prompt("目标路由器网段前三位", default=default)
        try:
            return normalize_subnet(raw)
        except ValueError as exc:
            err_console.print(f"[bold red]❌ {escape(str(exc))}[/bold red]")


def _prompt_choice(label: str, choices: frozenset[str], default: str) -> str:
    while True:
        value = typer.prompt(label, default=default).strip().lower()
        if value in choices:
            return value
        options = " / ".join(sorted(choices))
        err_console.print(
            f"[bold red]❌ 不支持的值：{escape(value)}，可选：{escape(options)}[/bold red]"
        )


def _prompt_positive_int(label: str, default: int, maximum: int) -> int:
    while True:
        value = typer.prompt(label, default=default, type=int)
        if 0 < value <= maximum:
            return value
        err_console.print(f"[bold red]❌ 请输入 1~{maximum} 之间的整数[/bold red]")


def _prompt_positive_float(label: str, default: float) -> float:
    while True:
        value = typer.prompt(label, default=default, type=float)
        if 0 < value <= 60:
            return value
        err_console.print("[bold red]❌ 超时时间需在 0~60 秒之间[/bold red]")


@app.command()
def config() -> None:
    """⚙ 交互式配置目标网段与代理参数"""
    current = load_config()
    console.print(
        Panel.fit("⚙  [bold cyan]lan-scan 交互式配置向导[/bold cyan]", border_style="cyan")
    )

    subnet = _prompt_subnet(current["subnet"])
    protocol = _prompt_choice(
        "代理协议 (socks5 / http / none)", PROTOCOLS, current["proxy_protocol"]
    )

    host = current["proxy_host"]
    port = current["proxy_port"]
    if protocol != "none":
        while True:
            host = typer.prompt("代理服务器地址", default=host).strip()
            if host:
                break
            err_console.print("[bold red]❌ 代理地址不能为空[/bold red]")
        port = _prompt_positive_int("代理服务器端口", port, 65535)

    timeout = _prompt_positive_float("单端口探测超时时间 (秒)", current["timeout"])
    workers = _prompt_positive_int("并发扫描线程数", current["workers"], 256)
    style = _prompt_choice("默认终端输出风格 (rich / plain)", STYLES, current["style"])

    save_config(
        {
            "subnet": subnet,
            "proxy_protocol": protocol,
            "proxy_host": host,
            "proxy_port": port,
            "timeout": timeout,
            "workers": workers,
            "style": style,
        }
    )
    console.print(
        f"\n[bold green]✅ 配置已保存至 {escape(str(default_config_path()))}[/bold green]"
    )


@app.command()
def health(
    protocol: str | None = typer.Option(None, "--protocol", help="临时指定代理协议"),
    host: str | None = typer.Option(None, "--host", help="临时指定代理地址"),
    port: int | None = typer.Option(None, "-p", "--port", help="临时指定代理端口"),
) -> None:
    """🩺 检查代理通道连通性"""
    cfg = load_config()
    p_proto = (protocol or cfg["proxy_protocol"]).strip().lower()
    if p_proto not in PROTOCOLS:
        raise typer.BadParameter(f"不支持的代理协议：{p_proto}")
    p_host = host or cfg["proxy_host"]
    p_port = port if port is not None else cfg["proxy_port"]

    try:
        scanner = LanScanner(cfg["subnet"], p_proto, p_host, p_port)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc

    ok, message = scanner.check_proxy_health()
    if ok:
        console.print(
            Panel.fit(
                f"[bold green]● {escape(message)}[/bold green]",
                title="🩺 Health Check",
                border_style="green",
            )
        )
    else:
        err_console.print(f"[bold red]❌ {escape(message)}[/bold red]")
        raise typer.Exit(code=1)


@app.command()
def scan(
    subnet: str | None = typer.Option(None, "-s", "--subnet", help="目标网段前三位"),
    port: int | None = typer.Option(None, "-p", "--port", help="代理端口"),
    host: str | None = typer.Option(None, "--host", help="代理地址"),
    protocol: str | None = typer.Option(None, "--protocol", help="代理协议 (socks5/http/none)"),
    workers: int | None = typer.Option(None, "-w", "--workers", help="并发线程数"),
    timeout: float | None = typer.Option(None, "-t", "--timeout", help="单端口超时秒数"),
    ios_only: bool = typer.Option(False, "--ios-only", help="极速模式：仅扫描 iOS 设备"),
    full_ports: bool = typer.Option(
        False,
        "--full-ports",
        help="全端口扫描：优先常见端口，再补全已发现主机的 1~65535 端口",
    ),
    style: str | None = typer.Option(None, "--style", help="输出风格 (rich / plain)"),
    quiet: bool = typer.Option(False, "-q", "--quiet", help="静默模式：不输出终端界面"),
    output: Path | None = typer.Option(None, "-o", "--output", help="导出 JSON 结果路径"),
) -> None:
    """📡 扫描局域网设备；可选全端口扫描并识别手机/电脑"""
    cfg = load_config()

    try:
        target_subnet = normalize_subnet(subnet or cfg["subnet"])
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc

    p_proto = (protocol or cfg["proxy_protocol"]).strip().lower()
    if p_proto not in PROTOCOLS:
        raise typer.BadParameter(f"不支持的代理协议：{p_proto}")
    p_host = host or cfg["proxy_host"]
    p_port = port if port is not None else cfg["proxy_port"]
    n_workers = workers if workers is not None else cfg["workers"]
    n_timeout = timeout if timeout is not None else cfg["timeout"]
    out_style = (style or cfg["style"]).strip().lower()
    if out_style not in STYLES:
        raise typer.BadParameter(f"不支持的输出风格：{out_style}")
    if full_ports and ios_only:
        raise typer.BadParameter("--full-ports 与 --ios-only 不能同时使用")

    try:
        scanner = LanScanner(
            target_subnet,
            p_proto,
            p_host,
            p_port,
            n_timeout,
            n_workers,
            full_ports=full_ports,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc

    if not quiet and out_style == "rich" and full_ports:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            TimeElapsedColumn(),
            console=console,
            transient=True,
        ) as progress:
            progress.add_task(
                f"[cyan]正在全端口扫描 {target_subnet}.1~254（常见端口优先）...",
                total=None,
            )
            results = scanner.run(ios_only=ios_only)
    elif not quiet and out_style == "rich":
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task(f"[cyan]正在扫描 {target_subnet}.1~254 ...", total=254)
            results = scanner.run(ios_only=ios_only, on_step=lambda: progress.advance(task))
    else:
        results = scanner.run(ios_only=ios_only)

    if output is not None:
        output = output.expanduser()
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            err_console.print(
                f"[bold red]❌ 无法写入 {escape(str(output))}: {escape(str(exc))}[/bold red]"
            )
            raise typer.Exit(code=1) from exc

    if quiet:
        return

    phones = sum(1 for device in results if device["type"] == "phone")
    pcs = sum(1 for device in results if device["type"] == "pc")
    routers = sum(1 for device in results if device["type"] == "router")
    unknowns = sum(1 for device in results if device["type"] == "unknown")

    if out_style == "plain":
        console.print(
            f"🚀 扫描完成 ({target_subnet}.0/24 | 代理: {p_proto}://{escape(p_host)}:{p_port})"
        )
        console.print("-" * 64)
        if not results:
            console.print("未发现存活设备")
        for device in results:
            if device["type"] == "phone":
                tag = "📱 手机"
            elif device["type"] == "pc":
                tag = "💻 电脑"
            elif device["type"] == "unknown":
                tag = "❓ 服务"
            else:
                tag = "🌐 网关"
            line = (
                f"{device['ip']:<15} | {tag} | {escape(device['os']):<18} | "
                f"{escape(device['evidence'])}"
            )
            if full_ports:
                line += f" | 端口: {escape(_format_open_ports(device))}"
            console.print(line)
        console.print("-" * 64)
        summary_line = f"📊 汇总: 共 {len(results)} 台 (手机 {phones} | 电脑 {pcs} | 网关 {routers}"
        if unknowns:
            summary_line += f" | 服务 {unknowns}"
        console.print(summary_line + ")")
        return

    table = Table(
        title=(
            f"📡 局域网全端口扫描报告 ({target_subnet}.0/24)"
            if full_ports
            else f"📡 局域网设备扫描报告 ({target_subnet}.0/24)"
        ),
        box=box.ROUNDED,
        header_style="bold cyan",
    )
    table.add_column("IP 地址", style="bold white", width=16)
    table.add_column("设备分类", width=14)
    table.add_column("系统 / 型号推测", style="green", width=20)
    table.add_column("协议握手特征", style="dim")
    if full_ports:
        table.add_column("开放端口", style="cyan")

    for device in results:
        if device["type"] == "phone":
            category = "[bold magenta]📱 手机/平板[/bold magenta]"
        elif device["type"] == "pc":
            category = "[bold blue]💻 电脑[/bold blue]"
        elif device["type"] == "unknown":
            category = "[bold red]❓ 未识别服务[/bold red]"
        else:
            category = "[bold yellow]🌐 路由器/Web[/bold yellow]"
        row = [
            device["ip"],
            category,
            escape(device["os"]),
            escape(device["evidence"]),
        ]
        if full_ports:
            row.append(escape(_format_open_ports(device)))
        table.add_row(*row)

    if results:
        console.print(table)
    else:
        console.print("[yellow]⚠ 未发现响应协议握手的存活设备[/yellow]")

    summary = (
        f"通道: [cyan]{p_proto}://{escape(p_host)}:{p_port}[/cyan]   "
        f"总计: [bold]{len(results)}[/bold] 台   "
        f"📱 手机: [bold magenta]{phones}[/bold magenta]   "
        f"💻 电脑: [bold blue]{pcs}[/bold blue]   "
        f"🌐 网关: [bold yellow]{routers}[/bold yellow]"
    )
    if unknowns:
        summary += f"   ❓ 服务: [bold red]{unknowns}[/bold red]"
    if output is not None:
        summary += f"\n💾 已导出 JSON: [underline]{escape(str(output))}[/underline]"
    if results:
        # 汇总框跟上面的表格同宽，否则两截边框对不齐（表格窄的时候也和终端宽度取小）
        width = min(console.measure(table).maximum, console.width)
        console.print(Panel(summary, border_style="cyan", width=width))
    else:
        console.print(Panel.fit(summary, border_style="cyan"))
