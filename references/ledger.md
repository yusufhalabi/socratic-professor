# Working with the course ledger

Run `python3 /absolute/path/to/this/skill/scripts/study.py` followed by a command below. The default library is `~/Documents/Codex/Socratic Studies` across chats. For a different library, use `--library "/absolute/path"` **before** the command every time. Use this override for fictional demos and tests. A local Python 3.9+ on macOS or Linux is sufficient.

| Command | Use |
|---|---|
| `status` | List course IDs, titles and current unit states. |
| `status COURSE` | Recover the syllabus, submissions, assessed skills, notes and pending question. The event list is chronological. |
| `begin INPUT` | Create a course with its goal and time budget. |
| `plan COURSE INPUT` | Save the ordered unit list. You can replan untouched units. Preserve units that already have activity verbatim. |
| `log COURSE INPUT` | Append one observation, checkpoint, submission or review. |
| `tree` | Build or refresh Knowledge tree.html, including for an empty library. |

INPUT is a UTF-8 JSON file or `-` for stdin. Use a private temporary input for learner work. Let this helper manage library.json, its lock, the generated HTML and local artifact copies. Every save prints the tree's actual path. Link that path in chat. If a render is interrupted after a committed save, retry with the same input or run `tree`. Stable event IDs make retries idempotent. Inspect the result before claiming a save succeeded.

## Course and syllabus

Begin with an object such as `{"id":"reading-poetry","title":"Reading a poem","goal":"Defend a close reading in a recorded talk.","budget":"Three weeks, two hours per week."}`. Put the central question in the goal or diagnostic note. IDs are lowercase words or numbers separated by hyphens.

A plan is an array of units in prerequisite order. Each follows this shape. Repeat the structure for succeeding units. Earlier unit IDs in `requires` are all necessary for credit. Parallel units may share a prerequisite. A course finishes when every unit, including the capstone, is complete.

```json
[{
  "id": "line-break", "title": "The line break",
  "question": "What does a reader know halfway through a broken word?",
  "outcome": "Explain a formal choice through a controlled comparison.",
  "workload": "45 minutes", "requires": [], "concepts": ["Lineation", "Attention"],
  "readings": [{"id":"wheelbarrow","author":"William Carlos Williams","title":"The Red Wheelbarrow","scope":"The whole poem, twice","purpose":"Compare one break with an unbroken version.","url":"https://poets.org/poem/red-wheelbarrow"}],
  "format": "Close reading",
  "assignment": "Write a short note for another reader. Identify one break and predict how moving it changes what they notice.",
  "criteria": ["Locate and describe one break accurately.", "Test a specific changed break against the original."]
}]
```

Reuse an existing concept label when it denotes the same idea in another course. The viewer connects matching labels. The optional reading URL may be omitted for a print or learner-provided source.

## Recording learning

Each event has a fresh stable slug `id` and a `kind`. Retry the same payload under the same ID. A `unit` is optional for the first three kinds and required for the rest.

| Kind | Other fields |
|---|---|
| diagnostic | `text` with actual question, learner response or identified self-report, and placement rationale. |
| note | `text` with the observed strength, uncertainty or correction and the evidence for it. |
| checkpoint | `text` with the learner's current task or pending question. On resume, check subsequent events before repeating it. |
| reading | `reading` (assigned source ID) and `text` stating what portion was read and how you know. A partial reading is valid. |
| submission | `title` and exactly one of `text` (full submitted words), `file` (absolute local path, archived at submission), or `url` (learner-supplied web link). For an editable external link, capture the version reviewed as a local file if available. |
| review | `submission` (latest submission ID), `marks` in published criterion order, `feedback`, and `defense` when available. |

For each mark use `{"met":true,"evidence":"Specific passage, timestamp or observation and why it meets the criterion."}`. A defense is `{"question":"…","answer":"Learner’s actual answer","met":true,"evidence":"Why the answer transfers or defends the work."}`. If any rubric criterion needs revision you may omit the defense. If all are met, save the defense question as a checkpoint and wait for the response before logging the review. A later defense can be reassessed against the same unchanged submission. A changed artifact gets its own submission ID. A review's computed pass requires every mark and the defense to pass.

The tree records local file submissions under works/ next to the HTML. Keep that directory alongside the tree when moving a library. The standalone HTML contains the study notes and inline submissions; share it only at the learner’s request.
