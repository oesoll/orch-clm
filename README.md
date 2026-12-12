# orch clm

**What does an agent inherit when its parent edits the conversation?**

An experimental multi-agent harness built on [Microsoft Research’s Freehand](https://github.com/microsoft/FreeHand), inspired by [Context Language Models](https://arxiv.org/abs/2609.37725). Start workers from one brief, fork a conversation, or pass along just one answer. Inspect what reaches the next request.

[Quick start](#quick-start) · [Experiments](experiments/README.md) · [Live sessions](docs/usage.md) · [Citations](ACKNOWLEDGMENTS.md) · [한국어](README.ko.md)

![Offline comparison: fresh and excerpt workers keep three old rows. A fork taken before the edit keeps three, while a fork taken afterwards keeps none. All four retain the current fact.](figures/handoff.svg)

**A fork is a snapshot, not a subscription.** We created one child before the parent removed obsolete ferry times and another after. Both received their question *after* the edit. Only the later child inherited the shorter timetable. A fresh worker that received a selected answer got the finding without the parent’s task, but still started with the old timetable.

This is a scripted test of request construction, not a model benchmark. [Inspect the four inputs and controls →](experiments/handoff.md)

## Quick start

Use Python 3.10+ on macOS or Linux. From the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python compare.py
```

Installation needs a package index or cached packages. After installation, the experiments below need **no account, API key, model or network**. They use Freehand 0.1.5 internals in a temporary home, with scripted replies and an explicit edit. Requests are captured in memory instead of sent.

| Question | Run | Evidence |
| --- | --- | --- |
| Does an edit change another worker’s input? | `python demo.py` | [Five requests](experiments/README.md) |
| Which parts of the parent reach each child? | `python compare.py --json` | [Four routes](experiments/handoff.json) |
| What happened in two recorded runs? | `python summarize.py` | [42 field calls](experiments/field.csv) · [10 synthetic calls](experiments/synthetic.csv) |

`python summarize.py` needs only the standard library. To check the harness, run `python -m unittest discover -s tests`.

## What happened with real workers?

Four workers helped prepare this repository. One removed two code blocks from its active input. Its next request used **5,907 fewer input tokens**, but the portion not reported as cached rose from **1,584 to 10,397**. The other three workers retained the original shared text across all 25 of their subsequent requests.

![Field run: input fell from 16,304 to 10,397 tokens. Reported cache reads went from 14,720 to zero, then 9,728 on the next call.](figures/reads.svg)

The four first requests together reported 44,160 cached tokens out of 62,227 (70.97%). Across all 42 calls the share was 88.93%, **including reuse within each worker**. Neither number measures savings. This was one staggered run, not a controlled comparison. [Method, raw counts and limitations →](experiments/field.md)

Those runs used a local launcher and account router. This portable version uses Freehand’s native forks and transport. It does not include the launcher, reproduce its delivery system or guarantee the same cache behavior.

## Use your own sessions

`clm.py` prepares sessions; Freehand runs them. Start with `python clm.py doctor` and follow the [live guide](docs/usage.md). Live runs can incur charges and execute commands with your permissions. Siblings share files. Use only trusted inputs and a disposable environment for unfamiliar code.

| Command | Purpose |
| --- | --- |
| `seed --file BRIEF` | Freeze the common starting material without calling a model. |
| `branch ID` | Fork a seed or a branch with a completed reply. |
| `recall ID [QUERY]` | Find a branch’s own replies without sending them anywhere. |
| `diff A B` | Compare recorded request inputs without printing the conversation. |
| `stats ID` | Count only calls made after this branch was created. |

## Research and attribution

Shao et al. proposed [Context Language Models](https://arxiv.org/abs/2609.37725). Zeng et al.’s [Freehand](https://arxiv.org/abs/2612.02442) provides the editable transcript, turn loop, journal and fork. This independent project tests how those primitives behave across workers. It is not an official implementation, a reproduction of the papers’ benchmarks or an implementation of Suffix Cache Reuse. References do not imply affiliation or endorsement.

[Research and implementation boundaries](experiments/provenance.md) · [Authors and BibTeX](ACKNOWLEDGMENTS.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

Original code: [MIT](LICENSE). The papers, research code and separately installed dependencies retain their own terms.
