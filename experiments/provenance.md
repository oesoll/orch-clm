# What changes in the next request?

**The seed stays fixed. Each worker edits its own copy.** The next request uses that worker’s current conversation, not a fresh copy of the seed or a replay of the full journal.

## What comes from where

- **Research.** [Context Language Models](https://arxiv.org/abs/2609.37725) gives the model control over what stays in context between calls. The paper already [studies subagents](https://arxiv.org/html/2609.37725v1#S5.SS1), and the authors’ [research harness](https://github.com/facebookresearch/context-language-models) can start a subagent with a copy of its parent’s context. This experiment applies the idea independently; it does not reproduce the paper’s benchmarks.
- **Runtime.** Microsoft’s [Freehand](https://github.com/microsoft/FreeHand) ([paper](https://arxiv.org/abs/2612.02442)) already implements the edit loop. In [freehand-ai 0.1.5](https://pypi.org/project/freehand-ai/0.1.5/), `Agent.load_transcript_if_edited` loads the revised `transcript.json` and retains model output and tool results added since the last save. Editing does not erase the separate journal. Native `session.fork` copies the current conversation and journal into a new session; the working directory and permissions remain shared.
- **Original local integration (measurement only).** `orch clm` saves common user context without calling a model, then gives each sibling a separate task. Alternatively, it forks an idle branch of the same seed. `recall` retrieves selected reply excerpts on demand. Usage reports count only calls after the branch point, excluding copied history. The live launcher and account router are local additions, not Freehand defaults.
- **Portable version in this directory.** `python clm.py` prepares a seed session, uses native forks both for siblings and for descendants, and offers `stats`, `recall` and `doctor`. You run the workers directly in Freehand. No account router, `sm` or `peer` is bundled. `demo.py` exercises this same seed and branch code with a temporary project, scripted data, scripted replies and no machine-specific context block.

## What the synthetic run tested

We specified the labels, ran B before A, and directed A to look up B’s reply and remove 460 rows. In [calls 4 and 5](synthetic.csv), A’s input fell from 11,657 to 5,164 tokens. We counted exact matches to each of the 460 synthetic reference lines in the first journal message and in the final first transcript item. [The recorded counts](synthetic-rows.csv) show zero such rows left in A and 460 each in B and its fork C. These are derived counts, not the raw transcripts. Neither B nor C made another call after A’s edit in this run. D forked C and retained the original. E and F were new siblings; G inherited E. E and G tested retries after lost acknowledgments in the original launcher. The CSV measures usage, not delivery. This tests a directed edit, not whether a model would choose a good edit unaided.

## Why prefix caching is not SCR

There are two routes to a shared key here:

- In the two **recorded runs**, the original local launcher created separate sibling sessions using an Anthropic-compatible transport. The local router set a common `prompt_cache_key` and `session_id` header per seed on the upstream Codex request.
- In the **portable CLI**, `session.fork` copies the parent's metadata. In Freehand 0.1.5 the native Responses transport, with prompt caching enabled, uses the copied internal `session_id` for both `prompt_cache_key` and the UUID-formatted `session_id` header. The session directory IDs are still distinct. Tests check this offline; they do not measure live cache reuse through this transport.

Shared routing hints can help the server reuse an identical beginning. Change the middle and ordinary prefix matching stops there, even if the ending still matches. [Suffix Cache Reuse (SCR)](https://github.com/facebookresearch/context-language-models/tree/main/suffix_cache_reuse) instead moves cached model states for surviving spans across an edit. This integration does not implement SCR. Reported cache reads neither identify the reused text nor measure savings; Freehand can record a missing count as zero.
