# StudyHub demonstration and rehearsal

Use [the editable slides](StudyHub.pptx) or [the PDF copy](StudyHub-Slides.pdf). The Chinese [slides with notes](StudyHub-zh-CN.pptx) and [PDF](StudyHub-Slides-zh-CN.pdf) follow the same page numbers. The private submission needs the four names and student IDs in place of A, B, C and D. The [37-second recording](evidence/student.mp4) shows a local Nginx run with the Java services in offline mode. The invitation code is hidden. Open the [rehearsal timer](rehearse.html) locally for the two practice rounds.

## Running order

Present in English. The talk and demonstrations take 18 minutes 40 seconds on the planned schedule. Keep 80 seconds for transitions and delays. Finish within 20 minutes, then invite questions. Narrate the clips while they play. The course settings screen is a Vue preview. The student recording uses local keyword search. The WeKnora and model flow on slides 12–14 describes the integrated design.

| Speaker | Time | Slides | Focus |
| --- | --- | --- | --- |
| A | 0:00–4:40 | 1–8 | Product, Vue, course management, citations, practice and results |
| B | 4:40–8:25 | 9–11 | Services, OpenAPI, JWT, PostgreSQL, JMS and JTA |
| C | 8:25–12:10 | 12–14 | WeKnora, citations, grading, mistakes, statistics and advice |
| D | 12:10–16:00 | 15–18 | Delivery, routing, rollback and monitoring |
| D for the team | 16:00–18:40 | 19–21 | AI oversight, collaboration, fixes and ten engineering highlights |

## A's English script

### Slide 1, 0:00–0:15

Sharing lecture notes is easy. Finding the right passage and checking that you understand it takes more work. That’s where StudyHub helps.

### Slide 2, 0:15–0:50

One use of AI in software engineering is helping people make sense of technical documents. That’s the part of AI4SE we chose to explore. In a course, everyone reads the same notes, but each person gets stuck in a different place. We wanted students to be able to ask a question, check the answer against the lecture and then try a few questions on that topic.

### Slide 3, 0:50–1:30

*Stage cue. Trace the same passage from an answer to a quiz. Point out which data is private.*

Here’s how that works in StudyHub. WeKnora retrieves passages from the current course. The model selects evidence that students can compare with the original PDF. It also identifies terms for a five-question quiz. After grading, the model uses missed questions to suggest what to review. The course library belongs to the group. Questions, scores and retries stay private. That distinction carries through to the frontend.

### Slide 4, 1:30–2:05

App handles sign-in and course selection. Workspace passes the course ID to four Vue components. StudyProgress covers both mistakes and statistics, so students see five tabs.

All five share navigation and status messages. Students can check their notes without losing exam answers. Switching courses starts a new workspace, so we ask first if an exam is open.

### Slide 5, 2:05–2:40

*Stage cue. Show [sign-in](evidence/login.png), [joining](evidence/join.png), [members](evidence/members.png), [upload](evidence/upload.png) and the [file list](evidence/shared.png).*

After registration and sign-in, the course list stays on the left. A student can create a course or join one with an invitation code. The owner can copy the code, manage members and remove access. In the centre, each file shows its author and status. Members can like, save or download a file. The status changes as the file becomes searchable.

### Slide 6, 2:40–3:15

*Stage cue. Point to the three actions in the [owner preview](evidence/course-owner.png). Leave the course unchanged.*

This is the course owner’s menu in the Vue preview. The owner can rename the course, transfer it to a member or archive it. A transfer replaces the invitation code. The previous owner stays in the course and loses the management controls. Deletion closes the course for everyone but keeps the underlying records.

### Slide 7, 3:15–3:55

*Stage cue. Play the [student recording](evidence/student.mp4) with English narration. Pause on the citation if needed.*

I used one Citation component in chat, exam feedback and the mistake list. Clicking a filename opens the relevant passage without taking students away from the answer. They can download the original document for more context. On the exam page, students pick a topic and answer five questions. The page waits for the grade before showing the answer key and explanations.

### Slide 8, 3:55–4:40

*Stage cue. Point to the [final score](evidence/stats.png). Compare the empty retry list with the retained history.*

