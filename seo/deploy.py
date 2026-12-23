#!/usr/bin/env python3
"""Upgrade or restore the catalog module on a Linux VPS, without loading page bodies."""
import fcntl
import hashlib
import http.client
import json
import time
from concurrent.futures import ThreadPoolExecutor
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


def update(root, hooks, action, markers=MARKERS, lock=None):
    require(len(hooks) == 2 and len(hooks[0]) != len(hooks[1]), 'Invalid upgrade pair.')
    for hook, start in zip(hooks, markers):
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
        directory = lock
        if directory is None:
            directory = os.open(root, os.O_DIRECTORY | os.O_RDONLY)
            stack.callback(os.close, directory)
            fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        records = []
        for name in TARGETS:
            path = root / name
            fd = os.open(path, os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK)
            stack.callback(os.close, fd)
            records.append(inspect_target(path, fd, hooks))
        if markers == GUIDE_MARKERS:
            require(all(r[4] for r in records), 'Catalog changed during guide installation.')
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


GUIDE_MARKERS = (MARKERS[1], b'<script id="mx-catalog-links-v3" type="module">')
GUIDE_ROOT = 'game-guides'
STAMP = '.mx-guides-v3'
PREFIXES = {
    'html': b'<!doctype html><!-- mx-guides-v3 -->',
    'css': b'/* mx-guides-v3 */',
    'xml': b'<?xml version="1.0" encoding="UTF-8"?>\n<!-- mx-guides-v3 -->',
}
MEDIA = {'html': ('text/html',), 'css': ('text/css',), 'xml': ('text/xml', 'application/xml')}


def public_payload(rev):
    manifest = git('cat-file', 'blob', rev + ':seo/guides/manifest.json')
    entries = json.loads(manifest)
    require(isinstance(entries, dict) and len(entries) == 16
            and {'guide.css', 'sitemap.xml', 'index.html'} <= entries.keys(), 'Unexpected guide manifest.')
    payload = {}
    for name, digest in entries.items():
        require(re.fullmatch(r'(?:[a-z0-9]+(?:-[a-z0-9]+)*/)?index\.html|guide\.css|sitemap\.xml', name),
                'Unexpected guide path.')
        data = git('cat-file', 'blob', rev + ':seo/guides/public/' + name)
        require(hashlib.sha256(data).hexdigest() == digest and
                data.startswith(PREFIXES[name.rsplit('.', 1)[1]]), 'Invalid guide asset.')
        payload[name] = data
    payload[STAMP] = hashlib.sha256(manifest).hexdigest().encode() + b'\n'
    return payload


def owned_site(folder, files):
    require(folder.is_dir() and not folder.is_symlink(), 'The guide path is already in use.')
    expected_dirs = {str(Path(k).parent) for k in files if '/' in k}
    for key in [STAMP] + [k for k in files if k != STAMP]:
        path = folder / key
        require(not path.parent.is_symlink() and path.parent.is_dir(), 'Guide directory mismatch.')
        require(not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1 and
                path.stat().st_size == len(files[key]) and path.read_bytes() == files[key],
                'Guide path is occupied or edited. No unrelated files will be replaced.')
    require({p.name for p in folder.iterdir()} == expected_dirs | {x for x in files if '/' not in x},
            'Guide directory contains additional entries.')
    for name in expected_dirs:
        require({p.name for p in (folder / name).iterdir()} == {'index.html'}, 'Guide directory changed.')


def retire(folder, files):
    # Never recursively delete an unknown directory. Only unpublish the unchanged release.
    owned_site(folder, files)
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix='.mx-retire-') as temp:
        moved = Path(temp) / 'previous'
        folder.rename(moved)
        try:
            owned_site(moved, files)
        except BaseException:
            moved.rename(folder)
            raise


def publish_files(folder, files):
    if os.path.lexists(folder):
        owned_site(folder, files)
        return False
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix='.mx-build-') as temp:
        ready = Path(temp) / GUIDE_ROOT
        ready.mkdir()
        ready.chmod(0o755)
        for key, data in files.items():
            output = ready / key
            output.parent.mkdir(exist_ok=True)
            output.parent.chmod(0o755)
            with output.open('xb') as staged:
                staged.write(data)
                staged.flush()
                os.fchmod(staged.fileno(), 0o644)
                os.fsync(staged.fileno())
        owned_site(ready, files)
        require(not os.path.lexists(folder), 'Destination appeared during installation.')
        ready.rename(folder)
    return True


