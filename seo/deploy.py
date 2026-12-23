#!/usr/bin/env python3
"""Install or remove the catalog module on a Linux VPS, without loading page bodies."""
import fcntl
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

# Release metadata for the two public listing templates.
TARGETS = {
    'index.html': (31364, 'd10da83db5ab2ea9ed34e7697b9cb592263152ce'),
    'all-games.html': (16702, '3f2ad5e8bde6f7d1f0599cf685520ac57f587111'),
}
START = b'<script id="mx-catalog-links-v1" type="module">'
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


def inspect_target(path, fd, hook):
    info = os.fstat(fd)
    size, blob = TARGETS[path.name]
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'Expected a regular, unshared template.')
    require(info.st_size in (size, size + len(hook)), 'Unexpected template size: ' + path.name)
    require(git('rev-parse', 'HEAD:' + path.name).decode().strip() == blob,
            'Different template revision: ' + path.name)
    require(git('rev-parse', ':' + path.name).decode().strip() == blob,
            'Staged template changes: ' + path.name)
    pos = trailer(fd, info.st_size)
    active = info.st_size != size
    if active:
        pos -= len(hook)
        require(pos > 0, 'Unexpected insertion point.')
        for offset, value in enumerate(hook):
            require(os.pread(fd, 1, pos + offset) == bytes([value]),
                    'Different local change detected. Not overwriting it.')
    return (path, fd, info, pos, active)


def stage(record, hook, enable, stack):
    path, fd, info, pos, active = record
    out, tmp = tempfile.mkstemp(dir=path.parent, prefix='.mx-catalog-', suffix='.tmp')
    tmp = Path(tmp)
    stack.callback(lambda: tmp.unlink() if tmp.exists() else None)
    try:
        transfer(fd, out, 0, pos)
        if enable:
            require(os.write(out, hook) == len(hook), 'Incomplete hook write.')
        start = pos + (len(hook) if active else 0)
        transfer(fd, out, start, info.st_size - start)
        expected = TARGETS[path.name][0] + (len(hook) if enable else 0)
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


def update(root, hook, enable):
    require(hook.startswith(START) and hook.endswith(END) and hook.count(b'\n') == 1
            and hook.lower().count(b'</script') == 1 and len(hook) < 16000, 'Invalid catalog module.')
    with ExitStack() as stack:
        directory = os.open(root, os.O_DIRECTORY | os.O_RDONLY)
        stack.callback(os.close, directory)
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        records = []
        for name in TARGETS:
            path = root / name
            fd = os.open(path, os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK)
            stack.callback(os.close, fd)
            records.append(inspect_target(path, fd, hook))
        changes = [(r, stage(r, hook, enable, stack)) for r in records if r[4] != enable]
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
            for path, *_ in records:
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                stack.callback(os.close, fd)
                require(inspect_target(path, fd, hook)[4] == enable, 'Post-install check failed.')
        except BaseException:
            for record in reversed(pending):
                os.replace(stage(record, hook, record[4], stack), record[0])
            os.fsync(directory)
            raise
    return True


def pm2_table(text):
    """Read only numeric IDs/PIDs and state from the PM2 app table."""
    columns = None
    pairs = []
    text = re.sub(r'\x1b\[[0-9;]*m', '', text)
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith(('│', '|')):
            continue
        values = [part.strip().lower() for part in line.strip('│|').replace('|', '│').split('│')]
        if values and values[0] == 'id':
            columns = None
            if all(key in values for key in ('name', 'pid', 'status')):
                columns = (values.index('pid'), values.index('status'))
            continue
        if not columns or len(values) <= max(columns):
            continue
        app_id, pid, state = values[0], values[columns[0]], values[columns[1]]
        if state == 'online' and re.fullmatch('[0-9]+', app_id) and re.fullmatch('[1-9][0-9]*', pid):
            pairs.append((app_id, pid))
    return pairs


def belongs_to_project(root, pid):
    proc = Path('/proc') / pid
    try:
        return ((proc / 'cwd').resolve(strict=True) == root
                and (proc / 'exe').resolve(strict=True).name in ('node', 'nodejs'))
    except (OSError, RuntimeError):
        return False


def metadata(*cmd):
    return subprocess.check_output(cmd, timeout=10, stderr=subprocess.DEVNULL,
                                   encoding='utf-8', errors='replace')


def find_server(root):
    """An eligible target must be a unique live Node listener in this checkout."""
    pm2_home = Path(os.environ.get('PM2_HOME', Path.home() / '.pm2'))
    try:
        if not (pm2_home / 'rpc.sock').is_socket() or not shutil.which('pm2'):
            return None, 'PM2 unavailable for this user'
        entries = pm2_table(metadata('pm2', 'ls', '--no-color'))
        if not entries:
            return None, 'no online PM2 entries with a PID'
        if not shutil.which('ss'):
            return None, 'listener check unavailable'
        # Listening sockets only. No HTTP requests, active connections or logs.
        listening = set(re.findall(r'\bpid=([1-9][0-9]*)\b', metadata('ss', '-H', '-ltnp')))
        in_project = [(i, pid) for i, pid in entries if belongs_to_project(root, pid)]
        matches = [(i, pid) for i, pid in in_project if pid in listening]
        if len(matches) != 1:
            return None, 'PM2 online={}, project Node={}, project listeners={}'.format(
                len(entries), len(in_project), len(matches))
        target = matches[0]
        if sum(i == target[0] or pid == target[1] for i, pid in entries) != 1:
            return None, 'ambiguous PM2 identity'
        return target, ''
    except (OSError, subprocess.SubprocessError):
        return None, 'service metadata unavailable'


def attempt_reload(root, before):
    target, reason = before
    if target is None:
        return 'RELOAD SKIPPED - ' + reason
    current, _ = find_server(root)
    if current != target:
        return 'RELOAD SKIPPED - process changed during deployment'
    app_id, old_pid = target
    try:
        subprocess.run(['pm2', 'reload', app_id], check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=45)
    except (OSError, subprocess.SubprocessError):
        return 'RELOAD UNCONFIRMED - PM2 id ' + app_id
    previous = None
    for _ in range(6):
        time.sleep(1)
        current, _ = find_server(root)
        if current and current == previous and current[0] == app_id and current[1] != old_pid:
            return 'RELOADED PM2 id ' + app_id + ' - new listening process verified.'
        previous = current
    return 'RELOAD UNCONFIRMED - no stable new listener for PM2 id ' + app_id


def main():
    require(len(sys.argv) == 3 and re.fullmatch('[0-9a-f]{40}', sys.argv[1])
            and sys.argv[2] in ('apply', 'rollback'), 'Expected release SHA and apply or rollback.')
    root = Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve()
    os.chdir(root)
    hook = git('cat-file', 'blob', sys.argv[1] + ':seo/catalog-hook.html')
    enable = sys.argv[2] == 'apply'
    before = find_server(root)
    changed = update(root, hook, enable)
    print(('APPLIED' if enable else 'REMOVED') if changed else 'ALREADY IN REQUESTED STATE',
          '- both catalog templates checked.')
    if changed:
        status = attempt_reload(root, before)
        print(status)
        if not status.startswith('RELOADED '):
            sys.exit(2)


if __name__ == '__main__':
    try:
        main()
    except ValueError as exc:
        sys.exit('STOP: ' + str(exc))
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit('STOP: deployment failed (' + type(exc).__name__ + '). Check permissions, Git checkout and disk space.')
