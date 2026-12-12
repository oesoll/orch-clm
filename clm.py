"""Prepare native Freehand sessions; only Freehand itself submits tasks."""
from __future__ import annotations

import argparse
import hashlib
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import re
import sys
import unicodedata


def runtime():
    try:
        if version('freehand-ai') == '0.1.5':
            from freehand import session
            from freehand.runtime.agent import Agent
            return session, Agent
    except PackageNotFoundError:
        pass
    raise ValueError('Use Python 3.10+ and run: python -m pip install -r requirements.txt')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def journal(directory):
    return directory / 'log' / 'journal.jsonl'


def project():
    # The same spelling can name a replacement directory after a move.
    cwd = Path.cwd().resolve(strict=True)
    st = cwd.stat()
    return {'cwd': str(cwd), 'device': st.st_dev, 'inode': st.st_ino}


def require_trusted(session):
    if session.trust(Path.cwd()) is not True:
        raise ValueError('Use a trusted project. Review folder trust in Freehand here first, or run python demo.py offline.')


def record(d, parent=None):
    # Stored outside log/; Freehand 0.1.5 does not copy this file on fork.
    data = dict(id=d.name, parent=parent, project=project(), offset=journal(d).stat().st_size,
                config=digest(d / 'config.json'), prompt=digest(d / 'prompt.md'),
                initial=digest(d / 'transcript.json'))
    with (d / 'orch-clm.json').open('x', encoding='utf-8') as f:
        json.dump(data, f)
    return d.name


def locate(session, sid):
    if not re.fullmatch(r'[0-9]{8}-[0-9]{6}-[a-f0-9]{6}', sid):
        raise ValueError('Provide a full session ID printed by seed or branch.')
    d = session.sessions_dir() / sid
    if d.is_symlink() or not (d / 'orch-clm.json').is_file():
        raise ValueError(f'No local orch-clm session {sid}. Check the ID and FREEHAND_HOME.')
    rec = read(d / 'orch-clm.json')
    if rec['id'] != sid or not 0 <= rec['offset'] <= journal(d).stat().st_size:
        raise ValueError('Session identity or journal length changed; cannot establish the branch point.')
    return d, rec


def seed(file):
    session, Agent = runtime()
    require_trusted(session)
    text = sys.stdin.read() if file == '-' else Path(file).read_text(encoding='utf-8')
    if not text.strip():
        raise ValueError('Give --file a non-empty brief or use --file - for stdin.')
    common = session.context_block(Path.cwd(), project=True) + text
    d = session.create(Path.cwd(), interactive=True)
    prompt = d / 'prompt.md'
    prompt.write_text(prompt.read_text(encoding='utf-8').replace(
        '{transcript_path}', '$FREEHAND_SESSION/transcript.json'), encoding='utf-8')
    agent = Agent(d)
    agent.log_to_stderr = False
    agent.start()
    agent.add_user_context(common)
    agent.save_meta()
    return record(d)


def has_final_reply(d, offset):
    # An interrupted turn also leaves Freehand idle. A tool call or interruption
    # after the last assistant text means that text was not a final reply.
    complete = False
    with journal(d).open('rb') as stream:
        stream.seek(offset)
        for line in stream:
            if not line.endswith(b'\n'):
                return False
            kind = json.loads(line)['kind']
            if kind == 'assistant':
                complete = True
            elif kind in ('user', 'model_call', 'tool_call', 'interrupt', 'rewind', 'turn_end'):
                complete = False
    return complete


def branch(sid):
    session, Agent = runtime()
    from freehand.runtime.agent import SessionBusy
    d, rec = locate(session, sid)
    try:
        with Agent(d)._session_lock():
            return fork_locked(session, d, rec)
    except SessionBusy as exc:
        raise SessionBusy('A turn or fork holds this session. Retry once it finishes.') from exc


def fork_locked(session, d, rec):
    require_trusted(session)
    if rec['project'] != project() or read(d / 'session.json')['cwd'] != str(Path.cwd()):
        raise ValueError('Run in the original project directory, or make a new seed.')
    if digest(d / 'config.json') != rec['config'] or digest(d / 'prompt.md') != rec['prompt']:
        raise ValueError('The session settings or prompt changed. Make a new seed.')
    meta = read(d / '.state' / 'meta.json')
    raw = (d / 'transcript.json').read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if meta.get('transcript_edit_pending') or sha != meta.get('transcript_sha'):
        raise ValueError('The transcript has an unconfirmed edit. Finish the turn first.')
    if rec['parent'] is None:
        if sha != rec['initial'] or journal(d).stat().st_size != rec['offset']:
            raise ValueError('The seed was used or changed. Create a new seed; resume only branches.')
    elif meta.get('status') != 'idle' or not has_final_reply(d, rec['offset']):
        raise ValueError('Wait for a completed turn in this branch, or branch from the original seed.')
    items = json.loads(raw)['items']
    if not items or not isinstance(items, list) or not all(isinstance(x, dict) for x in items):
        raise ValueError('No valid conversation to copy.')
    child = session.fork(d, items=items)
    return record(child, parent=rec['id'])


def excerpt(text, needle):
    text = unicodedata.normalize('NFC', text)
    folded = text.casefold()
    pos = folded.find(needle)
    if pos < 0:
        return None
    if len(text) != len(folded):
        # For example, a single ß expands to two characters when case-folded.
        end = 0
        for i, char in enumerate(text):
            end += len(char.casefold())
            if end > pos:
                pos = i
                break
    start = max(0, pos - 200)
    return text[start:start + 1000]


