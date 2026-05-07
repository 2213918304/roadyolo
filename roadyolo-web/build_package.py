"""
路面病害智能监管系统 — 交付包打包脚本
运行: python build_package.py
输出: roadyolo-release-vX.X.zip（当前目录上级）
"""
import zipfile
import shutil
import os
import sys
from pathlib import Path
from datetime import datetime

VERSION = "1.0.0"
PKG_NAME = Path(f"roadyolo-release-v{VERSION}")

BASE_DIR  = Path(__file__).parent.resolve()
ROOT_DIR  = BASE_DIR.parent          # e:\Project\路面YOLO
OUTPUT_ZIP = ROOT_DIR / f"{PKG_NAME}.zip"

# 模型文件（相对于 ROOT_DIR）
MODEL_REL  = Path("runs/detect/roadyolo/weights/best.pt")
MODEL_SRC  = ROOT_DIR / MODEL_REL
# 解压后模型放在包根目录同级 runs/ 下，与 .env.example 中 MODEL_PATH 一致
MODEL_ARC  = PKG_NAME / MODEL_REL

# ── 排除规则 ──────────────────────────────────────────────
EXCLUDE_DIRS = {
    "node_modules", "__pycache__", ".git", ".vscode",
    "dist", ".cache", "uploads", "websocket",
}
EXCLUDE_FILES = {
    ".env",           # 含密码，不打包
    ".DS_Store",
    "*.pyc",
    "*.pyo",
    "package-lock.json",  # 大且可重新生成
    "build_package.py",   # 打包脚本自身不需要
}
EXCLUDE_EXTS = {".pyc", ".pyo", ".log", ".tmp"}

# ── 需要额外包含的根目录文件 ──────────────────────────────
ROOT_EXTRAS = [
    BASE_DIR / "install.py",
    BASE_DIR / "start.ps1",
    BASE_DIR / "README.md",
    BASE_DIR / "backend" / ".env.example",
]

CHUNK = 1024 * 1024  # 1 MB 分块写入大文件

# ── 必须存在的空目录（占位用 .gitkeep）────────────────────
PLACEHOLDER_DIRS = [
    "backend/uploads",
]


def should_exclude(path: Path) -> bool:
    parts = set(path.parts)
    if parts & EXCLUDE_DIRS:
        return True
    name = path.name
    if name in EXCLUDE_FILES:
        return True
    if path.suffix in EXCLUDE_EXTS:
        return True
    # glob 模式匹配
    for pat in EXCLUDE_FILES:
        if "*" in pat:
            import fnmatch
            if fnmatch.fnmatch(name, pat):
                return True
    return False


def collect_files():
    """收集所有要打包的文件，返回 (本地路径, zip内路径) 列表"""
    entries = []

    # backend 目录
    backend = BASE_DIR / "backend"
    for f in backend.rglob("*"):
        if f.is_file() and not should_exclude(f):
            rel = f.relative_to(BASE_DIR)
            entries.append((f, PKG_NAME / rel))

    # frontend 目录（排除 node_modules）
    frontend = BASE_DIR / "frontend"
    for f in frontend.rglob("*"):
        if f.is_file() and not should_exclude(f):
            rel = f.relative_to(BASE_DIR)
            entries.append((f, PKG_NAME / rel))

    # 根目录额外文件
    for f in ROOT_EXTRAS:
        if f.exists():
            entries.append((f, PKG_NAME / f.name))

    # 模型文件
    if MODEL_SRC.exists():
        entries.append((MODEL_SRC, MODEL_ARC))
        size_mb = MODEL_SRC.stat().st_size / 1024 / 1024
        print(f"  模型文件: {MODEL_SRC}  ({size_mb:.1f} MB)")
    else:
        print(f"  ⚠  模型文件未找到: {MODEL_SRC}")
        print("     将跳过模型，安装后请手动将 best.pt 放到正确路径")

    return entries


