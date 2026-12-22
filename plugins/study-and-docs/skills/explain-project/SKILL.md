---
name: explain-project
description: Use when someone wants to understand, present or defend a project they built or inherited (a course project, pipeline, app or analysis), asks how a part of it works, why it was designed that way, where its numbers, rules or lists come from, or wants a report section, talk script or examiner Q&A that explains it. Covers grounding every claim in the actual files and outputs, separating what is fixed from what the data decides, and checking that figures and labels say what the numbers mean.
---

# Explaining a Project

The reader usually helped build the project, or has to present it, but does not
yet understand it. The goal is that they can explain it in their own words and
answer an examiner's follow-up questions. Every claim must come from the
project's real files, not from memory or from how such projects usually work.

## Before answering

1. **Read the parts the question touches.** Open the code, SQL, config, data
   files and outputs involved. Count rows, list rule files, run the script or
   query that produces a number. Quote numbers from the latest output, and
   recompute one when a claim depends on it.
2. **Read the brief or requirements** when the question is about what is
   required ("do we need to run only one step?"). Quote the requirement in a
   short phrase, then say how the project meets it.
3. **Check the course material** when the question mentions a lab or a course
   technology. Say what the labs actually cover before recommending a tool
   from them.

## How to explain

- **Answer the question first**, in one or two sentences, then explain. If the
  question has a wrong premise ("stored procedures in a table"), correct it
  gently in the first line.
- **Explain each term at first use** with a plain analogy, then show it in this
  project. A stored procedure is "a recipe the database can follow", a view is
  "a saved question you read like a table", and then name the project's own
  procedure and views and say what each one does here.
- **Separate what is fixed from what the data decides.** For every list, rule
  set or category (areas, rules, profiles, thresholds), say how many there are,
  which file holds it, and whether it came from the brief, from a dataset, or
  was written by the team. Then say what the data changes on each run, such as
  which records land where, the counts and the statuses.
- **Show the mechanism with one real example.** Follow one record through
  each step with its real ID and values, for example a job title keyword that
  proposes a group, and the record's own duties that confirm it.
- **Give the design reason** when one exists in the project: why this order,
  why this rule, why not the alternative. If the files do not record a reason,
  say so instead of inventing one.
- **Use a table** for comparisons, breakdowns and "where does X come from"
  answers, and short prose for the reasoning around it.
- **End with a sentence the person can say aloud** to an examiner or teammate,
  when they are preparing a presentation.

## Checking figures and labels

A wrong label is the most common error in an explanation. When a figure, table
or caption names a count, check what the count really measures:

- Break the number down by every condition behind it. "1,209 matched one
  rule" may really be "matched a rule **and** belongs to an accepted record",
  while 4,527 matched a rule.
- Make sure a chart's unit is stated: duties or people, ticks or respondents.
- When a label is wrong or ambiguous, point it out, propose the corrected
  label and caption, and fix it if asked. Rebuild the figure and look at the
  render, since longer labels can overflow.

## Recommending changes

When asked "how hard would it be to add X":

- Say where X would actually help in this project, with numbers. A fuzzy
  matcher may barely matter when the unmatched items are fixed answer options.
- Give two to four options in a table with effort, cost and what each one
  changes, and recommend one.
- Say plainly when keeping it as future work is the better choice, and what
  to tell an examiner who asks.

## Writing it into the project

When the explanation goes into a report, README or talk script:

- Put it where the reader meets the topic, usually inside the section that
  describes that part, not in an appendix. Keep a short pointer where the
  topic is first mentioned instead of repeating it.
- Write for people. State facts, not instructions to an assistant. Leave out
  dates of when work was done, and leave out agents, prompts and skills.
- Use the `humanizer` skill for the final wording and `report-to-pdf` to
  rebuild a PDF, then look at the rendered page.

## What to avoid

- Answering from general knowledge when the project's files can be read.
- Inventing a reason, a source or a number the project does not contain.
- Explaining every term at once. Explain only what the question needs.
- Long lists of options without a recommendation.
