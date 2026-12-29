# AI, assessment and verification

## Report section

Learning checks course membership and limits retrieval to ready notes in that course. Review forwards the student's bearer token to Learning and stores private questions and exam results by student and course. In live mode, WeKnora retrieves passages and the model selects evidence lines or candidate terms. Review validates selections against the retrieved material, builds the questions and retains the answer key. The offline service uses local text matching. A separate standalone rehearsal page uses fictional notes and browser-side grading.

An early model response confused the UDP length field with a TCP header property. We checked the original lecture and changed the model's role. A reference now identifies a retrieved passage, and the correct term must restore a sentence from that material. The generator also checks alternative completions against other retrieved passages. These checks establish textual support. A person still needs to assess whether a question is useful and whether a synonym could also be defensible.

Before submission, each public question contains only its prompt and four options. Review validates the submitted indices and computes the score from its stored paper. Two simultaneous submissions in a local HTTP test produced one stored result, one successful response and one conflict. The latest attempt for a given note, prompt and correct answer determines whether the item needs further practice. Earlier results remain in the history.

The statistics query reads four fields from submitted exams. Under one local k6 workload, throughput increased by 4.6% while the 95th percentile increased by 0.04 ms. The [test report](verification.md) separates these measurements from the live retrieval checks and the offline browser recording.

## Speaking notes · 08:30–13:00

Use [A's deck and recording](https://github.com/74tutututu/StudyHub/blob/79777fa/docs/frontend/defence.md). Allow roughly 15 seconds per slide for pointing, reading and switching. Rehearse with a timer.

### Slide 7 · 08:30–10:00 · The answer key stays on the server

*Point to a blank and its four choices. Keep the source sentence nearby.*

B has shown how a passage becomes available to a student. Now, how do we turn that passage into a question we can check?

This screenshot comes from our offline exercise. I also tested the live services separately using a networking lecture, WeKnora and a local language model.

I asked whether the UDP length includes the header. The model once said no, even though it cited the lecture. Page nine showed the opposite. The length includes the eight-byte header.

That mistake changed our design. For a question, the model suggests terms from the notes. Our server removes a term from a sentence and checks which option restores the original. It also looks for other passages that could support a different choice.

Look at what the browser receives. Each question has a prompt and four options. The correct index and explanation stay on the server until the student submits. With an empty course, we have no evidence, so we decline to generate a paper.

### Slide 8 · 10:00–11:30 · Grading links each mistake to its source

*Use the recorded example for the next two sentences. For a fresh paper, read the actual wrong choice and its source instead.*

In this recording, Chen picked the word “support”. The original sentence says that HTTP defines requests and responses for web resources.

The browser sends a list of choices. Review looks up the paper for this student and course, checks that every question has a valid answer, and calculates the score. Chen got four out of five.

Now look at the retry. Only the missed question comes back. After Chen answers it correctly, the list is empty. Why does the dashboard still say eighty-three percent? We keep the first five answers and add the retry. That gives five correct answers out of six.

We also sent two different submissions for the same paper at the same time. One succeeded. The other returned a conflict, and we found one result in the database. That matters when a student clicks twice or loses the connection while submitting.

### Slide 9 · 11:30–13:00 · The statistics query handled 4.6% more requests

*Point to the two throughput numbers, then pause before showing P95.*

Each time Chen opens the dashboard, Review reads the submitted exams. We wanted to know whether reading fewer fields would help. We kept the permission check and selected only the four fields needed to reconstruct each result.

We compared both versions with the same student, the same course and three submitted papers. First we checked that the responses matched. After a five-second warm-up, four virtual users requested the statistics for twenty seconds.

Throughput rose from about sixteen hundred and fifty-seven requests per second to seventeen hundred and thirty-three. Both runs had zero failed HTTP requests.

Did every request get faster? The ninety-fifth percentile actually went up slightly, from 2.98 to 3.02 milliseconds. We measured higher throughput in this run. We need repeated trials with longer histories to understand the difference in latency.

This test covered the dashboard. It tells us very little about model speed. D, how would we track response times on a running system?

## Questions to practise

**Can a valid citation still mislead a student?** Yes. A real passage can be irrelevant or incomplete. I check the cited words against the question and the original PDF. The UDP example is a case where that changed our answer.

**Why does Review call Learning for each course?** Learning owns membership. A token identifies a student, but their access to a particular course may have changed.

**How do you handle concurrent submissions?** Review checks the submission state. An exam also has a version field. If two writers race, an optimistic locking conflict becomes HTTP 409. The browser can recover the result by paper ID.

**What happens when the model fails?** In the timeout test Review returned 502 and saved no fabricated answer. An empty course skips generation and returns 422. Offline mode is selected explicitly.

**What breaks if two notes contain the same question?** Matching only the prompt could clear the wrong item. We also compare the note ID and the correct answer text. Shuffling the choices does not change that identity.

**Was the whole demonstration live?** The browser recording used offline Java services. The separate HTTP run used WeKnora and Ollama. I would need a browser run on the deployed live version to make a claim about that environment.

**What would you measure next?** I would vary history length, repeat the two versions in alternating order, and compare the spread of P95 and throughput. Model latency deserves a separate workload.

## Rehearsal and fallback

1. Time the three sections and the handoff. Record actual times after rehearsal. Verify the names and student IDs privately.
2. Repeat without network access. Use the saved slides and A's recording. If using [the standalone demo](offline.html), state that the browser scores fictional questions. The [demo card](day27.md) gives its fixed choices. Never reuse those letters on a shuffled server paper.
