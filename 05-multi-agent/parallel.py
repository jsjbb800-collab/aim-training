"""Launch two local model sessions on separate branches at the same base."""
from pathlib import Path
import subprocess
import sys
import time
from team import BRIEFS, ROLES, LIMITS

def git(path, *args):
    return subprocess.check_output(["git", *args], cwd=path, text=True).strip()


def launch(paths):
    if len(paths) != len(ROLES) or len(paths) > LIMITS["workers"]:
        raise ValueError("two worktrees required")
    base = git(paths[0], "rev-parse", "HEAD")
    for role, root in zip(ROLES, paths):
        if (git(root, "branch", "--show-current") != BRIEFS[role]["branch"]
                or git(root, "rev-parse", "HEAD") != base or git(root, "status", "--porcelain")):
            raise ValueError("expected clean role branch at common base")
    deadline = time.monotonic() + LIMITS["seconds_per_session"]
    children = []
    try:
        for role, root in zip(ROLES, paths):
            children.append(subprocess.Popen([sys.executable, "-B", "team.py", role],
                                             cwd=root / "05-multi-agent"))
        for child in children:
            if child.wait(timeout=max(0, deadline-time.monotonic())):
                raise RuntimeError("escalate failed session")
    finally:
        for child in children:
            if child.poll() is None:
                child.kill()
                child.wait()
    for role, root in zip(ROLES, paths):
        files = git(root, "status", "--porcelain", "-uall")
        if files != "?? 05-multi-agent/" + BRIEFS[role]["write"]:
            raise RuntimeError(files)
    print("parallel sessions complete", base)


if __name__ == "__main__":
    launch([Path(p).resolve() for p in sys.argv[1:]])
