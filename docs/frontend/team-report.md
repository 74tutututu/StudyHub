# StudyHub project report

CST3492 Assignment B · A, B, C and D · 26 December 2026

## StudyHub

Shared course notes and individual exam practice

### The question

Can classmates share a single handout while keeping their questions and results private? StudyHub gives each course a shared library and each student a separate record of practice. A citation links the answer back to the passage that supports it.

### The demonstration

Lin uploads a networking PDF. Chen joins with a code, downloads an identical copy and checks an answer about TCP. Chen answers four of five questions correctly and fixes the remaining error on retry. A third account outside the course receives HTTP 403 on five protected requests.

### Team responsibilities

A developed the Vue interface and browser tests. B implemented Learning, course access and indexing. C developed retrieval and Review, including grading and performance tests. D maintained continuous integration, release publication and monitoring.

### Evidence and scope

The browser demonstration used an isolated database and local Java services in offline mode. C separately tested live retrieval with WeKnora and Ollama over HTTP. The team still needs to verify the live browser flow on the target host.

### Reading guide

Pages 2 to 6 show the student workflow. Pages 7 to 10 explain storage, retrieval, deployment and the engineering evidence behind the demonstration.

## Sharing a course handout

Lin creates a networking course. Chen joins from a separate browser profile and downloads the same PDF. Both students can use the file, but only the owner sees the invitation code.

![Chen sees the uploader and the file controls. The green label means the handout is searchable.](evidence/shared.png)

### Create the course

Register with a 2 to 32 character username and a password of at least eight characters and at most 72 UTF-8 bytes. Select the plus button in the course list. Enter a title, confirm and copy the invitation code from the course header.

### Upload and join

On the first tab, select a PDF, Markdown or text file up to 10 MB. A queued file can take time to become searchable. In a second profile, register another student, choose the group icon and enter the code. Open the shared course and use the download icon to check the file.

### Control access

Open the member list to see how many searchable notes each person contributed. The owner can remove another member. Students can leave voluntarily. The next access check removes cached course content from a former member’s page.

## Checking a cited answer

A source lets a student check an answer against the handout. This example uses local keyword search. The browser also supports live retrieval when the services have a model and knowledge base.

![Chen opens the citation and checks the line about acknowledgements in network-notes.pdf.](evidence/citation.png)

### Ask a question

Select the second tab, enter TCP and submit. Expand the filename under the answer. Compare the sentence about reliable delivery with the first line of the PDF. Use the download button below the passage to inspect the original.

### Check for missing evidence

Try a term absent from the document. The page says when there is no source to check. It flags a reference number that does not point to a passage. If a request times out, the question stays in the input so the student can retry.

### Keep histories separate

Return to Lin’s browser and open the same tab. Chen’s question does not appear there. The server looks up the current student and course together when it reads the conversation history.

## Taking a five-question exam

The student chooses a topic and answers five multiple-choice questions. The server stores the key. Students see the correct options and explanations after submitting their choices.

![The first part of the paper shows four choices for each question. Scroll to reach the remaining items.](evidence/quiz.png)

### Generate a paper

Open the third tab and enter TCP. Select the generation button. The offline service needs at least five distinct keywords. If the course has too little material, upload a more detailed handout and wait for indexing.

### Complete every question

Select one option in each group. The counter tracks how many questions have answers. The submit button becomes available after the fifth selection. The browser rejects papers with a missing ID, a malformed option list or a visible answer key.

### Protect the draft

Switching between tabs in one course preserves the answers. Leaving the course view during an exam triggers a confirmation. Refreshing or closing the browser can still discard an unfinished paper.

## Reviewing a missed answer

Chen chose “support” where the handout says “resources”. The first result is four correct answers out of five. The missed question becomes a focused retry.

![The advice in this run identifies the original PDF and the term to review.](evidence/advice.png)

### Inspect the explanation

Expand the missed item after grading. Compare the selected option with the answer and read the cited sentence. The first submission stays in the history even after a successful retry.

### Request advice

Open the fourth tab and request a suggestion. Offline mode points to a document and a topic. If advice generation fails, the student can retry the request or start practising immediately.

### Practise again

Start a retry and answer the remaining item with “resources”. The retry uses up to five outstanding questions. After Chen answers correctly, the list is empty. With an unfinished paper, the student must finish that paper before starting another one.

## Reading the results

Chen has no questions left to retry. The dashboard still shows 83% because it counts all six answers across two submissions, including the original mistake.

![The history contains one five-question paper and a one-question retry. Chen answered five of six correctly.](evidence/stats.png)

### Check the calculation

Open the fifth tab. Expand each dated result to compare the stored answers. Four correct answers on the first paper plus one on the retry give 5 divided by 6, or 83% after rounding. A student with no submissions sees an empty state.

### Recover a missing response

If the browser loses the grading response, it searches the current student’s history for that paper ID. A newer result cannot replace the missing grade. If the lookup has no match, the page keeps the answers and shows an error.

### Check the updated view

Opening statistics during submission can display the previous totals briefly. When the server returns the grade, the open view refreshes. The wrong-answer list reflects the latest attempt on each question.

## Architecture and storage

One shared library, two independent data stores

### A. Browser and proxy

