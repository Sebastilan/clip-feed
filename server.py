# server.py — 短视频流本机服务:静态页+视频Range+feed+归档与各系列进度(存服务端)
import re, json, os, sys, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, 'state', 'state.json')  # {archived:[id],archivedSeries:[名],progress:{系列:id},order:[系列名]}
LOCK = threading.Lock()

def load():
    try:
        with open(STATE, encoding='utf8') as f: d = json.load(f)
    except Exception: d = {}
    return {'archived': d.get('archived', []), 'archivedSeries': d.get('archivedSeries', []), 'progress': d.get('progress', {}), 'order': d.get('order', [])}

def save(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf8') as f: json.dump(d, f, ensure_ascii=False)
    os.replace(tmp, STATE)

class H(SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
    def _json(s, o, code=200):
        b = json.dumps(o, ensure_ascii=False).encode()
        s.send_response(code); s.send_header('Content-Type', 'application/json; charset=utf-8')
        s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'no-store'); s.end_headers(); s.wfile.write(b)
    def do_HEAD(s):
        s.send_error(405)
    def do_GET(s):
        p = urlparse(s.path).path
        if p == '/api/feed':
            with open(os.path.join(ROOT, 'feed.json'), encoding='utf8') as f: return s._json(json.load(f))
        if p == '/api/state': return s._json(load())
        if p == '/': p = s.path = '/index.html'
        if p != '/index.html' and not re.fullmatch(r'/v/[a-zA-Z0-9_-]+[.]mp4', p): return s.send_error(404)
        f = s.translate_path(p)
        if not os.path.isfile(f) or os.path.realpath(f) != os.path.abspath(f): return s.send_error(404)
        return s._range(p)
    def do_POST(s):
        p = urlparse(s.path).path
        if p not in ('/api/archive', '/api/unarchive', '/api/progress', '/api/order'): return s.send_error(404)
        if s.headers.get('Content-Type') != 'application/json': return s.send_error(415)
        try: n = int(s.headers.get('Content-Length') or 0)
        except ValueError: return s.send_error(400)
        if not 0 < n <= 1048576: return s.send_error(400)
        try: b = json.loads(s.rfile.read(n))
        except Exception: return s._json({'ok': False}, 400)
        if not isinstance(b, dict): return s.send_error(400)
        with LOCK:
            d = load()
            if p == '/api/order':
                if not isinstance(b.get('order'), list): return s._json({'ok': False}, 400)
                d['order'] = [str(x) for x in b['order']]
            elif p == '/api/progress':
                if 'series' not in b or 'id' not in b: return s._json({'ok': False}, 400)
                d['progress'][str(b['series'])] = str(b['id'])
            else:
                k, add = ('archivedSeries', 'series') if 'series' in b else ('archived', 'id')
                v = str(b[add]) if add in b else None
                if v is None: return s._json({'ok': False}, 400)
                st = set(d[k]); (st.add if p == '/api/archive' else st.discard)(v); d[k] = sorted(st)
            save(d)
        return s._json({'ok': True, **d})
    def _range(s, p):  # 视频 Range,手机拖动/续播要用
        f = s.translate_path(p)
        r = s.headers.get('Range')
        if not r or not os.path.isfile(f):
            if os.path.isfile(f) and p.endswith(('.html', '.json', '/')): pass
            return super().do_GET()
        size = os.path.getsize(f)
        if not re.fullmatch(r'bytes=[0-9]{1,18}-[0-9]{0,18}', r): return s.send_error(416)
        a, _, b = r[6:].partition('-')
        a = int(a or 0); b = int(b) if b else size - 1; b = min(b, size - 1)
        if a > b: s.send_response(416); s.end_headers(); return
        s.send_response(206); s.send_header('Content-Type', s.guess_type(f))
        s.send_header('Content-Range', f'bytes {a}-{b}/{size}'); s.send_header('Content-Length', str(b - a + 1))
        s.send_header('Accept-Ranges', 'bytes'); s.end_headers()
        with open(f, 'rb') as fh:
            fh.seek(a); left = b - a + 1
            try:
                while left > 0:
                    d = fh.read(min(1 << 20, left))
                    if not d: break
                    s.wfile.write(d); left -= len(d)
            except (BrokenPipeError, ConnectionResetError): pass
    def end_headers(s):
        if urlparse(s.path).path.endswith(('.html', '/', '.json')) or s.path.startswith('/api'):
            s.send_header('Cache-Control', 'no-store')
        super().end_headers()

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    ThreadingHTTPServer(('localhost', port), H).serve_forever()
