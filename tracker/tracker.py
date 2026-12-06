#!/usr/bin/env python3
"""Read Annihilated's local progress and serve the tracker on loopback."""
import argparse
import hashlib
import json
import os
import re
import webbrowser
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
STORY_BUNDLE = 'naninovel_assets_naninovel_61443b875941b7300db528a283993b03.bundle'
SAVE_FOLDER = Path('AppData/LocalLow/DeathKumiai/Annihilated/NaninovelData/Saves')


def save_folder(game):
    if os.name == 'nt':
        return Path.home() / SAVE_FOLDER
    return game.parent.parent / 'compatdata/2638080/pfx/drive_c/users/steamuser' / SAVE_FOLDER


def check_build(game):
    if game is None:
        return None, None
    manifest = game.parent.parent / 'appmanifest_2638080.acf'
    try:
        match = re.search(r'"buildid"\s+"(\d+)"', manifest.read_text(encoding='utf-8'))
    except OSError:
        match = None
    bundles = game / 'Annihilated_Data/StreamingAssets/aa/StandaloneWindows64'
    names = [p.name for p in bundles.glob('naninovel_assets_naninovel_*.bundle')]
    return match[1] if match else None, names == [STORY_BUNDLE]


def read_catalog(name):
    return json.loads((HERE / name).read_text(encoding='utf-8'))


def read_progress(blob):
    objects = json.loads(zlib.decompress(blob, -15))['objectJsonMap']
    states = {key.split(',')[0]: json.loads(value)
              for key, value in zip(objects['keys'], objects['values'], strict=True)}
    variables = states['Naninovel.CustomVariableManager+GlobalState']['GlobalVariableMap']
    flags = dict(zip(variables['keys'], variables['values'], strict=True))
    scripts = states['Naninovel.CustomScriptPlayer+GlobalState']['PlayedScriptRegister']['playedScripts']
    played = {}
    for script in scripts:
        hits = played.setdefault(script['ScriptName'], set())
        for span in script['PlayedIndexes']:
            hits.update(range(span['startIndex'], span['endIndex'] + 1))
    return flags, played


def hints(conditions):
    return [entry['text'] if isinstance(entry, dict) else entry for entry in conditions]


def progress_data(catalog, flags, played):
    endings, scenes, evidence = catalog
    active_flags = {key for key, value in flags.items() if str(value).lower() in ('1', 'true')}
    groups = {}
    for route in endings['routes']:
        key = route['id'].lower()
        groups[key] = dict(key=key, name=route['name'], hints=hints(route['conditions']),
                           seen=False, chapters={}, endings=[])
    groups.setdefault('shared', dict(key='shared', name='Shared story', hints=[],
                                     seen=True, chapters={}, endings=[]))

    for scene in scenes:
        group = groups[scene['route'].lower()]
        anchors = set(scene['indexes'])
        if not anchors:
            raise ValueError('Scene has no playback markers')
        visited = played.get(scene['script'], set())
        hits = len(anchors & visited)
        state = 'seen' if hits == len(anchors) else 'partial' if hits else 'unseen'
        if active_flags.intersection(evidence.get(scene.get('id'), ())):
            state = 'seen'
        chapter = str(scene['chapter'])
        if chapter.isdecimal():
            chapter = 'Floor ' + chapter
        entry = dict(
            id=scene.get('id') or f"{scene['script']}:{scene['indexes'][0]}",
            name=scene['name'], hints=hints(scene['conditions']), state=state,
            reveal=scene.get('reveal', []))
        if state == 'partial':
            entry['parts'] = [
                {'label': part['label'], 'seen': True} if index in visited else
                {'label': part['label'], 'seen': False, 'hint': part['hint']}
                for index, part in zip(scene['indexes'], scene['parts'], strict=True)
            ]
        group['chapters'].setdefault(chapter, []).append(entry)
        group['seen'] |= state != 'unseen'

    for ending in endings['endings']:
        group = groups[ending['route'].lower()]
        seen = bool(active_flags.intersection(ending['flags']))
        seen |= any(m['index'] in played.get(m['script'], set()) for m in ending.get('markers', []))
        steps = hints(ending['conditions']) + hints([ending['trigger']])
        group['endings'].append(dict(id=ending['id'], name=ending['name'], hints=steps, state='seen' if seen else 'unseen',
                                     unconfirmed=ending.get('availability') == 'unconfirmed'))
        group['seen'] |= seen
    return list(groups.values())


