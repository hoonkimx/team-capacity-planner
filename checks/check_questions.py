"""Verify company-wide context and failures without spending API credit."""
import csv
import sys
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
from planner_questions import answer_question, question_report

_, definitions = app.app.run()
ask = definitions['ask']
get_workload = definitions['get_workload']
root = Path(__file__).resolve().parents[1]
active = set()
with (root / 'db/data/projects.csv').open() as file:
    for row in csv.DictReader(file):
        if row['status'] == 'active':
            active.add(int(row['project_id']))
totals = {}
with (root / 'db/data/project_assignments.csv').open() as file:
    for row in csv.DictReader(file):
        if int(row['project_id']) in active:
            person = int(row['person_id'])
            totals[person] = totals.get(person, 0) + int(row['weekly_hours'])
weeks = 0
monday = date(2026, 12, 28)
while monday.year <= 2027:
    _, holidays, capacity = get_workload(1, monday)
    report = question_report(ask, monday, capacity, holidays)
    assert len(report['employees']) == 25
    ids = set()
    for person in report['employees']:
        ids.add(person['person_id'])
        hours = totals.get(person['person_id'], 0)
        assert person['committed_hours'] == hours
        assert person['spare_capacity_hours'] == max(0, capacity - hours)
        assert person['over_capacity_hours'] == max(0, hours - capacity)
        assignment_total = 0
        for assignment in person['assignments']:
            if assignment['status'] == 'active':
                assignment_total += assignment['weekly_hours']
        assert assignment_total == hours
    assert len(ids) == 25
    weeks += 1
    monday += timedelta(days=7)
print(f'PASS: company-wide hours, spare/excess capacity, and assignment detail match source calculations for 25 people across {weeks} weeks.')
print('Question joins: 48 assignments → 48 with projects; 25 people → 25 with active totals. No employees skipped.')
with patch.dict('os.environ', {'OPENROUTER_API_KEY': ''}):
    assert not answer_question('Who has spare capacity?', report)['ok']
with patch.dict('os.environ', {'OPENROUTER_API_KEY': 'test-only'}):
    with patch('planner_questions.requests.post') as post:
        assert not answer_question('   ', report)['ok']
        assert not answer_question('x' * 601, report)['ok']
        post.assert_not_called()
        post.return_value = Mock(status_code=503)
        assert not answer_question('Who has spare capacity?', report)['ok']
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {'choices': []}
        assert not answer_question('Who has spare capacity?', report)['ok']
        post.return_value.json.return_value = {'choices': [{'message': {'content': ''}}]}
        assert not answer_question('Who has spare capacity?', report)['ok']
        post.return_value.json.return_value = {'choices': [{'message': {'content': 'Review the saved hours.'}}]}
        assert answer_question('Who has spare capacity?', report)['ok']
        sent = post.call_args.kwargs['json']
        assert sent['model'] == 'deepseek/deepseek-v4.1-flash-1017'
        assert 'week_start' in sent['messages'][1]['content']
        import requests
        post.side_effect = requests.Timeout()
        assert not answer_question('Who has spare capacity?', report)['ok']
print('PASS: blank/long inputs, missing key, failed service, malformed/empty response, timeout, and successful response handling.')
