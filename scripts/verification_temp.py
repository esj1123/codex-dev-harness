"""Lifetime of a fresh, private verification directory."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import uuid


def default_parent() -> Path:
    if os.name != "nt":
        return Path(tempfile.gettempdir())
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return Path(os.environ["RUNNER_TEMP"])
    return Path(r"D:\Codex\_tmp")


def identity(path: Path) -> tuple:
    info = path.lstat()
    if not info.st_ino or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Unknown identity or reparse point: {path}")
    key = (info.st_dev, info.st_ino, getattr(info, "st_birthtime_ns", 0))
    if stat.S_ISDIR(info.st_mode):
        return key
    if stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
        with path.open("rb") if os.name != "nt" else open(path, "rb", opener=_open_for_hash) as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())):
                raise ValueError(f"Verification file changed: {path}")
            digest = hashlib.file_digest(stream, "sha256").digest()
        return (*key, info.st_size, info.st_mtime_ns, digest)
    raise ValueError(f"Link or unsupported entry: {path}")


def _parents(root: Path):
    if os.name == "nt" and default_parent() not in root.parents:
        raise ValueError(f"Outside verification parent: {root}")
    return {p: identity(p) for p in reversed(root.parents)}


def _inventory(root: Path):
    entries = {}

    def visit(path):
        key = identity(path)
        if (path.name.lower() == ".git" and len(key) != 3) or (
            path.parent.name.lower() == ".git" and path.name.lower() == "worktrees"
        ):
            raise ValueError(f"Worktree metadata: {path}")
        entries[path] = key
        if len(key) == 3:
            for child in sorted(path.iterdir(), key=lambda p: p.name):
                visit(child)

    visit(root)
    return entries


def _proof(parents, entries):
    return hashlib.sha256(repr((parents, entries)).encode("utf-8")).hexdigest()


def _check(path, expected):
    if identity(path) != expected:
        raise ValueError(f"Verification path changed: {path}")


if os.name == "nt":
    import ctypes
    from ctypes import wintypes
    import msvcrt

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _open = _kernel.CreateFileW
    _open.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                      wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    _open.restype = wintypes.HANDLE
    _dispose = _kernel.SetFileInformationByHandle
    _dispose.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _close = _kernel.CloseHandle
    _close.argtypes = [wintypes.HANDLE]

    def _open_for_hash(path, flags):
        # Share with the pinned deletion handle, but not concurrent writers.
        handle = _open(path, 0x80000000, 5, None, 3, 0x00200000, None)
        if handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            _close(handle)
            raise


def _remove_windows(parents, entries):
    # Pin the complete ancestor chain without FILE_SHARE_DELETE. Disposition
    # targets the rechecked handle, never a second lookup by mutable name.
    children = {}
    for path in (*parents, *entries):
        children.setdefault(path.parent, []).append(path)

    def visit(path):
        access = 0x80 if path in parents else 0x10000 | 0x180
        share = 3 if path in parents or len(entries[path]) == 3 else 1
        handle = _open(str(path), access, share, None, 3, 0x02200000, None)
        if handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            _check(path, parents.get(path) or entries[path])
            for child in children.get(path, ()):
                if child != path:
                    visit(child)
            if path in entries:
                _check(path, entries[path])
                # FileDispositionInfoEx: delete, including read-only Git objects.
                flags = wintypes.DWORD(0x11)
                if not _dispose(handle, 21, ctypes.byref(flags), ctypes.sizeof(flags)):
                    raise ctypes.WinError(ctypes.get_last_error())
        finally:
            _close(handle)

    visit(next(iter(parents)))


def _remove(parents, entries):
    root = next(iter(entries))
    if os.name == "nt":
        _remove_windows(parents, entries)
    else:
        for path, expected in reversed(entries.items()):
            for ancestor in reversed(path.parents):
                _check(ancestor, parents.get(ancestor) or entries[ancestor])
            _check(path, expected)
            if len(expected) == 3:
                path.rmdir()
            else:
                path.unlink()
    if os.path.lexists(root):
        raise ValueError(f"Verification path still present: {root}")


class RunTree:
    def __init__(self, path: Path):
        if not path.is_absolute() or ".." in path.parts:
            raise ValueError("Verification path must be absolute")
        self.path = path
        self.parents = _parents(path)
        path.mkdir(mode=0o700, exist_ok=False)
        self.key = identity(path)
        self.children = {}
        self.finished = {}

    def finish_fixture(self, child):
        _check(self.path, self.key)
        _check(child, self.children[child])
        self.finished.update(_inventory(child))

    def register(self, child: Path):
        _check(self.path, self.key)
        if child.parent != self.path or child in self.children:
            raise ValueError(f"Not a new run child: {child}")
        self.children[child] = identity(child)
        return child

    def seal(self, expected=None):
        if self.parents != _parents(self.path):
            raise ValueError("Verification parent changed")
        _check(self.path, self.key)
        if set(self.path.iterdir()) != self.children.keys():
            raise ValueError("Unregistered verification entry")
        for child, key in self.children.items():
            _check(child, key)
        entries = _inventory(self.path)
        if self.finished and entries != {self.path: self.key, **self.finished}:
            raise ValueError("Fixture inventory changed after teardown")
        if expected is not None and set(entries) != expected | {self.path}:
            raise ValueError("Unexpected render output")
        return _proof(self.parents, entries)

    def finish(self, proof: str, *, deferred: bool):
        if proof != self.seal():
            raise ValueError("Verification tree changed")
        if deferred:
            print(f"HARNESS-SEALED:{proof}", flush=True)
        else:
            close_runs([(self.path, proof)])


def close_runs(runs):
    checked = []
    for root, proof in runs:
        parents = _parents(root)
        entries = _inventory(root)
        if _proof(parents, entries) != proof:
            raise ValueError(f"Verification tree changed: {root}")
        checked.append((parents, entries))
    for parents, entries in checked:
        _remove(parents, entries)


def fresh_path(prefix: str) -> Path:
    return default_parent() / f"{prefix}-{uuid.uuid4().hex}"


if __name__ == "__main__":
    pairs = iter(sys.argv[1:])
    runs = [(Path(p), proof) for p, proof in zip(pairs, pairs, strict=True)]
    if not runs or any(
        not p.is_absolute() or ".." in p.parts
        or not re.fullmatch(r"pytest-(core|full|routine)-\d+-[0-9a-f]{32}(-eval|-report)?", p.name)
        for p, _ in runs
    ):
        raise SystemExit("Invalid verification scope")
    close_runs(runs)
