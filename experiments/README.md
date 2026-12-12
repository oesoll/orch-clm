# Experiment index

[Overview](../README.md) · [Runtime and paper boundaries](provenance.md) · [Live-session guide](../docs/usage.md)

## Repeat locally

Run commands from the repository root after [installation](../README.md). Both probes use the portable code in this repository and Freehand 0.1.5. A temporary project replaces the machine’s normal instruction block with a fixed brief. No live model decides the edit or supplies an answer.

| Probe | Control | What would falsify the check? |
| --- | --- | --- |
| [Sibling isolation](../demo.py) | B keeps its input while A edits. C inherits B. | The removed rows appear in A's next input, B or C loses a row, or A sees B's private label. |
| [Handoff timing](handoff.md) | All recipients answer after the edit; the snapshot time and transfer method vary. | An early fork sees the revision, a later fork retains old rows, or an excerpt imports assistant history. |

### Five-request walkthrough

```sh
python demo.py
```

```text
Request       Label      Prior reply   Old rows   Kept fact
B first       BETA-309   -             3          Last ferry: 18:40
A first       ALPHA-214  -             3          Last ferry: 18:40
A edited      ALPHA-214  A noted       0          Last ferry: 18:40
B unchanged   BETA-309   B noted       3          Last ferry: 18:40
C fork of B   BETA-309   B noted       3          Last ferry: 18:40
```

The table is computed from captured requests. The fixture, labels and replies are scripted. The demonstration checks that a change in `transcript.json` becomes a change in the next request, not just a different file on disk.

## Recalculate recorded observations

These are snapshots from an earlier local integration, **not** outputs of the offline probes. The public data lets you recalculate counts but not reconstruct the private traces.

| Run | Calls | Branches | Reported reads / input | Records |
| --- | ---: | ---: | ---: | --- |
| [Synthetic marker test](provenance.md) | 10 | 7 | 79,872 / 102,749 | [Calls](synthetic.csv) · [Row retention](synthetic-rows.csv) |
| [Release preparation](field.md) | 42 | 4 | 1,214,208 / 1,365,296 | [Calls](field.csv) |

```sh
python summarize.py
python figures/render.py --check
```

`input_tokens` includes `cached_tokens`. Compute the share as **sum of reads / sum of inputs**, not the average of per-call ratios. `output_tokens` is separate. A zero can mean missing cache metadata. In the synthetic CSV, `call` is the observed order, `session_turn` includes copied history and an empty `parent` denotes a sibling of the original seed. In the field CSV, `start_ms` is relative to the first request, `turn` is branch-local and `shared_chars` counts the first user text, not tokens.

## Add a result

Keep new tests separate from the historical runs. State the question and the comparison that could disprove it. Record the runtime, model or scripted transport, start order, number of calls and the counting unit. Check the actual next input rather than inferring it from a reply. Include a small deterministic fixture or a numeric table, the command that reads it and a test. Keep transcripts, keys, session IDs and user paths out of public artifacts. Regenerate both diagrams with `python figures/render.py` after reviewing any fixture change.
