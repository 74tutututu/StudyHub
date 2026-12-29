# StudyHub demonstration and rehearsal

Use [the editable slides](StudyHub.pptx) or [the PDF copy](StudyHub-Slides.pdf). The Chinese [slides with notes](StudyHub-zh-CN.pptx) and [PDF](StudyHub-Slides-zh-CN.pdf) follow the same page numbers. The private submission needs the four names and student IDs in place of A, B, C and D. The [37-second recording](evidence/student.mp4) shows a local Nginx run with the Java services in offline mode. The invitation code is hidden. Open the [rehearsal timer](rehearse.html) locally for the two practice rounds.

## Running order

| Speaker | Time | Slides | Demonstration |
| --- | --- | --- | --- |
| A | 0:00–4:00 | 1–7 | Start with the student’s questions and the AI-assisted design choice. Explain the Vue workspace before walking through citations, retries and submission recovery. |
| B | 4:00–8:30 | 8–10 | Trace the two APIs, the membership check and the database and queue transaction. |
| C | 8:30–13:00 | 11–13 | Check a live answer against the source, grade the offline example and compare the two k6 runs. |
| D | 13:00–18:00 | 14–18 | Show a blocked merge, a deployment, a recovery drill and monitoring. Close with the ten verified items. |
| Team | 18:00–20:00 | — | Allow for speaker changes and technical delays. Use slide 18 for questions. |

## A's four-minute script

### Slide 1, 0:00–0:15

Imagine you have twenty minutes before a networking exam. Your classmates have shared several PDFs. You need to find what your lecturer said and decide what to practise first.

### Slide 2, 0:15–0:50

Chen wants to review TCP. Which file should he open? Lin has already shared the handout in their course. Can he trust the answer? He can expand the quotation and compare it with the PDF. What should he practise? He got four questions right out of five, so he can spend his remaining time on the one he missed. Lin can share the same handout without seeing Chen’s mistakes.

### Slide 3, 0:50–1:30

We used AI for software engineering, or AI4SE, when deciding how to organise the material. Our team wanted classmates to share notes and check sources. We had already chosen WeKnora for retrieval. The AI assistant suggested giving each course its own knowledge base.

We adopted that idea. Students have to choose a course first, but a question about Java now uses that course’s reading. We checked this offline with two courses. After we removed the student from one, the other still worked. That decision also shaped the frontend.

### Slide 4, 1:30–2:15

*Point to the frontend diagram, then show the [course workspace](evidence/shared.png) or play the [37-second recording](evidence/student.mp4).*

I organised the Vue frontend around the selected course. App handles sign-in and course selection. It gives the course ID to Workspace. Four components provide five tabs because the mistake list and statistics share StudyProgress. A common API client sends the login token with each request.

Suppose Chen checks a note halfway through a quiz. I keep ExamPanel mounted when he switches tabs, so his answers survive. If he switches courses, the app warns him about unfinished work. After confirmation, Vue creates a new workspace keyed by course ID.

### Slide 5, 2:15–2:50

*Expand the TCP citation and have the [handout](../../frontend/tests/fixtures/network-notes.pdf) ready.*

I wanted Chen to check a claim without losing his place. Here the TCP answer shows a filename. One click expands the passage about acknowledgements. Chen can download the full PDF if he needs context. I reused this interaction in chat, graded papers and the mistake list. If the source is incomplete, the component shows a warning. This recording uses offline search.

### Slide 6, 2:50–3:25

*Point to the empty mistake list and the 83% figure.*

I split the same study record into two views. The mistake list tells Chen what to do next. Selecting retry asks Workspace to open ExamPanel with just the missed question. When the result arrives, the next progress view loads fresh data. Statistics keeps both attempts. Four out of five plus one out of one gives five out of six. That is why an empty mistake list can sit beside 83 percent.

### Slide 7, 3:25–4:00

What if Chen submits his paper and the reply never arrives? The server may already have saved it. I block repeat clicks while we wait. If the reply is lost, the frontend searches the history for this exam ID. If it finds nothing, Chen keeps his selections and can try again. We used Playwright to drop the reply and put a newer score first. We still recovered the right grade. B will show how the services check who can read the course.

## Speaker handoffs and questions

### B, slides 8 to 10

