"""Keep the published aggregates and figure inputs tied to the numeric records."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

from figures import render
import summarize

ROOT = Path(__file__).resolve().parents[1]


class EvidenceTests(unittest.TestCase):
    def test_field_observations(self):
        rows = summarize.load('field.csv')
        first = [r for r in rows if r['turn'] == '1']
        self.assertEqual(len({r['branch'] for r in first}), 4)
        self.assertEqual(len(first), 4)
        self.assertEqual(len(rows), 42)
        self.assertEqual(len({(r['branch'], r['turn']) for r in rows}), len(rows))
        starts = [int(r['start_ms']) for r in rows]
        self.assertEqual(starts, sorted(starts))
        for r in rows:
            self.assertTrue(0 <= int(r['cached_tokens']) <= int(r['input_tokens']))
        edit = next(i for i,r in enumerate(rows) if r['shared_chars'] != first[0]['shared_chars'])
        self.assertEqual((rows[edit]['branch'], rows[edit]['turn']), ('cache', '3'))
        others = [r for r in rows[edit:] if r['branch'] != 'cache']
        self.assertEqual(len(others), 25)
        self.assertTrue(all(r['shared_chars'] == '46644' for r in others))
        self.assertTrue(all(r['shared_chars'] == '18523' for r in rows[edit:] if r['branch'] == 'cache'))
        key = lambda r: int(r['input_tokens'])
        edited = [r for r in rows if r['branch'] == 'cache']
        difference = key(edited[1]) - key(edited[2])
        for name in ('README.md', 'README.ko.md'):
            body = (ROOT / name).read_text(encoding='utf-8')
            self.assertIn(f'{difference:,}', body)
            for group in (first, rows):
                share = sum(int(r['cached_tokens']) for r in group) / sum(map(key, group))
                self.assertIn(f'{share:.2%}', body)

    def test_checked_in_figures(self):
        for draw in (render.handoff, render.reads):
            data = (ROOT / 'figures' / (draw.__name__ + '.svg')).read_bytes()
            self.assertEqual(data, draw().encode('utf-8'))
            ET.fromstring(data)

    def test_relative_links(self):
        for folder in (ROOT, ROOT / 'docs', ROOT / 'experiments'):
            for path in folder.glob('*.md'):
                for link in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                    if not link.startswith(('https://', '#')):
                        dest = (path.parent / link.split('#')[0]).resolve()
                        self.assertTrue(dest.is_relative_to(ROOT) and dest.is_file(), (path.name, link))
