# When should you fork?

[Overview](../README.md) · [Experiment index](README.md) · [Script](../compare.py) · [Recorded matrix](handoff.json)

A worker has verified the current ferry timetable. Three earlier departures in the brief are obsolete. How much of that worker’s work should the next worker inherit?

## Protocol

1. Seed the timetable with `Last ferry: 18:40` and three old rows. The parent gets the task marker `PIER-27` and a scripted answer marked `CHECK-81`.
2. Fork the parent. **Do not ask the child anything yet.**
3. Drop the three old rows from the parent’s active transcript. Submit another parent turn so Freehand loads the edit and records a reply marked `CLEAN-63`.
4. Fork the updated parent. Also start two fresh siblings from the untouched seed. For one sibling, search the parent’s journal for `CHECK-81` and prepend just that reply to the question. The other is the no-transfer control.
5. Ask all four workers `When is the last ferry?` after the edit. Capture each serialized Responses request at the HTTP boundary. Return scripted replies without contacting a server.

## Observations

| Route | Old rows | Parent task | Finding | Revision | Prior assistant replies |
| --- | ---: | --- | --- | --- | ---: |
| Fresh | 3 | No | No | No | 0 |
| Forward one reply | 3 | No | Yes | No | 0 |
| Fork before edit | 3 | Yes | Yes | No | 1 |
| Fork after edit | 0 | Yes | Yes | Yes | 2 |

Every input retained the current ferry time. The early child kept its snapshot even though the parent had already removed the rows when we queried it. The late child inherited the edited document **and** more conversation history. Fewer obsolete rows do not imply a smaller total request.

`recall` reads a journal; it does not update the receiving worker. The caller explicitly added the chosen text to the new question. A fresh sibling cannot inherit a corrected seed through this step. If the correction must apply to every new sibling, prepare a new seed.

## Reproduce or challenge the result

```sh
python compare.py
python compare.py --json
python -m unittest discover -s tests -p test_compare.py
```

The probe checks all six requests through Freehand (two parent turns and four recipient turns). It compares the four recipients’ instructions, tools and cache keys, checks marker counts across each body, and distinguishes a forwarded user message from inherited assistant history. Each recipient’s local call count must start at zero and end at one. The test suite also injects an unwanted marker into a runtime note and checks that the comparison rejects it.

The [JSON fixture](handoff.json) contains observations, not prompts, identities or model outputs. The old rows, task markers and replies are synthetic. This is not a privacy boundary: the project directory is shared, journals may retain removed text, and an answer may quote earlier instructions. It measures neither answer quality nor token caching. For a separate field observation, see [the real-worker run](field.md).
