# Frontend implementation, tests and delivery

## 21 December 2026

The user requested the member A tasks on a separate development branch with small commits. They approved the eight GitHub issues and staged draft reviews. They then asked to finish the work in one session while keeping separate commits. The team slide cover uses A, B, C and D as requested. All commits use their actual creation times.

**Implementation decision.** Codex inspected the existing Vue screens and the Learning and Review controllers. The proposed design retained the authenticated request helper, added a course-scoped workspace and used a separate Vite mode for fixtures. Mock accounts use a different session key. The real browser tests use separate sessions and the original Java services. A server check on every protected resource remains necessary even when navigation hides it.

**Follow-up and trade-off.** The user allowed missing collaborator interfaces to remain open. The Java endpoints already supported citations, grading and retry, so the frontend calls them directly. We left online model evaluation and deployment acceptance open. Relying on a fixed option letter would make the offline test dependent on shuffling. The test instead matches the visible handout, selects one deliberately wrong option and uses the graded result for the retry.

**Review.** The first sample PDF included a footer, which the offline generator selected as question material. After inspecting the recording, Codex removed the decorative text, recorded a second run and repeated the workflow with three fresh groups of accounts. The browser checks also verify missing sources and reject a paper containing a correct answer. The [test record](../frontend/README.md) distinguishes real and simulated paths. No human sign-off, rehearsal or live model result is implied.

## Commit evidence

Run the commands from the repository root. The linked changes show the patch and the paths below hold the corresponding evidence. The requirements commit belongs to the original team history.

| Stage | Reproduce the change | Evidence |
| --- | --- | --- |
| Requirements | [a107f00](https://github.com/74tutututu/StudyHub/commit/a107f00) · `git show a107f00 -- docs/ai4se/01-requirements.md` | [Original scope](01-requirements.md) |
| Design and planning | [ea1d86e](https://github.com/74tutututu/StudyHub/commit/ea1d86e) · `git show ea1d86e -- frontend/README.md` | [Course flow](../../frontend/README.md) |
| Implementation | [ce23e7b](https://github.com/74tutututu/StudyHub/commit/ce23e7b) · `git show ce23e7b -- frontend/src/review/CourseChat.vue` | [Cited answer](../frontend/evidence/citation.png) |
| Testing and review | [b4a1d96](https://github.com/74tutututu/StudyHub/commit/b4a1d96) · `git show b4a1d96 -- frontend/tests/course.offline.spec.ts` | [Three-account test](../../frontend/tests/course.offline.spec.ts) |
| Delivery | [9971c9b](https://github.com/74tutututu/StudyHub/commit/9971c9b) · `git show --stat 9971c9b` | [Recording](../frontend/evidence/student.mp4) and [speaker notes](../frontend/defence.md) |

Member A should confirm the demonstrated behaviour together with B. Keep real credentials, student IDs and private configuration outside the public repository.
