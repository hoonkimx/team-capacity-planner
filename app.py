import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium", app_title="Team Capacity Planner", css_file="theme.css", html_head_file="head.html")


@app.cell
def _():
    import csv
    import json
    import os
    from datetime import date, timedelta
    from pathlib import Path

    import altair as alt
    import duckdb
    import marimo as mo
    import polars as pl
    import requests
    from dotenv import load_dotenv

    panel_style = {"background": "var(--planner-paper)", "border": "1px solid var(--planner-line)",
                   "border-radius": "4px", "padding": "24px", "margin": "4px 0"}
    root = Path(__file__).resolve().parent
    _loaded = load_dotenv(root / ".env")
    return alt, csv, date, duckdb, json, mo, os, panel_style, pl, requests, root, timedelta


@app.cell
def _(duckdb, root, timedelta):
    def ask(sql, parameters=None):
        if parameters is None:
            parameters = []
        with duckdb.connect(str(root / "db/database.duckdb"), read_only=True) as con:
            return con.execute(sql, parameters).pl()

    # Each assignment matches exactly one person and one project.
    def join_counts():
        return ask("""
            SELECT
                (SELECT COUNT(*) FROM project_assignments) AS before_join,
                (SELECT COUNT(*) FROM project_assignments AS a
                 JOIN people AS p ON a.person_id = p.person_id) AS after_people,
                (SELECT COUNT(*) FROM project_assignments AS a
                 JOIN people AS p ON a.person_id = p.person_id
                 JOIN projects AS pr ON a.project_id = pr.project_id) AS after_projects
        """)

    # Sum ALL active commitments first, before selecting a project's roster.
    workload_sql = """
        WITH active_hours AS (
            SELECT a.person_id, CAST(SUM(a.weekly_hours) AS BIGINT) AS committed_hours
            FROM project_assignments AS a
            JOIN projects AS pr ON a.project_id = pr.project_id
            WHERE pr.status = 'active'
            GROUP BY a.person_id
        )
        SELECT p.person_id, p.first_name || ' ' || p.last_name AS employee,
               a.project_role, a.weekly_hours AS selected_project_hours,
               COALESCE(h.committed_hours, 0) AS committed_hours
        FROM project_assignments AS a
        JOIN people AS p ON a.person_id = p.person_id
        LEFT JOIN active_hours AS h ON a.person_id = h.person_id
        WHERE a.project_id = ?
        ORDER BY committed_hours DESC, p.person_id
    """

    def get_workload(project_id, monday):
        holidays = ask("""
            SELECT holiday_date, holiday_name FROM public_holidays
            WHERE holiday_date >= ? AND holiday_date < ?
            ORDER BY holiday_date, holiday_name
        """, [monday, monday + timedelta(days=7)])
        holiday_dates = set()
        for _row in holidays.to_dicts():
            if _row["holiday_date"].weekday() < 5:
                holiday_dates.add(_row["holiday_date"])
        capacity = 40 - 8 * len(holiday_dates)
        roster = ask(workload_sql, [project_id]).to_dicts()
        for _row in roster:
            _row["capacity_hours"] = capacity
            _row["over_capacity_hours"] = max(0, _row["committed_hours"] - capacity)
        return roster, holidays, capacity

    return ask, get_workload, join_counts, workload_sql


@app.cell(hide_code=True)
def _(mo):
    mo.Html("""
    <header class="planner-hero">
      <div class="planner-brand">
        <span class="planner-brand-name"><span class="planner-mark">✳</span>BabsonAI Labs / Planning desk</span>
        <span class="planner-edition">2027 / US calendar</span>
      </div>
      <div class="planner-hero-grid">
        <div><div class="planner-eyebrow">A little room for better work.</div>
          <h1>Team<br><span>capacity.</span></h1>
          <p>Team Capacity Planner. See commitments, account for holidays,
          and find room before assigning more work.</p>
        </div>
        <div class="planner-dial-panel" aria-label="Planning assumption: a standard 40-hour week before holidays">
          <div class="planner-dial"><div class="planner-dial-inner">
            <div class="planner-dial-number">40</div><div class="planner-dial-unit">hours / base week</div>
          </div></div>
          <div class="planner-dial-caption">A standard week.<br>Adjusted for real holidays.</div>
        </div>
      </div>
    </header>
    """)
    return


