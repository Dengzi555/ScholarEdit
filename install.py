"""Interactive local installation. Does not edit the host's global settings."""
import argparse
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parent / "scholaredit"
sys.path.insert(0, str(SOURCE / "scripts"))
import preferences


def install(host, setup=False):
    root = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex") if host == "codex" else Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home()/".claude")
    dest = root / "skills" / SOURCE.name
    if dest.is_symlink() or (dest.exists() and not (dest/"SKILL.md").is_file()):
        raise ValueError(f"目标目录存在且无法识别，未覆盖。{dest}")
    data = preferences.wizard() if setup or not preferences.PROFILE.exists() else preferences.load()
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SOURCE, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        print("安装完成", dest)
    else:
        print("已安装，保留现有文件。", dest)
    if setup or not preferences.PROFILE.exists():
        preferences.save(data)
    print("设置保存在", preferences.PROFILE)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--host", choices=("codex", "claude"))
    p.add_argument("--setup", action="store_true", help="重新设置个人选项")
    args = p.parse_args()
    try:
        install(args.host or preferences.choose("安装到哪个工具？", {"codex": "Codex", "claude": "Claude Code"}), args.setup)
    except (ValueError, OSError, EOFError, KeyboardInterrupt) as e:
        sys.exit("安装未完成。 " + str(e))
