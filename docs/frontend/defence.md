# StudyHub demonstration and rehearsal

Use [the editable slides](StudyHub.pptx) or [the PDF copy](StudyHub-Slides.pdf). The Chinese [slides with notes](StudyHub-zh-CN.pptx) and [PDF](StudyHub-Slides-zh-CN.pdf) follow the same page numbers. The private submission needs the four names and student IDs in place of A, B, C and D. The [37-second recording](evidence/student.mp4) shows a local Nginx run with the Java services in offline mode. The invitation code is hidden. Open the [rehearsal timer](rehearse.html) locally for the two practice rounds.

## Running order

| Speaker | Time | Slides | Demonstration |
| --- | --- | --- | --- |
| A | 0:00–4:00 | 1–7 | Explain the course knowledge base and AI4SE. Show sharing, citation checks, retries and score recovery. |
| B | 4:00–8:30 | 8–10 | Trace the two APIs, the membership check and the database and queue transaction. |
| C | 8:30–13:00 | 11–13 | Check a live answer against the source, grade the offline example and compare the two k6 runs. |
| D | 13:00–18:00 | 14–18 | Show a blocked merge, a deployment, a recovery drill and monitoring. Close with the ten verified items. |
| Team | 18:00–20:00 | — | Allow for speaker changes and technical delays. Use slide 18 for questions. |

## A's four-minute script

### Slide 1, 0:00–0:15

Think about the night before an exam. You have a stack of PDFs and an AI answer that sounds right. Which page would you trust? We built StudyHub around that question.

### Slide 2, 0:15–1:00

StudyHub gives each course its own AI knowledge base. Students share lecture notes, but each student keeps a private question history, score and retry list. In live mode, WeKnora finds passages from the course. Students can open the source and decide whether the answer fits the lecture.

The idea of separating courses came up during an AI-assisted design discussion. We tested the access rule offline. We searched for “Java” in two courses. Each returned its own handout. After we removed the student from the first course, the second handout was still available.

### Slide 3, 1:00–1:35

AI also helped us build the software. We call that AI4SE. Codex helped me reproduce a case where a student submitted answers but never saw a score. I used a browser test to check the fix.

B checked a rollback after a message went out. C caught a model mixing up two protocols. D compared two ways to estimate response time. In each case, we needed a test or a source before we could trust the result.

### Slide 4, 1:35–2:15

*Use separate logins for Lin and Chen, or play the [37-second recording](evidence/student.mp4) while introducing them. Have the [sample PDF](../../frontend/tests/fixtures/network-notes.pdf) ready.*

I built the Vue workspace. Lin uploads a networking handout once. Chen joins with a course code, sees who shared it and downloads the same file. The status tells Chen when the document is ready to search. Our browser test even compared the downloaded bytes with the original PDF.

### Slide 5, 2:15–2:45

*Enter TCP and open the filename under the answer.*

This is our offline demonstration. It searches the words in the PDF. The source tells us that TCP uses acknowledgements to support reliable delivery. Chen can check the exact wording. Lin can see the same file but cannot see Chen's questions. C will show the separate live model test.

### Slide 6, 2:45–3:15

*Point to the 83% score and the empty retry list.*

Chen got four questions right out of five. The retry contains just the missed question. One correct answer clears the list. Why does the score still say 83 percent? The dashboard keeps both attempts, so Chen now has five correct answers across six questions.

### Slide 7, 3:15–4:00

Here is the missing score I mentioned. The server had saved the answers when the browser lost the response. Showing the latest score could show the wrong exam. We now look up the exact exam ID. We made Playwright drop the reply and verified that Chen could recover the correct result even with a newer grade in the history.

Our nine browser tests ran with both Java services offline. B and C ran separate backend suites. What happens if someone signs in but never joins the course? B will take us through that request.

## Speaker handoffs and questions

### B, slides 8 to 10

- **4:00–5:25** Trace [B's service diagram](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/B-report.md#4-architecture-and-storage) from Nginx to both PostgreSQL databases. Review forwards a token and course ID to Learning. The non-member received HTTP 403 on five protected requests.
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
