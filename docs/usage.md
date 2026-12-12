# Run with your own Freehand setup

[Overview](../README.md) · [Offline experiments](../experiments/README.md)

## Before sending a task

`clm.py` prepares native sessions. It does not launch background workers or supply credentials. The commands below use the **same activated environment, project directory and Freehand home**. Use a fresh directory for your own experiment and adjust the paths to this script and brief if needed. First run `freehand` in a project you trust and complete its normal provider setup and folder trust prompt. Exit without sending a request. Run `python clm.py doctor` to check the installed version, folder trust and local authentication settings. This is not a connectivity check.

**Live Freehand runs model-generated commands with your permissions.** Use a disposable VM or container for unfamiliar code. Siblings share files, not just a starting brief. Use trusted materials only: the seed includes Freehand’s usual environment and instructions, and a fork can copy journals, snapshots and images. Do not put secrets in the brief. Edits are not secure deletion.

## 1. Prepare two independent sessions

Run the examples from the repository root. Save the printed IDs: the shell variables only last for this shell.

```sh
# Preparation only. Keep the seed untouched; only resume branch IDs.
SEED=$(python clm.py seed --file examples/brief.md) &&
A=$(python clm.py branch "${SEED:?seed failed}") &&
B=$(python clm.py branch "${SEED:?seed failed}") &&
printf 'A: %s\nB: %s\n' "$A" "$B"
```

## 2. Run two tasks and fork a reply

The following native Freehand commands **send requests** and may incur charges. Each runs one task to completion in the foreground. Stop on errors.

```sh
freehand --resume "${A:?missing branch A}" -p 'Which requirement is still binding? Answer briefly without tools.' &&
freehand --resume "${B:?missing branch B}" -p 'Describe one ambiguity. Answer briefly without tools.' &&
python clm.py recall "$B" --limit 1 &&
C=$(python clm.py branch "$B") &&
freehand --resume "${C:?missing branch C}" -p 'Turn that ambiguity into one test case. No tools.' &&
python clm.py stats "$C"
```

## 3. Compare recorded inputs without printing the conversation

```sh
python clm.py diff "$A" "$B"
python clm.py diff "$B" "$C"
```

The default compares **local request 1** in each session. For two turns of one branch, use `python clm.py diff "$A" "$A" --left 1 --right 2` once it has made a second request. This reads local Freehand traces; it makes no provider call. Request numbers count attempts, including retries. A child’s first local request can be turn 2 or later because turn numbers follow its parent.

| Field | How to read it |
| --- | --- |
| `left`, `right` | Local request number, inherited turn number, input item count and whether Freehand recorded a successful response. A false `response_ok` can mean the call is still in progress. |
| `same_frame` | All non-input body fields match, including the tools, model settings and cache key when present. Headers are not compared. |
| `common_prefix_items` | Number of consecutive equal input items from the beginning. A difference inside item 1 gives zero even if most of its text matches. |
| `same_input` | The full input arrays match, including any runtime notes and cache markers. |

With the tested Responses transport the first two siblings typically share the first user item, then diverge at the task. A fork may carry both the task and the answer. These counts **are not cached tokens**. The command verifies each recorded request checksum before comparison. Missing traces, incompatible input formats or failed checks produce an error, not a guessed match. It reads the selected sessions’ trace logs into memory. The report omits text and session IDs; the underlying traces are sensitive.

## Session and journal behavior

Create siblings one at a time: a parent is locked during a fork. Only fork a branch after a completed reply, not immediately after an interruption or rewind. The CLI returns full session IDs, not names.

Use `freehand --resume "${A:?missing branch A}"` for interactive follow-ups.

`recall ID [query]` shows recent matching assistant excerpts from that branch’s journal, including intermediate replies, excluding inherited and rewound turns. It **prints** results; it never injects them into another conversation.

`stats ID` counts calls after the fork, including work later rewound. A zero cache read may mean usage was not reported. If a project, configuration or prompt changes, make a new seed. Check the working directory and permissions yourself before native resume.

`seed` creates a real Freehand session containing the brief, not a file in this repository. Branches are native forks with distinct directory IDs. The default Responses provider in Freehand 0.1.5 can reuse the parent’s internal affinity value across forks; other transports may behave differently. Transcripts, snapshots and logs stay under the Freehand home until you manage them there. After the first call the native display can include inherited usage; `stats` starts at the fork point.

## Troubleshooting

- **No Freehand or a different version:** activate the environment used for installation. `python -m pip show freehand-ai` should report 0.1.5, and `command -v freehand` should point inside the same environment.
- **No trust decision:** use Freehand’s folder prompt in a project you trust. Do not grant blanket trust just to run a demo; use `python demo.py` instead.
- **A branch is locked:** wait for the running turn or another fork to finish. The command does not queue a second action.
- **An edit is pending:** the runtime must confirm the edit in a completed turn. Do not use the seed itself for tasks.
- **No local request:** verify the full ID and the Freehand home. A prepared branch has no local request until it runs. Copied parent history is not a local request.
