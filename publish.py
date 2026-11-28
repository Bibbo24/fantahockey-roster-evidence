"""Update exactly one public evidence file using this repository's ephemeral job token."""
import base64, json, os, pathlib, urllib.error, urllib.request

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
    previous = None
    try:
        previous = request('GET')['sha']
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
    data = {'message': 'Refresh public EP transfer evidence', 'branch': 'main',
            'content': base64.b64encode(body).decode()}
    if previous:
        data['sha'] = previous
    receipt = request('PUT', data)
    print('Published public evidence commit:', receipt['commit']['sha'])

if __name__ == '__main__':
    main()
