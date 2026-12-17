"""Pinterest routing and format selection, without network access."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bot'))

import yt_dlp
import downloader
from links import is_supported_url


class PinterestTests(unittest.TestCase):
    def test_pinterest_uses_normal_requests_without_forced_chunking(self):
        with tempfile.TemporaryDirectory() as tmp:
            for url in ('https://pin.it/2qN3Dneh2', 'https://ru.pinterest.com/pin/977633031604381770/'):
                opts = downloader._base_opts(tmp, url)
                self.assertNotIn('impersonate', opts)
                self.assertEqual(opts['http_chunk_size'], 0)

    def test_pin_and_share_links(self):
        for url in (
            'https://www.pinterest.com/pin/664281013778109217/',
            'https://pinterest.com/pin/origami--664281013778109217/',
            'https://ru.pinterest.com/pin/664281013778109217/',
            'https://www.pinterest.co.uk/pin/664281013778109217/',
            'https://pin.it/example123',
            'https://youtu.be/example',
            'https://vt.tiktok.com/example/',
        ):
            with self.subTest(url=url):
                self.assertTrue(is_supported_url(url))

    def test_non_pin_and_lookalike_links(self):
        for url in (
            'https://pinterest.com/person/board/',
            'https://pin.it/',
            'https://pinterest.com.evil.example/pin/123/',
            'https://evil.example/?url=https://pinterest.com/pin/123/',
            'https://pinterest.com@evil.example/pin/123/',
        ):
            with self.subTest(url=url):
                self.assertFalse(is_supported_url(url))

    def test_video_selection_including_silent_pins(self):
        for url in ('https://www.pinterest.com/pin/123/', 'https://pin.it/example'):
            for audio in ('aac', 'none'):
                with self.subTest(url=url, audio=audio):
                    opts = {'quiet': True, 'format': downloader._build_format(720, url)}
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        result = ydl.process_ie_result({
                            'id': '123', 'title': 'Video pin',
                            'formats': [
                                {'url': f'https://media.example/{height}.mp4',
                                 'format_id': str(height), 'ext': 'mp4',
                                 'height': height, 'vcodec': 'h264', 'acodec': audio}
                                for height in (360, 720, 1080)
                            ],
                        }, download=False)
                    self.assertEqual(result['height'], 720)


if __name__ == '__main__':
    unittest.main()
