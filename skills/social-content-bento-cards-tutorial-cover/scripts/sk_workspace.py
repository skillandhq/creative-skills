"""Skilland scaffold: output folder, staging and console helpers (copy into <skill>/scripts/).

Purpose
- Check that the output folder can be written before rendering, so a
  read-only or occupied folder costs no request and no task count.
- Write results into a hidden staging folder and move them into place only
  when the whole run succeeded: a failed run never leaves files that look done.
- Print safely on legacy Windows consoles; stop with a clear English message
  and the same-task-ID retry hint.

What to change
- Nothing in this file. Typical use in the entry script:
    problem = output_problem(args.out)            # before rendering
    if problem: return fail(problem)
    # local render
    with Staging(args.out) as stage:              # write into stage.path
        ...                                       # raise to discard everything
    # leaving the block moves files into args.out

Licence records

"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path


def console(text: str, err: bool = False) -> None:
    stream = sys.stderr if err else sys.stdout
    encoding = stream.encoding or "utf-8"
    print(str(text).encode(encoding, errors="replace").decode(encoding), file=stream, flush=True)


def fail(message: str, task: str | None = None, code: int = 2) -> int:
    """Print the problem (plus the retry hint when a task already exists) and return `code`."""
    if task:
        message += "\nFix this, then rerun the same command."
    console(message, err=True)
    return code


def _nearest_existing(path: Path) -> Path | None:
    for candidate in [path] + list(path.parents):
        if candidate.exists():
            return candidate
    return None


def _probe_write(folder: Path) -> str | None:
    try:
        handle, name = tempfile.mkstemp(prefix=".sk-write-", dir=str(folder))
        os.close(handle)
        os.remove(name)
        return None
    except OSError as error:
        return error.strerror or error.__class__.__name__


def output_problem(out, allow_existing: bool = False) -> str | None:
    """Return an English problem description, or None if `out` can be written.

    Nothing is created: a missing folder is judged by its nearest existing parent.
    By default the folder must be new or empty so earlier results are never mixed in.
    """
    if out is None:
        return "No output folder given."
    target = Path(out).expanduser().resolve()
    if target.exists() and not target.is_dir():
        return "The output path %s is a file. Choose a folder." % target
    if target.is_dir() and not allow_existing:
        try:
            if any(target.iterdir()):
                return "The output folder %s is not empty. Choose a new or empty folder." % target
        except OSError as error:
            return "The output folder %s cannot be read (%s)." % (target, error.strerror)
    base = _nearest_existing(target)
    if base is None or not base.is_dir():
        return "The output folder %s cannot be created: no existing parent folder." % target
    reason = _probe_write(base)
    if reason:
        return ("The output folder %s cannot be written (%s). Choose a folder you can write to, "
                "for example one inside your workspace." % (target, reason))
    return None


def _remove_tree(path: Path, attempts: int = 5) -> None:
    for attempt in range(attempts):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.2 * (attempt + 1))
    shutil.rmtree(path, ignore_errors=True)


class Staging:
    """Context manager: build results in `<parent>/.<name>.partial-XXXX`, publish on success."""

    def __init__(self, out, allow_existing: bool = False):
        self.target = Path(out).expanduser().resolve()
        self.allow_existing = allow_existing
        self.path: Path | None = None
        self.published: list[Path] = []

    def __enter__(self) -> "Staging":
        self.target.parent.mkdir(parents=True, exist_ok=True)
        self.path = Path(tempfile.mkdtemp(prefix="." + self.target.name + ".partial-", dir=str(self.target.parent)))
        return self

    def __exit__(self, kind, value, trace) -> bool:
        assert self.path is not None
        try:
            if kind is None:
                self._publish()
        finally:
            _remove_tree(self.path)
        return False

    def _publish(self) -> None:
        assert self.path is not None
        if not self.target.exists():
            os.replace(self.path, self.target)
            self.path.mkdir()
            self.published = sorted(p for p in self.target.rglob("*") if p.is_file())
            return
        if any(self.target.iterdir()) and not self.allow_existing:
            raise FileExistsError("The output folder %s is no longer empty." % self.target)
        for item in sorted(self.path.iterdir()):
            destination = self.target / item.name
            if destination.is_dir():
                _remove_tree(destination)
            os.replace(item, destination)
        self.published = sorted(p for p in self.target.rglob("*") if p.is_file())


def inside_git(path) -> Path | None:
    """Return the Git checkout containing `path`, if any (for warnings, never to refuse)."""
    here = Path(path).expanduser().resolve()
    for candidate in [here] + list(here.parents):
        if (candidate / ".git").exists():
            return candidate
    return None
