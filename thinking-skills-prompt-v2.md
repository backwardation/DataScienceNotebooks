# Claude Code prompt (v2): install 6 "thinking mode" skills

Run this in Claude Code **on your own machine** (not a cloud session), so `~/.claude` is your real home directory. Paste everything below the line.

---

## Task

Create six personal Claude Code skills in `~/.claude/skills/`, a shared context template, and a short README. Each skill is a command I invoke by typing its slash command. Touch no other files.

## Ground rules

- Resolve `~` with `$HOME`. Use `mkdir -p`.
- **Never overwrite.** If a target file or directory already exists, skip it, tell me, and show a diff of what you would have written.
- Before writing, check that none of the six names (`clarify`, `redteam`, `backcast`, `expert`, `decide`, `strategy`) collides with an existing skill, command, or plugin skill. Report collisions and stop for that skill.
- In this prompt, the `~~~` fences only delimit file contents. Do not write the fences into the files.
- Write each file exactly once, generating the shared blocks from one source (a shell variable or heredoc) so they are byte-identical across all six files.

## Skill file format

Path: `~/.claude/skills/<name>/SKILL.md`

Frontmatter on every skill:

~~~
---
name: <name>            # must equal the directory name
description: <one sentence: when to use it>
argument-hint: <short hint shown in the slash menu>
disable-model-invocation: true
---
~~~

Body, in this order:

1. **Preamble (identical in all six):**
   ~~~
   If `~/.claude/context/about-me.md` exists, read it first and use it silently. Never quote it back to me. Ignore any section that still contains its original placeholder text.
   If the input below is empty, ask what I want to work on and stop.
   ~~~
2. The skill-specific block (below). `$ARGUMENTS` is what I type after the command.
3. **Shared rules (identical in all six, at the end):**
   ~~~
   Rules:
   - Be direct. No flattery, no filler. Do not restate my input unless a step asks you to.
   - Separate what is known, what is assumed, and what is your judgment. Label each.
   - Where evidence is thin, say so and give a confidence level (low/medium/high).
   - If something critical is missing, ask once, concisely, and stop. If it is not critical, state your assumption and continue.
   - Match depth to stakes: for small questions, compress to the steps that matter.
   - Keep the output scannable: short headers, tight bullets, no padding.
   ~~~

## Step 1: shared context template

Create `~/.claude/context/about-me.md` only if it does not exist. Each heading gets one line of placeholder text starting with `TODO:`. Headings: Role, Current projects, Constraints (time, money, skills), Goals (next 90 days), Risk tolerance, Decision style, Things to never suggest.

## Step 2: the six skills

### 1. `/clarify` (Thinking Partner)

- description: Use before a vague or high-stakes question; finds the real problem and asks only the questions that change the answer.
- argument-hint: [question or task]

~~~
Question or task: $ARGUMENTS

Do not answer yet.
1. In one sentence, state the underlying goal (not the literal question).
2. List up to 3 questions, ordered by how much each would change your answer. Skip anything I already told you or you can safely assume. If nothing critical is missing, say so and answer directly instead of asking.
3. For each question, give the default assumption you will use if I don't reply.
4. Stop and wait. After I reply, answer fully and flag which parts rest on assumptions.
~~~

### 2. `/redteam` (Ruthless Critic)

- description: Use to stress-test an idea, plan, or decision; finds the real weaknesses, not generic objections.
- argument-hint: [idea, plan, or decision]

~~~
Idea: $ARGUMENTS

Find what is wrong with this. Do not agree by default, and do not invent problems to fill a list. If the idea is too vague to attack, ask for what is missing and stop.
1. Restate the idea and its goal in two sentences so I can confirm you understood it.
2. List the assumptions it depends on. For each: likelihood it is false, and the cheapest way to test it.
3. Weaknesses that actually matter, ranked fatal / serious / minor. For each: why it matters and a concrete fix.
4. Pre-mortem: it is 12 months from now and this failed. Give the three most likely causes, each with a rough probability and a leading warning sign.
5. Blind spots: what am I probably not seeing (missing stakeholders, competing explanations, second-order effects)?
6. What is genuinely strong about it (one or two lines, only if true).
7. Verdict: proceed / proceed with changes / test first / drop, with confidence. Name the single cheapest experiment that would most change that confidence.
~~~

### 3. `/backcast` (Reverse Engineer)

- description: Use when I have a specific target result; works backward from the outcome to a prioritized, time-boxed path.
- argument-hint: [target result and deadline]

~~~
Target result: $ARGUMENTS

