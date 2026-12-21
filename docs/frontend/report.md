# StudyHub frontend and user guide

CST3492 Assignment B · Member A · 21 December 2026

## Course access and shared notes

Lin creates a course and uploads a PDF. Chen can use the same source after joining. Each student has a separate question history and exam record.

![The member view shows the uploader and a download control. Only the owner sees the invitation code.](evidence/shared.png)

### Create the course

Open StudyHub and register a username with 2 to 32 characters and a password of at least eight characters. Choose the plus button in the course list, enter a title and confirm. Copy the invitation code from the course header.

### Share the handout

Use the upload button on the first tab. Select a PDF, Markdown or text file up to 10 MB. Wait for the green status. In a second browser profile, register another student, choose the group icon and enter the code. Compare the downloaded file with the original.

### Implementation

Learning accepts the file before its worker finishes indexing. The Vue component checks queued and pending notes every four seconds. A newer request supersedes an older response, and switching courses cancels the previous timer.

## Checking a cited answer

The second tab searches the current course. Students can verify an answer against a specific passage and download the original file without leaving the question history.

![The expanded citation shows the sentence about TCP acknowledgements from network-notes.pdf.](evidence/citation.png)

### Ask and inspect

Enter TCP and press the send button. Open the numbered filename under the answer. Compare the quoted passage with the first line of the handout, then use the download button if you need more context.

### When a source is missing

Try a term absent from the document. The application reports that there is no source to check. It flags an out-of-range citation number. If a request times out, the question stays in the input so the student can edit it or retry.

### Service boundary

Review forwards the bearer token to Learning, which checks membership before searching the course. In this run, keyword matching returned the original sentence. The online model and WeKnora still need a separate test.

## Taking a five-question exam

On the third tab, enter a topic and generate a paper. In offline mode, the service removes words from the course text and offers four choices for each blank.

![The first questions appear at the top of the paper. Scroll to reach the remaining choices and submit button.](evidence/quiz.png)

### Answer and submit

Select one option per question. The progress indicator counts completed items. Switching to notes and back preserves choices within the course. Finish before switching courses or reloading the page, which discards the draft.

### What the server sees

Review returns a paper ID and five public questions. Each contains only a prompt and four options. The browser sends an ordered array of option indices, starting at zero. Review grades the saved paper and returns a count of correct answers.

### Why the handout matters

The first sample contained a footer. The offline generator could turn its wording into a question. We removed administrative text so the demonstration draws on five networking statements.

## Correcting a missed answer

The score counts correct answers on the current paper. Expanding a question shows the selected option, the correct option and the supporting note.

![The first submission scored four out of five. The incorrect item opens automatically.](evidence/grade.png)

### Practise the missed item

Open the fourth tab and select the retry action. It requests up to five missed items. In the recorded run, only one question remained. Choose the correct answer and submit the shorter paper.

### Check the retry list

Return to the fourth tab. The corrected item should disappear. The service uses the latest attempt for each combination of source note and question text. It keeps earlier submissions in the history.

### Empty states

A new student has no missed questions. An empty course cannot supply an exam. If the service cannot find enough terms, upload searchable text and try again.

## Reading the results

The fifth tab separates cumulative accuracy from the number of questions that still need practice. Open a dated record to review its answers.

![Four correct answers plus one correct retry give five correct attempts out of six, or 83% after rounding.](evidence/stats.png)

### Browser verification

Playwright used three isolated Chrome sessions with the real Learning and Review services, PostgreSQL and ActiveMQ. The workflow passed three consecutive runs. The download matched the original bytes. The non-member received HTTP 403 on five protected requests.

### Failure tests

Five preview tests covered a narrow viewport, course switching, a timeout, an invalid citation, a failed file, an empty course, an exposed answer key and retry behaviour. The separate Node test checked membership and file sharing in the mock server.

### Scope and reproducibility

The test revision is b4a1d96. See frontend/README.md for commands and docs/frontend/evidence for the recording. This is the frontend chapter for the team report. It covers local offline services. Deployment and live AI evaluation remain open.
