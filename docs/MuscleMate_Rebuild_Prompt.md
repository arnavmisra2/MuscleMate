# MUSCLEMATE — Gym Management & Fitness Platform Rebuild Prompt

> One-shot prompt for an AI code generator working in the existing MuscleMate repository. Read the current project before editing it. Rebuild and refine the existing experience in place; do not start an unrelated app or replace working project features with a visual mockup.

## What this project is

MuscleMate is an AI-powered gym management and personalized fitness platform. The existing product has separate experiences for gym owners, trainers, and members. The public site introduces the product and directs people to account registration or login. The current application already has role-based authentication, owner dashboard metrics, member search and membership history, membership plan management, and owner actions to assign or cancel memberships. The trainer and member dashboards are present, with additional areas marked “Soon.” Preserve that distinction in the interface and copy.

The public landing page should tell a clear visual story as the visitor scrolls: an atmospheric gym scene resolves into the MuscleMate promise; the visitor sees how owners, coaches, and members use the system; a focused workout reel shows representative lifts and progress; a four-stage training journey draws itself as the visitor scrolls; three membership-duration cards show Monthly, Quarterly, and Yearly options; and the page ends with a launch-style countdown beside a signup call to action. Keep the original prompt’s cinematic pacing and interactions, translating its lunar expedition content into the MuscleMate fitness context.

Use the existing MuscleMate visual language: dark ink and gym charcoal, chalk and paper surfaces, muted steel, and the volt-lime accent; Barlow Condensed for display type and DM Sans for body text on the landing and dashboards. The authentication pages currently use Archivo and Work Sans; preserve their established styling unless a necessary shared change can be made without breaking them.

## Existing project facts — inspect before changing anything

- `backend/` is a FastAPI application using SQLAlchemy. `backend/app/main.py` mounts the static frontend at `/web` and redirects `/` to `/web/public/index.html`.
- `frontend/` is static HTML, CSS, and vanilla JavaScript. Do not convert the app to React, Vite, TypeScript, Tailwind, or another framework.
- `frontend/shared/js/api.js` is the existing API client. It handles the bearer token, registration, login, current-user lookup, role routing, and logout. Reuse it.
- `frontend/shared/js/shell.js` builds the responsive role-based dashboard shell and marks unfinished sections as “Soon.” Reuse it rather than duplicating it.
- Public account registration creates a client/member account. Do not add public owner or trainer role selection.
- Implemented backend routes currently cover authentication, the owner summary, owner member operations, and owner membership plans. Verify actual routes and schemas before connecting a UI to them.
- The landing page currently describes additional product areas including QR check-in, classes, workouts, progress, nutrition, and an AI assistant. Keep these as product features in the public story, but do not present them as working dashboard workflows unless the repository contains an implemented route and UI for them. Keep unfinished dashboard navigation labelled “Soon.”
- The database is configured by `backend/.env`; do not expose or overwrite secrets. Keep the existing environment-based configuration.

## Preserve the original prompt’s complete feature set

Keep every interaction below. Translate the lunar nouns and data into fitness terms while preserving the behavior and visual role of each feature.

