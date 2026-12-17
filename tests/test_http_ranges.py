"""Exercise yt-dlp's actual HTTP downloader against an HLS-like byte range."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bot'))
import downloader
import yt_dlp
from yt_dlp.downloader.http import HttpFD


class RangeTests(unittest.TestCase):
    def test_bounded_fragment_does_not_read_past_end(self):
        payload = b'x' * 8192
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requested = self.headers['Range']
                requests.append(requested)
                start, end = map(int, requested.removeprefix('bytes=').split('-'))
                body = payload[start:end + 1]
                self.send_response(206)
                self.send_header('Content-Range', f'bytes {start}-{end}/{len(payload)}')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                opts = downloader._base_opts(tmp)
                opts.update(proxy='', retries=0)
                opts.pop('impersonate', None)
                with yt_dlp.YoutubeDL(opts) as ydl:
                    fd = HttpFD(ydl, opts)
                    path = str(Path(tmp) / 'fragment')
                    self.assertTrue(fd.real_download(path, {
                        'url': f'http://127.0.0.1:{server.server_port}/video.mp4',
                        'http_headers': {'Range': 'bytes=0-1033'},
                    }))
                self.assertEqual(Path(path).read_bytes(), payload[:1034])
                self.assertEqual(requests, ['bytes=0-1033'])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