The Vue application sends requests to the same origin. Nginx serves the compiled files, routes /api/ to Learning and routes /review/ to Review. The browser keeps the signed-in session in session storage. A valid token identifies a user, but the server checks course membership independently.

### B. Learning and PostgreSQL

Learning stores users, courses, memberships, notes and reactions. The note row holds the original bytes, owner, processing state and optional remote document ID. A unique course and filename pair prevents duplicate uploads. Reactions use a note, student and reaction type so repeating a like cannot add another vote.

### B. One transaction for an upload

Atomikos coordinates PostgreSQL and ActiveMQ. The transaction writes the note and sends its ID to the index.notes queue. In B’s control test, one committed row produced one message. A forced exception after sending kept the original row count at one. No additional message arrived during the one-second observation window.

### B. Indexing after commit

A worker reads the ID and starts parsing. The UI polls queued and pending notes every four seconds. B observed recovery after two transient failures and a failed state after three failed attempts. Live parsing has a separate deadline. A failed note can be removed by its author or the course owner.

### C. Review and access checks

Review stores chat history, papers and submissions in its own PostgreSQL database. It forwards the student’s token to Learning to check membership or obtain course sources. This keeps Review independent of the Learning database schema.

## Retrieval, grading and measurement

Two modes share the same browser workflow

### Offline demonstration

Learning extracts PDF text with PDFBox and matches words in the course notes. Review builds fill-in-the-blank questions from those passages and shuffles the options. A checks the public paper against the handout rather than relying on a fixed answer letter.

### Live retrieval

C’s independent HTTP test used a transport-layer PDF with WeKnora and Ollama. Learning restricted results to ready notes in the requested course. The model selected source lines. Review checked the references and validated that the correct term restored the source sentence. An empty course returned no invented sources and rejected generation with HTTP 422.

### Concurrent submissions

C submitted two different answer lists to the same paper at once. One request received HTTP 200, the other received 409, and the database held one result. A separate browser test verified that recovery selects the correct paper even when a newer result exists.

### One local k6 comparison

C changed the statistics query to select four fields for submitted exams. In a local comparison, throughput rose from 1,656.77 to 1,733.40 requests per second, a 4.6% increase. The 95th percentile rose from 2.98 to 3.02 ms. Both runs recorded zero failed HTTP requests. The higher throughput did not reduce tail latency.

### Limits of the evidence

The local load test describes one workload. The HTTP test supports claims about retrieval and grading. Only a separate browser test against the configured team site can establish the full live experience.

## Deployment and release checks

A published image and a running service answer different questions

### Prepare an isolated environment

Use JDK 17 or 21, Maven 3.9, Node 22 and Docker Compose v2. From a clean checkout, run sh init.sh to create private local settings. In frontend, run npm ci, npm run lint and npm run build. Run Maven verify for each service. From the root run docker compose up -d --build. The default web address is http://localhost:8096.

### Configure the mode

Start with MODE=offline. For live use, configure WEKNORA_URL without /api/v1, WEKNORA_KEY, EMBEDDING_ID and SUMMARY_ID. Set LLM_URL including /v1, LLM_KEY and LLM_MODEL, then select MODE=live. Keep private settings outside source control.

### D. Release identity

The pull request workflow checks the frontend and both Java services. A push to main publishes three images to GHCR. The release workflow verifies the image digests before writing a manifest. Run 51927383529 succeeded for main commit 49e9fd9. That run identifies a main build, separate from this combined candidate.

### D. Health and monitoring

Nginx forwards /health/learning and /health/review to the services. The optional monitor profile uses Prometheus to collect metrics every ten seconds and Grafana to display them on port 13000. The local test used the proxy routes with loopback addresses. Both services reported UP.

### Host acceptance

On the approved test host, compare running image digests with the release manifest. Verify both health paths, then use two student accounts to repeat the PDF workflow. Record the live mode and the exact source passage before making a deployment claim.

## Verification and AI-assisted work

What the tests establish and where to find the evidence

### A. Browser checks

Three mock API checks, nine simulated browser scenarios and nine browser tests against the Java services passed. The latter used a production Vue build through local Nginx. A separate recording run captured the same student workflow. No cloud model was involved in that recording.

### Review and correction

AI assistance helped compare the controllers with the UI and draft regression cases. A reproduced a cached answer after course removal and a lost grading response after the database commit. The fixes clear inaccessible views and recover results by exam ID. A rejected a fixed answer letter because the service shuffles choices.

### Five development stages

The evidence includes the team requirements at a107f00, A’s design at ea1d86e, the cited chat implementation at ce23e7b, browser testing at b4a1d96 and the first recording at 9971c9b. The later recording at 770c440 adds member and advice screens. The source archive includes the five original changes and the AI decision records.

### Reproduction sources

The candidate uses B’s Learning work at 33d1279, C’s retrieval and Review work at 25b5935 and the A browser test at 544e69f. See docs/evidence/B09-results.md for the rollback experiment, docs/review/day24.md and day26.md for C’s tests, and docs/monitoring.md for D’s configuration.

### Outstanding confirmation

The target host, real-time team rehearsal and submission identities need confirmation from the four members. The local case studies establish the behavior of the tested revisions only.
