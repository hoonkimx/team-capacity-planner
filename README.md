# Team Capacity Planner

## The Plan

This app is for a project manager at BabsonAI Labs who needs to check employee workloads before assigning more work. Nicole, who is outside this class, will try the finished app and give feedback on whether it is clear and useful.

The manager will select a project and a week in 2027. The app will show the employees assigned to that project, their total weekly commitments across active projects, the public holidays in that week, and any commitments above the estimated capacity. A chart will make the workload differences easier to see.

I will build on the people, projects, project_assignments, tasks, and expenses tables from my database project. The workload query will join people, project_assignments, and projects through person_id and project_id, so it can connect each employee to their project commitments.

The new public_holidays table will hold real US holiday data loaded by a Python script from the [Nager.Date public holidays API](https://date.nager.at/api/v3/PublicHolidays/2027/US). The API was checked on December 6, 2026. I will use nationwide public holidays and make the planning assumption of a Monday-to-Friday, 40-hour week, reduced by eight hours for each holiday on a workday. These are capacity estimates, not actual attendance or hours worked.

The AI step will use the course OpenRouter key to turn the displayed workload and holiday results into a short staffing summary. It will explain which employees are over the estimated capacity and suggest what the manager should review before assigning more work, without inventing employee skills or availability.

After classmate feedback, I will add an **Ask the planner** text box alongside the existing features. It will answer questions about any employee’s commitments and estimated spare or excess capacity for the selected week, using calculated company-wide data. The existing staffing summary will stay focused on the selected project. Answers will explain the saved data and suggest reviews, without claiming to know skills, vacations, or actual availability.

## How to use it

Choose a project and a week to compare the team's existing commitments with the estimated capacity. The table and chart include each person's hours across all active projects, so you can review overloaded people before adding work. Click **Generate staffing summary** for a short explanation of the displayed results.

For a specific question, use **Ask the planner** below the summary. Enter a full employee name or ask who has spare capacity, which active projects contribute to someone’s workload, or what to review before assigning more work. Click **Ask the planner** to submit. This answer covers **all 25 employees for the selected week**, independent of the selected project. Changing the week clears the question and answer; changing the project keeps the company-wide answer. Calls happen only on submission, not while typing. Questions are limited to 600 characters.

Local run from the repository root:

```bash
uv sync --frozen
uv run python db/build.py
uv run marimo run app.py
```

Copy `.env.example` to `.env` and set the course OpenRouter key privately for both explanation features. On Render, set `OPENROUTER_API_KEY` in the service's environment settings. The table and chart still work when either explanation service is unavailable. The class key expires December 31, 2026, and uses shared credit.

Product: [Open Team Capacity Planner](https://team-capacity-planner-cbyz.onrender.com/). The free service may take about a minute to wake after inactivity.

Walkthrough video: to be recorded and added before the video deadline.

## The person who tried it

Nicole, who is outside this course, tried the app and said she wanted a more attractive design. In response, I redesigned the app with clearer headings, summary cards, larger controls, and a more readable workload chart and table. The final direction uses cobalt and cream, condensed editorial typography, subtle transitions, and an illustrated footer. The design changes keep the same planning features and calculations.

The reported classmate comments about graph functionality and layout, along with the related fixes, are recorded in [feedback.md](feedback.md).

## How I know these numbers are right

The [verification cell in app.py](app.py#L328) reads the original CSV files and adds each person's active-project hours with a Python loop. It separately counts distinct weekday holiday dates, calculates capacity, and compares the totals, roster membership, capacity, and excess hours with the product's SQL results. An `assert` stops the check if the numbers disagree; opening **Check these numbers** shows the comparisons for the selected inputs.

For Customer Support Assistant in the week of January 18, 2027, Alex Morgan has 60 committed hours (20 on each of three active projects). The holiday lowers capacity from 40 to 32 hours, so he is 28 hours above capacity. In the January 4 week, capacity is 40 hours and he is 20 hours above capacity.

Run the broader check with:

```bash
uv run python checks/check_planner.py
```

It checks all 12 projects and 53 weeks: **636 combinations**. It also intentionally changes an answer and duplicates an employee to confirm that the verification rejects both mistakes. The observed Juneteenth date in this source is Friday June 18, so that week has 32 hours of capacity.

## Your SQL join and your AI step

### SQL join

The [workload query](app.py#L50) connects `project_assignments` to `projects` on `project_id`, keeps active projects, and adds the hours for each person. It then connects the selected project's assignments to `people` on `person_id` to show names, and uses a `LEFT JOIN` to bring in the total. The left join keeps a person who has no active commitments and gives them zero. Summing before filtering the selected project matters: filtering first would leave out hours on the person's other projects. The selected project ID goes into `?`, separately from the SQL text.

The [join-count cell](app.py#L38) checks **48 assignments → 48 after joining people → 48 after joining projects**. Each assignment matches one person and one project. For project 1, four assignments must produce four employee rows; the source-file verification also checks for missing or duplicate employees after the final join.

### AI step

The [staffing_summary function](app.py#L220) sends the selected project's name, week, holiday dates, capacity, and employee totals to OpenRouter using `deepseek/deepseek-v4.1-flash-1017`. It reads the key from an environment variable. The [button cell](app.py#L270) calls it only when the user asks for a summary, rather than spending shared credit each time an input changes.

The model's job is to turn the table into a short explanation for a manager, including the overloaded employees and what to review before assigning work. SQL and Python calculate the numbers; the model explains them. The prompt tells it to use only the supplied report and not invent skills or availability. A live check of the January 18 example correctly returned Alex's 60 hours, 32-hour capacity, and 28-hour excess. A second live check used the planned Future Staff Portal and an ordinary week: it correctly reported 40-hour capacity and no overloaded employees. The summary is advice to review, not an automatic staffing decision.

### Question box

The [question helper](planner_questions.py) separately builds a company-wide report. SQL sums active commitments for each employee, then a left join retains all 25 people, including those with zero active hours. Python adds the already calculated weekly capacity, excess hours, spare hours, and assignment details. The question joins preserve **48 assignments → 48 with projects** and **25 people → 25 with active totals**; assertions reject lost or duplicated rows. The whole-hour cast affects 19 active employee totals without changing their values; the other six employees receive zero active hours.

The question and calculated report go to the same approved OpenRouter model using the private environment key. The question is sent as text, never executed as SQL. The model explains these facts in at most 150 words and suggests what to review. It is instructed to ask about ambiguous names, decline unknown people or unsupported questions, and avoid inventing skills or availability. It cannot change assignments. Unlike the existing project summary, its scope is company-wide and its focus comes from the user’s question. Model answers still need review against the numbers.

Run `uv run python checks/check_questions.py` to independently compare all 25 people’s totals, spare/excess hours, and assignment details for 53 weeks against the source CSVs. It also checks blank/long input, missing configuration, service errors, malformed/empty replies, timeouts, and successful response handling without spending credit. The existing 636 project/week checks also pass.

Local live checks on December 17, 2026 returned Alex’s **60 / 32 / 28** committed/capacity/excess hours for the January 18 week and his three 20-hour active projects. An unknown employee was declined. In the January 4 week, the answer correctly identified six employees tied at **40 spare hours** and warned that estimated spare capacity does not prove availability. The existing project summary returned Alex’s **60 / 40 / 20** hours in that ordinary week. Browser checks confirmed that a week change clears the question/answer and updates chart/table capacity, while changing the project preserves the company-wide answer. Desktop and phone layouts were inspected with the existing theme files unchanged.

## The verification question

I checked whether the code counted only hours on the selected project or all active commitments. Project 1 gives Alex 20 hours, but projects 2 and 3 add another 20 each. The independent Python loop confirmed 60, so the query keeps the all-project total before selecting the roster. The [running verification](checks/check_planner.py) checks every available project and week and refuses deliberately incorrect results.

During testing, DuckDB's sum came back as a decimal value that could not be sent as JSON. The query now casts the whole-hour sum to `BIGINT`; the source-file check confirms that no hours changed. This conversion affects one total per employee in the displayed roster (four rows for the default project). The live summary was then checked against the known numbers.

## Going further

I added a [refresh script](db/fetch_holidays.py) so the real holiday table can be refreshed from its source without entering dates by hand. It checks for download errors before replacing the saved snapshot, records the source and download time, and reports how many records it kept and excluded.

```bash
uv run python db/fetch_holidays.py
uv run python db/build.py
uv run python checks/check_planner.py
```

The refresh was run successfully on December 14, 2026: **17 source records, 10 nationwide public holidays kept, 7 regional/non-public records excluded**. All 10 retained date strings convert to database dates; none are skipped during the build. The five original files load 565 rows with their declared types, with zero skipped. Committed source files make deployment repeatable even when the holiday API is unavailable.

### Data source and limits

- Real holidays: [Nager.Date 2027 US public holidays](https://date.nager.at/api/v3/PublicHolidays/2027/US), downloaded December 14, 2026. The exact timestamp and filter are saved in [holiday_source.json](db/data/holiday_source.json).
- Employee, project, assignment, task, and expense records are fictional and reused from the database project. The two intentionally invalid task assignments from that exercise are preserved; this app uses project assignments, not task assignees.
- The original project-status snapshot is November 8, 2026. Standing commitments are projected into 2027 unchanged; changing the week changes holidays and estimated capacity, not assignment history.
- Capacity assumes a Monday-to-Friday, 40-hour week, reduced by eight hours for each distinct weekday holiday in the saved source. It does not include vacations, actual attendance, employee skills, or individual schedules. Only the nationwide public holidays returned by this source are included.

### Render settings

Use the Free instance. Build: `uv sync --frozen && uv run python db/build.py`. Start: `uv run marimo run app.py --host 0.0.0.0 --port $PORT --headless`. The [render.yaml](render.yaml) records these settings without a key.

### Visual theme and responsive design

I also tried a responsive visual redesign after Nicole asked for a more attractive interface. The app uses a cobalt-and-cream palette, large condensed headings, a capacity dial labelled as the 40-hour baseline, clearer data panels, and an original contour illustration in its footer. The dial is a visual explanation of the baseline, not a measure of the selected week's capacity; the changing capacity is in the summary cards and table.

The layout was checked at desktop and phone widths. Selectors stack on smaller screens, the table keeps employee names visible when scrolled, and the chart resizes. Short CSS reveals and hover transitions add feedback. A `prefers-reduced-motion` rule disables the animations and transitions when requested. These presentation changes keep the SQL and capacity calculations the same.

The design word bank was **cobalt, cream, engraved, oversized, condensed, editorial, asymmetric, tactile, modular, and deliberate**. Inspiration came from supplied Sequel footer and Dazed references, the [card-to-page animation](https://ca.pinterest.com/pin/395261304821200857/), and the [Orchid site reference](https://ca.pinterest.com/pin/1091982240929432766/). The app uses its own layout and contour artwork.

Colors and layout are in [theme.css](theme.css). [head.html](head.html) embeds the two bundled fonts so they load without an external font request. The original font files and SIL Open Font Licenses are in [public/fonts](public/fonts): [Barlow Condensed](https://github.com/google/fonts/tree/main/ofl/barlowcondensed) for headings and [Manrope](https://github.com/google/fonts/tree/main/ofl/manrope) for body text. The contour drawing is in [public/contours.svg](public/contours.svg).
