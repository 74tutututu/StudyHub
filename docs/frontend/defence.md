# StudyHub demonstration and rehearsal

Use [the editable slides](StudyHub.pptx) or [the PDF copy](StudyHub-Slides.pdf). The Chinese [slides with notes](StudyHub-zh-CN.pptx) and [PDF](StudyHub-Slides-zh-CN.pdf) follow the same page numbers. The private submission needs the four names and student IDs in place of A, B, C and D. Open the [rehearsal timer](rehearse.html) locally for the two practice rounds.

## Running order

The English talk runs for 15 minutes, including the monitoring clip on slide 18. Play it after the explanation. Keep the timer running. The remaining five minutes of the 20-minute limit are available for transitions or delays. Q&A follows the presentation.

The course settings screen is a Vue preview. The Q&A screenshot shows local retrieval. Slides 12–14 explain the WeKnora and model integration.

| Speaker | Time | Budget | Slides | Focus |
| --- | --- | --- | --- | --- |
| A | 0:00–3:10 | 3:10 | 1–8 | Product, Vue, course controls, citations, exams and results |
| B | 3:10–6:50 | 3:40 | 9–11 | Service boundaries, permissions, PostgreSQL, JMS and JTA |
| C | 6:50–10:30 | 3:40 | 12–14 | WeKnora, source verification, grading, retries and statistics |
| D | 10:30–15:00 | 4:30 | 15–21 | Deployment, monitoring clip, AI oversight, collaboration and closing |

## A's English script

### Slide 1, 0:00–0:11

Welcome to StudyHub. Our AI knowledge base helps students find, check and practise what’s in their course notes.

### Slide 2, 0:11–0:31

We chose a familiar problem in software engineering. Technical documents are easy to share, but the right passage can be hard to find. Our AI4SE focus is helping students check AI answers against those documents.

### Slide 3, 0:31–0:51

WeKnora finds a passage for a question. Students can open the PDF to verify the answer. That same passage can become a practice question. Everyone shares the notes, while scores and feedback stay private.

### Slide 4, 0:51–1:26

I organised the Vue frontend around courses. App handles sign-in and course selection. Workspace connects four components through a shared course ID. Students can switch tabs to check notes without losing their exam answers. Switching courses opens a fresh workspace. If students have an unfinished exam, we ask them to confirm before leaving so they don’t lose their work by accident.

### Slide 5, 1:26–1:45

Students create a course or join with a code. The owner manages the member list. Members can upload, download, like and save notes. The file status shows when a document is searchable.

### Slide 6, 1:45–2:03

Here’s the owner menu in our preview. Renaming keeps the notes. A transfer changes the invitation code and makes the former owner a member. Archiving closes access but preserves the records.

### Slide 7, 2:03–2:50

When students ask a question, they can see the filename right below the answer. Clicking it opens the relevant passage, so they can check the wording without leaving the conversation. They can also download the full PDF for more context. To practise, students choose a topic and answer five questions. After they submit, each explanation includes the same link back to the notes. If they miss a question, they can revisit that passage in the mistake list.

### Slide 8, 2:50–3:10

Correcting a mistake clears it from the list. The statistics still count both attempts. Here, four out of five plus one correct retry gives five out of six overall. B will explain the backend.

## Speaker handoffs and questions

