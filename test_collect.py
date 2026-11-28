import json, pathlib, unittest, xml.etree.ElementTree as ET
from unittest.mock import patch
import collect, publish

class PublicWorkerTests(unittest.TestCase):
    def feed(self, url):
        return '<rss xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>Other content</title><atom:link rel="self" href="'+url+'"/><item><title>Editorial</title><link>https://www.eliteprospects.com/transfer/2026/11/27/example/123</link><description>\nStatus: Loan&lt;br&gt;Date: 11/27/2026&lt;br&gt;Player: Example&lt;br&gt;Information: B-Licence&lt;br&gt;Source: Account restricted</description><image>photo</image></item></channel></rss>'
    def test_registry(self):
        self.assertEqual(len(json.loads((collect.ROOT/'clubs.json').read_text())),14)
    def test_all_fourteen(self):
        with patch.object(collect,'read',side_effect=self.feed):
            data=collect.payload(json.loads((collect.ROOT/'clubs.json').read_text()))
        self.assertEqual(sum('rss' in r for r in data['clubs'].values()),14)
    def test_failure_is_not_fresh(self):
        with patch.object(collect,'read',side_effect=OSError('403')):
            row=collect.collect_club(('117',{'slug':'ev-zug'}))[1]
        self.assertNotIn('checked_at',row)
        self.assertIn('attempted_at',row)
    def test_no_account_or_editorial_material(self):
        result=collect.compact_feed(self.feed('https://example.test/'))
        self.assertNotIn('Editorial',result)
        self.assertNotIn('photo',result)
        self.assertNotIn('Account restricted',result)
        self.assertIn('Status: Loan',result)
        self.assertIn('Information: B-Licence',result)
        self.assertEqual(ET.fromstring(result).find('channel/item/link').text,'https://www.eliteprospects.com/transfer/2026/11/27/example/123')
    def test_entities_rejected(self):
        with patch.object(collect,'read',return_value='<!DOCTYPE rss><rss/>'):
            self.assertNotIn('checked_at',collect.collect_club(('117',{'slug':'ev-zug'}))[1])
    def test_wrong_feed_rejected(self):
        with patch.object(collect,'read',return_value=self.feed('https://wrong.test/')):
            self.assertIn('error',collect.collect_club(('117',{'slug':'ev-zug'}))[1])
    def test_publisher_refuses_other_repository(self):
        with patch.dict('os.environ',{'GITHUB_REPOSITORY':'other/repo','GITHUB_REF':'refs/heads/main'}):
            with self.assertRaises(SystemExit): publish.main()
    def test_publisher_refuses_other_branch(self):
        with patch.dict('os.environ',{'GITHUB_REPOSITORY':publish.REPOSITORY,'GITHUB_REF':'refs/heads/other'}):
            with self.assertRaises(SystemExit): publish.main()

if __name__=='__main__': unittest.main()
