# StudyHub demonstration and rehearsal

Use [the editable slides](StudyHub.pptx) or [the PDF copy](StudyHub-Slides.pdf). The Chinese [slides with notes](StudyHub-zh-CN.pptx) and [PDF](StudyHub-Slides-zh-CN.pdf) follow the same page numbers. The private submission needs the four names and student IDs in place of A, B, C and D. The [37-second recording](evidence/student.mp4) shows a local Nginx run with the Java services in offline mode. The invitation code is hidden. Open the [rehearsal timer](rehearse.html) locally for the two practice rounds.

## Running order

| Speaker | Time | Slides | Focus |
| --- | --- | --- | --- |
| A | 0:00–4:00 | 1–7 | Product, Vue workspace, shared files, Q&A, exams and progress |
| B | 4:00–8:30 | 8–10 | Service boundaries, OpenAPI, JWT, course permissions and asynchronous indexing |
| C | 8:30–13:00 | 11–13 | WeKnora, citations, grading, retries and statistics |
| D | 13:00–18:00 | 14–18 | GitHub Actions, GHCR, Compose, Nginx, recovery and monitoring |
| Team | 18:00–20:00 | — | Speaker changes and questions |

## A's four-minute script

### Slide 1, 0:00–0:15

Sharing lecture notes is easy. Finding the right passage and checking that you understand it takes more work. That’s where StudyHub helps.

### Slide 2, 0:15–0:50

One use of AI in software engineering is helping people make sense of technical documents. That’s the part of AI4SE we chose to explore. In a course, everyone reads the same notes, but each person gets stuck in a different place. We wanted students to be able to ask a question, check the answer against the lecture and then try a few questions on that topic.

### Slide 3, 0:50–1:30

Here’s how that works in StudyHub. WeKnora retrieves passages from the current course. The model selects evidence that students can compare with the original PDF. It also identifies terms for a five-question quiz. After grading, the model uses missed questions to suggest what to review. The course library belongs to the group. Questions, scores and retries stay private. That distinction carries through to the frontend.

### Slide 4, 1:30–2:10

My part covers the Vue pages and the requests they send to both services. App manages sign-in and course selection. Once a student chooses a course, Workspace passes its ID to the four components below. StudyProgress provides two views, so four components give us five tabs.

The tabs share the same navigation, buttons and status messages. The exam stays open when students switch to their notes. Changing courses opens a fresh workspace, so we ask for confirmation if a paper is still in progress.

### Slide 5, 2:10–2:45

After registration and sign-in, the course list stays on the left. A student can create a course or join one with an invitation code. The course owner sees the code and manages the member list. In the centre, each file shows its author and status. The list refreshes during indexing, so everyone can see when a new handout is ready for questions.

### Slide 6, 2:45–3:20

I used one Citation component in chat, exam feedback and the mistake list. Clicking a filename opens the relevant passage without taking students away from the answer. They can download the original document for more context. On the exam page, students pick a topic and answer five questions. The page waits for the grade before showing the answer key and explanations.

### Slide 7, 3:20–4:00

The mistake list and the statistics page read the same record. One shows what still needs practice. The other keeps every attempt. Here the first paper was four out of five and the retry was one out of one. That gives five out of six overall. If the browser misses the grading response, it looks up that paper by ID before offering a retry. B will explain how the services decide who can open the course.

## Speaker handoffs and questions

