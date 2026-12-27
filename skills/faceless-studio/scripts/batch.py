#!/usr/bin/env python3
"""Run heavy work for many episodes without overloading the computer.

render   run one render command when no other render is running and the disk has room
work     run a command, and if its service has hit a usage limit, hand the same job to a second command
status   what is rendering, free space and BUSY files, including ones left by a program that died

One render runs at a time per workspace. The lock belongs to the running program, so a crash releases it.

Exit codes: the command's own, or 75 when it is not this job's turn, the disk is short or every service is at its limit."""
import argparse
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time

from studio import MARK, require

LATER = 75
LIMIT = re.compile(r"usage[ _]limit|rate[ _]limit|hit your .{0,40}limit|limit reached|quota exceeded|too many requests", re.I)


def workspace(job):
    job = job.resolve()
    root = job.parents[2]
    require(job.is_dir() and job.parent.name == "episodes" and (root / MARK).is_file(),
            "Supply an episode folder inside a Faceless Studio workspace")
    return root, job


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def log_path(job, kind):
    folder = job / "scratch/logs"
    folder.mkdir(parents=True, exist_ok=True)
    n = 1
    while (folder / f"{kind}-{n}.log").exists():
        n += 1
    return folder / f"{kind}-{n}.log"


def run(cmd, job, log, lock=None, timeout=None):
    """Run without a shell. The render keeps the lock open, so the lock lasts exactly as long as the render."""
    if platform.system() == "Darwin" and shutil.which("caffeinate"):
        cmd = ["caffeinate", "-ims", *cmd]
    with log.open("xb") as out:
        proc = subprocess.Popen(cmd, cwd=job, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                pass_fds=(lock,) if lock is not None else (), start_new_session=True)
        try:
            return proc.wait(timeout=timeout)
        except BaseException:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            raise


def render(a):
    root, job = workspace(a.episode)
    cmd = a.cmd
    require(cmd, "Give the render command after --")
    require(a.need_gb >= 0 and a.keep_gb >= 0 and a.wait >= 0, "Use positive numbers")
    until = time.monotonic() + a.wait * 60
    with (root / ".render.lock").open("a+") as lock:
        while True:
            busy = [str(p) for p in a.respect if p.expanduser().exists()]
            why = f"Another program is using the machine: {busy[0]}" if busy else None
            if not why:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    lock.seek(0)
                    why = f"A render is running: {lock.read().strip() or 'unknown'}"
            if not why:
                break
            if time.monotonic() >= until:
                return dict(started=False, reason=why), LATER
            time.sleep(min(a.poll, max(until - time.monotonic(), 0.05)))
        free = shutil.disk_usage(root).free / 1e9
        if free < a.need_gb + a.keep_gb:
            return dict(started=False, reason=f"{free:.1f} GB free. This render needs {a.need_gb:g} GB and {a.keep_gb:g} GB must stay free."), LATER
        started = dt.datetime.now(dt.timezone.utc).isoformat()
        flag = job / "BUSY"
        require(not flag.exists(), "This episode has a BUSY file. Run status, and leave it alone if you did not write it.")
        with flag.open("x") as f:
            json.dump(dict(pid=os.getpid(), started=started, by="batch.py"), f)
        try:
            lock.seek(0)
            lock.truncate()
            lock.write(f"{job.parent.parent.name}/{job.name} since {started}\n")
            lock.flush()
            log = log_path(job, "render")
            began = time.monotonic()
            code = run(cmd, job, log, lock.fileno(), a.timeout * 60 if a.timeout else None)
            return dict(started=True, exit=code, minutes=round((time.monotonic() - began) / 60, 1), log=str(log),
                        free_gb=round(shutil.disk_usage(root).free / 1e9, 1)), code
        finally:
            flag.unlink(missing_ok=True)


def work(a):
    _, job = workspace(a.episode)
    tries = []
    for text in [a.first, *a.then]:
        cmd = shlex.split(text)
        require(cmd and shutil.which(cmd[0]), f"Not installed: {cmd[0] if cmd else 'empty command'}")
        log = log_path(job, "work")
        try:
            code = run(cmd, job, log, timeout=a.timeout * 60)
        except subprocess.TimeoutExpired:
            tries.append(dict(command=cmd[0], exit=None, log=str(log)))
            return dict(done=False, tries=tries, reason=f"{cmd[0]} ran out of time"), 1
        with log.open("rb") as f:
            f.seek(max(log.stat().st_size - 8000, 0))
            tail = f.read().decode("utf8", "replace")
        out_of_use = bool(code and LIMIT.search(tail))
        tries.append(dict(command=cmd[0], exit=code, usage_limit=out_of_use, log=str(log)))
        if not out_of_use:  # a real failure is not handed on, so a broken job is not run twice
            return dict(done=code == 0, by=cmd[0], tries=tries), code
    return dict(done=False, tries=tries, reason="Every service is at its usage limit. Try again later."), LATER


def status(a):
    root = a.workspace.expanduser().resolve()
    require((root / MARK).is_file(), "Supply the workspace folder")
    running = None
    path = root / ".render.lock"
    if path.exists():
        with path.open("r+") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                running = lock.read().strip()
    rows = []
    for flag in sorted(root.glob("*/episodes/*/BUSY")):
        try:
            pid = json.loads(flag.read_text()).get("pid")
        except (ValueError, AttributeError):
            pid = None
        rows.append(dict(episode=flag.parent.relative_to(root).as_posix(), pid=pid,
                         state="unknown owner" if pid is None else "running" if alive(pid) else "left by a program that ended"))
    return dict(rendering=running, busy=rows, free_gb=round(shutil.disk_usage(root).free / 1e9, 1)), 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("render")
    p.add_argument("episode", type=Path)
    p.add_argument("--need-gb", type=float, required=True, help="Space this render will use")
    p.add_argument("--keep-gb", type=float, default=10, help="Space that must stay free")
    p.add_argument("--wait", type=float, default=0, help="Minutes to wait for a turn")
    p.add_argument("--poll", type=float, default=15, help="Seconds between looks while waiting")
    p.add_argument("--timeout", type=float, help="Stop the render after this many minutes")
    p.add_argument("--respect", type=Path, action="append", default=[], help="Another program's lock file. Wait while it exists, never touch it.")
    p.epilog = "Put the render command after --"
    p = sub.add_parser("work")
    p.add_argument("episode", type=Path)
    p.add_argument("--first", required=True, help="Command to try first, as one quoted string")
    p.add_argument("--then", action="append", default=[], help="Command that takes over at a usage limit")
    p.add_argument("--timeout", type=float, default=240, help="Minutes")
    sub.add_parser("status").add_argument("workspace", type=Path)
    given = sys.argv[1:]
    cut = given.index("--") if "--" in given else len(given)  # everything after the first -- belongs to the render
    a = parser.parse_args(given[:cut])
    a.cmd = given[cut + 1:]
    require(a.command == "render" or not a.cmd, "Only render takes a command after --")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    out, code = dict(render=render, work=work, status=status)[a.command](a)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(code if code >= 0 else 128 - code)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, IndexError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Stopped • {error}")
