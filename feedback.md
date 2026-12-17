# Class Group Feedback

These notes record the classmate feedback I remember. The comments are paraphrases, not direct quotations. Nicole's separate feedback is recorded in README.md.

## Input chosen by the group

The exact project and week used for this feedback are not available in these notes.

## Prediction before running

A prediction made before the original trial is not available in these notes.

## What the product showed

One classmate reported that the graph functionality was not working. The specific graph behavior and numerical output from that trial are not available in these notes.

## Questions asked

The feedback provided concerned graph functionality and the layout. No specific questions were supplied.

## Comments and “I would want” requests

- One classmate reported that the graph functionality was not working.
- Another classmate said the layout was difficult to follow.

The exact wording of any “I would want” sentences was not provided; the comments above are paraphrases.

## Additional classmate feedback — December 17, 2026

My classmates suggested adding a text box where a user can type a question and get an answer. They wanted this alongside the existing project and week selectors, chart, table, and staffing summary, giving the user another way to interact with the app.

I added this as an **Ask the planner** panel: questions cover all employees for the selected week, while the existing summary stays focused on the selected project. It includes example questions and explains the data limits. The original controls, chart, table, summary, and theme remain in place. The local version was reviewed and approved before committing and deploying the enhancement.

## Related fixes and improvements

- Corrected the workload chart rendering so the bars appear. The [chart correction](https://github.com/hoonkimx/team-capacity-planner/commit/b30fcaa2c8f7929161b17859fb07199de15f41c4) is in the repository history.
- Checked that changing the selected week changes the capacity and excess-hour figures, and visually checked the chart at desktop and phone widths.
- Made the layout easier to follow with numbered sections for choosing inputs, reading workload, reviewing the team, and generating a staffing summary.
- Added clearer headings, summary cards, responsive controls, and a consistent cobalt-and-cream visual theme. The [editorial redesign](https://github.com/hoonkimx/team-capacity-planner/commit/1fe2f79118f9244fe3705e5cb92d1044b3fcf04c) records these changes.
- Re-ran the independent checks: all 636 project/week combinations agreed with the Python calculations.
