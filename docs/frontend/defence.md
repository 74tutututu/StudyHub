# StudyHub demonstration and rehearsal

Use [the editable slides](StudyHub.pptx) or [the PDF copy](StudyHub-Slides.pdf). The private submission needs the four names and student IDs in place of A, B, C and D. The [37-second recording](evidence/student.mp4) shows a local Nginx run with the Java services in offline mode. The invitation code is hidden. Open the [rehearsal timer](rehearse.html) locally for the two practice rounds.

## Running order

| Speaker | Time | Slides | Demonstration |
| --- | --- | --- | --- |
| A | 0:00–4:00 | 1–4 | Join a course and inspect a citation. Explain the retry result. |
| B | 4:00–8:30 | 5–6 | Check membership, show the worker and explain the database and queue transaction. |
| C | 8:30–13:00 | 7–9 | Inspect the public paper, server grading and the local k6 comparison. Label the retrieval mode. |
| D | 13:00–18:00 | 10–11 | Show the three PR checks, published manifest and local health checks. Identify any separate deployment evidence. |
| Team | 18:00–20:00 | — | Reserve for speaker changes and technical delays. |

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

One issue we found was that the offline generator could choose a word from a page footer. We revised the sample so every line contains course material. A third account also tried to access the course without joining. B will show where the services enforce that boundary.

## Speaker handoffs and questions

**B, slides 5 and 6.** Spend 90 seconds on the signed-in student who received HTTP 403. Spend two minutes on the note transaction and one minute on worker recovery. Open [B's rollback evidence](https://github.com/74tutututu/StudyHub/blob/33d1279/docs/evidence/B09-results.md) and compare the two rows with the same ID. The control produced one message. The forced rollback left one row and produced no message in the next second. Pass to C with “Now that a passage is ready, how do we turn it into a question we can check?”

**C, slides 7 to 9.** Use 90 seconds for source selection, 90 seconds for grading and retries, and 90 seconds for the [k6 comparison](https://github.com/74tutututu/StudyHub/blob/25b5935/docs/review/day26.md). Explain that C tested the live services over HTTP separately from A's offline recording. Ask “Did every request get faster?” Throughput rose by 4.6% in this sample, but the 95th percentile rose by 0.04 ms. Then ask D how to track this on a running system.

**D, slides 10 and 11.** Spend 90 seconds on [the checks](https://github.com/74tutututu/StudyHub/pull/20/checks) and two minutes on [the published manifest](https://github.com/74tutututu/StudyHub/actions/runs/51927383529). Use the final 90 seconds for health checks and monitoring. Explain why a successful publish does not establish the version on a host. If the dashboard is unavailable, describe the configured ten-second scrape interval and return to the recorded student workflow. Only claim a deployment or rollback with the corresponding host logs.

## Rehearsal and fallback

These checks need the team in the room. Record the actual times and evidence when they happen.

- [ ] Run the full English presentation once with a timer. Keep the four speaking slots within 18 minutes.
- [ ] Repeat with the network unavailable. Open the local PDF and play the MP4. Explain which steps the recording demonstrates. Ask each speaker a question.
- [ ] Check the projector, two independent browser sessions, the sample handout, the service health pages and the retrieval mode. Avoid displaying credentials or a reusable invitation.
- [ ] Confirm the running version with D, replace A–D privately, have B review the assembled English report and verify both PDFs and the submission archive against Canvas.

**Why separate browser contexts?** They isolate session storage. A test that reused a login could accidentally prove only the owner's access.

**Can the browser hide an answer that was already sent?** A student could inspect the network response. Review omits the key when it creates the paper, and the test checks the returned fields.

**What happens when an older request finishes later?** The note list assigns each refresh a sequence number. Only the current response can replace the visible rows. Changing course disposes of the previous workspace.
