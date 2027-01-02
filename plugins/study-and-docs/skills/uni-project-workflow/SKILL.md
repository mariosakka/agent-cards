---
name: uni-project-workflow
description: >-
  Use when starting, building, writing up or handing in a university project
  that is not a weekly lab: a course project, homework project, semester
  assignment or research-style study, usually with data, experiments, a report
  and a presentation. Triggers include "do what the brief says", "do what the
  spec file says", "make a repo for this project" and "write the report".
  For labs and lab exercises use course-lab-workflow instead.
---

# Uni Project Workflow

A university project is a small investigation that a teacher reads. The brief
decides what is required; this skill decides what the result looks like when
the brief does not say.

## Order

1. Read the whole brief, then the course handouts it names. List deliverables,
   page or time limits, deadline, template and file format, and rules about teams,
   reuse and AI use. Ask only when the answer changes the deliverable.
2. Audit the data before choosing a model. Download it, inspect raw rows, look
   for leakage, then write down the decision and what was rejected.
3. Fix the split, metric and baseline, then train.
4. Write the report from the saved results, never from memory.
5. Re-run everything from clean inputs and check each number in the report.

Independent work (data audit, literature, course mapping) can run in parallel
agents. Modelling waits for the audit.

## Repository

Private on GitHub unless the user says otherwise. Name it after the topic
(`exoplanet-candidate-vetting`), not the course. Description:
`<one line: question and method> - <Institution / Programme> - Year <n> Sem <n>`.

```text
README.md          see below
LICENSE            MIT, code only; the data keeps its own terms
pyproject.toml     requirements.txt   .gitignore
.github/workflows/ci.yml             install and pytest
src/<package>/     data, models, evaluate, paths
src/run_all.py     one command that regenerates every result and figure
tests/             synthetic data, no download: leakage, split overlap, determinism
data/              ignored; large raw files cache outside synced folders
results/           audit/, main/, logs/, CHANGELOG.md
figures/           computed figures only
report/            report.md, report.pdf, figs/
submission/        exactly what is uploaded: report.pdf, one notebook, requirements.txt
```

For two or more courses use `report/<course>/` and `submission/<course>/`.
`figures/` holds what the code computes, `report/figs/` drawings and pictures.
Keep the brief, course handouts and student numbers out of the repository.

`results/CHANGELOG.md` records what changed after seeing output, and why.
The submission notebook is self-contained: it trains, tests and draws everything
the report shows without importing `src/`.

## README

In this order: the question in one sentence; **Verdict** (the answer first, with
the numbers against the baseline, then "How far to trust this"); data and
licence; split and evaluation; results table; what ML adds over the baseline and
what it does not; limitations, including what was not checked; how to run; file
map. Report a baseline that wins as a finding.

## Report

Render with the `report-to-pdf` skill. One report per course, each with its own
narrative.

- Decide who reads it before writing: a teacher who grades it, classmates, or
  someone outside the field. Ask what they already know, what they want to see
  (usually that the student understands the choices) and what they will ask
  next. Explain what that reader needs and leave out the rest.
- Tell it as one connected story in past tense—"I" for an individual project
  or "we" for a team project—in the voice of the user's last accepted report;
  read that report in full first. Use the `humanizer` skill, patterns 30 to 33,
  on the draft.
- Write the report, slides, figures, code and README as standalone work: do not
  mention lab numbers, lecture numbers, course names, syllabi or the assignment
  brief, and skip meta-framing such as "in this individual project" or "for
  this assignment"—state directly what was built, tested and found.
- Start from the object being studied and why the decision matters. A reader
  who knows neither ML nor the domain can follow it.
- Define each term once, where it first appears, in plain words, in bold. Later
  sections, tables and symbol lists use the term without defining it again.
  Before handing in, search the report for each bold term and remove every
  second definition, including a table that only repeats the text.
- Say why each measure, threshold, model and setting was chosen and where it
  comes from. A value picked by hand is called that.
- Describe the ordinary case first and the edge cases after it.
- Say each thing once. If a figure or table shows it, the text says what it
  means.
- Keep numbers out of the paragraphs. Values belong in the figures and tables,
  and the text says in words what they show ("needs most of the evening", not
  "needs 4.0 hours, from 19.3 to 21 °C"). The main result may appear in the
  conclusions. A setting no figure shows goes into a table, so that it is not
  lost. The words must be as true as the number: "slightly more" cannot stand
  for a large difference, and a weakness stays visible.
- Explain a step of a method by how it is done first and why it helps second.
  Say why an unusual operation is there: what the logarithm, the square or the
  division changes, compared with leaving it out.
- Credit a change only with what was tested. When two changes were made in one
  step, say so instead of naming the one that helped.
- Keep the conclusions to one short paragraph: the verdict, the main weakness,
  how the result could be used, the limits that change how far to trust it, and
  what would improve it most. Do not list the results again.
- Use calm verbs. A heater runs at full output; it does not "blast". A method
  scores higher; it does not "dominate" or "solve" the problem.
- Past tense for what was done and found; present for definitions, general
  facts and what figures show.
- Full sentences. No "X: Y" pivots, clipped "X; Y" fragments or "we did not"
  lines. State limitations as full sentences.
- Let figures carry the explanation and keep the text around them short; see
  Figures below.
