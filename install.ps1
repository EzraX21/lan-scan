# pyscan 一键安装脚本（Windows PowerShell）
#
#   irm https://raw.githubusercontent.com/EzraX21/pyscan/main/install.ps1 | iex
#
# 参数：
#   -Version v0.2.0     安装指定版本（默认 latest）
#   -InstallDir <目录>  安装目录（默认 %LOCALAPPDATA%\pyscan）
#   -Repo owner/repo    指定 GitHub 仓库（默认 EzraX21/pyscan）
param(
    [string]$Version = "latest",
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "pyscan"),
    [string]$Repo = "EzraX21/pyscan"
)

$ErrorActionPreference = "Stop"

if ($Version -ne "latest" -and -not $Version.StartsWith("v")) {
    $Version = "v$Version"
}

$asset = "pyscan-windows-x64.zip"
$base = "https://github.com/$Repo/releases"
$url = if ($Version -eq "latest") { "$base/latest/download/$asset" } else { "$base/download/$Version/$asset" }

$tmp = Join-Path $env:TEMP ("pyscan-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmp | Out-Null

try {
    Write-Host "→ 下载 $asset"
    Invoke-WebRequest -Uri $url -OutFile (Join-Path $tmp $asset) -UseBasicParsing

    $shaFile = Join-Path $tmp "$asset.sha256"
    Write-Host "→ 下载校验文件"
    try {
        Invoke-WebRequest -Uri "$url.sha256" -OutFile $shaFile -UseBasicParsing
    } catch {
        throw "缺少 $asset.sha256，无法校验下载内容，已停止"
    }

    $expected = (Get-Content $shaFile -Raw).Split()[0].ToLower()
    $actual = (Get-FileHash (Join-Path $tmp $asset) -Algorithm SHA256).Hash.ToLower()
    if ($expected -ne $actual) {
        throw "SHA256 校验失败，已停止"
    }
    Write-Host "→ 校验通过"

    if (-not (Test-Path $InstallDir)) {
        New-Item -ItemType Directory -Path $InstallDir | Out-Null
    }
    Expand-Archive -Path (Join-Path $tmp $asset) -DestinationPath $InstallDir -Force

    $exe = Join-Path $InstallDir "pyscan.exe"
    Write-Host "→ 已安装: $exe"
    & $exe --version

    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath -notlike "*$InstallDir*") {
        if ([string]::IsNullOrEmpty($userPath)) {
            $newPath = $InstallDir
        } else {
            $newPath = "$userPath;$InstallDir"
        }
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        Write-Host "→ 已把 $InstallDir 加进用户 PATH，重开终端后生效"
    }
} finally {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
}
