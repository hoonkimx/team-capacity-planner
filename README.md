# Team Capacity Planner

## The Plan

This app is for a project manager at BabsonAI Labs who needs to check employee workloads before assigning more work. Nicole, who is outside this class, will try the finished app and give feedback on whether it is clear and useful.

The manager will select a project and a week in 2027. The app will show the employees assigned to that project, their total weekly commitments across active projects, the public holidays in that week, and any commitments above the estimated capacity. A chart will make the workload differences easier to see.

I will build on the people, projects, project_assignments, tasks, and expenses tables from my database project. The workload query will join people, project_assignments, and projects through person_id and project_id, so it can connect each employee to their project commitments.

The new public_holidays table will hold real US holiday data loaded by a Python script from the [Nager.Date public holidays API](https://date.nager.at/api/v3/PublicHolidays/2027/US). The API was checked on December 6, 2026. I will use nationwide public holidays and make the planning assumption of a Monday-to-Friday, 40-hour week, reduced by eight hours for each holiday on a workday. These are capacity estimates, not actual attendance or hours worked.

The AI step will use the course OpenRouter key to turn the displayed workload and holiday results into a short staffing summary. It will explain which employees are over the estimated capacity and suggest what the manager should review before assigning more work, without inventing employee skills or availability.

## How to use it

The product will be built and deployed after the plan is committed.
