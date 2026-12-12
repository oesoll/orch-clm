"""Exercise the portable CLI with the native Freehand parser and offline transport."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import OpenerDirector
import uuid

import clm
from freehand import cli, session
from freehand.runtime.agent import Agent, SessionBusy


class NativeSessions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        env = patch.dict(os.environ, clear=True, HOME=str(self.home), FREEHAND_HOME=str(self.home/'fh'),
                         PATH=os.defpath, LOGNAME='demo')
        env.start()
        self.addCleanup(env.stop)
        self.project = self.home / 'work'
        self.project.mkdir()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.project)
        session.set_trust(self.project, True)
        session.write_settings(dict(session.read_settings(), provider='openai-responses',
                                    auth='none', api_base='offline://demo', stream=False, status_line=False))
        self.brief = self.project / 'facts.md'
        self.brief.write_text('Old: 17:00\nLast ferry: 18:40\n', encoding='utf-8')
        self.seed = self.command('seed', '--file', str(self.brief))

    def command(self, *args):
        out = io.StringIO()
        with patch.object(sys, 'argv', ['clm.py', *args]), contextlib.redirect_stdout(out):
            clm.main()
        return out.getvalue().strip()

    def submit(self, sid, text, answer):
        calls = []

        def respond(opener, req, **kw):
            self.assertEqual(req.full_url, 'offline://demo/responses')
            self.assertFalse(req.has_header('Authorization'))
            body = json.loads(req.data)
            self.assertEqual(uuid.UUID(body['prompt_cache_key']), uuid.UUID(req.get_header('Session_id')))
            calls.append(body)
            response = {'status': 'completed', 'output': [{'type': 'message', 'role': 'assistant',
                        'content': [{'type': 'output_text', 'text': answer}]}],
                        'usage': {'input_tokens': 120, 'output_tokens': 3,
                                  'input_tokens_details': {'cached_tokens': 90}}}
            r = io.BytesIO(json.dumps(response).encode())
            r.headers = {'Content-Type': 'application/json'}
            return r

        with (patch.object(OpenerDirector, 'open', respond), contextlib.redirect_stderr(io.StringIO()),
              contextlib.redirect_stdout(io.StringIO())):
            self.assertEqual(cli.main(['--resume', sid, '-p', text]), 0)
        self.assertEqual(len(calls), 1)
        return calls[0]

    def test_native_resume_and_fork(self):
        a, b = self.command('branch', self.seed), self.command('branch', self.seed)
        self.assertEqual(len({self.seed, a, b}), 3)
        one = self.submit(a, 'LABEL-A', 'Alpha')
        two = self.submit(b, 'LABEL-B', 'Beta')
        self.assertEqual(one['instructions'], two['instructions'])
        self.assertEqual(one['prompt_cache_key'], two['prompt_cache_key'])
        self.assertEqual(one['input'][0], two['input'][0])
        self.assertNotIn('LABEL-A', json.dumps(two))
        c = self.command('branch', b)
        self.assertFalse(json.loads(self.command('recall', c))['excerpts'])
        self.assertFalse(json.loads(self.command('stats', c))['calls'])
        third = self.submit(c, 'next', 'Result')
        self.assertIn('Beta', json.dumps(third))
        self.assertNotIn('Alpha', json.dumps(third))
        self.assertEqual(json.loads(self.command('recall', c, 'result'))['excerpts'],
                         [{'turn': 2, 'excerpt': 'Result'}])
        stats = json.loads(self.command('stats', c))
        self.assertEqual((stats['input_tokens'], stats['cached_tokens'], stats['ratio']), (120, 90, .75))
        self.assertFalse(json.loads(self.command('recall', c, 'Beta'))['excerpts'])

    def test_refuse_busy_unfinished_or_edited_parent(self):
        a = clm.branch(self.seed)
        d = session.find(a)
        with self.assertRaises(ValueError):
            clm.branch(a)
        self.submit(a, 'Question', 'Answer')
        with Agent(d)._session_lock(), self.assertRaises(SessionBusy):
            clm.branch(a)
        transcript = d / 'transcript.json'
        transcript.write_text(transcript.read_text().replace('17:00', '17:05'))
        with self.assertRaisesRegex(ValueError, 'unconfirmed'):
            clm.branch(a)

    def test_interruption_is_not_a_completed_turn(self):
        sid = clm.branch(self.seed)
        self.submit(sid, 'Question', 'First answer')
        a = Agent(session.find(sid))
        a.start()
        a.interrupted()
        with self.assertRaisesRegex(ValueError, 'completed turn'):
            clm.branch(sid)

    def test_search_expanding_casefold_and_decomposed_text(self):
        sid = clm.branch(self.seed)
        self.submit(sid, 'Question', 'ß' * 300 + ' NEEDLE 한글')
        for query in ('needle', '한글'):
            answer = clm.inspect_branch(sid, query)['excerpts'][0]
            self.assertIn('NEEDLE 한글', answer['excerpt'])

    def test_rewind_excludes_answer_not_usage(self):
        a = clm.branch(self.seed)
        self.submit(a, 'question', 'first')
        self.submit(a, 'question 2', 'second')
        agent = Agent(session.find(a))
        agent.start()
        agent.journal('rewind', users=1)
        self.assertEqual([r['excerpt'] for r in clm.inspect_branch(a, '')['excerpts']], ['first'])
        self.assertEqual(len(clm.inspect_branch(a)['calls']), 2)

    def test_no_reuse_of_mutated_seed(self):
        self.submit(self.seed, 'accidental task', 'reply')
        with self.assertRaisesRegex(ValueError, 'seed was used'):
            clm.branch(self.seed)

    def test_project_trust_and_config_changes(self):
        a = clm.branch(self.seed)
        self.submit(a, 'task', 'reply')
        session.set_trust(self.project, False)
        with self.assertRaisesRegex(ValueError, 'trust'):
            clm.branch(a)
        session.set_trust(self.project, True)
        cfg = session.find(a) / 'config.json'
        cfg.write_text(json.dumps(dict(clm.read(cfg), reasoning_effort='low')))
        with self.assertRaisesRegex(ValueError, 'settings'):
            clm.branch(a)
        self.assertEqual(clm.inspect_branch(a)['input_tokens'], 120)
        os.chdir(self.home)
        self.project.rename(self.home / 'previous')
        self.project.mkdir()
        os.chdir(self.project)
        session.set_trust(self.project, True)
        with self.assertRaisesRegex(ValueError, 'original project'):
            clm.branch(self.seed)

    def test_no_ambiguous_id_or_blank_seed(self):
        for invalid in (self.seed[:5], '../other', ''):
            with self.assertRaises(ValueError):
                clm.branch(invalid)
        with patch.object(sys, 'stdin', io.StringIO('   ')), self.assertRaises(ValueError):
            self.command('seed', '--file', '-')