@app.cell
def _(ask, date, mo, panel_style, timedelta):
    project_rows = ask("SELECT project_id, project_name, status FROM projects ORDER BY project_id").to_dicts()
    project_options = {}
    for _row in project_rows:
        label = f"{_row['project_name']} ({_row['status']})"
        project_options[label] = _row["project_id"]
    project_picker = mo.ui.dropdown(project_options, value=list(project_options)[0], label="Project", full_width=True)
    week_options = {}
    monday = date(2026, 12, 28)
    while monday.year <= 2027:
        sunday = monday + timedelta(days=6)
        week_options[f"{monday:%b %d, %Y} – {sunday:%b %d, %Y}"] = monday
        monday += timedelta(days=7)
    week_picker = mo.ui.dropdown(week_options, value="Jan 18, 2027 – Jan 24, 2027", label="Planning week", full_width=True)
    mo.vstack([
        mo.Html('<div class="planner-section"><span class="planner-eyebrow">01 / Set your view</span><h2>Plan the week ahead</h2><p>Choose a project and a week in 2027.</p></div>'),
        mo.hstack([project_picker.style({"flex": "1", "min-width": "min(100%, 280px)"}),
                   week_picker.style({"flex": "1", "min-width": "min(100%, 260px)"})],
                  wrap=True, gap=1.25, align="end"),
    ]).style(panel_style)
    return project_picker, week_picker


@app.cell
def _(get_workload, project_picker, week_picker):
    roster, week_holidays, capacity = get_workload(project_picker.value, week_picker.value)
    over_count = 0
    for person in roster:
        if person["over_capacity_hours"] > 0:
            over_count += 1
    return capacity, over_count, roster, week_holidays


@app.cell(hide_code=True)
def _(capacity, mo, over_count, roster):
    mo.Html(f"""
    <div class="planner-metrics">
      <section class="planner-metric"><div class="planner-metric-label">Project team</div>
        <div class="planner-metric-value">{len(roster)}</div><div class="planner-metric-note">employees assigned</div></section>
      <section class="planner-metric"><div class="planner-metric-label">Weekly capacity</div>
        <div class="planner-metric-value">{capacity}<span style="font-size:18px"> h</span></div><div class="planner-metric-note">per employee, after holidays</div></section>
      <section class="planner-metric planner-metric-attention"><div class="planner-metric-label">Above capacity</div>
        <div class="planner-metric-value">{over_count}</div><div class="planner-metric-note">employees to review</div></section>
    </div>
    """)
    return


@app.cell(hide_code=True)
def _(mo, week_holidays):
    from html import escape as _escape
    holiday_text = "No nationwide public holidays in this week."
    if week_holidays.height:
        holiday_lines = []
        for _holiday in week_holidays.to_dicts():
            holiday_lines.append(f"{_holiday['holiday_date']:%b %d}: {_holiday['holiday_name']}")
        holiday_text = " · ".join(holiday_lines)
    mo.Html(f'<aside class="planner-holiday"><div><strong>Holidays this week</strong>{_escape(holiday_text)}</div></aside>')
    return