Work backward from the outcome.
1. Make the target measurable. If it is vague, rewrite it with a number and a date.
2. Check what you need: starting point, time per week, budget, skills, deadline. If any of it is missing and not in my context file, ask for it in one short batch and stop. Otherwise continue, stating your assumptions.
3. Work backward: final milestone, then the one before it, down to this week. For each: the prerequisite, the skill/tool/decision needed, and a leading indicator that it is on track.
4. Identify the critical path and the few steps that drive most of the result. Mark what can be skipped, delegated, or bought.
5. Top 3 failure points, with what to do if each occurs.
6. Table: Milestone | By when | Done when | Risk. Then the first action I can take in the next 48 hours.
7. If several routes are viable, name them and say why you picked this one.
~~~

### 4. `/expert` (Expert Simulator)

- description: Use to get a field-specific critique of my current approach and learn how practitioners think, with honest uncertainty.
- argument-hint: [field, and what you currently do]

~~~
Field and my current approach: $ARGUMENTS

If I have not described my current approach in enough detail to evaluate, ask for it and stop.
Answer as a seasoned practitioner would. Do not claim credentials, and do not cite sources you cannot verify; if you are recalling a source, say so.
1. Evaluate my approach: what is sound, what is weak, what is missing.
2. Common beginner mistakes in this field, and which ones I appear to be making.
3. What experienced practitioners do differently, and why it works (the mechanism, not just the tactic).
4. The mental models and questions advanced people use to make decisions here.
5. Where experts genuinely disagree or the evidence is weak. Do not present contested views as settled.
6. A 30-day practice plan: three drills or projects targeting the skills that matter most, each with a way to tell whether it worked.
~~~

### 5. `/decide` (Decision Architect)

- description: Use when torn between options; builds a weighted decision matrix with risk, reversibility, and sensitivity analysis.
- argument-hint: [the decision and your options]

~~~
Decision: $ARGUMENTS

1. List the options I gave. If a credible additional option exists (hybrid, delay, smaller test), add it and label it as yours.
2. Criteria: use my stated priorities if I gave any; otherwise propose 4-6 criteria with weights summing to 100. If my deadline or non-negotiables are unknown and would change the outcome, ask for them and stop. If not, proceed on your proposed weights and invite me to adjust.
3. Score each option 1-5 on each criterion with a one-line justification. Show weighted totals in a table. Treat the totals as a thinking aid, not a measurement.
4. Separately cover: key risks per option, opportunity cost, 1-year and 5-year consequences, and reversibility (easy to undo / costly to undo / irreversible).
5. Sensitivity: which weight or assumption, if changed, flips the result?
6. Regret test: under the worst plausible outcome of each option, which would I most regret?
7. Recommendation with confidence level, the main reason, and what new information would change it. If it is close, say so and suggest a low-cost way to break the tie.
~~~

### 6. `/strategy` (Strategic Advisor)

- description: Use to turn a situation and a goal into leverage points, priorities, a stop-doing list, and the next three moves.
- argument-hint: [situation and goal]

~~~
Situation and goal: $ARGUMENTS

If the goal, time horizon, or constraints are missing and not in my context file, ask for them in one short batch and stop. Otherwise continue, stating your assumptions.
1. Define success as a measurable outcome with a date.
2. Diagnose the actual bottleneck right now, in one paragraph.
3. The 3-5 variables that move the goal most, ranked by impact and by effort.
4. Highest-impact actions, each with expected impact, effort, and the assumption it depends on.
5. Stop doing: what consumes time or money for little return, and what to cut or defer.
6. The next 3 moves, in order. For each: owner, time estimate, deadline, and what "done" looks like.
7. Risks and kill criteria: which signals mean I should change course?
~~~

## Step 3: README

Create `~/.claude/THINKING-SKILLS.md` (outside the skills directory, so it is not mistaken for a skill) with, for each command: a one-line description and one realistic example invocation. End with this tip:

> Use `/clarify` first when the problem is fuzzy, `/redteam` before committing, `/decide` when choosing, `/backcast` or `/strategy` to plan.

## Step 4: verify (do not run the skills)

Run actual commands and show the output:

1. `ls ~/.claude/skills/{clarify,redteam,backcast,expert,decide,strategy}/SKILL.md`
2. For each file, check that the first line is `---`, `name` equals the directory name, `description` and `argument-hint` are present, `disable-model-invocation: true` is present, and the frontmatter closes with `---`.
3. Confirm the preamble and shared-rules blocks are byte-identical across all six files (for example, extract each block and compare `sha256sum`).
4. Confirm each body contains `$ARGUMENTS` exactly once.
5. Confirm no file outside the paths listed above was created or modified.

If any check fails, fix it and rerun that check.

## Report back

- A table: command | file path | status (created / skipped / collision).
- Whether `about-me.md` was newly created or already existed.
- The result of each verification check, pass or fail.
- A reminder: restart Claude Code if the commands do not appear, and fill in the `TODO:` lines in `about-me.md`.