The [seven bilingual questions](rehearse.html#questions) are for the discussion after the talk.

## B · Learning Service

### Slide 8, 4:00–5:25

I led the service design and built Learning. The diagram follows a request from the Vue app through Nginx. Requests under /api/ go to Learning for accounts, courses and files. Requests under /review/ go to Review for private study records. Each service owns its own PostgreSQL database.

Review needs to know whether the student still belongs to a course. It sends the original token and course ID to Learning, which checks the current roster. This gives us one place to remove access. OpenAPI describes the Learning endpoints, and Swagger UI lets a developer inspect the request and response fields before connecting a page.

### Slide 9, 5:25–6:40

Registration stores a BCrypt hash of the password. When a student signs in, Learning issues a signed JWT. The token carries the user ID, while the members table links that ID to a course. The two columns together identify a single membership. Each note also has a course and an author.

The course owner can invite and remove members. The owner can also transfer the course to another member, which changes the invitation code. A soft deletion closes the course and disables the code while keeping the records. Checking the current roster on each request lets these changes take effect before the token expires.

### Slide 10, 6:40–8:30

An upload has two effects. Learning saves the file bytes and author in PostgreSQL. It also sends the new note ID to an ActiveMQ queue through JMS. The message carries just the ID, so the worker can read the file from the same row later.

If only the file reached the database, it could wait forever for indexing. If only the message arrived, the worker would look for a missing file. Atomikos uses JTA to commit the two writes together. Document parsing runs after that transaction, so a slow parser does not hold the upload open.

The note starts as pending. Students can download it while the worker prepares it for search. Once ready, it can supply passages to Review. The worker schedules a retry after a processing error and marks repeated failures. C will follow the note from indexing to an answer.

## C · AI and Review Service

### Slide 11, 8:30–10:00

I built the WeKnora adapter in Learning and the Review Service. When a note is indexed, the adapter keeps the connection between the local note and the remote document. Each course has its own knowledge base. Review passes the question and student token to Learning, which checks membership before retrieving passages.

Learning checks the document ID against the ready notes for this course. The adapter also skips chunks marked as summaries and drops duplicates. The model chooses lines from the remaining text. Review checks that selection and takes the quote from the source itself. Students can follow the citation back to the PDF. If there is no source, the app suggests a different keyword or another upload.

### Slide 12, 10:00–11:30

For an exam, Review asks Learning for passages related to the chosen topic. The model proposes important terms that occur in the text. Review builds questions around those terms and keeps the source sentence with the answer. Each question has four choices. When there is too little material for five questions, the service asks for more notes.

The browser only needs the paper ID, the questions and the choices. On submission the service checks the course, student and exam, then compares each selection with the stored answer. A version field prevents two requests from overwriting one another. The graded paper includes the explanation and the passage behind each question.

### Slide 13, 11:30–13:00

The mistake list and the overall score answer different needs. For practice, Review reads the most recent attempts first. It identifies a question by its note ID, wording and correct answer text. That still works if the choices move. Once the latest answer is correct, the question leaves the retry list.

Statistics keeps all attempts. The advice feature can use up to five remaining mistakes to suggest where to focus. I also led backend testing and performance analysis. For the statistics page I narrowed the database query to the four fields we need for submitted papers. D will now explain how the team delivers and runs the services.

## D · DevOps

### Slide 14, 13:00–14:05

I handle delivery and operations. GitHub Actions separates the frontend, Learning and Review jobs, so each team member can see which module needs attention before a merge. The main branch also requires a reviewer’s approval.

Once the change reaches main, the release workflow builds three images and publishes them to GitHub Container Registry. Each line in this manifest identifies a specific image by its digest. Keeping those three entries together tells the deployment host exactly which versions belong to the same release.

### Slide 15, 14:05–15:15

The team’s staging environment runs on a Windows workstation with Docker Desktop and Ubuntu in WSL. Docker Compose describes the services, their networks and persistent storage. The web container serves the Vue application through Nginx. The browser uses that same address for both APIs.

The path chooses the destination. Learning receives course and note requests. Review receives chat and exam requests. Each connects to its own database. With the monitoring profile enabled we have seven containers and five volumes. The volumes keep both databases, the message broker and monitoring data across application updates.

### Slide 16, 15:15–16:30

The host reads a release from WSL. Preview is the default. It shows what would change and checks the current images and resources without switching services. Applying the release requires a separate action. Only the three application containers change. The controller records what it did in a local journal.

The controller checks the home page and both services. If the new version stays unhealthy, it can restore the previous application images. The databases stay in place. An older build that ignores a course deletion flag could reopen archived files, so the rollback target needs to understand the current data format.

### Slide 17, 16:30–17:30

Prometheus collects metrics from Learning and Review separately. Grafana brings them onto one dashboard. The first panels show whether each service is reporting and how long it has been running. The next panels show request volume and separate client errors from server errors.

The response time panels show both the mean and the 95th percentile. The average describes most of the traffic, while P95 helps us notice slower requests. Comparing the two services helps us decide where to look first when the site slows down.

### Slide 18, 17:30–18:00

These ten items support one study workflow. The frontend brings the course together. Learning controls access to shared material. Review uses it for answers and practice. Our release and monitoring tools keep the services running. Together, students can share notes while keeping their questions, mistakes and results private. Thank you.

## Presentation materials

[Course workspace](evidence/shared.png) · [Quoted answer](evidence/citation.png) · [Exam](evidence/quiz.png) · [Results](evidence/stats.png) · [B’s original diagram](https://github.com/74tutututu/StudyHub/blob/ea7ff0d/docs/B-report.md#figure-1--service-boundaries)