@app.cell(hide_code=True)
def _(alt, capacity, mo, panel_style, roster):
    workload_chart = alt.Chart(alt.Data(values=roster)).mark_bar(orient="horizontal", size=28).encode(
        x=alt.X("committed_hours:Q", title="Weekly committed hours", axis=alt.Axis(tickCount=6)),
        y=alt.Y("employee:N", sort="-x", title=None),
        color=alt.condition(alt.datum.committed_hours > capacity,
                            alt.value("#b53825"), alt.value("#123fa4")),
        tooltip=[alt.Tooltip("employee:N", title="Employee"),
                 alt.Tooltip("committed_hours:Q", title="Committed hours"),
                 alt.Tooltip("capacity_hours:Q", title="Capacity"),
                 alt.Tooltip("over_capacity_hours:Q", title="Hours above capacity")],
    ).properties(height=230)
    capacity_line = alt.Chart(alt.Data(values=[{"limit": capacity}])).mark_rule(
        color="#626361", strokeDash=[5, 4], size=2
    ).encode(x="limit:Q")
    mo.vstack([
        mo.Html('<div class="planner-section"><span class="planner-eyebrow">02 / See the balance</span><h2>Weekly workload</h2><p>All active projects, side by side. Red bars exceed this week’s capacity; the dashed line marks the limit.</p></div>'),
        (workload_chart + capacity_line).properties(width="container", background="#fbf8ef")
            .configure_view(stroke=None)
            .configure_axis(labelFont="Planner Sans", titleFont="Planner Sans", labelColor="#626361",
                            titleColor="#626361", gridColor="#dedacf", domain=False,
                            ticks=False, labelPadding=10, titlePadding=16),
    ]).style(panel_style)
    return


@app.cell(hide_code=True)
def _(mo, panel_style, roster):
    display_rows = []
    for _row in roster:
        display_rows.append({"Employee": _row["employee"], "Project role": _row["project_role"],
                             "Project hours": _row["selected_project_hours"],
                             "Active hours": _row["committed_hours"],
                             "Capacity": _row["capacity_hours"],
                             "Over capacity": _row["over_capacity_hours"]})
    mo.vstack([
        mo.Html('<div class="planner-section"><span class="planner-eyebrow">03 / Meet the team</span><h2>Commitments in detail</h2><p>All values are weekly hours. Project hours count toward active hours only when the selected project is active.</p></div>'),
        mo.ui.table(display_rows, selection=None, show_download=True, freeze_columns_left=["Employee"],
                    wrapped_columns=["Project role"], show_data_types=False),
    ]).style(panel_style)
    return


@app.cell
def _(json, os, requests):
    def staffing_summary(report):
        key = os.getenv("OPENROUTER_API_KEY")
        if not key:
            return {"ok": False, "text": "The staffing summary is unavailable because the service key is not configured. The table and chart still work."}
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                json={
                    "model": "deepseek/deepseek-v4.1-flash-1017",
                    "max_tokens": 500,
                    "temperature": 0.2,
                    "messages": [
                        {"role": "system", "content":
                         "You help a project manager interpret workload estimates. Use only the supplied report. "
                         "Write at most 100 words. State capacity and the most overloaded employees with their "
                         "exact committed hours and hours above capacity. Suggest reviewing or redistributing "
                         "work before new assignments. Never invent skills, availability, staffing facts or "
                         "project dates. All people and projects are fictional. Totals include active projects only; "
                         "standing commitments are projected into the selected week, not measured attendance. "
                         "Public holidays reduce estimated capacity only on weekdays."},
                        {"role": "user", "content": json.dumps(report)},
                    ],
                },
                timeout=45,
            )
            if response.status_code != 200:
                return {"ok": False, "text": f"The staffing summary is temporarily unavailable (service status {response.status_code}). Please use the verified table and chart; no summary was generated."}
            text = response.json()["choices"][0]["message"]["content"]
            if not isinstance(text, str) or not text.strip():
                return {"ok": False, "text": "The summary service returned no text. Please try again later."}
            return {"ok": True, "text": text.strip()}
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
            return {"ok": False, "text": "The summary service could not be reached or returned an unreadable response. The table and chart still work."}

    return (staffing_summary,)


@app.cell(hide_code=True)
def _(mo, panel_style):
    summary_button = mo.ui.run_button(label="Generate staffing summary", kind="success", full_width=True)
    mo.vstack([
        mo.Html('<div class="planner-section"><span class="planner-eyebrow">04 / Decide what’s next</span><h2>From numbers to next steps</h2><p>Get a short staffing summary with the key numbers and what to review before assigning more work.</p></div>'),
        summary_button,
    ]).style(panel_style)
    return (summary_button,)


