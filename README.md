# orch clm

An experimental multi-agent harness built on [Microsoft Research’s Freehand](https://github.com/microsoft/FreeHand), inspired by [Context Language Models](https://arxiv.org/abs/2609.37725).

This is an independent project, not an official implementation of either paper. References to the research teams do not imply affiliation or endorsement.

**If one worker edits its context, what does the next request contain?** Start two workers with the same material, let one discard obsolete data, then inspect both inputs. A third worker can inherit a conversation instead of starting over.

## Run the offline experiment first

Python 3.10+ on macOS or Linux. From this directory:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py
```

The install needs the package index or a populated cache. The demo itself requires **no API key, network, account, daemon or model**. It exercises `clm.py` with a temporary trusted directory and a fixed ferry timetable instead of your project instructions, runs real Freehand turns and intercepts five serialized HTTP requests in memory. The replies and the edit are scripted. It checks the inputs, not model intelligence or cache hits.

```text
Request       Label      Prior reply   Old rows   Kept fact
B first       BETA-309   -             3          Last ferry: 18:40
A first       ALPHA-214  -             3          Last ferry: 18:40
A edited      ALPHA-214  A noted       0          Last ferry: 18:40
B unchanged   BETA-309   B noted       3          Last ferry: 18:40
C fork of B   BETA-309   B noted       3          Last ferry: 18:40
```

Run `python -m unittest discover -s tests` for the offline checks. The project pins `freehand-ai==0.1.5` because it relies on runtime internals.

## Try it with your own Freehand setup

`clm.py` prepares native sessions. It does not launch background workers or supply credentials. The commands below use the **same activated environment, project directory and Freehand home**. Use a fresh directory for your own experiment and adjust the paths to this script and brief if needed. First run `freehand` in a project you trust and complete its normal provider setup and folder trust prompt. Exit without sending a request. Run `python clm.py doctor` to check the installed version, folder trust and local authentication settings. This is not a connectivity check.

**Live Freehand runs model-generated commands with your permissions.** Use a disposable VM or container for unfamiliar code. Siblings share files, not just a starting brief. Use trusted materials only: the seed includes Freehand’s usual environment and instructions, and a fork can copy journals, snapshots and images. Do not put secrets in the brief. Edits are not secure deletion.

```sh
# Preparation only. Keep the seed untouched; only resume branch IDs.
SEED=$(python clm.py seed --file examples/brief.md) &&
A=$(python clm.py branch "${SEED:?seed failed}") &&
B=$(python clm.py branch "${SEED:?seed failed}") &&
printf 'A: %s\nB: %s\n' "$A" "$B"
```

The following native Freehand commands **send requests** and may incur charges. Each runs one task to completion in the foreground. Stop on errors.

```sh
freehand --resume "${A:?missing branch A}" -p 'Which requirement is still binding? Answer briefly without tools.' &&
freehand --resume "${B:?missing branch B}" -p 'Describe one ambiguity. Answer briefly without tools.' &&
python clm.py recall "$B" --limit 1 &&
C=$(python clm.py branch "$B") &&
freehand --resume "${C:?missing branch C}" -p 'Turn that ambiguity into one test case. No tools.' &&
python clm.py stats "$C"
```

Create siblings one at a time: a parent is locked during a fork. Only fork a branch after a completed reply, not immediately after an interruption or rewind. The CLI returns full session IDs, not names. Use `freehand --resume "${A:?missing branch A}"` for interactive follow-ups. `recall ID [query]` shows recent matching assistant excerpts from that branch’s journal, including intermediate replies, excluding inherited and rewound turns. It **prints** results; it never injects them into another conversation. `stats ID` counts calls after the fork, including work later rewound. A zero cache read may mean usage was not reported. If a project, configuration or prompt changes, make a new seed. Check the working directory and permissions yourself before native resume.

`seed` creates a real Freehand session containing the brief, not a file in this repository. Branches are native forks with distinct directory IDs. The default Responses provider in Freehand 0.1.5 can reuse the parent’s internal affinity value across forks; other transports may behave differently. Transcripts, snapshots and logs stay under the Freehand home until you manage them there. After the first call the native display can include inherited usage; `stats` starts at the fork point.

## What happened with real models?

We used four workers to prepare this project. One removed two code blocks. Its next input shrank from **16,304 to 10,397 tokens**, but reported cache reads dropped from **14,720 to 0**. The other three workers continued to send the original shared text. [Read the field notes and numbers](experiments/field.md) or run `python summarize.py` with just the standard library.

Those measurements used the original, local `orch clm` integration with `sm`, `peer` and an account router. This portable version uses Freehand’s own model configuration, session fork and transport instead. It does not reproduce that router, delivery/retry system or cache rates. No cache hit is guaranteed.

## Credits and license

The original code in this repository is available under the [MIT License](LICENSE). The papers, research code and separately installed dependencies retain their own terms.

[Authors and citations](ACKNOWLEDGMENTS.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [What each project contributes](experiments/provenance.md)
