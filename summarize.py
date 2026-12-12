"""Recalculate the published token shares from the numeric records (stdlib only)."""
import csv
from pathlib import Path


def load(name):
    with (Path(__file__).parent / 'experiments' / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def show(label, rows):
    total = sum(int(r['input_tokens']) for r in rows)
    cached = sum(int(r['cached_tokens']) for r in rows)
    print(f'{label:29s} {len(rows):2} calls   {cached:9,} / {total:9,}   {cached/total:7.2%}')


def main():
    field = load('field.csv')
    first = [r for r in field if int(r['turn']) == 1]
    print('Reported cache reads / total input; not a cost estimate.')
    show('Field: all first requests', first)
    show('Field: later three starts', first[1:])
    show('Field: including follow-ups', field)
    synth = load('synthetic.csv')
    show('Synthetic: first two starts', synth[:2])
    show('Synthetic: all', synth)
    print('\nField: requests surrounding the directed edit')
    for r in field:
        if r['branch'] == 'cache' and 2 <= int(r['turn']) <= 4:
            print('Turn {turn}: {shared_chars} shared characters, {input_tokens} input, {cached_tokens} cached'.format(**r))


if __name__ == '__main__':
    main()