The mistake list and the statistics page read the same record. One shows what still needs practice. The other keeps every attempt. Here the first paper was four out of five and the retry was one out of one. That gives five out of six overall. If the browser misses the grading response, it looks up that paper by ID before offering a retry. B will explain how the services decide who can open the course.

## Speaker handoffs and questions

A hands over to B after the result screen. B passes the indexed note to C. C hands off to D after showing the study record. D closes for the team. Open the [discussion prompts](rehearse.html#questions) after the timed presentation.

## B · Learning Service

### Slide 9, 4:40–5:50

*Stage cue. Follow each route on [B’s original diagram](https://github.com/74tutututu/StudyHub/blob/ea7ff0d/docs/B-report.md#figure-1--service-boundaries).*

I led the service design and built Learning. The diagram follows a request from the Vue app through Nginx. Requests under /api/ go to Learning for accounts, courses and files. Requests under /review/ go to Review for private study records. Each service owns its own PostgreSQL database.

Review needs to know whether the student still belongs to a course. It sends the original token and course ID to Learning, which checks the current roster. This gives us one place to remove access. OpenAPI describes the Learning endpoints, and Swagger UI lets a developer inspect the request and response fields before connecting a page.

### Slide 10, 5:50–7:00

*Stage cue. Trace one user through the members table to the notes.*

Registration stores a BCrypt hash of the password. When a student signs in, Learning issues a signed JWT. The token carries the user ID, while the members table links that ID to a course. The two columns together identify a single membership. Each note also has a course and an author.

The course owner can invite and remove members. The owner can also transfer the course to another member, which changes the invitation code. A soft deletion closes the course and disables the code while keeping the records. Checking the current roster on each request lets these changes take effect before the token expires.

### Slide 11, 7:00–8:25

*Stage cue. Point to the database and the queue. Show what happens to both writes if the transaction fails.*

An upload has two effects. Learning saves the file bytes and author in PostgreSQL. It also sends the new note ID to an ActiveMQ queue through JMS. The message carries just the ID, so the worker can read the file from the same row later.

If only the file reached the database, it could wait forever for indexing. If only the message arrived, the worker would look for a missing file. Atomikos uses JTA to commit the two writes together. Document parsing runs after that transaction, so a slow parser does not hold the upload open.

A note is queued first, then moves into processing. Students can download it while the worker prepares it for search. Once ready, it can supply passages to Review. The worker schedules a retry after a processing error and marks repeated failures. C will follow the note from indexing to an answer.

## C · AI and Review Service

### Slide 12, 8:25–9:45

*Stage cue. Open the [citation](evidence/citation.png) and compare it with the [PDF](../../frontend/tests/fixtures/network-notes.pdf).*

I built the WeKnora adapter in Learning and the Review Service. When a note is indexed, the adapter keeps the connection between the local note and the remote document. Each course has its own knowledge base. Review passes the question and student token to Learning, which checks membership before retrieving passages.

Learning checks the document ID against the ready notes for this course. The adapter also skips chunks marked as summaries and drops duplicates. The model chooses lines from the remaining text. Review checks that selection and takes the quote from the source itself. Students can follow the citation back to the PDF. If there is no source, the app suggests a different keyword or another upload.

### Slide 13, 9:45–11:00

*Stage cue. Compare the [quiz](evidence/quiz.png) with the [graded paper](evidence/grade.png).*

For an exam, Review asks Learning for passages related to the chosen topic. The model proposes important terms that occur in the text. Review builds questions around those terms and keeps the source sentence with the answer. Each question has four choices. When there is too little material for five questions, the service asks for more notes.

The browser only needs the paper ID, the questions and the choices. On submission the service checks the course, student and exam, then compares each selection with the stored answer. A version field prevents two requests from overwriting one another. The graded paper includes the explanation and the passage behind each question.

### Slide 14, 11:00–12:10

*Stage cue. Show [advice](evidence/advice.png), a [retry](evidence/retry.png) and [statistics](evidence/stats.png).*

The mistake list and the overall score answer different needs. For practice, Review reads the most recent attempts first. It identifies a question by its note ID, wording and correct answer text. That still works if the choices move. Once the latest answer is correct, the question leaves the retry list.

The statistics include every attempt. The advice feature can use up to five remaining mistakes to suggest where to focus. I also led backend testing and performance analysis. For the statistics page I narrowed the database query to the four fields we need for submitted papers. D will now explain how the team delivers and runs the services.

## D · DevOps

### Slide 15, 12:10–13:05

*Stage cue. Point out the three image digests in the release manifest.*

I handle delivery and operations. GitHub Actions separates the frontend, Learning and Review jobs, so each team member can see which module needs attention before a merge. The main branch also requires a reviewer’s approval.

Once the change reaches main, the release workflow builds three images and publishes them to GitHub Container Registry. Here, release 0951279 has a separate digest for web, Learning and Review. Keeping those three entries together tells the deployment host exactly which versions belong to the same release.

### Slide 16, 13:05–13:55

*Stage cue. Follow /api/ and /review/ to the two databases.*

The team’s staging environment runs on a Windows workstation with Docker Desktop and Ubuntu in WSL. Docker Compose describes the services, their networks and persistent storage. The web container serves the Vue application through Nginx. The browser uses that same address for both APIs.

The path chooses the destination. Learning receives course and note requests. Review receives chat and exam requests. Each connects to its own database. With the monitoring profile enabled we have seven containers and five volumes. The volumes keep both databases, the message broker and monitoring data across application updates.

### Slide 17, 13:55–15:00

*Stage cue. Show which containers change and which data survives a rollback.*

The host reads a release from WSL. Preview is the default. It shows what would change and checks the current images and resources without switching services. Applying the release requires a separate action. Only the three application containers change. The controller records what it did in a local journal.

The controller checks the home page and both services. If the new version stays unhealthy, it can restore the previous application images. The databases stay in place. An older build that ignores a course deletion flag could reopen archived files, so the rollback target needs to understand the current data format.

### Slide 18, 15:00–16:00

*Stage cue. Show the two green status panels. Narrate the 19-second monitoring clip from the private pack during this slot.*

Prometheus collects metrics from Learning and Review separately. Grafana brings them onto one dashboard. The two green panels show both services are reporting. The uptime graph shows how long each has run. The next panels show request volume and separate client errors from server errors.

The response time panels show both the mean and the 95th percentile. The mean summarises all requests. P95 helps us notice slower requests. Comparing the two services helps us decide where to look first when the site slows down.

## Team closing

### Slide 19, 16:00–17:05

*Stage cue. Use the UDP header correction to show why the team read the original lecture.*

We gave AI specific tasks, then checked its work against something independent. A asked it to reproduce a lost submission reply and made sure a newer grade could not hide the right result. B checked an upload against two independent records, the database row and the queue message.

C caught a factual error by reading page nine of the lecture. A citation alone did not make the answer correct. We changed the model’s role to selecting lines. For monitoring, D asked for a comparison of two latency formulas using the same input before choosing how the dashboard should handle quiet periods.

### Slide 20, 17:05–18:05

*Stage cue. Use [#29](https://github.com/74tutututu/StudyHub/pull/29), [#11](https://github.com/74tutututu/StudyHub/pull/11) and [#31](https://github.com/74tutututu/StudyHub/pull/31) to identify who raised each problem and who fixed it.*

We divided work through GitHub issues. The person building a feature opened a pull request, and the teammate using that interface could flag a problem before it reached the group. C told A that quiz generation needed five source sentences. A updated the shared file without changing the name used by the browser.

A also noticed two cases where the application was still acting on old information. After a course was archived, a worker could still upload a file. After a transfer, a second window could keep showing owner controls. B fixed the checks, A reviewed both changes, and C merged the frontend change after approval.

### Slide 21, 18:05–18:40

*Stage cue. Use the slide numbers to connect the ten items to the demonstrations. Stop the timer before Q&A.*

These ten items support one study workflow. The frontend brings the course together. Learning controls access to shared material. Review uses it for answers and practice. Our release and monitoring tools keep the services running. Students share the course notes and keep their questions, mistakes and results private. Thank you.

## Presentation materials

[Course workspace](evidence/shared.png) · [Quoted answer](evidence/citation.png) · [Exam](evidence/quiz.png) · [Results](evidence/stats.png) · [B’s original diagram](https://github.com/74tutututu/StudyHub/blob/ea7ff0d/docs/B-report.md#figure-1--service-boundaries)
