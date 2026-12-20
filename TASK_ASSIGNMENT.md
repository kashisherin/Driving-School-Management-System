# FirstGear 360 — Contributor Work Package

## Contributor
**Harini**

## Ownership
Backend owner — FastAPI, database, authentication, business logic and APIs

## Read first
Read `README.md` and `DEVELOPMENT_STATUS.md`. The status file describes the intended
project structure and reported modules. Verify the current repository before assuming
that every listed feature is present or passing.

## Assigned responsibilities
1. Own the backend/ application and backend-specific configuration.
2. Maintain SQLAlchemy models, relationships, constraints, Alembic migrations and seed data.
3. Maintain FastAPI routers, Pydantic schemas, services and API documentation.
4. Validate login, JWT access/refresh, password hashing, role-based access and record ownership.
5. Implement and validate student, instructor, course, vehicle, registration, scheduling, leave, evaluation, accessibility, payment, test and notification APIs.
6. Enforce scheduling rules including conflict checks, instructor capacity, leave-driven slot release and safe concurrent booking.
7. Publish stable endpoint, request, response and error contracts for Kashi and Adithyan.
8. Maintain backend tests and coordinate database/API changes before merging.

## Definition of done
- [ ] Backend starts and Swagger/OpenAPI docs load.
- [ ] Migrations and seed process run successfully.
- [ ] Authentication, role permissions and ownership checks are tested.
- [ ] Core API workflows return validated database-backed results.
- [ ] Backend test suite passes, with any known skips/failures documented.
- [ ] No credentials, production secrets or personal data are committed.

## Git workflow
1. Clone the team's existing repository; do not create a replacement repository.
2. Create a dedicated branch: `work/harini`.
3. Work only in your assigned ownership area. Coordinate shared-file changes first.
4. Commit small, descriptive changes and push your branch.
5. Open a pull request to the team's agreed integration branch.
6. In the PR, list changed areas, setup steps, tests run, screenshots (for UI changes),
   known issues and any API/database contract changes.
7. Do not force-push shared branches or overwrite another contributor's work.
8. Keep real `.env` files, passwords, tokens, private keys, database dumps and personal
   data out of Git and out of shared ZIPs.

## Coordination
- Kashi owns the frontend and coordinates UI/API integration.
- Harini owns backend APIs and database contracts.
- Adithyan owns AI, end-to-end QA, Docker validation and release readiness.
- Agree on API contracts before parallel implementation. Report cross-owner changes
  in the relevant pull request and get the owning contributor's review.

## Important: source-code availability
This ZIP is a role-specific handoff package containing instructions and the supplied
project documentation/configuration. It is **not a complete runnable source-code split**:
the uploaded materials did not include the actual `frontend/` and `backend/` directories.
Clone the existing team repository to access the application source. Do not replace the
existing project with an empty scaffold.
