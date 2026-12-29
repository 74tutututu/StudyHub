# StudyHub demonstration and rehearsal

Use [the editable slides](StudyHub.pptx) or [the PDF copy](StudyHub-Slides.pdf). The private submission needs the four names and student IDs in place of A, B, C and D. The [37-second recording](evidence/student.mp4) shows a local Nginx run with the Java services in offline mode. The invitation code is hidden. Open the [rehearsal timer](rehearse.html) locally for the two practice rounds.

## Running order

| Speaker | Time | Slides | Demonstration |
| --- | --- | --- | --- |
| A | 0:00–4:00 | 1–4 | Join a course and inspect a citation. Explain the retry result. |
| B | 4:00–8:30 | 5–6 | Trace both service routes. Compare a committed upload with a forced failure. |
| C | 8:30–13:00 | 7–9 | Check the UDP answer against the lecture. Explain grading and the local k6 results. |
| D | 13:00–18:00 | 10–12 | Explain the blocked merge, deployment, isolated recovery and low-load dashboard. |
| Team | 18:00–20:00 | — | Reserve for speaker changes and technical delays. |
| Questions | After the talk | 13 | Keep this page in reserve for questions about each member's test. |

## A's four-minute script

### 0:00–0:35 · The question

Two classmates are revising for a networking exam. Lin has a useful PDF. Chen wants to check a statement about TCP, try a short exam and focus on mistakes. They want to share the file and keep their results separate. We built StudyHub around that distinction. Today I will use the offline service, which searches the words in the PDF and generates fill-in-the-blank questions.

### 0:35–1:25 · Join the course

*Show the owner and student windows. Have a searchable copy of the [sample PDF](../../frontend/tests/fixtures/network-notes.pdf) ready.*

On the left, Lin has created the course and uploaded the file. Notice the green status. Uploading can finish before the document is ready to search. The page checks the status while the worker processes the file.

I will switch to Chen's browser and open the invitation dialog. If I use an invalid code, I can correct it here. Once Chen joins, the course appears in the list. We can see who uploaded the file and download it. Only Lin, the course owner, sees the invitation code in the header.

### 1:25–2:35 · Verify the answer

*Enter TCP in the second tab. Expand the filename, then open the handout.*

Here is Chen's question. The result links to the source file, and the first line of that file says that TCP uses acknowledgements to support reliable delivery. I can compare those words with the passage on the screen.

Now I will enter a term that the document does not contain. There is no passage for the application to cite. It tells us that the search found no matching material. Chen can try another keyword or add a better source. If I go back to Lin's browser, Chen's conversation does not appear there.

### 2:35–3:35 · Check the score

*Switch to the [recorded paper](evidence/grade.png) or play the recording from the quiz onward.*

This paper has five questions. The browser sends the choices once all five have answers. On this attempt, Chen answered four correctly. We can expand the missed item and read the sentence that supports the correct answer. The retry contains only that question. After Chen answers it correctly, the retry list is empty.

Why does the dashboard still show 83 percent? The history includes all six attempts. Five answers were correct. The retry changed the list of items to practise, while the first result stayed in the history.

### 3:35–4:00 · Handoff

Three tests failed before anyone could submit answers. Our sample had only one sentence. We supplied five independent sentences and checked that we received a complete paper before testing submission. A third account also tried to open the course without joining. B will show how the services handled those requests.

## Speaker handoffs and questions

### B, slides 5 and 6

- **4:00–5:30** Follow [B's service diagram](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/B-report.md#4-architecture-and-storage) from Nginx to each database. Explain why Review forwards a token to Learning. The third student received HTTP 403 on five requests.
- **5:30–8:30** Spend two minutes on [the transaction test](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/evidence/B09-results.md) and one on indexing. The control produced one row and one message. A forced failure after the send preserved the original row. The consumer saw no new message in the next second. Ask C how students can check an answer once the file is ready.

### C, slides 7 to 9

- **8:30–10:00** Explain how an early answer contradicted page 9 of the networking lecture. The UDP length includes the header. In [C's separate live HTTP test](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/review/day27.md), all three citations matched the source. WeKnora retrieved passages and the model selected lines.
- **10:00–11:30** Return to the offline [quiz](evidence/quiz.png) and [grade](evidence/grade.png). The browser receives prompts and options. The key stays on the server until submission. Explain how the latest attempt determines the retry list.
- **11:30–13:00** In [one local k6 comparison](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/review/day26.md), throughput rose by 4.6% and the 95th percentile rose by 0.04 ms. Ask D how the team checks a running system.

### D, slides 10 to 12

- **13:00–14:35** Show the required Learning failure on [PR #30](https://github.com/74tutututu/StudyHub/pull/30). The review was also pending. Switch to the separate [release manifest](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence/ghcr-release.png). On 27 December D verified three image digests and deployed `0951279`. Five HTTP checks passed.
- **14:35–16:30** Time the [isolated recovery drill](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence.md#isolated-recovery-and-scheduling) from HTTP 503 until version `475f69d` recovered, about 99.9 seconds. In a separate compatibility test, three accounts regained access to a deleted course after a version change. Explain why a rollback target must understand the deletion flag.
- **16:30–18:00** Read the [21 December dashboard](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence/grafana.png). Both services were up at low load. If playing D's later monitoring clip, include its 19 seconds in this slot. Keep the two observation windows separate. Close with Lin and Chen, who share a handout and keep their scores private.

### Questions, slide 13

Use the four examples on request. The [offline tests](README.md) covered nine cases in A's candidate. A separate build with course management included the same nine plus one extra case. C's [36 Review tests](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/review/verification.md) and the live HTTP exercise used separate test setups.

## Rehearsal and fallback

These checks need the team in the room. Record the actual times and evidence when they happen.

- [ ] Run the full English presentation once with a timer. Keep the four speaking slots within 18 minutes.
- [ ] Repeat with the network unavailable. Open the local PDF and play the MP4. Explain which steps the recording demonstrates. Ask each speaker a question.
- [ ] Check the projector, two independent browser sessions, the sample handout, the service health pages and the retrieval mode. Avoid displaying credentials or a reusable invitation.
- [ ] Confirm the running version with D, replace A–D privately, have B review the assembled English report and verify both PDFs and the submission archive against Canvas.

**Why separate browser contexts?** They isolate session storage. A test that reused a login could accidentally prove only the owner's access.

**Can the browser hide an answer that was already sent?** A student could inspect the network response. Review omits the key when it creates the paper, and the test checks the returned fields.

**What happens when an older request finishes later?** The note list assigns each refresh a sequence number. Only the current response can replace the visible rows. Changing course disposes of the previous workspace.
