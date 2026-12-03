#!/bin/sh
# lan-scan 一键安装脚本（Linux / macOS）
#
#   curl -fsSL https://raw.githubusercontent.com/EzraX21/lan-scan/main/install.sh | sh
#
# 可选参数：
#   --version v0.2.0   安装指定版本（默认 latest）
#   --dir ~/bin        安装目录（默认 ~/.local/bin）
#   --repo owner/repo  指定 GitHub 仓库（默认 EzraX21/lan-scan）
#
# 也可以用环境变量 LAN_SCAN_VERSION / LAN_SCAN_INSTALL_DIR / LAN_SCAN_REPO。
set -eu

REPO="${LAN_SCAN_REPO:-EzraX21/lan-scan}"
BIN="lan-scan"
VERSION="${LAN_SCAN_VERSION:-latest}"
INSTALL_DIR="${LAN_SCAN_INSTALL_DIR:-$HOME/.local/bin}"
BASE_URL="${LAN_SCAN_BASE_URL:-https://github.com/$REPO/releases}"

usage() {
    cat <<'EOF'
用法: install.sh [选项]

  --version <v>   指定版本，例如 v0.2.0（默认 latest）
  --dir <目录>    安装目录（默认 ~/.local/bin）
  --repo <repo>   GitHub 仓库，格式 owner/repo（默认 EzraX21/lan-scan）
  -h, --help      显示本帮助

也支持环境变量 LAN_SCAN_VERSION / LAN_SCAN_INSTALL_DIR / LAN_SCAN_REPO / LAN_SCAN_BASE_URL。
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --version) VERSION="${2:?--version 需要参数}"; shift 2 ;;
        --dir) INSTALL_DIR="${2:?--dir 需要参数}"; shift 2 ;;
        --repo) REPO="${2:?--repo 需要参数}"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "未知参数: $1" >&2; usage; exit 1 ;;
    esac
done

case "$VERSION" in
    latest|v*) ;;
    *) VERSION="v$VERSION" ;;
esac

os=$(uname -s 2>/dev/null || echo unknown)
arch=$(uname -m 2>/dev/null || echo unknown)

case "$os" in
    Linux) platform="linux" ;;
    Darwin) platform="macos" ;;
    *)
        echo "不支持的平台: $os（Windows 请用 install.ps1）" >&2
        exit 1
        ;;
esac

case "$arch" in
    x86_64|amd64) cpu="x64" ;;
    arm64|aarch64) cpu="arm64" ;;
    *)
        echo "不支持的 CPU 架构: $arch" >&2
        exit 1
        ;;
esac

source_install_hint() {
    echo "暂未提供 $1 的可执行文件，可以改用源码安装（需要 Python 3.10+）：" >&2
    echo "  uv tool install git+https://github.com/$REPO" >&2
    echo "  或：pip install git+https://github.com/$REPO" >&2
    exit 1
}

if [ "$platform" = "linux" ] && [ "$cpu" = "arm64" ]; then
    source_install_hint "Linux arm64"
fi
if [ "$platform" = "macos" ] && [ "$cpu" = "x64" ]; then
    source_install_hint "macOS Intel"
fi

asset="$BIN-$platform-$cpu.tar.gz"
if [ "$VERSION" = "latest" ]; then
    url="$BASE_URL/latest/download/$asset"
else
    url="$BASE_URL/download/$VERSION/$asset"
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

fetch() {
    # $1 = 远程地址，$2 = 本地路径
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$1" -o "$2"
    elif command -v wget >/dev/null 2>&1; then
        wget -q "$1" -O "$2"
    else
        echo "需要 curl 或 wget 才能下载" >&2
        exit 1
    fi
}

echo "→ 下载 $asset"
fetch "$url" "$tmp/$asset"

echo "→ 下载校验文件"
if ! fetch "$url.sha256" "$tmp/$asset.sha256"; then
    echo "缺少 $asset.sha256，无法校验下载内容，已停止" >&2
    exit 1
fi

( cd "$tmp" && {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum -c "$asset.sha256" >/dev/null
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 -c "$asset.sha256" >/dev/null
    else
        echo "需要 sha256sum 或 shasum 才能校验" >&2
        exit 1
    fi
} ) || { echo "SHA256 校验失败，已停止" >&2; exit 1; }
echo "→ 校验通过"

tar -xzf "$tmp/$asset" -C "$tmp"
mkdir -p "$INSTALL_DIR"
mv "$tmp/$BIN" "$INSTALL_DIR/$BIN"
chmod +x "$INSTALL_DIR/$BIN"

echo "→ 已安装: $INSTALL_DIR/$BIN"
"$INSTALL_DIR/$BIN" --version

case ":$PATH:" in
    *":$INSTALL_DIR:"*) ;;
    *)
        echo ""
        echo "提示：$INSTALL_DIR 不在 PATH 里，把下面一行加到 ~/.bashrc 或 ~/.zshrc："
        echo "  export PATH=\"$INSTALL_DIR:\$PATH\""
        ;;
esac