- **4:00–5:25** Trace [Figure 1 from B’s report](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/B-report.md#figure-1--service-boundaries) from Nginx to both PostgreSQL databases. Review forwards a token and course ID to Learning. The non-member received HTTP 403 on five protected requests.
- **5:25–6:35** Point to the composite membership key. Compare [Swagger and access checks](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/evidence/B09-results.md). An anonymous request returned 401 and the member's request succeeded. In a separate removal test the old token still identified the user, but course access returned 403.
- **6:35–8:30** Explain why Atomikos coordinates the file and JMS message. The control produced one row and one message. A forced exception after sending left only the original row, and no new message arrived within one second. The 33 ms worker test used a stub parser. Ask C what students can verify after indexing.

### C, slides 11 to 13

- **8:30–10:00** Ask whether UDP length includes the header. Page 9 says it does. In a separate search, one of five hits was a generated summary. PR #33 skips tagged summaries before deduplication. In [C's local WeKnora and Ollama retest](https://github.com/74tutututu/StudyHub/blob/c4cfdc2/docs/review/day27.md), all three quotes and five completed quiz sentences matched the single uploaded page. After deletion, the search returned no sources and quiz generation returned HTTP 422.
- **10:00–11:30** Use the offline [quiz](evidence/quiz.png) and [grade](evidence/grade.png) to explain why one successful retry takes 4/5 to 5/6. Review keeps the key until submission. It identifies a retry by the note ID, question and correct answer text. In a separate concurrency test the version check let one submission succeed (200) and rejected the other (409). The database held one result.
- **11:30–13:00** The [first k6 comparison](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/review/day26.md) measured 4.6% more requests per second and a 0.04 ms rise in P95. In the [single-page retest](https://github.com/74tutututu/StudyHub/blob/c4cfdc2/docs/review/day26.md), throughput rose 0.6% and P95 fell 0.43 ms. Both measurements cover the statistics endpoint only. Ask D how the team tracks response times after deployment.

Practice [seven questions in English and Chinese](rehearse.html#questions). Slides 11, 12 and 13 also include the answers in their speaker notes.

### D, slides 14 to 18

- **13:00–13:55** Show the failed Learning job on [PR #30](https://github.com/74tutututu/StudyHub/pull/30). The review was also pending. The team closed the exercise without merging.
- **13:55–15:10** Show the separate [release manifest](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence/ghcr-release.png). The monitoring profile ran seven containers with five volumes. On 27 December D deployed `0951279` after digest and database restore checks. Five HTTP checks passed.
- **15:10–16:25** The [isolated recovery drill](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence.md#isolated-recovery-and-scheduling) measured 99.9 seconds from HTTP 503 to confirmed recovery of `475f69d`. A separate version change exposed a deleted course to three accounts. Check how the earlier version handles stored data before using it for rollback.
- **16:25–17:35** Read the [21 December dashboard](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence/grafana.png). If using the 19-second monitoring clip, include it in this slot. The clip shows a later window. Keep the measurements separate.
- **17:35–18:00** Point to the ten engineering items. Use the contributor and slide columns to answer follow-up questions. Close with the student benefit. Lin and Chen can share a handout, check a passage and practise independently.

### Questions on AI and testing

**How did AI help the engineers?** The [design record](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/ai4se/02-design.md) captures the course knowledge base suggestion. [A's engineering log](../ai4se/03-frontend.md) links five stages of work to commits and shows how browser tests checked AI-assisted changes.

**How did you check the AI inside the product?** C tested real retrieval and changed how the model selects evidence. A matching citation establishes that the words appeared in the retrieved text. The student still needs to judge whether that text answers the question.

**Can we add the test counts together?** The [nine offline browser cases](README.md), [16 Learning baseline tests](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/evidence/B09-results.md) and [36 Review tests](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/review/verification.md) ran separately. The ten-case integration copy already includes the original nine browser cases.

## Rehearsal and fallback

These checks need the team in the room. Record the actual times and evidence when they happen.

- [ ] Run the full English presentation once with a timer. Keep the four speaking slots within 18 minutes.
- [ ] Repeat with the network unavailable. Open the local PDF and play the MP4. Explain which steps the recording demonstrates. Ask each speaker a question.
- [ ] Check the projector, two independent browser sessions, the sample handout, the service health pages and the retrieval mode. Avoid displaying credentials or a reusable invitation.
- [ ] Confirm the running version with D, replace A–D privately, have B review the assembled English report and verify both PDFs and the submission archive against Canvas.

**Why separate browser contexts?** They isolate session storage. A test that reused a login could accidentally prove only the owner's access.

**Can the browser hide an answer that was already sent?** A student could inspect the network response. Review omits the key when it creates the paper, and the test checks the returned fields.

**What happens when an older request finishes later?** The note list assigns each refresh a sequence number. Only the current response can replace the visible rows. Changing course disposes of the previous workspace.
