"""Offline deployment tests. Uses temporary, synthetic pages exclusively."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import deploy

HOOK = Path(__file__).with_name('catalog-hook.html').read_bytes()


class TemplateTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        # Synthetic non-UTF8 bytes make accidental whole-file decoding fail.
        self.pages = {name: b'<!doctype html><html><body>' + b'\xff' * length + closing for name, length, closing in (
            ('index.html', 2000, b'</body>\n</html>\n'),
            ('all-games.html', 1600, b'</BODY>\r\n</HTML>  '))}
        for name, body in self.pages.items():
            (self.root / name).write_bytes(body)
            (self.root / name).chmod(0o640)
        self.enter(mock.patch.object(deploy, 'TARGETS', {name: (len(page), 'test') for name, page in self.pages.items()}))
        self.enter(mock.patch.object(deploy, 'git', return_value=b'test\n'))

    def enter(self, patch):
        self.addCleanup(patch.stop)
        return patch.start()

    def run_update(self, enable=True):
        return deploy.update(self.root, HOOK, enable)

    def assert_originals(self):
        for name, body in self.pages.items():
            self.assertEqual((self.root / name).read_bytes(), body)
            self.assertEqual(os.stat(self.root / name).st_mode & 0o777, 0o640)

    def test_install_rerun_and_rollback(self):
        self.assertTrue(self.run_update())
        for name, original in self.pages.items():
            data = (self.root / name).read_bytes()
            self.assertEqual(data.count(HOOK), 1)
            self.assertEqual(data.replace(HOOK, b''), original)
            self.assertTrue(data.split(HOOK)[1].lower().startswith(b'</body>'))
        self.assertFalse(self.run_update())
        self.assertTrue(self.run_update(False))
        self.assertFalse(self.run_update(False))
        self.assert_originals()

    def test_wont_load_the_body(self):
        pread = os.pread
        def boundary_read(fd, n, pos):
            self.assertEqual(n, 1)
            self.assertGreaterEqual(pos, 1600)
            b = pread(fd, n, pos)
            self.assertNotEqual(b, b'\xff')
            return b
        self.enter(mock.patch.object(os, 'pread', side_effect=boundary_read))
        self.run_update()
        self.run_update(False)
        self.assert_originals()

    def test_second_replace_failure_restores_first(self):
        replace = os.replace
        def swap(source, dest):
            if dest.name == 'all-games.html':
                raise OSError('simulated interruption')
            return replace(source, dest)
        self.enter(mock.patch.object(os, 'replace', side_effect=swap))
        with self.assertRaises(OSError):
            self.run_update()
        self.assert_originals()
        self.assertFalse(list(self.root.glob('.mx-catalog-*')))

    def test_size_or_revision_mismatch_is_rejected_before_write(self):
        path = self.root / 'all-games.html'
        path.write_bytes(self.pages[path.name] + b' ')
        with self.assertRaises(ValueError):
            self.run_update()
        path.write_bytes(self.pages[path.name])
        self.enter(mock.patch.object(deploy, 'git', return_value=b'other\n'))
        with self.assertRaises(ValueError):
            self.run_update()
        self.assert_originals()

    def test_invalid_end_tag_and_symlink(self):
        path = self.root / 'all-games.html'
        path.write_bytes(self.pages[path.name].replace(b'BODY>', b'xxxx>'))
        with self.assertRaises(ValueError):
            self.run_update()
        path.unlink()
        path.symlink_to('index.html')
        with self.assertRaises(OSError):
            self.run_update()
        self.assertEqual((self.root / 'index.html').read_bytes(), self.pages['index.html'])

    def test_modified_module_is_never_removed(self):
        self.run_update()
        path = self.root / 'all-games.html'
        path.write_bytes(path.read_bytes().replace(b'mx-catalog', b'xx-catalog'))
        with self.assertRaises(ValueError):
            self.run_update(False)
        self.assertIn(HOOK, (self.root / 'index.html').read_bytes())

    def test_only_expected_pm2_application_is_reloaded(self):
        self.enter(mock.patch.object(Path, 'is_socket', return_value=True))
        self.enter(mock.patch.object(deploy.shutil, 'which', return_value='/usr/bin/pm2'))
        self.enter(mock.patch.object(Path, 'resolve', return_value=self.root))
        self.enter(mock.patch.object(subprocess, 'check_output', side_effect=['1122', '2233']))
        self.enter(mock.patch.object(deploy.time, 'sleep'))
        runner = self.enter(mock.patch.object(subprocess, 'run'))
        self.assertIn('RELOADED', deploy.attempt_reload(self.root))
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(runner.call_args[0][0], ['pm2', 'reload', 'modxnet'])

    def test_no_unverified_reload(self):
        self.enter(mock.patch.object(Path, 'is_socket', return_value=True))
        self.enter(mock.patch.object(deploy.shutil, 'which', return_value='/usr/bin/pm2'))
        self.enter(mock.patch.object(subprocess, 'check_output', return_value=str(os.getpid())))
        runner = self.enter(mock.patch.object(subprocess, 'run'))
        self.assertIn('UNCONFIRMED', deploy.attempt_reload(self.root))
        runner.assert_not_called()


if __name__ == '__main__':
    unittest.main()
