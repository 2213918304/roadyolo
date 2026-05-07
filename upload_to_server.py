"""
SSH/SFTP 上传脚本 - 将本地 roadyolo 项目同步到服务器

Usage:
    python upload_to_server.py                    # 上传全部文件
    python upload_to_server.py --files train.py   # 仅上传指定文件
    python upload_to_server.py --dry-run          # 模拟上传（不实际传输）

依赖: pip install paramiko
"""

import os
import sys
import time
import hashlib
import argparse
import threading
from pathlib import Path
from datetime import datetime

# Windows 控制台编码修复
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

try:
    import paramiko
except ImportError:
    print("❌ 缺少 paramiko 库，请运行: pip install paramiko")
    sys.exit(1)


# ── 配置 ──────────────────────────────────────────────────
SSH_CONFIG = {
    "host": "100.95.185.218",
    "port": 22,
    "username": "qingjiao",
    "password": "qingjiao",
}

# 本地项目根目录
LOCAL_ROOT = Path(__file__).parent.resolve()

# 服务器目标目录
REMOTE_ROOT = "/home/qingjiao/roadyolo"

# 需要排除的文件/目录
EXCLUDE_PATTERNS = [
    "__pycache__",
    "*.pyc",
    "*.pyo",
    ".git",
    ".DS_Store",
    "*.log",
    "node_modules",
    ".venv",
    "venv",
    "output/",
    "*.weights",
    "runs/",
    "data/",
]


def should_exclude(path: str) -> bool:
    """检查路径是否应该排除."""
    path_lower = path.lower()
    for pattern in EXCLUDE_PATTERNS:
        if pattern.endswith("/"):
            # 目录
            if path_lower.startswith(pattern.rstrip("/").lower()):
                return True
        elif "*" in pattern:
            # 通配符
            import fnmatch
            if fnmatch.fnmatch(path_lower, pattern.lower()):
                return True
        else:
            if pattern.lower() in path_lower:
                return True
    return False


