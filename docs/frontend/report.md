# StudyHub frontend and user guide

CST3492 Assignment B · Member A · 26 December 2026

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
