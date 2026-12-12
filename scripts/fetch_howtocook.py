"""下载 HowToCook 菜谱仓库到 data/raw/HowToCook。"""

import subprocess
from datetime import date
from pathlib import Path

REPO_URL = "https://github.com/Anduin2017/HowToCook.git"
DEST = Path("data/raw/HowToCook")


def main() -> int:
    if DEST.exists():
        print(f"已存在，跳过下载：{DEST}")
    else:
        DEST.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--filter=blob:none",
                "--sparse",
                REPO_URL,
                str(DEST),
            ],
            check=True,
        )
        subprocess.run(
            ["git", "sparse-checkout", "set", "dishes"],
            cwd=DEST,
            check=True,
        )

    fetched = DEST / "FETCHED.txt"
    fetched.write_text(
        f"source: {REPO_URL}\ndate: {date.today().isoformat()}\n",
        encoding="utf-8",
    )
    print(f"完成：{DEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