class Tracker(BaseHTTPRequestHandler):
    def send(self, code, content=b'', mime='text/plain; charset=utf-8', etag=None):
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        if etag:
            self.send_header('ETag', etag)
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        if content:
            self.wfile.write(content)

    def do_GET(self):
        port = self.server.server_port
        if self.headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
            return self.send(403)
        if self.path in ('/', '/timeline', '/flowchart'):
            return self.send(200, self.server.page, 'text/html; charset=utf-8')
        if self.path in self.server.static:
            content, mime = self.server.static[self.path]
            return self.send(200, content, mime)
        if self.path == '/health':
            return self.send(200, b'annihilated-tracker', etag=self.server.instance)
        if self.path != '/api/progress':
            return self.send(404)
        try:
            with self.server.save_file.open('rb') as source:
                st = os.fstat(source.fileno())
                build, matches = check_build(self.server.game)
                tag = f'"{self.server.revision}-{st.st_mtime_ns}-{st.st_size}-{build}-{matches}"'
                if tag == self.headers.get('If-None-Match'):
                    return self.send(304, etag=tag)
                flags, played = read_progress(source.read())
            groups = progress_data(self.server.catalog, flags, played)
            result = dict(groups=groups, build=build, catalogMatches=matches, savedAt=st.st_mtime)
            self.send(200, json.dumps(result, ensure_ascii=False).encode(), 'application/json', tag)
        except (OSError, ValueError, KeyError, TypeError, IndexError, zlib.error) as exc:
            self.send(503, f'Could not read progress: {exc}'.encode())

    def log_message(self, fmt, *args):
        pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game', nargs='?', type=Path, help='Steam game folder containing Annihilated_Data')
    parser.add_argument('--save-dir', type=Path, help='folder containing GlobalSave.nson')
    parser.add_argument('--port', type=int, default=26381)
    parser.add_argument('--open', action='store_true', help='open the tracker in your browser')
    args = parser.parse_args(argv)
    game = args.game.expanduser().resolve() if args.game else None
    if game and not (game / 'Annihilated_Data').is_dir():
        parser.error('game folder must contain Annihilated_Data')
    if not args.save_dir and game is None:
        parser.error('supply the Steam game folder or --save-dir')
    if not 1 <= args.port <= 65535:
        parser.error('--port must be between 1 and 65535')
    folder = args.save_dir.expanduser() if args.save_dir else save_folder(game)
    save_file = folder.resolve() / 'GlobalSave.nson'
    url = f'http://127.0.0.1:{args.port}/'
    identity = json.dumps([str(game), str(save_file)]).encode()
    instance = '"' + hashlib.sha256(identity).hexdigest() + '"'
    if args.open:
        try:
            with urlopen(url + 'health', timeout=1) as response:
                if response.read(100) == b'annihilated-tracker' and response.headers.get('ETag') == instance:
                    webbrowser.open(url)
                    return
        except OSError:
            pass
    scenes = []
    for filename in ('scenes.json', 'shared.json'):
        data = read_catalog(filename)
        scenes.extend(data['scenes'] if isinstance(data, dict) else data)
    with ThreadingHTTPServer(('127.0.0.1', args.port), Tracker) as server:
        server.game = game
        server.save_file = save_file
        server.instance = instance
        server.catalog = (read_catalog('endings.json'), scenes, read_catalog('scene-evidence.json'))
        server.revision = hashlib.sha256(json.dumps(server.catalog).encode()).hexdigest()[:16]
        server.page = (HERE / 'index.html').read_bytes()
        server.static = {
            '/' + name: ((HERE / name).read_bytes(), mime)
            for name, mime in (('timeline.css', 'text/css'), ('timeline.js', 'text/javascript'),
                               ('flowchart.js', 'text/javascript'), ('flow-layout.js', 'text/javascript'),
                               ('flowchart.css', 'text/css'), ('paths.json', 'application/json'),
                               ('flow-links.json', 'application/json'))
        }
        if args.open:
            webbrowser.open(url)
        print(url, flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
