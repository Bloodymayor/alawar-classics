import unittest
from scripts.discover import parse_results
from scripts.build import merge_catalog, compile_source

class DiscoverTests(unittest.TestCase):
    def test_metadata_only(self):
        rows = parse_results({'results': {'bindings': [{'game': {'value': 'http://www.wikidata.org/entity/Q123'}, 'gameLabel': {'value': 'Example'}, 'ru': {'value': 'Пример'}}]}})
        self.assertEqual(rows[0]['titleRu'], 'Пример')
        self.assertEqual(rows[0]['status'], 'candidate')
        self.assertEqual(compile_source(rows)['downloads'], [])
    def test_bad_rows(self):
        self.assertEqual(parse_results({'results': {'bindings': [{'gameLabel': {'value': 'Q123'}}]}}), [])
    def test_merge(self):
        a={'title':'Example', 'catalogUrl':'https://www.gametop.com/'}
        b={'title':' example ', 'titleRu':'Пример','catalogUrl':'https://www.wikidata.org/wiki/Q1'}
        c={'title':'Other'}
        result=merge_catalog([a],[b,c])
        self.assertEqual(len(result),2)
        self.assertEqual(result[0]['catalogUrl'],a['catalogUrl'])
        self.assertEqual(result[0]['titleRu'],'Пример')
