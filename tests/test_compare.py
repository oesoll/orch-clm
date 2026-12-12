"""Offline checks against actual serialized requests and Freehand call traces."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import clm
import compare
import demo


class HandoffTests(unittest.TestCase):
    def test_matrix_matches_published_fixture(self):
        with (patch('socket.create_connection', side_effect=AssertionError('network')),
              patch('subprocess.Popen', side_effect=AssertionError('subprocess'))):
            requests = compare.capture()
        observed = compare.measure(requests)
        fixture = Path(__file__).resolve().parents[1] / 'experiments' / 'handoff.json'
        self.assertEqual(observed, json.loads(fixture.read_text(encoding='utf-8')))
        # A forwarded answer is in the question, not in inherited assistant history.
        self.assertIn(compare.FINDING, requests['excerpt']['input'][-1]['content'][0]['text'])
        self.assertNotIn(compare.TASK, json.dumps(requests['excerpt']))
        self.assertIn(compare.REVISION, json.dumps(requests['fork-after']))
        self.assertNotIn(compare.REVISION, json.dumps(requests['fork-before']))

    def test_matrix_rejects_information_leak(self):
        requests = compare.capture()
        requests['fresh']['input'].append({'role': 'developer', 'content': compare.TASK})
        with self.assertRaisesRegex(AssertionError, 'fresh'):
            compare.measure(requests)

    def test_trace_diff_is_local_and_content_free(self):
        with demo.offline_session(demo.SEED) as (sid, worker):
            a, b = worker(sid), worker(sid)
            demo.turn(a, 'PRIVATE-A', 'REPLY-A')
            demo.turn(b, 'PRIVATE-B', 'REPLY-B')
            child = worker(a.h.name)
            demo.turn(child, 'next', 'done')
            demo.drop_old_rows(a.h / 'transcript.json')
            demo.turn(a, 'next', 'done')
            x, y = a.h.name, b.h.name
            pair = clm.request_diff(x, y)
            self.assertEqual(pair['common_prefix_items'], 1)
            self.assertFalse(pair['same_input'])
            self.assertTrue(pair['same_frame'])
            self.assertTrue(pair['left']['response_ok'])
            self.assertEqual(clm.request_diff(x, x, 1, 2)['common_prefix_items'], 0)
            copied = clm.request_diff(x, child.h.name)
            self.assertEqual(copied['right']['turn'], 2)
            self.assertEqual(copied['right']['request'], 1)
            self.assertEqual(copied['common_prefix_items'], 2)
            self.assertTrue(clm.request_diff(x, x)['same_input'])
            for secret in ('PRIVATE-A', 'REPLY-B', x, y, demo.FACT, str(a.h)):
                self.assertNotIn(secret, json.dumps(pair))
            with self.assertRaisesRegex(ValueError, 'No local request'):
                clm.request_diff(x, y, 1, 8)

    def test_bad_trace_fails_closed(self):
        with demo.offline_session(demo.SEED) as (sid, worker):
            a = worker(sid)
            demo.turn(a, 'PRIVATE-A', 'done')
            f = a.trace.requests
            data = [json.loads(line) for line in f.read_text().splitlines()]
            req = next(r for r in data if r['kind'] == 'request')
            req['sha'] = '0' * 64
            f.write_text(''.join(json.dumps(r) + '\n' for r in data))
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                clm.request_diff(a.h.name, a.h.name)