@app.cell
def _(capacity, mo, project_picker, roster, staffing_summary, summary_button, week_holidays, week_picker):
    mo.stop(not summary_button.value)
    report = {"project": project_picker.selected_key, "week_start": str(week_picker.value),
              "capacity_hours": capacity, "holidays": [], "employees": roster}
    for _holiday in week_holidays.to_dicts():
        report["holidays"].append({"date": str(_holiday["holiday_date"]), "name": _holiday["holiday_name"]})
    with mo.status.spinner(title="Preparing the staffing summary…"):
        summary_result = staffing_summary(report)
    mo.callout(mo.md(summary_result["text"]), kind="info" if summary_result["ok"] else "warn")
    return


@app.cell
def _():
    from planner_questions import answer_question, question_report
    return answer_question, question_report


@app.cell(hide_code=True)
def _(mo, panel_style, week_picker):
    question_form = mo.ui.text_area(
        label="Your workload question", placeholder="Why is Alex Morgan over capacity?",
        max_length=600, rows=3, full_width=True,
    ).form(submit_button_label="Ask the planner", clear_on_submit=False)
    mo.vstack([
        mo.Html('<div class="planner-section"><span class="planner-eyebrow">05 / Ask a follow-up</span><h2>Ask the planner</h2><p>Ask about any employee in the company for the selected week. The project selector does not limit these answers.</p></div>'),
        mo.md(f"**Week of {week_picker.value:%B %d, %Y}** · Company-wide workload estimates"),
        mo.md("Try **‘Why is Alex Morgan over capacity?’**, **‘Who has the most spare capacity?’**, or **‘Which active projects contribute to Alex Morgan’s workload?’**"),
        question_form,
        mo.md("Answers use saved commitments and holiday-adjusted capacity. They can suggest what to review, but cannot confirm skills, vacations, actual availability, or change assignments. Unlike the project summary, you choose the question. Changing the week clears this question and answer."),
    ]).style(panel_style)
    return (question_form,)


@app.cell
def _(ask, get_workload, question_report, week_picker):
    _unused_roster, _holidays, _capacity = get_workload(1, week_picker.value)
    company_report = question_report(ask, week_picker.value, _capacity, _holidays)
    return (company_report,)


@app.cell(hide_code=True)
def _(answer_question, company_report, mo, panel_style, question_form, week_picker):
    mo.stop(question_form.value is None)
    from html import escape as _question_escape
    _question = question_form.value
    with mo.status.spinner(title="Reviewing the company workload…"):
        _answer = answer_question(_question, company_report)
    mo.vstack([
        mo.md(f"**Answer for the week of {week_picker.value:%B %d, %Y} · All employees**"),
        mo.Html(f"<p><strong>Your question:</strong> {_question_escape(_question)}</p>"),
        mo.callout(mo.md(_answer["text"]), kind="info" if _answer["ok"] else "warn"),
        mo.md("Check the hours before making a staffing decision. Changing assignments requires a manager’s review."),
    ]).style(panel_style)
    return