1. **Layered scroll-revealed hero:** retain a full-screen cinematic opening built from six independently moving visual layers. Adapt the dust-clearing and Earthrise moment into a subtle gym-light / training-scene reveal behind a large MuscleMate wordmark and the existing fitness promise. Use separate desktop and mobile crops or equivalent responsive compositions. Keep the hero’s motion toggle and make the reduced-motion version readable and complete.
2. **Corner telemetry:** retain a small clock-like readout and a changing progress readout in the hero. Present them as clearly labelled training/session telemetry. If the values are illustrative, label them as a demo; do not imply that they are live user data.
3. **Scroll-drawn four-stage journey:** keep a pinned section where a route is drawn progressively through four stages as the visitor scrolls. Use a moving training marker on the active leg and update a progress counter from the same scroll progress. Translate the route to the existing “How it works” journey: join and pick a plan, meet your coach, log a session/check in, review progress and adjust. Do not keep the lunar distance number or lunar labels.
4. **Four-frame focused reel:** keep the sideways scroll-driven reel with four stills. The frame nearest the viewport centre must be the brightest and sharpest; frames farther from centre are dimmed and softened. Let the picture within each frame drift as it passes. Use MuscleMate scenes such as signup/membership, coaching, a workout, and progress/PRs, or reuse the appropriate existing local media.
5. **Three plan cards:** keep three cards with duration represented by orbit-ring-like progress graphics. Translate the cards to Monthly, Quarterly, and Yearly. Make the ring lengths communicate plan duration while preserving clear text labels and calls to action. Do not invent prices or claim the public page is dynamically connected to the owner’s plan database unless you implement and verify that behavior against the existing API.
6. **Countdown and signup call to action:** keep a ticking countdown beside the final signup form/call to action. Use a clearly labelled, editable campaign/demo date and do not create false scarcity. Connect signup to the existing `/web/auth/register.html` flow and existing registration API. Do not add a pretend waitlist backend or a mailto-only form in place of real account registration.
7. **Responsive and accessible behavior:** retain navigation, semantic headings, labels, status messages, keyboard focus, image alternatives, `aria-label`, `aria-hidden`, reduced-motion behavior, and usable controls. Keep the layout free of horizontal overflow at 390, 768, 1280, and 1920 pixels.

## How the page works — preserve the intent

- Keep scroll effects tied to scroll progress, not arbitrary timers. A single `requestAnimationFrame` loop may update the pinned journey and hero layer styles directly. Avoid setting application state on every scroll event or adding a second scroll engine.
- Use the browser’s existing capabilities and project dependencies. Do not add GSAP, Motion, Lenis, WebGL, or a new animation framework just to reproduce the effects. CSS/SVG transforms and measured scroll progress are sufficient.
- The hero should be composed from the existing vector scene and/or local project media. Use six controllable layers with independent movement and responsive composition; do not require a new remote asset archive.
- The journey line is scroll-drawn. Its active marker, active stage, and counter must all derive from the same progress value so they stay in sync.
- The reel focus is based on each frame’s distance from the viewport centre. It must remain correct on narrow screens, not just at one desktop width.
- Include an accessible reduced-motion path. It must show the same information and all four journey steps without requiring motion or scroll timing.

## Rules for changing the existing project

- Preserve all existing working functionality: login, registration, role-based redirects and access checks, logout, owner summary, member search/filter/pagination, member detail and membership history, assigning/cancelling memberships, and plan create/edit/activate/deactivate.
- Keep the existing FastAPI routes, schemas, database behavior, and API response shapes unless a requested interface feature cannot work without a backend change. Do not silently rename endpoints or change stored values.
- Keep the product roles as owner, trainer, and client/member. Keep public signup assigned to the client/member role.
- Reuse existing local media and shared styles/scripts. Keep asset paths compatible with the `/web` static mount. Do not hotlink images or fonts from a third-party asset host.
- Keep user-provided text out of unsafe HTML insertion paths. Follow the safe DOM-building approach already used in `shared/js/shell.js` when rendering data from the API.
- Preserve form validation, loading/disabled states, useful error messages, and empty states. Do not replace an API-backed screen with fabricated data.
- Avoid broad unrelated changes to Python dependencies, `backend/requirements.txt`, auth/security, database configuration, or dashboard pages.
- Keep all accessibility attributes and reduced-motion branches. Keep comments that explain behavior or non-obvious values.
- Do not erase existing pages or replace working app areas with scaffolder boilerplate. Add or remove files only when the feature needs them and their purpose is clear.
- Do not invent product facts, workout metrics, customer counts, prices, coach credentials, or live session data. Use explicitly labelled illustrative copy/data for visual examples.

## Existing pages and expected product flow

Preserve the current URLs and user journeys unless the app already defines a different canonical route:

- Public landing: `/web/public/index.html`
- Register: `/web/auth/register.html`
- Login: `/web/auth/login.html`
- Owner dashboard: `/web/owner/dashboard.html`
- Owner members: `/web/owner/members.html`
- Owner plans: `/web/owner/plans.html`
- Trainer dashboard: `/web/trainer/dashboard.html`
- Member/client dashboard: `/web/client/dashboard.html`