def _write_large(zf: zipfile.ZipFile, src: Path, arc: Path, file_index: int, total: int):
    """分块写入大文件并显示进度"""
    file_size = src.stat().st_size
    written = 0
    zinfo = zipfile.ZipInfo.from_file(src, arc)
    zinfo.compress_type = zipfile.ZIP_DEFLATED
    with zf.open(zinfo, "w", force_zip64=True) as dest, open(src, "rb") as fsrc:
        while True:
            chunk = fsrc.read(CHUNK)
            if not chunk:
                break
            dest.write(chunk)
            written += len(chunk)
            file_pct = written / file_size
            overall  = int((file_index + file_pct) / total * 95)
            bar = "█" * (overall // 5) + "░" * (19 - overall // 5)
            mb_done = written / 1024 / 1024
            mb_total = file_size / 1024 / 1024
            print(f"\r  [{bar}] {overall}%  {src.name} {mb_done:.0f}/{mb_total:.0f}MB",
                  end="", flush=True)


def write_zip(entries):
    total = len(entries)
    OUTPUT_ZIP.parent.mkdir(parents=True, exist_ok=True)
    LARGE_THRESHOLD = 10 * 1024 * 1024  # >10MB 用分块写入

    with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        # 写入文件
        for i, (src, arc) in enumerate(entries):
            if src.stat().st_size > LARGE_THRESHOLD:
                _write_large(zf, src, arc, i, total)
            else:
                zf.write(src, arc)
                pct = int((i + 1) / total * 95)
                bar = "█" * (pct // 5) + "░" * (19 - pct // 5)
                print(f"\r  [{bar}] {pct}%  {src.name[:45]:<45}", end="", flush=True)

        # 占位空目录
        for d in PLACEHOLDER_DIRS:
            placeholder = Path(PKG_NAME) / d / ".gitkeep"
            zf.writestr(str(placeholder).replace("\\", "/"), "")

        # 写入版本信息
        info = (
            f"roadyolo-release v{VERSION}\n"
            f"打包时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"文件数量: {total}\n"
            f"\n安装方式:\n"
            f"  1. 解压此 ZIP 包\n"
            f"  2. 进入 {PKG_NAME}/ 目录\n"
            f"  3. 运行: python install.py\n"
            f"\n手动启动:\n"
            f"  PowerShell: .\\start.ps1\n"
        )
        zf.writestr(f"{PKG_NAME}/INSTALL.txt", info)

    print(f"\r  [{'█'*18}] 100%  完成{'':40}")


def print_summary(entries):
    size_mb = OUTPUT_ZIP.stat().st_size / 1024 / 1024
    print()
    print("  ╔══════════════════════════════════════════════╗")
    print("  ║           交付包打包完成                     ║")
    print("  ╠══════════════════════════════════════════════╣")
    print(f"  ║  文件路径: {str(OUTPUT_ZIP)[-40:]:<40} ║")
    print(f"  ║  文件大小: {size_mb:>6.1f} MB{'':30} ║")
    print(f"  ║  包含文件: {len(entries):>5} 个{'':32} ║")
    print("  ╠══════════════════════════════════════════════╣")
    print("  ║  接收方安装步骤:                             ║")
    print(f"  ║    1. 解压 {PKG_NAME}.zip{'':15} ║")
    print("  ║    2. 进入解压目录                           ║")
    print("  ║    3. python install.py  （图形安装向导）    ║")
    print("  ╚══════════════════════════════════════════════╝")
    print()


def main():
    print()
    print("  路面病害智能监管系统 — 交付包打包工具")
    print(f"  版本: v{VERSION}    目标: {OUTPUT_ZIP.name}")
    print()

    if OUTPUT_ZIP.exists():
        ans = input(f"  ⚠  {OUTPUT_ZIP.name} 已存在，覆盖？(y/N): ").strip().lower()
        if ans != "y":
            print("  已取消")
            return

    print("  正在收集文件...")
    entries = collect_files()
    print(f"  共找到 {len(entries)} 个文件，开始压缩...")
    print()

    write_zip(entries)
    print_summary(entries)


if __name__ == "__main__":
    main()