- Right after every display formula, state what each symbol represents and its
  unit (if any). For a symbol the text has already explained, give only the
  unit. Typeset formula symbols in LaTeX (`$...$`) wherever prose,
  tables or figures quote them. Write every display formula in LaTeX
  (`$$...$$`), also one made of words such as score = electricity + discomfort,
  and never as bold text or a raster image. Build with `math: vector` in
  `report-to-pdf` and check that the formula can be selected by extracting the
  text of the PDF. Use LaTeX mathtext for math labels in figures.
- Keep the scope and presentation realistic for the team size (one student or a
  group).
- The story and the explanation come first; citations support them and are not
  always necessary. Well-known methods can be explained without one, and a
  short project may need no reference list or comparison with other papers.
  Do give a source for the data, for numbers and drawings taken from others,
  and wherever the brief asks for it. A list, if there is one, holds only
  works the text mentions.
- When the user wants only the final version described, leave out the earlier
  ones, keep the history in `results/CHANGELOG.md`, and never state or imply
  that a reused test set was used once. Tell the user what a reader could ask.
- Keep to the page limit; drop a side result before shrinking the layout.

## Scores and tables

- Report only the scores the decision needs, after checking which ones the
  brief asks for. Tell the user before a required one is dropped.
- Explain the main score by what it catches: show a useless answer that does
  well on the other scores and badly on this one. Say what is divided by what,
  and whether cases are averaged or their counts added up first.
- Put the reading into the table. A last column "What it means" says in a few
  words how the score is computed and what this value tells, so no paragraph or
  list has to repeat it. If the text already defines the scores, leave the
  definitions out of the table, or drop the table when nothing else is left. Use
  the values of the table, not a second example.
- Keep to about four columns. Check the rendered table for broken words, and
  merge columns or shorten cells when one appears.
- Show uncertainty in the simplest form that is still true. If a confidence
  range needs half a page of explanation, give it in one sentence, or show the
  score of every case and say how many cases there are. Never drop the warning
  that the test was small.

## Figures

A reader understands a good picture faster than a paragraph. When something is
hard to explain, improve or add a panel first, then cut the sentences that
repeat it. Keep in the text why the choice was made, what the result means and
any limit on trusting it.

- Show the real thing. Data preparation is the same picture before and after
  each step; a mask is a picture beside its mask; an invisible band is a place
  on the spectrum.
- Work a calculation out on a tiny example, such as six pixels or two hours:
  one box per step, arrows between them, the real formula, and the final number.
  Compute the numbers in the figure script and follow the project's own code.
- One panel answers one question, and its title says which ("what each surface
  reflects", "repeats blue"). Split a chart that needs a paragraph to decode.
- Write the finding next to the mark it belongs to ("hardly any shortwave
  infrared", "wrong decision: marked too little"). Put a colour legend inside
  the picture, name every part and axis in plain words with its unit, and say
  whether higher or lower is better. The legend covers every kind of mark: dots,
  lines, dashed limits and shaded areas.
- Let the caption only name what the figure shows, with (a) and (b) for the
  panels. Explanations belong in the legend or the text, and nothing the reader
  needs may get lost when a caption is shortened.
- Replace forms that are hard to read:

  | Instead of | Use |
  |---|---|
  | many crossing lines over categories | a grid of shaded cells with the value in each |
  | a full correlation matrix | one or two scatter plots of the pairs that matter |
  | predicted against true as a scatter | one row per case, two dots and the limit as a line |
  | a formula or curve alone | the worked example, with the formula as one of its steps |
  | two y-axes | two panels |

- Take the settings in a model diagram from the code, and let its legend say
  what each part is for, not only what it is called.
- Use one colour for one thing in every figure.
- Say in the caption when an example is made up or a value is simplified.
- Look at the rendered page at reading size after every change. Check for
  cut-off labels, text over data, colours that cannot be told apart, and a
  figure pushed away from its text. Then ask what someone seeing it for the
  first time would misread.

## Presentation

The slides and the speaker notes tell the same story as the report, in the same
voice, and fit the time limit with room for questions.

- One message per slide. The title says it in plain words, the figure shows it,
  and two or three short cards help to read the figure. The rules under Figures
  apply here too; enlarge one panel instead of shrinking a whole report figure.
- Write cards as short full sentences: no "Goal:" or "Conclusion:" banners, no
  numbers joined by arrows and bullets, no labels such as "honest scope" or
  "mechanism in action". Keep card text at 15 pt or larger; what does not fit
  goes into the notes.
- Put a number on a slide only when it will be spoken about. Leave result tiles
  off the title slide, where nobody can know yet what they mean.
- Write notes as words to say aloud, not as instructions ("Emphasize panel C").
  Say what the axes and colours of a figure mean before what it shows.
- Keep the notes in one file and have the deck builder copy them into the
  slides, so the two cannot drift apart.
- Add short answers to the questions a teacher is likely to ask, including the
  result that looks worst.
- Render the deck and look at every slide, and check each number, time and unit
  against the saved results.

## Not negotiable

- Every number comes from a script output; every source was opened.
- Nothing is chosen on test data. Re-running the frozen setup is fine.
- Simulated or synthetic results are labelled where they appear.
- The user submits, emails and publishes; prepare the files and leave the
  hand-in to them.
