# Four workers preparing their own release

On 2026-12-13 we used the local `orch clm` integration on macOS, Freehand 0.1.5, one Codex account and GPT-6.3-Astra at high reasoning effort. We asked four independent workers to prepare this case study. They received the same documentation, draft, code and tests, then different assignments. No worker was given another worker’s answer. They shared the filesystem; separate transcripts are not a sandbox.

| Worker | Assignment | First input | Cache reads on first request |
| --- | --- | ---: | ---: |
| cache | Edit only its own context and inspect the result | 15,568 | 0 |
| port | Build the offline demonstration | 15,603 | 14,720 |
| paper | Check attribution and limits of the claims | 15,540 | 14,720 |
| user | Test the public dependencies from an empty home | 15,516 | 14,720 |

The first four **worker starts** accounted for 44,160 reported cache reads out of 62,227 input tokens (70.97%). The later three starts alone were 94.64%. The other workers started 11.695–14.314 seconds after the first request began, before it finished at 14.752 seconds. This is one staggered run, not four simultaneous cold requests. We did not measure a control run with different routing keys. The server does not tell us exactly which text was reused.

## What changed after the edit?

The first boundary check rejected a blank line and made no change. During turn 2 the `cache` worker removed two full source blocks from its first user message. It kept the instructions and three documents. This was an **explicit assignment**, not a model deciding on its own to compress context.

| Request from `cache` | Characters in shared item | Total input tokens | Reported cached | Input minus reported cached |
| --- | ---: | ---: | ---: | ---: |
| 2, before edit | 46,644 | 16,304 | 14,720 | 1,584 |
| 3, after edit | 18,523 | 10,397 | 0 | 10,397 |
| 4, follow-up | 18,523 | 11,365 | 9,728 | 1,637 |

Total input fell by 5,907 tokens (36.2%), yet the portion not reported as cached **grew** for the next request. Shorter context is not necessarily cheaper. A zero may be an unreported read count. New tool results arrived between calls, so the difference is not the token count of the removed code. Removing the blocks did not erase the journal, tool excerpts or files on disk.

The important check was the next input, not just the file. We reconstructed all 42 Freehand request bodies from its local traces and checked the recorded hashes, usage against the branch journals and totals against `orch clm stats`. This is the Freehand side **before** router translation, not the provider’s internal representation. Initial system instructions, tools and shared user items matched, while all four assignments differed. All five post-edit requests by `cache` had the exact shortened shared item. All 25 post-edit requests by the other three workers still carried the exact original.

## Inspect the numbers

[Field CSV](field.csv) lists request starts relative to the earliest start. `turn` is local to a branch; `shared_chars` measures the first user text, not the whole prompt. `input_tokens` includes `cached_tokens`. Across 42 calls, 1,214,208 of 1,365,296 input tokens were reported cached (88.93%); output was 19,552 tokens. This includes repeated history **within** workers and is not a cross-worker reuse rate. The coordinator and separate reviewer are excluded.

Run `python summarize.py` from the project root. It also reads the earlier [synthetic experiment](synthetic.csv) described in [provenance](provenance.md). No raw project content, user instructions, session IDs or request traces are published in these CSVs. The tables let readers check arithmetic, not independently inspect the private traces or estimate billing, speed or answer quality.