def inspect_branch(sid, query=None, limit=3):
    session, _ = runtime()
    d, rec = locate(session, sid)
    calls, starts, matches = [], [], []
    edits = 0
    needle = unicodedata.normalize('NFC', query or '').casefold()
    with journal(d).open('rb') as stream:
        while True:
            offset = stream.tell()
            line = stream.readline()
            if not line.endswith(b'\n'):
                break
            event = json.loads(line)
            kind = event['kind']
            own = offset >= rec['offset']
            if query is None:
                if own and kind == 'model_call':
                    calls.append({k: event.get(k) for k in ('turn', 'input_tokens', 'cached_tokens', 'output_tokens')})
                elif own and kind == 'transcript_edit':
                    edits += 1
            elif kind == 'user' and not event.get('context_only') and not event.get('queued'):
                starts.append(len(matches))
            elif kind == 'rewind' and 0 <= event['users'] < len(starts):
                n = event['users']
                del matches[starts[n]:]
                del starts[n:]
            elif own and kind == 'assistant':
                result = excerpt(event['text'], needle)
                if result is not None:
                    matches.append({'turn': event['turn'], 'excerpt': result})
    if query is not None:
        return {'excerpts': list(reversed(matches[-limit:]))}
    totals = {k: sum(c[k] or 0 for c in calls) for k in ('input_tokens', 'cached_tokens', 'output_tokens')}
    total = totals['input_tokens']
    return dict(**totals, calls=calls, edits=edits, ratio=round(totals['cached_tokens']/total, 4) if total else None,
                zero_reads_may_be_unreported=any(not c['cached_tokens'] for c in calls))


def request_diff(left, right, left_request=1, right_request=1):
    """Compare local Freehand request inputs; never print message text or trace keys."""
    session, _ = runtime()
    from freehand.runtime.calltrace import Reader, trace_dir

    def selected(sid, number):
        directory, _ = locate(session, sid)
        if sid not in readers:
            readers[sid] = Reader(trace_dir(directory))
        trace = readers[sid]
        if number not in trace.requests:
            raise ValueError(f'No local request #{number}. Check the ID, request number and trace retention.')
        record = trace.requests[number]
        if not trace.check(number):
            raise ValueError('Request checksum mismatch.')
        body = trace.body(number)
        key = record['key']
        items = body.pop(key)
        summary = dict(request=number, turn=record['turn'], items=len(items),
                       response_ok=any(r.get('ok') for r in trace.responses.get(number, ())))
        return summary, key, items, body

    readers = {}
    try:
        a, key_a, x, frame_a = selected(left, left_request)
        b, key_b, y, frame_b = selected(right, right_request)
    except (OSError, KeyError, IndexError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        raise ValueError('Cannot reconstruct the recorded request. Check the local session and trace.') from exc
    if key_a != key_b:
        raise ValueError('These requests use different input formats.')
    common = 0
    for item_a, item_b in zip(x, y):
        if item_a != item_b:
            break
        common += 1
    return dict(left=a, right=b, same_frame=frame_a == frame_b,
                common_prefix_items=common, same_input=x == y)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('doctor', help='check Freehand, trust and local credential readiness')
    sub.add_parser('seed', help='prepare a shared template; do not resume this ID').add_argument('--file', required=True)
    sub.add_parser('branch', help='copy a seed or completed branch; print the new Freehand ID').add_argument('id')
    sub.add_parser('stats', help='count local calls after branching').add_argument('id')
    diff = sub.add_parser('diff', help='compare recorded input items without showing their content')
    diff.add_argument('left_id')
    diff.add_argument('right_id')
    diff.add_argument('--left', type=int, default=1, metavar='N', help='local request number on the left (default 1)')
    diff.add_argument('--right', type=int, default=1, metavar='N', help='local request number on the right (default 1)')
    q = sub.add_parser('recall', help='find this branch’s own replies')
    q.add_argument('id')
    q.add_argument('query', nargs='?', default='')
    q.add_argument('--limit', type=int, choices=range(1, 21), default=3, metavar='1..20')
    args = p.parse_args()
    if args.cmd == 'doctor':
        session, _ = runtime()
        print('OK: Freehand 0.1.5. Offline: python demo.py')
        require_trusted(session)
        cfg = session.new_config(Path.cwd(), interactive=True)
        print('OK: trusted directory. Provider:', cfg['provider'], 'Model:', cfg['model'])
        if problem := session.credentials_problem(cfg):
            raise ValueError(problem)
        print('No local credential problem detected. No connection tested.')
    elif args.cmd == 'seed':
        print(seed(args.file))
    elif args.cmd == 'branch':
        print(branch(args.id))
    elif args.cmd == 'diff':
        print(json.dumps(request_diff(args.left_id, args.right_id, args.left, args.right), indent=2))
    else:
        print(json.dumps(inspect_branch(args.id, getattr(args, 'query', None), getattr(args, 'limit', 3)),
                         ensure_ascii=False, indent=2))


if __name__ == '__main__':
    os.umask(0o077)
    try:
        main()
    except (ValueError, OSError, RuntimeError, KeyError, TypeError) as exc:
        sys.exit(f'clm: {exc}')
