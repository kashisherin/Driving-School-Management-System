# FirstGear 360 — Contributor Work Package

## Contributor
**Adithyan**

## Ownership
Major third workstream — AI assistant, quality assurance, Docker and end-to-end integration

## Read first
Read `README.md` and `DEVELOPMENT_STATUS.md`. The status file describes the intended
project structure and reported modules. Verify the current repository before assuming
that every listed feature is present or passing.

## Assigned responsibilities
1. Own the AI assistant workstream under backend/app/ai (coordinate any backend edits with Harini before changing shared files).
2. Complete the multilingual student registration assistant experience for English, Malayalam and Hindi, using verified backend tools and live database results.
3. Integrate and test Ollama configuration, configured model/fallback behavior and deterministic guided fallback when Ollama is unavailable.
4. Ensure the assistant never fabricates course fees, slot availability, approvals, eligibility, evaluation scores or test dates; obtain those from backend tools/data.
5. Own end-to-end quality assurance: define test scenarios for student, instructor and admin journeys and report reproducible defects to the relevant owner.
6. Validate Docker Compose startup, service health, environment variable wiring and frontend-to-backend connectivity.
7. Test critical integrated journeys including login, student registration, slot booking, leave handling, instructor evaluation and admin management.
8. Coordinate integration readiness with Kashi and Harini; prepare a release checklist and document known issues, setup steps and demo flow.
9. Do not independently rewrite frontend/backend modules owned by the other contributors; submit focused PRs for agreed integration fixes.

## Definition of done
- [ ] AI health endpoint reports the correct active or guided-fallback mode.
- [ ] AI registration flow supports the agreed languages and uses verified backend tools.
- [ ] AI responses do not invent operational facts or claim unconfirmed actions succeeded.
- [ ] Docker Compose services start and health/connectivity checks pass.
- [ ] Critical end-to-end workflows are tested and defects are documented with reproduction steps.
- [ ] A release checklist and final integration notes are delivered.

## Git workflow
1. Clone the team's existing repository; do not create a replacement repository.
2. Create a dedicated branch: `work/adithyan`.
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
