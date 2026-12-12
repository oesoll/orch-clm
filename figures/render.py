"""Render both README figures directly from the checked-in observations. Stdlib only."""
import argparse
import csv
from html import escape
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'experiments'
INK = '#102738'
MUTED = '#486274'
PAPER = '#fbfcfd'
LINE = '#d5e0e6'
GREEN = '#006c59'
ORANGE = '#a34018'
BLUE = '#2356a1'


def canvas(title, description, height):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            '<style>text{font-family:Arial,Helvetica,sans-serif;font-variant-numeric:tabular-nums}</style>',
            f'<rect width="960" height="{height}" fill="{PAPER}"/>']


def text(x, y, label, size=20, color=INK, weight=400, align='start'):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{align}">{escape(str(label))}</text>')


def box(x, y, width, height, color, radius=0):
    return (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="{radius}" fill="{color}"/>')


def handoff():
    rows = json.loads((DATA / 'handoff.json').read_text())
    labels = {'fresh': 'Fresh from seed', 'excerpt': 'Forward one reply',
              'fork-before': 'Fork before edit', 'fork-after': 'Fork after edit'}
    s = canvas('What travels with a fork?', 'Four next requests, recorded offline. '
               'Only the fork made after the edit drops the old rows.', 408)
    s += [text(32, 43, 'What travels with a fork?', 30, INK, 700),
          text(32, 77, 'The parent drops three old rows. All four workers get the same question after the edit.', 20, MUTED)]
    for x, name in [(32, 'Start from'), (329, 'Kept fact'), (468, 'Old rows'), (608, 'Task'), (740, 'Finding'), (871, 'Revision')]:
        s.append(text(x, 126, name, 19, MUTED, 700, 'start' if x == 32 else 'middle'))
    for i, row in enumerate(rows):
        y = 138 + 54*i
        s += [box(32, y, 896, 1, LINE), text(32, y+35, labels[row['route']], 21, INK, 700)]
        for x, key in [(329, 'kept_fact'), (468, 'old_rows'), (608, 'parent_task'),
                       (740, 'finding'), (871, 'revision')]:
            value = row[key]
            if key == 'old_rows':
                color, bg, label = (ORANGE, '#fce9df', value) if value else (GREEN, '#def3ed', 0)
            elif value:
                color, bg, label = BLUE, '#e6effd', 'Yes'
            else:
                color, bg, label = MUTED, PAPER, '—'
            s += [box(x-42, y+10, 84, 34, bg, 7), text(x, y+34, label, 20, color, 700, 'middle')]
    s += [box(32, 354, 896, 1, LINE), text(32, 387, 'OFFLINE   /   Freehand 0.1.5', 16, MUTED, 700),
          text(928, 387, 'Scripted requests and replies   ·   —  absent', 17, MUTED, 400, 'end')]
    return '\n'.join(s + ['</svg>', ''])


def reads():
    with (DATA / 'field.csv').open(encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r['branch'] == 'cache' and 2 <= int(r['turn']) <= 4]
    scale = 485 / max(int(r['input_tokens']) for r in rows)
    s = canvas('A shorter input with fewer reported cache reads',
               'The first request after the edit reports zero cache reads. Reads resume on the next call.', 354)
    s += [text(32, 44, 'A shorter input can mean fewer cache reads', 29, INK, 700),
          text(32, 77, 'One worker   /   input tokens on three successive requests', 20, MUTED)]
    for x, color, label in [(32, GREEN, 'Reported cached'), (248, '#d97945', 'Other input')]:
        s += [box(x, 105, 17, 17, color, 3), text(x+26, 120, label, 18, MUTED)]
    s += [text(809, 120, 'Cached', 19, MUTED, 700, 'end'), text(927, 120, 'Total', 19, MUTED, 700, 'end')]
    for i, (row, label) in enumerate(zip(rows, ['Before edit', 'After edit', 'Next call'], strict=True)):
        total, cached = int(row['input_tokens']), int(row['cached_tokens'])
        y = 151 + i*53
        left, end = round(cached*scale), round(total*scale)
        s += [text(32, y+23, label, 20, INK, 700), box(195, y, 485, 30, '#ebeff3'),
              box(195, y, left, 30, GREEN), box(195+left, y, end-left, 30, '#d97945'),
              text(809, y+23, f'{cached:,}', 21, GREEN, 700, 'end'),
              text(927, y+23, f'{total:,}', 21, INK, 700, 'end')]
    s += [box(32, 304, 896, 1, LINE), text(32, 335, 'FIELD   /   local integration', 16, MUTED, 700),
          text(928, 335, 'A missing cache count can appear as zero.', 17, MUTED, 400, 'end')]
    return '\n'.join(s + ['</svg>', ''])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail instead of updating stale files')
    args = parser.parse_args()
    for draw in (handoff, reads):
        path = HERE / (draw.__name__ + '.svg')
        svg = draw().encode('utf-8')
        if args.check:
            if not path.is_file() or path.read_bytes() != svg:
                raise SystemExit(f'Stale figure: {path.name}. Run python figures/render.py')
        else:
            path.write_bytes(svg)
