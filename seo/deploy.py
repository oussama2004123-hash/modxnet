#!/usr/bin/env python3
"""Upgrade or restore the catalog module on a Linux VPS, without loading page bodies."""
import fcntl
import os
import re
import stat
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

# Release metadata for the two public listing templates.
TARGETS = {
    'index.html': (31364, 'd10da83db5ab2ea9ed34e7697b9cb592263152ce'),
    'all-games.html': (16702, '3f2ad5e8bde6f7d1f0599cf685520ac57f587111'),
}
MARKERS = (b'<script id="mx-catalog-links-v1" type="module">',
           b'<script id="mx-catalog-links-v2" type="module">')
END = b'</script>\n'


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(['git', *args], stderr=subprocess.DEVNULL)


def trailer(fd, size):
    # Only accept literal closing tags and surrounding ASCII whitespace.
    # Stop at the start of the closing body tag. Never parse the page.
    cursor = size
    for tag in (b'</html>', b'</body>'):
        while cursor > 0 and size - cursor < 256 and os.pread(fd, 1, cursor - 1) in (b' ', b'\r', b'\n', b'\t'):
            cursor -= 1
        for char in reversed(tag):
            cursor -= 1
            require(cursor >= 0 and os.pread(fd, 1, cursor).lower() == bytes([char]),
                    'Unsupported HTML ending. No guessing.')
    return cursor


def transfer(src, dest, start, length):
    # Linux kernel-to-kernel copying. No template data passes through Python.
    while length:
        count = os.sendfile(dest, src, start, length)
        require(count > 0, 'Short file transfer.')
        start += count
        length -= count


def signature(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def inspect_target(path, fd, hooks):
    info = os.fstat(fd)
    size, blob = TARGETS[path.name]
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'Expected a regular, unshared template.')
    active = next((h for h in (b'', *hooks) if size + len(h) == info.st_size), None)
    require(active is not None, 'Unexpected template size: ' + path.name)
    require(git('rev-parse', 'HEAD:' + path.name).decode().strip() == blob,
            'Different template revision: ' + path.name)
    require(git('rev-parse', ':' + path.name).decode().strip() == blob,
            'Staged template changes: ' + path.name)
    pos = trailer(fd, info.st_size)
    if active:
        pos -= len(active)
        require(pos > 0, 'Unexpected insertion point.')
        for offset, value in enumerate(active):
            require(os.pread(fd, 1, pos + offset) == bytes([value]),
                    'Different local change detected. Not overwriting it.')
    return (path, fd, info, pos, active)


def stage(record, desired, stack):
    path, fd, info, pos, active = record
    out, tmp = tempfile.mkstemp(dir=path.parent, prefix='.mx-catalog-', suffix='.tmp')
    tmp = Path(tmp)
    stack.callback(lambda: tmp.unlink() if tmp.exists() else None)
    try:
        transfer(fd, out, 0, pos)
        if desired:
            require(os.write(out, desired) == len(desired), 'Incomplete hook write.')
        start = pos + len(active)
        transfer(fd, out, start, info.st_size - start)
        expected = TARGETS[path.name][0] + len(desired)
        require(os.fstat(out).st_size == expected, 'Unexpected result size.')
        if (os.geteuid(), os.getegid()) != (info.st_uid, info.st_gid):
            os.fchown(out, info.st_uid, info.st_gid)
        os.fchmod(out, stat.S_IMODE(info.st_mode))
        for key in os.listxattr(fd):
            if key == 'system.posix_acl_access' or key == 'security.selinux':
                value = os.getxattr(fd, key)
                if key not in os.listxattr(out) or os.getxattr(out, key) != value:
                    os.setxattr(out, key, value)
            else:
                require(False, 'Custom file metadata present. Stopped safely.')
        os.fsync(out)
    finally:
        os.close(out)
    return tmp


def update(root, hooks, action):
    require(len(hooks) == 2 and len(hooks[0]) != len(hooks[1]), 'Invalid upgrade pair.')
    for hook, start in zip(hooks, MARKERS):
        require(hook.startswith(start) and hook.endswith(END) and hook.count(b'\n') == 1
                and hook.lower().count(b'</script') == 1 and len(hook) < 16000, 'Invalid catalog module.')
    require(action in ('apply', 'rollback', 'remove'), 'Invalid action.')

    def target(active):
        if action == 'apply':
            return hooks[1]
        if action == 'rollback' and active:
            return hooks[0]
        return b''

    with ExitStack() as stack:
        directory = os.open(root, os.O_DIRECTORY | os.O_RDONLY)
        stack.callback(os.close, directory)
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        records = []
        for name in TARGETS:
            path = root / name
            fd = os.open(path, os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK)
            stack.callback(os.close, fd)
            records.append(inspect_target(path, fd, hooks))
        changes = [(r, stage(r, target(r[4]), stack)) for r in records if r[4] != target(r[4])]
        if not changes:
            return False
        # Keep original inodes open. A failed second replacement is reversed
        # using the same kernel transfer, with no persistent backup files.
        pending = []
        try:
            for record, tmp in changes:
                path, _, info, _, _ = record
                require(signature(os.lstat(path)) == signature(info), 'File changed while staging.')
                os.replace(tmp, path)
                pending.append(record)
            os.fsync(directory)
            for path, _, _, _, original in records:
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                stack.callback(os.close, fd)
                require(inspect_target(path, fd, hooks)[4] == target(original), 'Post-install check failed.')
        except BaseException:
            for record in reversed(pending):
                os.replace(stage(record, record[4], stack), record[0])
            os.fsync(directory)
            raise
    return True


def main():
    labels = {'apply': 'APPLIED V2', 'rollback': 'RESTORED V1', 'remove': 'REMOVED'}
    require(len(sys.argv) == 3 and re.fullmatch('[0-9a-f]{40}', sys.argv[1])
            and sys.argv[2] in labels, 'Expected release SHA and apply, rollback or remove.')
    root = Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve()
    os.chdir(root)
    hooks = tuple(git('cat-file', 'blob', sys.argv[1] + ':seo/' + name)
                  for name in ('catalog-hook-v1.html', 'catalog-hook.html'))
    action = sys.argv[2]
    changed = update(root, hooks, action)
    print(labels[action] if changed else 'ALREADY IN REQUESTED STATE',
          '- both catalog templates checked.')


if __name__ == '__main__':
    try:
        main()
    except ValueError as exc:
        sys.exit('STOP: ' + str(exc))
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit('STOP: deployment failed (' + type(exc).__name__ + '). Check permissions, Git checkout and disk space.')
