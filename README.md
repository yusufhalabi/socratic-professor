# Socratic Professor

A Codex skill for independent study. Pick a topic and a piece of work you want to make. The professor gives you a diagnostic, builds a syllabus around your goal, and reviews what you produce. Each unit has assigned readings, a deliverable, and criteria you can see before you begin.

[Explore the example knowledge tree](https://yusufhalabi.github.io/socratic-professor/)

## Try the tree

Open **The art of close reading**, select **The line break**, then select **Before the barrow** beneath it. You can read the fictional learner’s submission, their professor’s comments, and the answer they gave in defense of their reading. **View portfolio** collects submissions across both example courses.

## Install in Codex

The ledger uses Python 3.9 or later on macOS or Linux. Install the skill into your local Codex skills directory.

```sh
git clone https://github.com/yusufhalabi/socratic-professor.git "${CODEX_HOME:-$HOME/.codex}/skills/socratic-professor"
```

In a new Codex chat, try a prompt like this.

> Use $socratic-professor to teach me documentary film. I have three hours a week and want to make a five-minute video essay.

## Return to a course

Ask the professor to resume your course or show your knowledge tree. It keeps the readings you report, the questions you leave open, and each version of your submitted work. To unlock a dependent unit, satisfy the rubric and answer a follow-up question about the work.

Your library lives in `~/Documents/Codex/Socratic Studies` by default. Its HTML tree opens locally and refreshes after each save. The public demo contains two fictional courses. See the [ledger guide](references/ledger.md) for custom library locations and the course format.

The questioning format draws on [Jane Street’s Socratic Tutor](https://github.com/janestreet/agent_skills/blob/master/socratic-tutor/SKILL.md).
