# Sprint 5 demo files

Use a demo database and an admin account for imports. Apply the files in this order.

1. In **Import catalog**, upload [ms-cs-catalog.csv](ms-cs-catalog.csv).
2. In **Import degree requirements**, upload [ms-cs-requirements.json](ms-cs-requirements.json).
3. In **Import degree requirements**, upload [ai-games-demo-minor.json](ai-games-demo-minor.json).
4. Sign in as a student and select **NYU Tandon CS MS - Curriculum Demo**. Start with no minor, a 9-credit term limit, and Spring 2031 as the target.

The catalog has 23 graduate courses. Its Fall and Spring values are rehearsal availability. Consult [NYU Public Class Search](https://bulletins.nyu.edu/class-search/) for actual sections. The 30-credit major rules simplify the [NYU Tandon MS CS curriculum](https://bulletins.nyu.edu/graduate/engineering/programs/computer-science-tandon-ms/). The AI and Games minor is a demo-only configuration based on two [NYU graduate CS courses](https://bulletins.nyu.edu/courses/cs_gy/).

## Live walkthrough

Keep the same student session open for all four presenters. Open the admin in a separate browser profile or private window. Import the files before presenting. Rehearse the comparison settings and the infeasible credit limit on the demo build.

| Time | Presenter | Walkthrough |
| --- | --- | --- |
| 0:00–2:45 | Omkar | Introduce the student and admin users and the six completed Sprint 5 stories. Show the imported catalog and degree rules. In the student session, search for CS-GY 6943 and show its prerequisite. Generate and save **Baseline MS Plan**. For **US-14**, compare two scenarios and show the saved profile is unchanged. |
| 2:45–5:00 | Han | For **US-03**, lower the credit limit and show the stale warning on the baseline. For **US-15**, generate an infeasible plan, show the conflict, and apply a verified fix. Generate again and save **Revised MS Plan**. |
| 5:00–7:15 | Hanyue | Reopen the revised plan and show CSV export. For **US-16**, enter one registration date and leave another blank, then show the single calendar event. For **US-11**, cancel deletion of the baseline, show it remains, then confirm deletion. |
| 7:15–10:00 | Maitri | For **US-17**, select **AI and Games (Sprint 5 Demo Minor)**, generate the combined plan, and show CS-GY 6613 and CS-GY 6943. Save and reopen the plan, then close with the retrospective actions. |
| 10:00–15:00 | All four | Take questions. |

The [root README](../../README.md) has localhost setup instructions.
