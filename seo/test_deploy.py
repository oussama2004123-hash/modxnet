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

    def test_pm2_table_extracts_only_online_app_ids(self):
        meta = """│ id │ name   │ namespace │ version │ mode │ pid │ uptime │ status │
│ 0  │ server │ default   │ 1       │ fork │ 252 │ 12h    │ online │
│ 8  │ tasks  │ default   │ 1       │ fork │ 275 │ 10m    │ stopped │
│ id │ module │ pid │ status │
│ 4  │ helper │ 300 │ online │"""
        self.assertEqual(deploy.pm2_table(meta), [('0', '252')])
        self.assertEqual(deploy.pm2_table('| id | name | pid | status |\n| 2 | abc | 123 | \x1b[32monline\x1b[0m |'),
                         [('2', '123')])
        self.assertEqual(deploy.pm2_table('| id | name | status |\n| 2 | server | online |'), [])

    def setup_metadata(self):
        self.enter(mock.patch.object(Path, 'is_socket', return_value=True))
        self.enter(mock.patch.object(deploy.shutil, 'which', return_value='present'))
        self.enter(mock.patch.object(deploy, 'belongs_to_project', side_effect=lambda root, pid: pid in ('1122','2233')))
        return self.enter(mock.patch.object(deploy, 'metadata'))

    def test_different_name_and_only_matching_listener(self):
        reader = self.setup_metadata()
        listing = '| id | name | pid | status |\n| 0 | server | 1122 | online |\n| 1 | app | 5566 | online |'
        reader.side_effect = [listing, 'LISTEN users:(("node",pid=1122,fd=18))\nLISTEN users:(("node",pid=5566,fd=1))']
        self.assertEqual(deploy.find_server(self.root), (('0', '1122'), ''))
        self.assertEqual(reader.call_args_list, [
            mock.call('pm2', 'ls', '--no-color'), mock.call('ss', '-H', '-ltnp')])

    def test_no_unverified_or_ambiguous_reload(self):
        reader = self.setup_metadata()
        listing = '| id | name | pid | status |\n| 0 | api | 1122 | online |\n| 1 | worker | 2233 | online |'
        runner = self.enter(mock.patch.object(subprocess, 'run'))
        for ports in ('', 'pid=7000,', 'pid=1122, pid=2233,', 'pid=11220,'):
            reader.side_effect = [listing, ports]
            before = deploy.find_server(self.root)
            self.assertIsNone(before[0])
            self.assertIn('SKIPPED', deploy.attempt_reload(self.root, before))
        runner.assert_not_called()

    def test_only_matching_numeric_id_is_reloaded_and_verified(self):
        self.enter(mock.patch.object(deploy.time, 'sleep'))
        before = (('0', '1122'), '')
        after = (('0', '2233'), '')
        self.enter(mock.patch.object(deploy, 'find_server', side_effect=[before, after, after]))
        runner = self.enter(mock.patch.object(subprocess, 'run'))
        self.assertIn('RELOADED', deploy.attempt_reload(self.root, before))
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(runner.call_args[0][0], ['pm2', 'reload', '0'])

    def test_changed_pid_aborts_reload(self):
        self.enter(mock.patch.object(deploy, 'find_server', return_value=(('2','2233'),'')))
        runner = self.enter(mock.patch.object(subprocess, 'run'))
        self.assertIn('SKIPPED', deploy.attempt_reload(self.root, (('2','1122'),'')))
        runner.assert_not_called()

    def test_stale_pid_cannot_report_success(self):
        self.enter(mock.patch.object(deploy.time, 'sleep'))
        before = (('2','1122'),'')
        self.enter(mock.patch.object(deploy, 'find_server', return_value=before))
        self.enter(mock.patch.object(subprocess, 'run'))
        self.assertIn('UNCONFIRMED', deploy.attempt_reload(self.root, before))

    def test_metadata_failure_is_nonfatal(self):
        self.setup_metadata().side_effect = subprocess.TimeoutExpired('pm2', 10)
        self.assertIsNone(deploy.find_server(self.root)[0])

    def test_non_node_process_excluded(self):
        self.assertFalse(deploy.belongs_to_project(Path.cwd().resolve(), str(os.getpid())))


if __name__ == '__main__':
    unittest.main()
