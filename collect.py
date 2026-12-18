"""Read EP's public team RSS feeds. No cookies, accounts, browser challenges or proxies."""
import argparse, concurrent.futures, json, pathlib, re, time
import urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent
LIMIT = 2 * 1024 * 1024

def read(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {'User-Agent': 'Fantahockey roster verification/2.0'})
    with urllib.request.urlopen(req, timeout=18) as r:
        body = r.read(LIMIT + 1)
        if r.status != 200 or len(body) > LIMIT:
            raise ValueError('Unexpected response size/status')
        return body.decode('utf-8')

def read_with_retry(url):
    for attempt in range(2):
        try:
            return read(url)
        except urllib.error.HTTPError as exc:
            if attempt or exc.code not in (408, 500, 502, 503, 504):
                raise
        except OSError:
            if attempt:
                raise
        time.sleep(3)

def collect_club(pair):
    club_id, club = pair
    url = f"https://www.eliteprospects.com/rss/team/{club_id}/{club['slug']}/transactions"
    checked = int(time.time())
    try:
        rss = read_with_retry(url)
        if '<!DOCTYPE' in rss.upper() or '<!ENTITY' in rss.upper():
            raise ValueError('Unexpected XML declaration')
        root = ET.fromstring(rss)
        channel = root.find('channel')
        link = channel.find('{http://www.w3.org/2005/Atom}link') if channel is not None else None
        if root.tag != 'rss' or link is None or link.attrib.get('href') != url:
            raise ValueError('Feed identity mismatch')
        if len(channel.findall('item')) > 30:
            raise ValueError('Unexpected feed size')
        return club_id, {'url': url, 'checked_at': checked, 'rss': rss}
    except (ValueError, ET.ParseError, OSError) as e:
        # A blocked read is not refreshed evidence. The site retains its last good receipt.
        return club_id, {'url': url, 'attempted_at': checked, 'error': type(e).__name__}

def payload(clubs):
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        rows = dict(pool.map(collect_club, clubs.items()))
    return {'schema': 1, 'season': '2026-2027', 'generated_at': int(time.time()), 'clubs': rows}

def compact_feed(xml):
    """Publish only transfer facts needed by the parser, with original source links."""
    root = ET.fromstring(xml)
    channel = root.find('channel')
    for node in list(channel):
        if node.tag not in ('item', '{http://www.w3.org/2005/Atom}link'):
            channel.remove(node)
    for item in channel.findall('item'):
        for node in list(item):
            if node.tag not in ('link', 'description'):
                item.remove(node)
        description = item.find('description')
        fields = re.split(r'<br\s*/?>\s*', description.text or '', flags=re.I)
        description.text = '<br>'.join(f.strip() for f in fields if re.match(r'^(Status|Date|Player|From|To|Information):', f.strip()))
    return ET.tostring(root, encoding='unicode')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args=parser.parse_args()
    clubs=json.loads((ROOT/'clubs.json').read_text())
    result=payload(clubs)
    for row in result['clubs'].values():
        if 'rss' in row:
            try:
                row['rss']=compact_feed(row['rss'])
            except (ValueError, AttributeError, ET.ParseError):
                row.pop('rss',None)
                row['attempted_at']=row.pop('checked_at')
                row['error']='InvalidTransferFacts'
    pathlib.Path(args.output).write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')))
    good=sum('rss' in r for r in result['clubs'].values())
    print(f'EP public feeds fetched: {good}/14')
    if good!=14:
        raise SystemExit('Partial collection: publish successful clubs, do not refresh failed ones')

if __name__=='__main__': main()
