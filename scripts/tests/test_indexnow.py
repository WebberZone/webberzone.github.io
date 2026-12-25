import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import indexnow as job


class SearchTests(unittest.TestCase):
    def test_canonical_and_robots(self):
        url = job.ROOT + 'sample/'
        link = f'<link rel="canonical" href="{url}">'
        for html in ['', link + '<meta name="robots" content="noindex">', link + link]:
            with patch.object(job, 'fetch', return_value=(html.encode(), 'text/html')):
                with self.assertRaises(ValueError):
                    job.inspect(url)
        with self.assertRaises(ValueError):
            job.fetch('https://example.com/')

    def test_failure_isolation_and_repeat(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(job, 'STATE', Path(folder) / 'state'), \
                patch.object(sys, 'argv', ['indexnow.py', '--submit']), patch.object(job, 'submit') as send, \
                patch.object(job, 'locations', side_effect=[['bad', 'map'], ValueError(), ['x','y']] * 2), \
                patch.object(job, 'inspect', side_effect=lambda url: ('x', 'new') if url == 'x' else self.fail_page()):
            job.STATE.write_text('{"y":"old"}')
            job.main()
            job.main()
            send.assert_called_once_with(['x'])
            self.assertEqual(json.loads(job.STATE.read_text()), {'x': 'new', 'y': 'old'})

    def fail_page(self):
        raise ValueError('noindex')
