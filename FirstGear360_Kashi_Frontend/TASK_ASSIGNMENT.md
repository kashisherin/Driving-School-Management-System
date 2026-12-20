# FirstGear 360 — Contributor Work Package

## Contributor
**Kashi**

## Ownership
Frontend owner — Next.js application, UI, UX and all portal screens

## Read first
Read `README.md` and `DEVELOPMENT_STATUS.md`. The status file describes the intended
project structure and reported modules. Verify the current repository before assuming
that every listed feature is present or passing.

## Assigned responsibilities
1. Own the frontend/ application and frontend-specific configuration.
2. Maintain the shared frontend shell: routing, navigation, responsive layout, design tokens, shared components and role-aware layouts.
3. Implement and polish the public landing page and login/signup experience.
4. Own the Student Portal UI routes and student-facing interactions.
5. Own the Instructor Portal UI routes and instructor-facing interactions.
6. Own the Admin Portal UI routes and admin-facing interactions.
7. Integrate screens with the backend API contracts agreed with Harini; use real API responses rather than hardcoded demo values.
8. Implement responsive states, form validation, loading, empty, success and error states, accessibility and reduced-motion behavior.
9. Coordinate API needs and shared component changes with Harini and Adithyan; do not silently change backend contracts.

## Definition of done
- [ ] Frontend installs, builds and starts using the documented commands.
- [ ] All assigned portal routes render and navigation works.
- [ ] Authentication and role guards work with the agreed backend contract.
- [ ] Core portal views use backend data and handle loading/error/empty states.
- [ ] No secrets, local .env files, or generated node_modules/.next directories are committed.

## Git workflow
1. Clone the team's existing repository; do not create a replacement repository.
2. Create a dedicated branch: `work/kashi`.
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
