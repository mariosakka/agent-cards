---
name: explain-project
description: Use when someone wants to understand, present or defend a project they built or inherited (a course project, pipeline, model, app or analysis), asks how a part of it works, why it was designed that way, what a measure or method means, where its numbers, rules or thresholds come from, checks their own understanding ("so it means…?"), or wants a report section, talk script or examiner Q&A that explains it. Covers grounding every claim in the actual files and outputs, worked examples with the project's own numbers, separating what is fixed from what the data decides, testing design choices instead of guessing their reason, and checking that figures, labels and rounded claims say what the numbers mean.
---

# Explaining a Project

The reader usually helped build the project, or has to present it, but does not
yet understand it. The goal is that they can explain it in their own words and
answer an examiner's follow-up questions. Every claim must come from the
project's real files, not from memory or from how such projects usually work.

## Before answering

1. **Read the parts the question touches.** Open the code, config, data files
   and outputs involved. Count rows, list rule files, run the script or query
   that produces a number. Quote numbers from the latest output, and recompute
   one when a claim depends on it.
2. **Read the brief or requirements** when the question is about what is
   required. Quote the requirement in a short phrase, then say how the project
   meets it.
3. **Check the course or team material** when the question names a course
   technology or method. Say what that material actually covers before
   recommending something from it.

## How to explain

- **Answer the question first**, in one or two sentences, then explain. If the
  question has a wrong premise, correct it gently in the first line.
- **Explain each term at first use** with a plain analogy, then show it in this
  project. Explain only the terms the question needs.
- **Use the project's own numbers in a worked example.** Explain a measure,
  formula or algorithm on a tiny case first (four items, three steps), then
  show the same computation on one real record or result. Say where each
  number in the worked example comes from: "add these three, divide by three
  because there are three positives".
- **Give two views of a formula when they exist**, such as "the average of the
  value at each hit" and "the area under the curve", and show they are the
  same thing.
- **Separate everyday and technical meanings.** When a word has a common or
  neighbouring-field meaning (precision in measurement vs in classification,
  significant, bias, error), say which one applies here and how the other one
  differs, with one line each.
- **Compare like with like.** When two measures or methods are confused, put
  them side by side: what each counts, what each ignores, and a case where
  they disagree.
- **Relate a method to one the reader already knows.** A hand-written rule set
  is a small decision tree whose shape was fixed by hand and only its
  thresholds were learned; a resampling check reuses saved predictions and
  retrains nothing. Say what is the same and what is different.
- **Separate what is fixed from what the data decides.** For every list, rule
  set, threshold or setting, say how many there are, which file holds it, and
  whether it came from the brief, from a dataset, or was chosen by the team.
  Then say what the data changes on each run.
- **Show the mechanism with one real example.** Follow one record through each
  step with its real ID and values.
- **Use a table** for comparisons, breakdowns and "where does X come from"
  answers, and short prose for the reasoning around it.
- **End with a sentence the person can say aloud** when they are preparing a
  presentation or defence.

## When the person restates it

People check their understanding by paraphrasing ("so it means we…?").

- Start with yes, no or partly, then fix only the part that is off.
- Repeat their sentence with the correction in place, so they keep their own
  words.
- If the paraphrase mixes up two steps (training vs testing, resampling vs
  retraining), name both and say which one happens where.

## Why it was designed this way

- **Give the design reason** when the project records one: why this order,
  this rule, this setting, not the alternative.
- **When nothing records a reason, test it instead of inventing one.** For a
  number like a grid size, a repeat count or a threshold, rerun with a smaller
  and a larger value and report what changed. "One round gave 12.6, a second
  gave 11.7, a third and fourth changed nothing" is an answer; "it is a common
  choice" is not.
- **When a value is learned, show its spread.** Report the range over runs,
  folds or seeds next to the starting value, not one run's result.
- **Explain a ceiling with counts.** When a method cannot reach a target, show
  the numbers that make it impossible, such as how many wrong items pass the
  strictest setting.

## Checking figures, labels and claims

A wrong label is the most common error in an explanation. When a figure, table
or caption names a count, check what the count really measures:

- Break the number down by every condition behind it. "1,209 matched a rule"
  may really be "matched a rule **and** was accepted".
- Make sure a chart's unit is stated: items or people, events or respondents.
- Check rounded claims against every value they cover. "All three score
  0.999" is wrong if one is 0.9995 and rounds to 1.000; write "about 0.999".
- When a label is wrong or ambiguous, point it out, propose the corrected
  label and caption, and fix it if asked. Rebuild the figure and look at the
  render, since longer labels can overflow.

## Recommending changes

When asked "how hard would it be to add X" or "does this add value":

- Say where X would actually help in this project, with numbers.
- Give two to four options in a table with effort, cost and what each one
  changes, and recommend one.
- Say plainly when an analysis does not support any claim the report makes,
  and recommend dropping it. Say plainly when keeping something as future work
  is the better choice, and what to tell an examiner who asks.

## Writing it into the project

When the explanation goes into a report, README or talk script:

- Put it where the reader meets the topic, usually inside the section that
  describes that part, not in an appendix. Keep a short pointer where the
  topic is first mentioned instead of repeating it.
- Explain a baseline or comparison method as fully as the main methods: what
  it does, why each of its parts exists, its starting and learned values in a
  table, and what its output means. Readers cannot judge a comparison against
  something they do not understand.
- Keep the document about the work, not the files. Do not name scripts,
  functions or folders unless the reader asked for them; the code should
  still regenerate every computed figure the document shows.
- When adding a section, change nothing else silently. Diff before and after,
  and tell the person whether anything was removed or moved.
- Write for people. State facts, not instructions to an assistant. Leave out
  dates of when work was done, and leave out agents, prompts and skills.
- Use the `humanizer` skill for the final wording and `report-to-pdf` to
  rebuild a PDF, then look at the rendered page.

## What to avoid

- Answering from general knowledge when the project's files can be read.
- Inventing a reason, a source or a number the project does not contain.
- Explaining every term at once, or a formula without one worked example.
- Agreeing with a paraphrase that is only half right.
- Long lists of options without a recommendation.
