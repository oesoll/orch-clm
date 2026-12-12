"""Measure which information reaches four recipients. No model or network required."""
import argparse
import json

import clm
from demo import FACT, FOLLOW_UP, ROWS, SEED, drop_old_rows, offline_session, turn

# The markers let us distinguish a task from its answer and a later revision.
TASK = 'PIER-27: verify the departure.'
FINDING = 'CHECK-81: timetable confirmed.'
REVISION = 'CLEAN-63: old entries removed.'
CASES = ('fresh', 'excerpt', 'fork-before', 'fork-after')


def capture():
    """Construct the early fork first, but send every probe *after* the edit."""
    with offline_session(SEED) as (seed, worker):
        parent = worker(seed)
        source = parent.h.name
        turn(parent, TASK, FINDING)
        early = worker(source)
        drop_old_rows(parent.h / 'transcript.json')
        turn(parent, 'Confirm this revision.', REVISION)
        late = worker(source)
        fresh, excerpt = worker(seed), worker(seed)

        # Recall is read-only. Only the caller can carry a selected reply into a new task.
        hits = clm.inspect_branch(source, 'CHECK-81')['excerpts']
        if [hit['excerpt'] for hit in hits] != [FINDING]:
            raise AssertionError('Expected one exact match in the parent journal.')
        question = hits[0]['excerpt'] + '\n' + FOLLOW_UP
        requests = {}
        for label, recipient, task in [('fresh', fresh, FOLLOW_UP), ('excerpt', excerpt, question),
                                       ('fork-before', early, FOLLOW_UP), ('fork-after', late, FOLLOW_UP)]:
            sid = recipient.h.name
            if clm.inspect_branch(sid, '')['excerpts'] or clm.inspect_branch(sid)['calls']:
                raise AssertionError(f'{label}: inherited turns counted as local')
            requests[label] = turn(recipient, task, 'Done')
            if len(clm.inspect_branch(sid)['calls']) != 1:
                raise AssertionError(f'{label}: expected one new call')
        return requests


def measure(requests):
    """Inspect the serialized bodies, including runtime notes, without exporting them."""
    expected = {
        # Old rows, parent task, finding, revision
        'fresh': (3, False, False, False),
        'excerpt': (3, False, True, False),
        'fork-before': (3, True, True, False),
        'fork-after': (0, True, True, True),
    }
    results = []
    for name in CASES:
        body = requests[name]
        for key in ('tools', 'instructions', 'prompt_cache_key'):
            if body[key] != requests['fresh'][key]:
                raise AssertionError(f'{name}: inconsistent {key}')
        serialized = json.dumps(body)
        markers = (FACT, FOLLOW_UP, *ROWS, TASK, FINDING, REVISION)
        counts = [serialized.count(marker) for marker in markers]
        if counts[:2] != [1, 1] or max(counts) > 1:
            raise AssertionError(f'{name}: missing fact/question or duplicate marker')
        old = sum(counts[2:2 + len(ROWS)])
        task, finding, revision = map(bool, counts[-3:])
        if (old, task, finding, revision) != expected[name]:
            raise AssertionError(f'{name}: unexpected transfer of history or stale data')
        items = body['input']
        question = items[-1]['content'][0]['text']
        if question != (FINDING + '\n' if name == 'excerpt' else '') + FOLLOW_UP:
            raise AssertionError(f'{name}: unexpected final question')
        replies = [p['text'] for item in items if item['role'] == 'assistant' for p in item['content']]
        if replies != ([FINDING] if task else []) + ([REVISION] if revision else []):
            raise AssertionError(f'{name}: unexpected assistant history')
        results.append(dict(route=name, kept_fact=True, old_rows=old, parent_task=task,
                            finding=finding, revision=revision, prior_replies=len(replies)))
    return results


def report(results):
    yield 'Route          Fact  Old rows  Parent task  Finding  Revision  Prior replies'
    for row in results:
        def mark(key):
            return 'yes' if row[key] else 'no'
        yield (f"{row['route']:<15}{mark('kept_fact'):<6}{row['old_rows']:<10}"
               f"{mark('parent_task'):<13}{mark('finding'):<9}{mark('revision'):<10}{row['prior_replies']}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='emit the observed marker matrix')
    args = parser.parse_args()
    rows = measure(capture())
    print(json.dumps(rows, indent=2) if args.json else '\n'.join(report(rows)))