Hand over at 3:10, 6:50 and 10:30. D closes for the team. Open the [discussion prompts](rehearse.html#questions) after the talk.

## B · Learning Service

### Slide 9, 3:10–4:10

I designed the service boundaries and built Learning. Follow the two routes in this diagram. Nginx sends requests under /api/ to Learning for accounts, courses and files. Under /review/, questions and exams go to Review. Each service has its own PostgreSQL database. This keeps private study records separate from shared files. Both services still need the same answer about course access. Review sends the student’s token and course ID to Learning, which checks the current roster. We documented Learning’s endpoints in OpenAPI so teammates could check the request and response fields in Swagger UI.

### Slide 10, 4:10–5:14

The diagram shows how we separate identity from access. Learning stores a BCrypt hash when a student registers. At sign-in it issues a signed JWT that identifies the student for eight hours. The members table pairs a student ID with a course ID. Each note links to its course and author. The course record identifies the owner, so we can transfer ownership without moving the notes. When the owner removes someone, that membership ends immediately. Even with a valid token, the former member can no longer open the course. Archiving also disables the invitation code, so nobody can use it to rejoin.

### Slide 11, 5:14–6:50

Uploading a note involves two writes. Learning saves the file in PostgreSQL and sends its ID to ActiveMQ through JMS. The message contains only the ID. The worker uses it to read the file, so even a large PDF stays out of the queue. If the course already has a file with that name, Learning rejects the upload before sending a message. That avoids a duplicate indexing job. If only the file were saved, nobody would index it. If only the message arrived, the worker would have no file to read. We use Atomikos and JTA to commit both writes together. If either fails, both roll back. The worker then indexes the file in the background. Students can download it while they wait. Once it’s ready, Review can use it for questions and quizzes. The worker retries processing errors and flags repeated failures. C will show how a ready note becomes an answer.

## C · AI and Review Service

### Slide 12, 6:50–8:07

I built the WeKnora adapter and the Review Service. Each course has its own knowledge base. When a student asks a question, Learning checks membership and searches that course. The adapter matches the results to ready documents, removes duplicate passages and skips generated summaries. That matters because a summary can change the meaning of a technical term. Review numbers the original sentences and asks the model to select relevant lines. The service checks the line numbers and takes each quotation directly from the original text. It also keeps the note ID and filename with the passage. Students can open the citation to check it. If there’s no matching passage, we suggest another keyword or an additional upload and skip the model call.

### Slide 13, 8:07–9:21

For a practice exam, students choose a topic. The model picks key terms from the notes. Review turns the source sentences into five questions with four choices each. If there isn’t enough material, it asks for more notes. To avoid ambiguous questions, we try each alternative in the blank. If the resulting sentence also appears in the notes, we discard that option. We shuffle the choices and keep the source sentence with each question. The browser receives the exam ID, questions and choices. The answer key stays on the server. When the student submits, Review checks who owns the paper, grades each answer and saves the result. Students can then read the explanation and the passage behind each question.

### Slide 14, 9:21–10:30

One exam history supports three views. The mistake list uses the latest answer to each question. We identify it by the note ID, the question and the correct answer text. That still works when the options move. A correct retry clears it from the list. Statistics count every attempt. For that page we reduced the database query to four fields per submitted paper. We read the exam ID, submission time, questions and answers for the current student and course. Finally, Review uses up to five remaining mistakes to suggest which topics to revisit. Students can go straight from that advice to another round of practice. D will take us through deployment.

## D · DevOps and team closing

### Slide 15, 10:30–11:02

I handle deployment and monitoring. GitHub Actions checks the frontend and both Java services separately. A teammate reviews the pull request before we merge. On main, the workflow publishes three images to GitHub Container Registry. The manifest here ties each image digest to the same release, so we know exactly which builds belong together.

### Slide 16, 11:02–11:32

Our staging environment runs Docker Desktop with Ubuntu in WSL. Compose starts the services and manages their storage. The browser uses one address. Nginx serves the Vue app and routes requests by path to Learning or Review. With monitoring enabled, seven containers run together. Five volumes keep the data across updates.

### Slide 17, 11:32–12:21

We preview a release before applying it. Only the three application containers change. We check both services directly and through Nginx. If only the direct checks succeed, we know to look at the routing configuration first. If the new version stays unhealthy, the controller restores the previous images. The databases stay in place. That makes compatibility important. An older service might ignore the flag on a deleted course and expose its files again. We check that the rollback version understands the current data.

### Slide 18, 12:21–13:10

Prometheus collects metrics from both services. In the clip, the two green panels show that both are reporting. Below them, Grafana compares traffic, errors and response times. The 95th percentile helps us spot slow requests that the average can hide.

*Play the 19-second Grafana clip from the private pack now. Return to slide 19 at 13:10.*

### Slide 19, 13:10–13:58

We gave AI specific tasks and checked its work independently. A asked it to reproduce a lost grading reply and verified the result by exam ID. B compared the database row with the queue message after a rollback. C checked a UDP answer against page nine of the lecture. The model had left out the header, so we now quote the original lines. I compared two latency formulas on the same data to avoid misleading readings during quiet periods.

### Slide 20, 13:58–14:37

We assigned work through GitHub issues and reviewed each other’s changes. C flagged that the shared handout needed five sentences for quiz generation. A updated it. A also found two permission problems. Background uploads could continue after archiving, and a second window kept owner controls after a transfer. B fixed both, A reviewed the changes, and C merged the frontend fix.

### Slide 21, 14:37–15:00

These ten engineering highlights support one goal. Students can share course materials, check AI answers against the original notes and practise privately. Thank you. We’re ready for questions.

## Presentation materials

[Course workspace](evidence/shared.png) · [Quoted answer](evidence/citation.png) · [Exam](evidence/quiz.png) · [Results](evidence/stats.png) · [B’s original diagram](https://github.com/74tutututu/StudyHub/blob/ea7ff0d/docs/B-report.md#figure-1--service-boundaries)

[Course controls](evidence/course-owner.png) · [Grading](evidence/grade.png) · [Advice](evidence/advice.png) · [Retry](evidence/retry.png)