def check_public(key, expected=None):
    # Check only the new guide URLs, no redirects, cookies, logs or other pages.
    suffix = key.rsplit('.', 1)[1]
    target = '/' + GUIDE_ROOT + '/' + (key[:-10] if key.endswith('index.html') else key)
    connection = http.client.HTTPSConnection('modxnet.com', timeout=9)
    try:
        connection.request('GET', target, headers={'Accept-Encoding': 'identity',
                           'User-Agent': 'ModXNet-Guide-Deploy/3', 'Cache-Control': 'no-cache'})
        with connection.getresponse() as response:
            if response.status != 200:
                return target + ' HTTP ' + str(response.status)
            if response.headers.get_content_type() not in MEDIA[suffix]:
                return target + ' MIME'
            marker = PREFIXES[suffix]
            for value in marker:
                if response.read(1) != bytes([value]):
                    return target + ' MARKER'
            if expected is not None:
                # Each guide has a different title and canonical URL. Verify the exact
                # release up to its canonical link, without relying on a shared marker.
                # CDNs can add tags later in the document.
                if suffix == 'html':
                    canonical = ('<link rel="canonical" href="https://modxnet.com' + target + '">').encode()
                    if canonical not in expected:
                        return target + ' CANONICAL'
                    expected = expected[:expected.index(canonical) + len(canonical)]
                for value in expected[len(marker):]:
                    if response.read(1) != bytes([value]):
                        return target + ' CONTENT'
                if suffix != 'html' and response.read(1):
                    return target + ' LENGTH'
    except (OSError, http.client.HTTPException):
        return target + ' CONNECTION'
    finally:
        connection.close()
    return None


def confirm_public(files, match_release=False):
    keys = [x for x in files if x != STAMP]
    for attempt in range(2):
        with ThreadPoolExecutor(max_workers=3) as pool:
            checks = pool.map(check_public, keys, [files[k] if match_release else None for k in keys])
            problems = [x for x in checks if x]
        if not problems:
            return
        if not attempt:
            time.sleep(2)
    raise ValueError('Guide URLs could not be confirmed. ' + ', '.join(problems[:3]))


def guide_release(root, rev, command):
    files = public_payload(rev)
    hooks = (git('cat-file', 'blob', rev + ':seo/catalog-hook.html'),
             git('cat-file', 'blob', rev + ':seo/guides/catalog-hook-v3.html'))
    require(hooks[1].count(b'/game-guides/') >= 1 and b'Game Guides' in hooks[1],
            'Invalid guide entry.')
    if command in ('link-guides', 'unlink-guides'):
        # The separate static host now owns these URLs. Never create, read or
        # delete a local guides directory in either of these two modes.
        if command == 'link-guides':
            confirm_public(files, match_release=True)
            print('GUIDES HTTPS OK - 14 titles and canonical URLs, CSS and sitemap.')
            changed = update(root, hooks, 'apply', markers=GUIDE_MARKERS)
            print('LINKED V3' if changed else 'ALREADY LINKED V3', '- both catalog templates checked.')
        else:
            update(root, hooks, 'rollback', markers=GUIDE_MARKERS)
            print('RESTORED V2 - guide hosting unchanged.')
        return
    folder = root / GUIDE_ROOT
    with ExitStack() as stack:
        handle = os.open(root, os.O_DIRECTORY | os.O_RDONLY)
        stack.callback(os.close, handle)
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        originals = []
        for name in TARGETS:
            fd = os.open(root / name, os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK)
            stack.callback(os.close, fd)
            originals.append(inspect_target(root / name, fd, hooks)[4])
        require(all(originals), 'Install the verified V2 catalog before adding the guides.')
        if command == 'guides-rollback':
            if os.path.lexists(folder):
                owned_site(folder, files)
            update(root, hooks, 'rollback', markers=GUIDE_MARKERS, lock=handle)
            if os.path.lexists(folder):
                retire(folder, files)
            os.fsync(handle)
            print('RESTORED V2 - guide entry and verified guide directory removed.')
            return
        require(not git('ls-files', '--', GUIDE_ROOT), 'The guide directory is tracked in this checkout.')
        created = publish_files(folder, files)
        try:
            os.fsync(handle)
            confirm_public(files)
            owned_site(folder, files)
            changed = update(root, hooks, 'apply', markers=GUIDE_MARKERS, lock=handle)
        except BaseException:
            if created and all(h == hooks[0] for h in originals):
                retire(folder, files)
                os.fsync(handle)
            raise
        print('APPLIED V3' if changed or created else 'ALREADY V3',
              '- 14 guide pages, CSS and sitemap verified over HTTPS. Both catalog templates checked.')


def main():
    labels = {'apply': 'APPLIED V2', 'rollback': 'RESTORED V1', 'remove': 'REMOVED'}
    require(len(sys.argv) == 3 and re.fullmatch('[0-9a-f]{40}', sys.argv[1])
            and sys.argv[2] in (*labels, 'guides', 'guides-rollback', 'link-guides', 'unlink-guides'), 'Expected release SHA and valid action.')
    root = Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve()
    os.chdir(root)
    if sys.argv[2] in ('guides', 'guides-rollback', 'link-guides', 'unlink-guides'):
        return guide_release(root, sys.argv[1], sys.argv[2])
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
