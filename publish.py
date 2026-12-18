"""Update exactly one public evidence file using this repository's ephemeral job token."""
import base64, json, os, pathlib, time, urllib.error, urllib.request

REPOSITORY = 'Bibbo24/fantahockey-roster-evidence'
ENDPOINT = 'https://api.github.com/repos/' + REPOSITORY + '/contents/latest.json'

def request(method, data=None):
    headers = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
               'Accept': 'application/vnd.github+json', 'User-Agent': 'Fantahockey public roster evidence'}
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(ENDPOINT + ('?ref=main' if method == 'GET' else ''),
        data=json.dumps(data).encode() if data is not None else None, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

def main():
    if os.environ.get('GITHUB_REPOSITORY') != REPOSITORY or os.environ.get('GITHUB_REF') != 'refs/heads/main':
        raise SystemExit('Unexpected publisher repository/ref')
    body = pathlib.Path(os.environ['EVIDENCE_FILE']).read_bytes()
    doc = json.loads(body)
    clubs = json.loads(pathlib.Path(__file__).with_name('clubs.json').read_text())
    if len(body) > 2 * 1024 * 1024 or doc.get('schema') != 1 or set(doc.get('clubs', {})) != set(clubs):
        raise SystemExit('Invalid evidence document')
    data = {'message': 'Refresh public EP transfer evidence', 'branch': 'main',
            'content': base64.b64encode(body).decode()}
    publish(data)

def publish(data):
    """Reconcile an ambiguous PUT before retrying; never replace another publisher's update."""
    original = None
    for attempt, delay in enumerate((0, 5, 20)):
        if delay:
            time.sleep(delay)
        try:
            try:
                current = request('GET')
            except urllib.error.HTTPError as exc:
                if not (exc.code == 404 and original in (None, '')):
                    raise
                current = {'sha': ''}
            if current['sha'] == data_sha(data['content']):
                print('Snapshot already published and verified.')
                return
            if original is None:
                original = current['sha']
            if original != current['sha']:
                raise SystemExit('A different snapshot was published during this run.')
            receipt = request('PUT', dict(data, sha=original) if original else data)
            print('Published public evidence commit:', receipt['commit']['sha'])
            return
        except urllib.error.HTTPError as exc:
            if attempt == 2 or exc.code not in (408, 500, 502, 503, 504):
                raise
        except OSError:
            if attempt == 2:
                raise

def data_sha(encoded):
    import hashlib
    raw = base64.b64decode(encoded, validate=True)
    return hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest()

if __name__ == '__main__':
    main()
