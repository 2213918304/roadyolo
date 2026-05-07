# 路面病害智能监管系统 — 一键启动脚本
# 使用方法: 右键 -> 用 PowerShell 运行，或 .\start.ps1

$ErrorActionPreference = "Continue"
$BackendDir  = "$PSScriptRoot\backend"
$FrontendDir = "$PSScriptRoot\frontend"

# ── 从 .env 读取端口配置 ──────────────────────────────────
$BePort = "8001"
$FePort = "5173"
$EnvFile = "$BackendDir\.env"
if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -match "^BACKEND_PORT=(.+)") { $BePort = $Matches[1].Trim() }
        if ($_ -match "^FRONTEND_PORT=(.+)") { $FePort = $Matches[1].Trim() }
    }
}

Clear-Host
Write-Host ""
Write-Host "  ╔══════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "  ║    路面病害智能监管系统  v1.0            ║" -ForegroundColor Cyan
Write-Host "  ╚══════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# ── 检查 Python ───────────────────────────────────────────
Write-Host "  [1/3] 检查运行环境..." -ForegroundColor Yellow
$pyVer = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ Python 未找到，请先安装 Python 3.10+" -ForegroundColor Red
    pause; exit 1
}
Write-Host "         Python: $pyVer" -ForegroundColor Green

$nodeVer = node --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "  ✗ Node.js 未找到，请先安装 Node.js 18+" -ForegroundColor Red
    pause; exit 1
}
Write-Host "         Node.js: $nodeVer" -ForegroundColor Green

# ── 检查 .env 是否存在 ────────────────────────────────────
if (-not (Test-Path $EnvFile)) {
    Write-Host ""
    Write-Host "  ✗ 未找到配置文件 backend\.env" -ForegroundColor Red
    Write-Host "    请先运行安装器: python install.py" -ForegroundColor Yellow
    pause; exit 1
}
Write-Host "         配置文件: 已就绪" -ForegroundColor Green

# ── 启动前端 ──────────────────────────────────────────────
Write-Host ""
Write-Host "  [2/3] 启动前端..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList `
    "-NoExit", "-Command", `
    "Write-Host '前端服务' -ForegroundColor Cyan; Set-Location '$FrontendDir'; npm run dev" `
    -WindowStyle Normal
Write-Host "         前端已启动 -> http://localhost:$FePort" -ForegroundColor Green
Write-Host "         居民上报  -> http://localhost:$FePort/report" -ForegroundColor Green

# ── 启动后端 ──────────────────────────────────────────────
Write-Host ""
Write-Host "  [3/3] 启动后端..." -ForegroundColor Yellow
Write-Host ""
Write-Host "  ┌─────────────────────────────────────────┐" -ForegroundColor DarkCyan
Write-Host "    管理后台:  http://localhost:$FePort" -ForegroundColor White
Write-Host "    API 文档:  http://localhost:$BePort/docs" -ForegroundColor White
Write-Host "    居民上报:  http://localhost:$FePort/report" -ForegroundColor White
Write-Host "  └─────────────────────────────────────────┘" -ForegroundColor DarkCyan
Write-Host ""
Write-Host "  按 Ctrl+C 停止后端服务" -ForegroundColor DarkGray
Write-Host ""

Set-Location $BackendDir
uvicorn main:app --host 0.0.0.0 --port $BePort --reload
