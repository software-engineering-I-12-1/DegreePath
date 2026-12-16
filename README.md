# DegreePath

**Group I2-1 ? Software Engineering I (CS-GY 6063), Section I2 ? NYU Tandon**

**Team:** Omkar Gadute, Achyuthan Sivasankar, Maitri Savaliya, Han Yang, and Hanyue Liao.

DegreePath helps computer science students build, compare, and manage semester plans using course history, prerequisites, credit limits, and major or minor requirements. Catalog administrators maintain the course and program data.

- [Final Demo release v1.0.0](https://github.com/software-engineering-I-12-1/DegreePath/releases/tag/v1.0.0)
- [Live deployment](https://degreepath-g0ig.onrender.com/)
- [Final presentation slides](https://docs.google.com/presentation/d/1Gr1XY92sjC88qWzQBsfS3LfyVdk3I2oO_acQKZkdV4U/edit?slide=id.p1#slide=id.p1)
- [Final architecture](docs/final-architecture.md)
- [Final backlog and contribution traceability](docs/final-backlog.md)
- [Scrum sprint boards on GitHub Projects](https://github.com/orgs/software-engineering-I-12-1/projects)

**AI-use disclosure.** The team used AI assistance for code and test drafting, debugging, documentation, and presentation preparation. The team reviewed, tested, and integrated the submitted work.


> **Automated, constraint-aware academic degree planning for undergraduate Computer Science students.**

DegreePath is an intelligent degree planning system designed for NYU undergraduate Computer Science students. It eliminates the manual guesswork of academic tracking by automatically generating valid, semester-by-semester course schedules that satisfy complex departmental degree requirements, prerequisite structures (including AND/OR logic), corequisites, credit limits, and term offerings.

When degree completion is infeasible within a student's chosen constraints (such as graduation target date or credit caps), DegreePath isolates and explains the **minimal set of conflicting constraints**, empowering students and catalog administrators to identify solutions without trial-and-error.

---

## Table of Contents

- [Overview & Problem Statement](#overview--problem-statement)
- [Key Features](#key-features)
  - [Student Planning Experience](#student-planning-experience)
  - [Intelligent Constraint Solver & Conflict Explainer](#intelligent-constraint-solver--conflict-explainer)
  - [Independent Plan Validator](#independent-plan-validator)
  - [Catalog & Degree Rule Administration](#catalog--degree-rule-administration)
- [Architecture & System Design](#architecture--system-design)
  - [High-Level Architecture](#high-level-architecture)
  - [Core Backend Modules](#core-backend-modules)
  - [Data Model & CNF Representation](#data-model--cnf-representation)
  - [Deployment Model](#deployment-model)
- [Technology Stack](#technology-stack)
- [Architectural Decision Records (ADRs)](#architectural-decision-records-adrs)
- [Non-Functional Requirements (NFRs)](#non-functional-requirements-nfrs)
- [Project Documentation](#project-documentation)
- [Team](#team)

---

## Overview & Problem Statement

Academic planning in Computer Science involves navigating a complex web of prerequisites, co-requisites, alternating term availability (Fall vs. Spring), credit limits, and degree rule buckets (e.g., core courses, "choose $N$ from $M$" elective pools, 3000+ level credit thresholds). 

Existing university registration tools only validate enrollment at registration time, offering no forward-looking semester roadmap. Students frequently face graduation delays due to hidden prerequisite bottlenecks or unavailable off-cycle courses. 

**DegreePath** bridges this gap:
1. **Automates feasible roadmaps** from the student's current status through graduation.
2. **Guarantees plan validity** with an independent constraint checker.
3. **Explains infeasibility** by pointing directly to the conflicting requirements when a plan cannot be formed.

---

## Key Features

### Student Planning Experience
- **Profile & Course History Tracking:** Students record completed courses, declared programs, per-term credit bounds (1–24 credits), and target graduation terms.
- **Automated Semester-by-Semester Planning:** One-click generation of a valid schedule mapping courses from the upcoming term through the target graduation term.
- **Plan Lifecycle & Staleness Detection:** Plans can be saved, named, reopened, or deleted. If a student updates their course history or the department catalog changes, existing plans are flagged as `"Out of date — regenerate"`.
- **Advisor Export:** Students can export valid plans as structured CSV files (`term, course_code, title, credits`) to share with academic advisors.

### Intelligent Constraint Solver & Conflict Explainer
- **Multi-Constraint Optimization:** Powered by Google OR-Tools CP-SAT, balancing prerequisite DAGs, AND/OR logic clauses, corequisites, seasonal term offerings, credit caps, and elective pools.
- **Deterministic Scheduling:** Generates repeatable plans using fixed solver seeds and deterministic time budgets.
- **Minimal Conflict Extraction (US-12):** When a graduation timeline is impossible (e.g., 5-term prerequisite chain remaining with only 4 terms until graduation), the explainer runs an assumption core extraction and deletion pass to isolate the exact conflicting constraints in plain language.

### Independent Plan Validator
- To protect against solver modeling bugs, an **independent Plan Validator** inspects every generated plan before it reaches the UI or gets committed to the database (NFR-4).
- Neither solver output nor client-submitted plans are ever trusted without passing validator checks.

### Catalog & Degree Rule Administration
- **Transactional Imports:** Department administrators upload course catalogs and degree rule requirements via CSV or JSON files.
- **All-or-Nothing Integrity:** Import processing runs in an isolated database transaction (`transaction.atomic`). Any formatting error, unknown reference, or prerequisite cycle immediately rolls back the entire batch.
- **Cycle & Contradiction Detection:** Leverages NetworkX to detect prerequisite cycles (e.g., $A \to B \to C \to A$) and prerequisite-corequisite contradictions (e.g., $A \to B \to C \rightleftarrows A$) before data ever enters the active catalog.

---

## Architecture & System Design

DegreePath follows a clean **client-server architecture** comprising a React/TypeScript Single Page Application (SPA), a modular Django API backend, and PostgreSQL.

### High-Level Architecture

```mermaid
graph TD
    subgraph Client ["Client Tier (Browser)"]
        UI["React + TypeScript SPA<br/>(Student & Admin Views)"]
    end

    subgraph Backend ["Backend Tier (Django Web Service)"]
        APIRouter["API Routing & Dispatch (/api/)"]
        AuthMid["Access Control & Sessions (Argon2id, CSRF)"]
        
        subgraph Modules ["Application Modules"]
            Profiles["Profiles Module"]
            Catalog["Catalog Module<br/>(NetworkX Cycle Check)"]
            Planner["Planning Engine<br/>(OR-Tools CP-SAT)"]
            Explainer["Conflict Explainer<br/>(Assumption Core & Deletion)"]
            Validator["Independent Plan Validator"]
            SavedPlans["Saved Plans & CSV Export"]
        end
    end

    subgraph Database ["Persistence Tier"]
        Postgres[(PostgreSQL Managed DB)]
    end

    UI -->|HTTPS JSON API + CSRF| APIRouter
    APIRouter --> AuthMid
    AuthMid --> Profiles
    AuthMid --> Catalog
    AuthMid --> Planner
    AuthMid --> SavedPlans
    Planner --> Explainer
    Planner --> Validator
    SavedPlans --> Validator
    Profiles --> Postgres
    Catalog --> Postgres
    SavedPlans --> Postgres
```

### Core Backend Modules

1. **Access Control (`AccessControl` / `AuthService`)**:
   - Manages user registration, session authentication, and role verification (Student vs. Administrator).
   - Enforces ownership checks on profiles and saved plans (returning HTTP 403 on unauthorized access).
2. **Profiles (`ProfileService`)**:
   - Manages student profiles, completed course lists, target terms, and per-semester credit boundaries.
3. **Catalog (`CatalogService` / `ImportService`)**:
   - Handles course search, term offerings, and transactional imports with NetworkX graph cycle detection.
4. **Planning Engine (`PlanningEngine`)**:
   - Reads an immutable `PlanningInput` snapshot.
   - Formulates and executes the CP-SAT constraint optimization model.
5. **Conflict Explainer (`ConflictExplainer`)**:
   - Solves infeasible models using assumption literals to isolate minimal conflict cores under a 28-second operational budget.
6. **Plan Validator (`PlanValidator`)**:
   - Standalone module that evaluates course sequence validity, prerequisite satisfaction, corequisites, and pool allocations without database or solver dependencies.
7. **Saved Plans & Export (`PlanService` / `ExportService`)**:
   - Manages plan persistence, staleness evaluation against profile/catalog version hashes, and CSV export.

### Data Model & CNF Representation

Course prerequisites are stored normalized in **Conjunctive Normal Form (CNF)** (AND of ORs):
- **`PrereqClause`**: Represents each AND-ed group.
- **`PrereqClauseCourse`**: Represents each OR-ed course option within a clause.
- **`Corequisite`**: Canonical pairs enforcing $course\_id < coreq\_course\_id$.
- **`Requirement` & `RequirementCourse`**: Degree requirements categorizing courses as `required`, `pool` ("choose $N$"), or `credit_threshold`.

### Deployment Model

```mermaid
flowchart LR
    Browser["User Browser"] -->|HTTPS| WebService["Web Service Container<br/>(Gunicorn + WhiteNoise)"]
    subgraph WebContainer ["Hosted Application Container"]
        Static["WhiteNoise<br/>(Compiled React Assets)"]
        Django["Django REST API<br/>(/api/...)"]
    end
    WebService --> Static
    WebService --> Django
    Django -->|Encrypted DB Connection| Postgres[("Managed PostgreSQL Database")]
```

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Modern Component Library, Vite / Webpack |
| **Backend Framework** | Python 3.11+, Django, Django REST Framework (DRF) |
| **Constraint Solver** | Google OR-Tools (CP-SAT Constraint Programming Solver) |
| **Graph Analysis** | NetworkX (prerequisite cycle detection & corequisite contraction) |
| **Database & ORM** | PostgreSQL, Django ORM |
| **Security & Auth** | Argon2id password hashing, Django DB-backed sessions (24-hour expiry), CSRF protection |
| **Static Serving / WSGI** | WhiteNoise, Gunicorn |
| **CI / CD & Tooling** | GitHub Actions, Git, GitHub CLI (`gh`), Pytest |

---

## Local Setup

Clone the tagged Final Demo release and enter the checkout.

```bash
git clone --branch v1.0.0 https://github.com/software-engineering-I-12-1/DegreePath.git
cd DegreePath
```

The example configuration is in [backend/.env.example](backend/.env.example). Local setup uses SQLite when DATABASE_URL is unset. To customize settings, copy the example to backend/.env and keep credentials outside version control.

Requires Python 3.11 and Node.js 20 or later. Run everything from the repository root.

**Backend, Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py createsuperuser
..\.venv\Scripts\python.exe manage.py runserver
```

**Backend, macOS / Linux**

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py createsuperuser
../.venv/bin/python manage.py runserver
```

`createsuperuser` creates the administrator account (email and password). Students register in the app.

**Frontend (second terminal)**

```bash
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite (http://localhost:5173).

### Final Demo data

1. Sign in with the administrator created during setup.
2. Import [the MS CS catalog](docs/sprint-5-demo/ms-cs-catalog.csv) using **Import catalog**.
3. Import [the MS CS requirements](docs/sprint-5-demo/ms-cs-requirements.json), then [the AI and Games demo minor](docs/sprint-5-demo/ai-games-demo-minor.json), using **Import degree requirements**.
4. Register a student account. In **Profile**, pick the MS CS demo program, set 9 credits per term and Spring 2031 as the target, and save.
5. Open **Generate plan**. The walkthrough in [docs/sprint-5-demo](docs/sprint-5-demo/README.md) covers comparison, infeasibility, saving, exports, deletion, and adding the minor.

### Additional import fixtures

Sign in as the administrator, open **Import catalog**, and upload these files from [backend/catalog](backend/catalog) in this order:

| File | What it shows | Expected result |
|---|---|---|
| [demo_bad_credits.csv](backend/catalog/demo_bad_credits.csv) | Credits "four" in row 2 (US-05 AC2) | Rejected with "Row 2, credits"; nothing imported |
| [demo_courses.csv](backend/catalog/demo_courses.csv) | 3 valid courses (US-05 AC1; upload twice for AC3) | "3 courses imported (3 new, 0 updated)" |
| [demo_rules.csv](backend/catalog/demo_rules.csv) | AND/OR prerequisite, corequisite pair, prose prerequisite (US-06) | "6 courses imported (6 new, 0 updated)" |
| [demo_cycle.csv](backend/catalog/demo_cycle.csv) | Prerequisite cycle (US-07 AC1, AC2) | Rejected: "Prerequisite cycle detected: CS-UY 3101 → CS-UY 3102 → CS-UY 3103 → CS-UY 3101" |
| [demo_contradiction.csv](backend/catalog/demo_contradiction.csv) | Prerequisite chain between corequisites (US-07 AC4) | Rejected: "Corequisite contradiction detected: CS-UY 3201 → CS-UY 3202 → CS-UY 3203 ⇄ CS-UY 3201" |

For degree requirements (US-08), import [demo_major_courses.csv](backend/catalog/demo_major_courses.csv) on **Import catalog** first, then upload these on **Import requirements**:

| File | What it shows | Expected result |
|---|---|---|
| [demo_requirements.json](backend/catalog/demo_requirements.json) | 8 required courses, a "choose 3 from 6" pool, 12 credits at 3000-level, `max_elective_pools_per_course: 1` (US-08 AC1) | "3 requirements imported for Computer Science (BS)" and a summary of all three rule types |
| [demo_requirements_bad_pool.json](backend/catalog/demo_requirements_bad_pool.json) | Pool "choose 5 from 4" (US-08 AC2) | Rejected: 'Pool "Theory electives" asks to choose 5 from 4 courses' |
| [demo_requirements_unknown_course.json](backend/catalog/demo_requirements_unknown_course.json) | Course not in the catalog (US-08 AC3) | Rejected: 'Requirement "Core courses" references CS-UY 9999, which is not in the catalog' |

For a larger planning demo, import [demo_full_major_courses.csv](backend/catalog/demo_full_major_courses.csv), then [demo_full_major_requirements.json](backend/catalog/demo_full_major_requirements.json). The 25-course **Computer Science (BS Demo)** catalog has prerequisite chains, seasonal offerings, a same-term capstone lab, and rules that allow the capstone to count toward two pools. In a student profile, select that program, 12 credits per term, and a target of Spring 2031. These are synthetic demonstration rules inspired by the [NYU Tandon MS core/capstone overlap](https://bulletins.nyu.edu/graduate/engineering/programs/computer-science-tandon-ms/), not NYU degree requirements; the lab's season was aligned with its capstone for a feasible demo.

Then register a student and use **Courses** to search (try "algorithms", "physics", "special").

### Tests

From `backend`: `..\.venv\Scripts\python.exe manage.py test` (Windows) or `../.venv/bin/python manage.py test` (macOS/Linux). From `frontend`: `npm run build`.

---

## Architectural Decision Records (ADRs)

- **[ADR-01] React Frontend with Django Backend & Sessions:**
  - Selected Django session-based authentication with `HttpOnly`, `Secure`, and `SameSite=Lax` cookies with CSRF protection over stateless JWTs to simplify secure session invalidation and role management.
- **[ADR-02] Transactional Imports for Course Catalog & Requirements:**
  - Enforced single-transaction atomic imports (`transaction.atomic` with savepoints) so invalid rows or prerequisite cycles completely roll back, preventing catalog corruption.
- **[ADR-03] Google OR-Tools CP-SAT for Planning & Conflict Explanation:**
  - Chose CP-SAT over greedy heuristics or linear programming (PuLP). Enabled direct modeling of boolean logic, elective pools, and automated extraction of minimal conflict sets using assumption literals.
- **[ADR-04] Normalized CNF Tables for Prerequisites:**
  - Modeled prerequisites as Conjunctive Normal Form relational entities (`PrereqClause`, `PrereqClauseCourse`, and canonical `Corequisite`) rather than raw JSON strings to guarantee referential database integrity.

---

## Non-Functional Requirements (NFRs)

- **NFR-1 (Permissions):** Centralized ownership verification prevents any student from accessing or modifying another student's profile or plans (HTTP 403). Profile IDs and Plan IDs use random UUIDs.
- **NFR-2 (Security):** Passwords hashed using Argon2id; sessions expire after 24 hours; CSRF token validation on all state-changing endpoints.
- **NFR-3 (Performance):** Plan generation completes in $\le 10$ seconds (95th percentile). Conflict explanation finishes within a 28-second deadline.
- **NFR-4 (Data Integrity):** 100% of generated plans pass the independent validator before persistence; catalog imports operate with all-or-nothing guarantees.
- **NFR-5 (Privacy):** Request bodies for authentication, profiles, and plans are never written to server logs; canary string tests verify log sanitation.
- **NFR-6 (Persistence):** All profiles, plans, and catalog versions persist reliably in PostgreSQL across server and container restarts.

---

## Project Documentation

Detailed specification and architecture documents are maintained in the [`docs/`](./docs) directory:
- 📄 [Sprint 1 Requirements Specification](./docs/Software%20Engineering%20Sprint%201_%20Requirements.pdf) — Complete user stories (US-01 to US-18), acceptance criteria, personas, and out-of-scope definitions.
- 📄 [Sprint 2 Architectural Design Document](./docs/Software%20Engineering%20-%20Sprint%202%20Design.pdf) — Component models, sequence diagrams (plan generation, catalog import, conflict explanation), ER diagrams, ADRs, and traceability matrix.

---

## Team

- **Omkar Gadute**
- **Achyuthan Sivasankar**
- **Maitri Savaliya**
- **Han Yang**
- **Hanyue Liao**

*Course: Software Engineering I (CS-GY 6063) — NYU Tandon School of Engineering*