@app.cell
def _(csv, date, root, timedelta):
    # Independent calculation: read source CSVs, without SQL or its results.
    def verify_numbers(project_id, monday, actual_roster, actual_capacity):
        active_ids = set()
        with (root / "db/data/projects.csv").open(newline="") as file:
            for _row in csv.DictReader(file):
                if _row["status"] == "active":
                    active_ids.add(int(_row["project_id"]))
        totals = {}
        expected_ids = set()
        with (root / "db/data/project_assignments.csv").open(newline="") as file:
            for _row in csv.DictReader(file):
                person_id = int(_row["person_id"])
                if int(_row["project_id"]) == project_id:
                    expected_ids.add(person_id)
                if int(_row["project_id"]) in active_ids:
                    totals[person_id] = totals.get(person_id, 0) + int(_row["weekly_hours"])
        closed_days = set()
        with (root / "db/data/public_holidays.csv").open(newline="") as file:
            for _row in csv.DictReader(file):
                _holiday = date.fromisoformat(_row["holiday_date"])
                if monday <= _holiday < monday + timedelta(days=7) and _holiday.weekday() < 5:
                    closed_days.add(_holiday)
        expected_capacity = 40 - 8 * len(closed_days)
        assert actual_capacity == expected_capacity, "Holiday capacity differs from Python calculation."
        seen = set()
        comparisons = []
        for person in actual_roster:
            person_id = person["person_id"]
            assert person_id not in seen, "A join duplicated an employee."
            seen.add(person_id)
            expected_hours = totals.get(person_id, 0)
            assert person["committed_hours"] == expected_hours, "SQL and Python hours disagree."
            assert person["over_capacity_hours"] == max(0, expected_hours - expected_capacity)
            comparisons.append({"employee": person["employee"], "SQL hours": person["committed_hours"],
                                "Python hours": expected_hours, "agrees": True})
        assert seen == expected_ids, "The join lost or added employees."
        return comparisons

    return (verify_numbers,)


@app.cell
def _(capacity, join_counts, mo, project_picker, roster, verify_numbers, week_picker):
    comparisons = verify_numbers(project_picker.value, week_picker.value, roster, capacity)
    counts = join_counts().row(0, named=True)
    assert counts["before_join"] == counts["after_people"] == counts["after_projects"], "Assignment join changed the row count."
    check_message = f"PASS: all {len(comparisons)} employee totals and the {capacity}-hour capacity agree with Python. Assignment join: {counts['before_join']} → {counts['after_people']} → {counts['after_projects']} rows."
    print(check_message)
    mo.accordion({"Check these numbers": mo.vstack([mo.md(check_message), mo.ui.table(comparisons, selection=None)])})
    return (check_message,)


@app.cell(hide_code=True)
def _(json, mo, root):
    source_info = json.loads((root / "db/data/holiday_source.json").read_text())
    mo.accordion({"Sources and planning assumptions": mo.md(f"""
    - People and projects are **fictional**, from the database project snapshot of November 8, 2026.
    - Standing weekly hours on projects marked **active** are projected unchanged into 2027. This is a planning estimate, not a dated work schedule.
    - Capacity assumes Monday–Friday, eight hours a day. Each distinct weekday holiday removes eight hours. Weekends remove no additional hours. Vacation and part-time schedules are not included.
    - [US public holidays]({source_info['source']}) downloaded **{source_info['downloaded_at'][:10]}**. Retained {source_info['kept']} nationwide public-holiday records; excluded {source_info['excluded']} regional/non-public records. Only dates in this saved source affect capacity.
    - The summary explains the displayed estimates. Review the numbers before making staffing decisions.
    """)})
    return


@app.cell(hide_code=True)
def _(mo, root):
    _contours = (root / "public/contours.svg").read_text()
    mo.Html("""
    <footer class="planner-footer">
      <div class="planner-footer-top">
        <div><div class="planner-footer-name">✳ BabsonAI Labs</div>
          <h2>Good work starts<br>with a little breathing room.</h2>
          <p>Standing commitments. Real holiday dates. A clearer view of the week ahead.
          Staffing records are fictional; capacity is a planning estimate.</p>
        </div>
        <div class="planner-footer-links">
          <span class="planner-eyebrow">The details</span>
          <a href="https://date.nager.at/api/v3/PublicHolidays/2027/US" target="_blank" rel="noopener noreferrer">Holiday data ↗</a>
          <a href="https://github.com/hoonkimx/team-capacity-planner" target="_blank" rel="noopener noreferrer">Project &amp; methodology ↗</a>
          <span>Planning edition / 2027</span>
        </div>
      </div>
      <div class="planner-footer-art" aria-hidden="true"><!-- contours --></div>
    </footer>
    """.replace("<!-- contours -->", _contours))
    return


if __name__ == "__main__":
    app.run()
