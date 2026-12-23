"""Offline deployment tests. Uses temporary, synthetic pages exclusively."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import deploy

V1 = Path(__file__).with_name('catalog-hook-v1.html').read_bytes()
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
        return deploy.update(self.root, (V1, HOOK), 'apply' if enable else 'remove')

    def assert_originals(self):
        for name, body in self.pages.items():
            self.assertEqual((self.root / name).read_bytes(), body)
            self.assertEqual(os.stat(self.root / name).st_mode & 0o777, 0o640)

    def test_install_rerun_and_removal(self):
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
        self.install_old()
        self.run_update()
        self.rollback()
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

    def install_old(self):
        for name, body in self.pages.items():
            tag = body.lower().rindex(b'</body>')
            (self.root / name).write_bytes(body[:tag] + V1 + body[tag:])

    def rollback(self):
        return deploy.update(self.root, (V1, HOOK), 'rollback')

    def snapshot(self):
        return {name: (self.root / name).read_bytes() for name in self.pages}

    def test_upgrade_from_v1_and_restore_on_repeat(self):
        self.install_old()
        old = self.snapshot()
        self.assertTrue(self.run_update())
        for name, page in self.snapshot().items():
            self.assertEqual(page, old[name].replace(V1, HOOK))
            self.assertEqual((self.root / name).stat().st_mode & 0o777, 0o640)
        self.assertFalse(self.run_update())
        self.assertTrue(self.rollback())
        self.assertFalse(self.rollback())
        self.assertEqual(old, self.snapshot())

    def test_rollback_keeps_clean_templates_clean(self):
        self.assertFalse(self.rollback())
        self.assert_originals()

    def test_interrupted_upgrade_restores_v1_in_both_templates(self):
        self.install_old()
        old = self.snapshot()
        replace = os.replace
        def swap(source, dest):
            if dest.name == 'all-games.html':
                raise OSError('simulated interruption')
            return replace(source, dest)
        self.enter(mock.patch.object(os, 'replace', side_effect=swap))
        with self.assertRaises(OSError):
            self.run_update()
        self.assertEqual(old, self.snapshot())
        self.assertFalse(list(self.root.glob('.mx-catalog-*')))

    def test_mixed_partial_upgrade_converges(self):
        self.install_old()
        path = self.root / 'index.html'
        path.write_bytes(path.read_bytes().replace(V1, HOOK))
        self.assertTrue(self.run_update())
        self.assertFalse(self.run_update())
        self.assertTrue(all(body.count(HOOK) == 1 and V1 not in body for body in self.snapshot().values()))

    def test_altered_old_hook_stops_upgrade_without_writing(self):
        self.install_old()
        path = self.root / 'all-games.html'
        path.write_bytes(path.read_bytes().replace(b'mx-catalog', b'xx-catalog'))
        old = self.snapshot()
        with self.assertRaises(ValueError):
            self.run_update()
        self.assertEqual(old, self.snapshot())

    def test_invalid_release_or_unrecognized_action_is_rejected(self):
        for pair, action in [((V1, V1), 'apply'), ((HOOK, V1), 'apply'),
                             ((V1, HOOK), 'other'), ((V1, HOOK + b' '), 'apply')]:
            with self.assertRaises(ValueError):
                deploy.update(self.root, pair, action)
        self.assert_originals()


if __name__ == '__main__':
    unittest.main()
