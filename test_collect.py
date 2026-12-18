import urllib.error, json, pathlib, unittest, xml.etree.ElementTree as ET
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
        with patch.object(collect,'read',side_effect=OSError('unavailable')), patch('time.sleep'):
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

    def test_feed_retries_only_transient_failures(self):
        with patch('time.sleep') as delay, patch.object(collect, 'read', side_effect=[TimeoutError(), 'feed']) as fetch:
            self.assertEqual(collect.read_with_retry('url'), 'feed')
            self.assertEqual(fetch.call_count, 2)
            delay.assert_called_once()
        with patch.object(collect, 'read', side_effect=urllib.error.HTTPError('url',403,'',{},None)) as fetch:
            with self.assertRaises(urllib.error.HTTPError):
                collect.read_with_retry('url')
            fetch.assert_called_once()

    def test_publish_retry_verifies_lost_response(self):
        data = {'content': 'e30='}
        saved = {'sha': publish.data_sha(data['content'])}
        with patch('time.sleep'), patch.object(publish, 'request', side_effect=[{'sha':'before'}, TimeoutError(), saved]) as http:
            publish.publish(data)
            self.assertEqual([c.args[0] for c in http.call_args_list], ['GET','PUT','GET'])

    def test_publisher_does_not_overwrite_concurrent_snapshot(self):
        with patch('time.sleep'), patch.object(publish, 'request', side_effect=[{'sha':'a'}, TimeoutError(), {'sha':'b'}]) as http:
            with self.assertRaises(SystemExit):
                publish.publish({'content':'e30='})
            self.assertEqual(http.call_count, 3)

    def test_publish_recovers_after_server_error(self):
        err = urllib.error.HTTPError('url',500,'',{},None)
        with patch('time.sleep'), patch.object(publish, 'request', side_effect=[err, {'sha':'a'}, {'commit':{'sha':'b'}}]) as http:
            publish.publish({'content':'e30='})
            self.assertEqual(http.call_args.args[1]['sha'], 'a')

    def test_publish_does_not_retry_denied_access(self):
        err = urllib.error.HTTPError('url',403,'',{},None)
        with patch.object(publish, 'request', side_effect=err) as http:
            with self.assertRaises(urllib.error.HTTPError):
                publish.publish({'content':'e30='})
            http.assert_called_once()

if __name__=='__main__': unittest.main()