The public navigation should lead to the landing sections and existing auth pages. After login or registration, use `API.me()` and `API.goHome(user)` so each role lands in its current dashboard. Protected pages must continue using the existing role check through `Shell.mount` / `API.requireRole`.

## Files to inspect first

Read these files and their related imports before editing:

- `README.md`
- `backend/app/main.py`, `backend/app/core/config.py`, and the auth/owner routers and schemas
- `frontend/public/index.html` and `frontend/public/landing.css`
- `frontend/auth/login.html` and `frontend/auth/register.html`
- `frontend/shared/js/api.js`, `frontend/shared/js/shell.js`, `frontend/shared/css/style.css`, and `frontend/shared/css/app.css`
- Existing owner, trainer, and client pages

Keep the current folder structure. Prefer focused edits to existing files. If a shared helper is needed, place it under `frontend/shared/` and load it from the relevant existing pages.

## Build sequence

1. Inspect the repository and identify the working features and current asset paths.
2. Preserve the existing backend and auth flow. Plan the landing-page sections and map each original visual interaction to its MuscleMate equivalent above.
3. Update the public landing page and its styles/scripts in place. Keep the current brand palette, typography, responsive layout, links, and local media.
4. Keep dashboard functionality intact. Only adjust shared/dashboard styling when necessary for consistency and verify the responsive sidebar still works.
5. Check the four required viewport widths, keyboard navigation, reduced-motion behavior, the centre-focused reel, scroll-drawn journey synchronization, and the signup path.
6. Run the repository’s existing verification commands only when they are documented or already used by the project. Report what was run and any remaining issue; do not claim a feature is complete if its backend or route does not exist.

## Required landing-page content and sections

Keep the existing product claims and core section coverage, improving their order and visual storytelling without deleting them:

1. Header with MuscleMate brand, in-page links, login, and “Start free trial.”
2. Layered animated hero with the MuscleMate promise, short explanation, primary signup action, secondary in-page action, telemetry readouts, and a usable motion toggle.
3. Roles section explaining the owner, coach/trainer, and member experience.
4. Workout reel featuring four representative lift/progress frames. Keep existing accessible lift labels and descriptions.
5. Programs/goals section, preserving the current goal examples where present.
6. Four-step pinned journey that explains signup/plan, coach, training/check-in, and review/adjustment.
7. Coaches/team section using existing local images and meaningful alt text.
8. Three membership-duration cards for monthly, quarterly, and yearly options.
9. Final countdown and signup call to action linked to the existing account-registration flow.
10. Footer with brand and working section/auth links.

## Completion checks

Before finishing, confirm:

- No horizontal overflow at 390, 768, 1280, or 1920 pixels.
- The hero’s visual layers reveal in the intended order and its motion control works.
- The four journey legs, active marker, stage label, and progress counter stay synchronized while scrolling.
- The reel always focuses the frame nearest the viewport centre.
- Reduced-motion users can access all content without being required to scroll through an animation.
- The owner, trainer, and member navigation and route protection still behave as before.
- Registration and login still call the existing API and route users by role.
- API-backed owner screens still use live API data and keep their validation, loading, error, empty, and success states.
- No copy implies that a feature is live when the repository only marks it “Soon.”

## Design notes

- The original lunar dust/Earthrise choreography becomes a gym scene reveal. Preserve its layered depth and order of movement, but use MuscleMate scenes and copy.
- The four-frame reel stays focused by distance from the centre of the viewport, and its imagery drifts inside each frame.
- The route animation preserves the original drawn-as-you-scroll behavior; the fitness counter is a clearly identified demo value unless it is sourced from a real existing endpoint.
- The countdown is a visual campaign element, not a statement that a real class or launch window is closing.
- The waitlist/manifest action becomes account registration. Keep the existing name, email, and password requirements and public-member role assignment.
- Public copy may describe QR check-in, classes, workouts, progress, nutrition, and AI assistance as part of the product vision. The authenticated interface must continue to distinguish implemented features from planned sections.