def get_file_md5(filepath: Path) -> str:
    """计算文件 MD5."""
    if not filepath.exists() or not filepath.is_file():
        return ""
    try:
        with open(filepath, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()
    except Exception:
        return ""


def get_remote_file_md5(sftp, remote_path: str) -> str:
    """获取远程文件 MD5."""
    try:
        with sftp.open(remote_path, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()
    except Exception:
        return ""


# Emoji 替换（Windows 兼容）
EMOJI_MAP = {
    "🔌": "[连接]",
    "✅": "[OK]",
    "❌": "[错误]",
    "📁": "[目录]",
    "📂": "[文件夹]",
    "📤": "[上传]",
    "🚀": "[开始]",
    "👋": "[完成]",
    "⚠️": "[警告]",
}


def _(s: str) -> str:
    """Windows 兼容的 emoji 替换."""
    if sys.platform == "win32":
        for e, r in EMOJI_MAP.items():
            s = s.replace(e, r)
    return s


def format_size(size_bytes: int) -> str:
    """格式化文件大小."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


class UploadProgress:
    """上传进度追踪."""

    def __init__(self, total_files: int):
        self.total_files = total_files
        self.completed = 0
        self.failed = 0
        self.total_size = 0
        self.uploaded_size = 0
        self.start_time = time.time()
        self.lock = threading.Lock()

    def update(self, filename: str, size: int, success: bool = True):
        with self.lock:
            self.completed += 1
            if success:
                self.uploaded_size += size
            else:
                self.failed += 1

            elapsed = time.time() - self.start_time
            speed = self.uploaded_size / elapsed if elapsed > 0 else 0

            pct = self.completed / self.total_files * 100 if self.total_files > 0 else 0

            print(
                f"\r  📤 [{pct:5.1f}%] {self.completed}/{self.total_files} "
                f"({self.failed} failed) | {format_size(speed)}/s | {filename[:40]}",
                end="", flush=True
            )

    def finish(self):
        elapsed = time.time() - self.start_time
        print(f"\n\n  ✅ 完成! 耗时 {elapsed:.1f}s | 失败 {self.failed} 个文件")


def connect_ssh():
    """建立 SSH 连接."""
    print(f"  [连接] {SSH_CONFIG['host']}:{SSH_CONFIG['port']} ...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(
        SSH_CONFIG["host"],
        port=SSH_CONFIG["port"],
        username=SSH_CONFIG["username"],
        password=SSH_CONFIG["password"],
        timeout=30,
    )
    print("  [OK] 连接成功!")
    return client


def get_sftp(client):
    """获取 SFTP 会话 (兼容新旧 paramiko)."""
    try:
        # 新版本 paramiko
        return client.open_sftp()
    except AttributeError:
        # 旧版本
        transport = client.get_transport()
        return transport.open_sftp()


def ensure_remote_dir(sftp, remote_dir: str):
    """确保远程目录存在."""
    try:
        sftp.stat(remote_dir)
    except FileNotFoundError:
        parent = os.path.dirname(remote_dir.rstrip("/"))
        if parent and parent != "/":
            ensure_remote_dir(sftp, parent)
        try:
            sftp.mkdir(remote_dir)
            print(f"  📁 创建目录: {remote_dir}")
        except Exception:
            pass


def upload_file(sftp, local_path: Path, remote_path: str, progress: UploadProgress, dry_run: bool = False):
    """上传单个文件."""
    if dry_run:
        print(f"  [DRY-RUN] {local_path} → {remote_path}")
        progress.update(str(local_path), local_path.stat().st_size, True)
        return True

    try:
        # 确保远程目录存在
        remote_dir = os.path.dirname(remote_path)
        if remote_dir:
            ensure_remote_dir(sftp, remote_dir)

        # 检查是否需要上传（比较 MD5）
        local_md5 = get_file_md5(local_path)
        try:
            remote_md5 = get_remote_file_md5(sftp, remote_path)
            if local_md5 and local_md5 == remote_md5:
                # 文件相同，跳过
                progress.update(str(local_path), 0, True)
                return True
        except Exception:
            pass

        # 上传文件
        sftp.put(str(local_path), remote_path)
        progress.update(str(local_path), local_path.stat().st_size, True)
        return True

    except Exception as e:
        print(f"\n  ❌ 上传失败 {local_path}: {e}")
        progress.update(str(local_path), 0, False)
        return False


def scan_local_files(local_root: Path) -> list:
    """扫描本地文件列表."""
    files = []
    for root, dirs, filenames in os.walk(local_root):
        # 排除目录
        dirs[:] = [d for d in dirs if not should_exclude(os.path.join(root, d))]

        for filename in filenames:
            full_path = Path(root) / filename
            rel_path = full_path.relative_to(local_root)

            # 跳过排除的文件
            if should_exclude(str(rel_path)):
                continue

            files.append({
                "local": full_path,
                "remote": f"{REMOTE_ROOT}/{rel_path}",
                "rel": str(rel_path),
            })

    return files


def upload_all(sftp, files: list, dry_run: bool = False):
    """上传所有文件."""
    progress = UploadProgress(len(files))

    print(f"\n  📂 共 {len(files)} 个文件待上传\n")

    for f in files:
        upload_file(sftp, f["local"], f["remote"], progress, dry_run)

    progress.finish()
    return progress.failed



def main():
    parser = argparse.ArgumentParser(description="SSH 上传脚本")
    parser.add_argument("--files", nargs="+", help="仅上传指定文件")
    parser.add_argument("--dry-run", action="store_true", help="模拟上传（不实际传输）")
    parser.add_argument("--force", action="store_true", help="强制上传所有文件（忽略 MD5）")
    args = parser.parse_args()

    print("="*60)
    print("  🚀 roadyolo 项目 - SSH 上传工具")
    print(f"  本地: {LOCAL_ROOT}")
    print(f"  服务器: {SSH_CONFIG['username']}@{SSH_CONFIG['host']}:{REMOTE_ROOT}")
    print("="*60)

    if args.dry_run:
        print("\n  ⚠️  DRY-RUN 模式（仅显示不上传）\n")

    # 扫描文件
    if args.files:
        files = []
        for f in args.files:
            local_path = LOCAL_ROOT / f
            if local_path.exists():
                files.append({
                    "local": local_path,
                    "remote": f"{REMOTE_ROOT}/{f}",
                    "rel": f,
                })
            else:
                print(f"  ⚠️  文件不存在: {f}")
        if not files:
            print("  ❌ 没有找到要上传的文件")
            return
    else:
        print("\n  📂 扫描本地文件 ...")
        files = scan_local_files(LOCAL_ROOT)
        print(f"  ✅ 找到 {len(files)} 个文件")

    # 连接
    if not args.dry_run:
        client = connect_ssh()
        sftp = get_sftp(client)
    else:
        client = None
        sftp = None

    try:
        # 上传
        failed = upload_all(sftp, files, args.dry_run)


    finally:
        if sftp:
            sftp.close()
        if client:
            client.close()

    print("\n  👋 上传完成!")


if __name__ == "__main__":
    main()