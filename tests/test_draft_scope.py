"""Unsaved-edit drafts are scoped to the download they were made in (issue #517).

The draft key used to be only the slot file name plus the slot bytes, so a new download of the same
unchanged PS5 save (identical bytes) inherited the previous download's unsaved draft. With a scope (the
decrypted folder the slot was read from), the same download keeps its draft across a restart, and a
different download or local snapshot of the same bytes does not. Fake names and bytes only.
"""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import hashlib  # noqa: E402

import synth  # noqa: F401,E402  (puts engine on sys.path)
import drafts  # noqa: E402


class DraftScope(unittest.TestCase):
    def test_same_scope_keeps_the_key(self):
        a = drafts.key_for('sdimg_SAVEDATASARC0001', b'fake slot bytes', 'download-a')
        b = drafts.key_for('sdimg_SAVEDATASARC0001', b'fake slot bytes', 'download-a')
        self.assertEqual(a, b)

    def test_different_scope_changes_the_key_for_identical_bytes(self):
        a = drafts.key_for('sdimg_SAVEDATASARC0001', b'fake slot bytes', 'download-a')
        b = drafts.key_for('sdimg_SAVEDATASARC0001', b'fake slot bytes', 'download-b')
        self.assertNotEqual(a, b)

    def test_no_scope_keeps_the_old_key(self):
        old = hashlib.sha256(b'sdimg_SAVEDATASARC0001\0fake slot bytes').hexdigest()[:32]
        self.assertEqual(drafts.key_for('sdimg_SAVEDATASARC0001', b'fake slot bytes'), old)

    def test_read_slot_scopes_download_folders_but_not_standalone_files(self):
        import app
        from test_platforms import money_jsav
        from test_retry_decrypt import write_decrypted_slot
        name = 'sdimg_SAVEDATASARC0001'
        with tempfile.TemporaryDirectory() as td:
            tops = []
            for sess in ('session-a', 'session-b'):
                top = pathlib.Path(td) / sess / 'dec' / name
                write_decrypted_slot(top, name, money_jsav(cash=1), subtitle='T')
                tops.append(top)
            ka = app.read_slot(name, tops[0])['draftKey']
            self.assertNotEqual(ka, app.read_slot(name, tops[1])['draftKey'])   # another download, same bytes
            self.assertEqual(ka, app.read_slot(name, tops[0])['draftKey'])      # same download again (a restart)
            self.assertEqual(app.read_slot(name, tops[0], standalone=True)['draftKey'],
                             app.read_slot(name, tops[1], standalone=True)['draftKey'])  # a file on its own: the old key

    def test_store_does_not_cross_scopes(self):
        with tempfile.TemporaryDirectory() as td:
            store = drafts.Store(td)
            ka = drafts.key_for('sdimg_SAVEDATASARC0001', b'fake slot bytes', 'download-a')
            kb = drafts.key_for('sdimg_SAVEDATASARC0001', b'fake slot bytes', 'download-b')
            store.put(ka, 'sdimg_SAVEDATASARC0001', {'cash': 1}, count=1)
            self.assertIn(ka, store.get([ka]))
            self.assertEqual(store.get([kb]), {})


if __name__ == '__main__':
    unittest.main()
