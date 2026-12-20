"""Exercise a disposable local library, never the user's state."""
import http.client, json, shutil, tempfile, threading, unittest
from pathlib import Path
import server

class LocalTest(unittest.TestCase):
    def test_library(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in ('index.html', 'feed.json'):
                shutil.copy(Path(__file__).with_name(name), root)
            (root / 'v').mkdir()
            (root / 'v/one.mp4').write_bytes(b'abcdef')
            saved = server.ROOT, server.STATE
            server.ROOT, server.STATE = d, str(root / 'state/state.json')
            try:
                with server.ThreadingHTTPServer(('localhost', 0), server.H) as app:
                    threading.Thread(target=app.serve_forever, daemon=True).start()
                    try:
                        def call(path, data=None, code=200, **headers):
                            c = http.client.HTTPConnection('localhost', app.server_port, timeout=4)
                            try:
                                if data is not None:
                                    headers['Content-Type'] = 'application/json'
                                c.request('GET' if data is None else 'POST', path,
                                          None if data is None else json.dumps(data), headers)
                                r = c.getresponse()
                                self.assertEqual(r.status, code)
                                return r.read()
                            finally:
                                c.close()
                        self.assertIn(b'<html', call('/'))
                        item = json.loads(call('/api/feed'))[0]
                        self.assertEqual(call('/'+item['f'], code=206, Range='bytes=1-3'), b'bcd')
                        for action, expected in [('archive', [item['id']]), ('unarchive', [])]:
                            call('/api/'+action, {'id':item['id']})
                            self.assertEqual(json.loads(call('/api/state'))['archived'], expected)
                        call('/api/progress', item)
                        call('/api/order', {'order':[item['series']]})
                        state = json.loads(call('/api/state'))
                        self.assertEqual(state['order'], [item['series']])
                        self.assertEqual(state['progress'][item['series']], item['id'])
                        call('/state/state.json', code=404)
                        call('/server.py', code=404)
                    finally:
                        app.shutdown()
            finally:
                server.ROOT, server.STATE = saved

if __name__ == '__main__':
    unittest.main()
