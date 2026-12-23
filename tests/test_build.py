import unittest
from scripts.build import compile_source, supported


class BuildTest(unittest.TestCase):
    def row(self):
        return {'approved': True, 'title': 'Test game', 'fileSize': '1 MB',
                'uris': ['https://archive.org/download/example/example.zip'],
                'uploadDate': '2026-01-01T00:00:00Z',
                'rightsEvidence': 'https://example.org/license'}

    def test_empty(self):
        self.assertEqual(compile_source([])['downloads'], [])

    def test_unapproved(self):
        self.assertEqual(compile_source([{'title': 'Candidate'}])['downloads'], [])

    def test_deduplicate(self):
        self.assertEqual(len(compile_source([self.row(), self.row()])['downloads']), 1)

    def test_schema(self):
        self.assertEqual(set(compile_source([self.row()])['downloads'][0]),
                         {'title', 'fileSize', 'uris', 'uploadDate'})

    def test_wrong_host(self):
        row = self.row()
        row['uris'] = ['https://example.org/file.exe']
        with self.assertRaises(ValueError):
            compile_source([row])

    def test_no_evidence(self):
        row = self.row()
        row.pop('rightsEvidence')
        with self.assertRaises(ValueError):
            compile_source([row])

    def test_hosts(self):
        self.assertTrue(supported('magnet:?xt=urn:btih:' + 'a'*40))
        self.assertTrue(supported('https://pixeldrain.com/u/example'))
        self.assertFalse(supported('https://pixeldrain.com.example.org/u/example'))
        self.assertFalse(supported('https://archive.org/details/example'))
        self.assertFalse(supported('magnet:?xt=invalid'))
