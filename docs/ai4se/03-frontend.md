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

## 23 December · Integration review

The follow-up request was to compare A's pending work with the other remote branches and review the frontend. Codex checked the controllers against the UI and ran Chrome against an isolated PostgreSQL instance, Learning at `87dd6c8` and the Review code shared with `main` at `08e935b`. Both services ran in offline mode.

| Reproduction | Decision and evidence |
| --- | --- |
| Remove a student after the student has viewed a cited answer. A request fails, but the cached answer remains. | Remove the course and unmount its cached views on access loss. Check membership before showing cached tabs. A forbidden deletion requires a separate membership check. See [access tests](../../frontend/tests/access.offline.spec.ts). |
| Let the server finish grading, then drop its response. Open statistics during a different submission. | Look up the submitted paper by ID before offering a retry. Refresh an open statistics view after grading. See [submission tests](../../frontend/tests/submit.offline.spec.ts). |
| Switch courses with an unfinished paper or load a damaged browser session. | Confirm before leaving the paper and discard unreadable sessions. See [browser tests](../../frontend/tests/preview.mock.spec.ts). |
| Check member counts, reactions and deletion against B's implementation. | Use server counts, keep stars private to the account and confirm removals. See [members](../../frontend/tests/members.offline.spec.ts) and [notes](../../frontend/tests/notes.offline.spec.ts). |

Manual follow-up for the team includes checking citations and advice from a configured live model and running the same course flow through the deployed proxy. The existing video and slide screenshots document the original offline run.

## 26 December · Release candidate

The follow-up requested completion of the remaining integration and presentation work. The team asked what D had supplied. Inspection found a Compose file, Nginx proxy configuration and a deployment controller tied to a specific WSL project. This machine lacked that project directory and the private live settings. A successful image publication establishes the identity of the images. It leaves the host version unconfirmed.

Codex combined the Learning and Review changes without modifying the contributors' branches. The browser ran through a local Nginx instance with loopback upstreams. A new site test requires an explicit origin and expected mode. It refuses to substitute Vite for an unavailable deployment. A recorded three-account workflow at [770c440](https://github.com/74tutututu/StudyHub/commit/770c440) now includes the member list and advice. The new [report](../frontend/StudyHub-Report.pdf) distinguishes C's live HTTP evidence from A's local browser test.

The original five change extracts use `git show --stat --patch --unified=0` with author metadata omitted. See [requirements](A-git/01-requirements-a107f00.txt), [design](A-git/02-design-ea1d86e.txt), [implementation](A-git/03-implementation-ce23e7b.txt), [testing](A-git/04-testing-b4a1d96.txt) and [delivery](A-git/05-delivery-9971c9b.txt). The delivery extract lists binary changes. The current images and recording reflect the later run. The four speakers must record their own rehearsal times and verify student details privately.

## 29 December · Offline exam integration

The user asked Codex to check incoming reviews and integration requests. [C's request on #29](https://github.com/74tutututu/StudyHub/pull/29#issuecomment-8154909491) identified a one-sentence fixture. An explicit exam creation status check reproduced HTTP 422 in all three submission scenarios. Codex applied C's five-sentence sample, checked it against B's #31 and preserved the grading assertions. [Commit cfb2987](https://github.com/74tutututu/StudyHub/commit/cfb29873a0b601f7ae007bbc0575ea995821429a) changes only the tests. The [integration record](../frontend/README.md) lists the tested revisions and results. The team still needs to run the suite on the final merge and check the deployed configuration.

## 29 December · Team presentation

The user asked Codex to update the English slides using D's evidence and check B's architecture diagrams. [The revised deck](https://github.com/74tutututu/StudyHub/commit/d262537) adapts [B's first figure](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/B-report.md#4-architecture-and-storage) and separates C's live retrieval check from the offline recording. D's archived images match the [published evidence](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence.md). The recovery timer belongs to the isolated stack. The dashboard numbers belong to the 21 December sample.

Codex opened the deck in PowerPoint, edited table cells in a disposable copy and compared the PDF text with all 13 slides. An offline browser check exercised both timer modes, speaker changes, the recording and time exports. The team still needs to rehearse together and add names and IDs to its private copy.

## 29 December · Four speaker sections and verified bonus items

The user asked for a product opening about AI4SE and the course knowledge base. Codex compared the work plan with the implementation, [the original design exchange](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/ai4se/02-design.md) and [the two-course test](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/evidence/B09-results.md). The test shows isolation in offline retrieval. C's separate live test checked the model's selected passages. The performance comparison reports both the throughput gain and the small rise in the 95th percentile.

The [18-slide revision](https://github.com/74tutututu/StudyHub/commit/24433f6) supersedes the 13-slide version. PowerPoint sections begin at 1, 8, 11 and 14. The last slide identifies the owners, checks and slide references for all ten items. Codex verified that the exported PDF retained the text of all 18 slides and checked table edits in a separate copy. The rehearsal page uses the same slide ranges. Actual speaking times still need a team rehearsal.

## Bilingual presentation and local model checks

Codex compared the slide claims with [C's local HTTP checks](https://github.com/74tutututu/StudyHub/blob/c4cfdc2/docs/review/day27.md) and [repeated measurements](https://github.com/74tutututu/StudyHub/blob/c4cfdc2/docs/review/day26.md). Slides 11–13 distinguish the offline recording, the local model test and the statistics endpoint. The English and Chinese decks include seven practice questions in their speaker notes. Codex checked the text on all 18 pages of each PDF against its deck and tested chart and table edits in disposable PowerPoint copies.

## Course design and frontend structure

The [requirements](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/ai4se/01-requirements.md) and [design discussion](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/ai4se/02-design.md) distinguish the team's choice of retrieval service from the AI suggestion to give each course its own knowledge base. Slides 2 and 3 follow that decision from the student's perspective. Slide 4 maps [App](../../frontend/src/App.vue) and [Workspace](../../frontend/src/courses/Workspace.vue) to four components and five tabs. Slides 5–7 show how the interface handles evidence, retries and lost responses. Slide 8 uses the complete Mermaid source of [B's Figure 1](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/B-report.md#figure-1--service-boundaries).
