# Final architecture

The Final Demo release is [v1.0.0](https://github.com/software-engineering-I-12-1/DegreePath/releases/tag/v1.0.0). The overview below describes that release.

```mermaid
flowchart LR
    UI["React + TypeScript"] -->|"HTTPS, session and CSRF"| API["Django REST API"]
    API --> Catalog["Accounts, profiles and catalog"]
    API --> Planner["Snapshot and OR-Tools CP-SAT"]
    Planner --> Validate["Independent rule validation"]
    Planner --> Explain["Conflict explanation and verified suggestions"]
    Validate --> Plans["Saved plans and CSV / iCalendar export"]
    Catalog --> DB[("PostgreSQL on Render / SQLite locally")]
    Plans --> DB
```

- **Catalog and profiles.** Staff import course CSV or JSON and program rules. Catalog imports validate course references and reject prerequisite cycles and contradictions in a transaction. Students manage course history, major, optional minor, term credit cap, and graduation target.
- **Planning.** The planner reads a snapshot of available courses and profile and degree rules. CP-SAT models placement, prerequisites, offerings, credit caps, and elective allocations. Comparison uses temporary scenarios. Infeasible requests return conflicts and may include solver-verified fixes.
- **Persistence and export.** An independent validator checks generated and submitted schedules. Profile edits make earlier plans stale. Owned saved plans can be reopened or deleted. Valid saved plans support CSV and registration-date iCalendar export.
- **Trade-offs.** Serving Django and the compiled frontend from one origin simplifies session and CSRF configuration and couples their releases. CP-SAT expresses Boolean constraints directly and needs bounded search. Independent validation adds maintenance work and catches solver or client inconsistencies before persistence or export.
- **Testing and deployment.** GitHub Actions runs the Django tests and the React/TypeScript production build. The default branch workflow triggers Render, where Gunicorn serves Django and WhiteNoise serves the frontend assets. Render runs migrations and uses PostgreSQL. Local setup uses SQLite by default.

See the [Sprint 2 design](Software%20Engineering%20-%20Sprint%202%20Design.pdf) for the original diagrams and decision records. The [final slides](https://docs.google.com/presentation/d/1Gr1XY92sjC88qWzQBsfS3LfyVdk3I2oO_acQKZkdV4U/edit?slide=id.p1#slide=id.p1) describe the final design and demo.
