# StudyTask design direction

## Reading

An academic task workspace for a class coordinator in Indonesian informatics, in a paper-ledger visual language.

Dial: **ENERGY 1 / RHYTHM 2 / MOTION 1**.

## Why this direction

The product is a class ledger, not a SaaS dashboard. The interface should feel like a well-kept notebook: warm paper, dark ink, one terracotta accent, and a clear margin. Calm enough for daily use, varied enough that the task list, roster, and recap do not read as the same template.

## Identity

- **Palette**: paper (`#F6F1E6`), ink (`#1F2B24`), terracotta accent (`#9C4A2A`), plus semantic status colors. Two core colors and one accent, within R-29.
- **Type**: Georgia for headings because an academic ledger benefits from an editorial serif; Segoe UI for interface text because it is native, compact, and highly readable on Windows. Neither is the model default sans (Inter, Geist, Space Grotesk).
- **Motif**: a single vertical margin rule on the content column, and square status marks that read like checkboxes. The squares carry state, not decoration.
- **Composition**: one focal point per screen. On Tugas, the next deadline is the focal card; the list and progress rail support it. No stat-card row, no bento grid.

## Decisions and reasons

| Decision | Reason |
| --- | --- |
| Warm paper background | The product is a study ledger; paper reduces the sterile white-dashboard feel and gives the terracotta accent a ground. |
| Georgia headings | Academic record keeping reads better with an editorial serif; it separates the product from generic SaaS sans defaults. |
| Terracotta accent | Warm and ink-friendly, distinct from the blue-purple AI default, and used only for primary actions, active navigation, and the margin rule. |
| Flat surfaces, one shadow on dialogs | Elevation is reserved for the modal layer; the workspace itself stays flat so hierarchy comes from type and rules. |
| Square status marks | A checkbox metaphor belongs to task tracking and carries status without relying on color alone. |
| Task list, not feature cards | The screen's job is deciding what to work on next; rows preserve scanning order and deadline grouping. |
| Right progress rail | One contextual view of course progress, not a second dashboard. |
| Motion limited to hover, focus, and the mobile drawer | MOTION 1. No entrance animation, parallax, or looping pulse. |
| Light and dark themes | Students work at night; a real toggle is included and both themes are checked. |

## Scope note

Seed data is demo data. Team names and NIMs come from the assignment; emails use `example.com`, course codes and lecturers are placeholders, and the footer says the data lives in memory. The application is a course prototype without authentication.

## Additions for tugas 9–15

The auth screen, dashboard, and member profile reuse the same paper-ledger identity rather than introducing a second visual language.

| Decision | Reason |
| --- | --- |
| Split auth screen: brand column left, single card right | Register and login are the first screens a marker sees; the brand column carries the course identity without a marketing hero. |
| One accent rule on top of the auth card | The terracotta margin rule already marks the workspace; the card repeats it as the only elevation cue. |
| Dashboard reuses the summary strip, progress rail, and deadline list | The screen answers "what is due next" with the same components as Tugas and Rekap, so no new card grid appears. |
| Account block sits above the sidebar footer | Session state belongs to chrome, not content; it must not compete with navigation. |
| Profile page is a separate static document | Tugas 12 asks for one page listing every member; it works on Vercel without a backend and keeps the app shell uncluttered. |
| Demo mode banner, plain and full width | When the frontend runs without a backend the page must say so; hiding write controls keeps the demo honest. |
