package hub;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import com.fasterxml.jackson.databind.*;
import java.util.*;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.server.ResponseStatusException;

class ExamTest {
  final ObjectMapper json = new ObjectMapper();
  final Exams exams = mock(Exams.class);
  final Tutor tutor = mock(Tutor.class);
  final MockMvc mvc = MockMvcBuilders.standaloneSetup(new Practice(exams, null, tutor, json)).build();
  final Source note = new Source("lecture.pdf", "Alpha Bravo Charlie Delta Echo", 17);
  final Exam exam = new Exam();
  final String path = "/review/7/exams";

  @BeforeEach
  void setup() throws Exception {
    var ctx = new Context(8, List.of(note));
    when(tutor.context(7, "Bearer student", "test", true)).thenReturn(ctx);
    when(tutor.context(7, "Bearer student", null, false)).thenReturn(ctx);
    var paper = new ArrayList<Question>();
    for (int i = 0; i < 5; i++)
      paper.add(new Question("Question " + i, List.of("A", "B", "C", "D"), i % 4,
          "private explanation", "test", note));
    when(tutor.generate("test", ctx.sources())).thenReturn(paper);
    exam.id = 31L;
    exam.questions = json.writeValueAsString(paper);
    when(exams.findByIdAndCourseAndStudent(31L, 7L, 8L)).thenReturn(Optional.of(exam));
  }

  org.springframework.test.web.servlet.ResultActions send(String suffix, String body) throws Exception {
    return mvc.perform(post(path + suffix).header("Authorization", "Bearer student")
        .contentType("application/json").content(body));
  }

  @Test
  void latestAnswerClearsOnlyTheMatchingNoteAndAnswerRegardlessOfOptionOrder() {
    var options = List.of("A", "B", "C", "D");
    var first = new Question("____", options, 0, "a", "topic", note);
    var second = new Question("____", options, 1, "b", "topic", note);
    var other = new Question("____", options, 0, "a", "topic", new Source("b", "A", 18));
    var retry = new Question("____", List.of("B", "A", "C", "D"), 1, "a", "topic", note);
    var old = new Practice.Result(1, null, 0, new Question[]{first, second, other}, new int[]{3,3,3});
    var missed = new Practice.Result(2, null, 0, new Question[]{retry}, new int[]{2});
    var solved = new Practice.Result(3, null, 1, new Question[]{retry}, new int[]{1});
    assertEquals(List.of(retry, second, other), Practice.wrong(List.of(missed, old)));
    assertEquals(List.of(second, other), Practice.wrong(List.of(solved, missed, old)));
    assertEquals(List.of(retry), Practice.wrong(List.of(missed, solved)));
  }

  @Test
  void onlyPublicFieldsBeforeSubmission() throws Exception {
    when(exams.save(any())).thenAnswer(call -> {
      Exam created = call.getArgument(0);
      assertEquals(7, created.course);
      assertEquals(8, created.student);
      assertEquals(exam.questions, created.questions);
      created.id = 31L;
      return created;
    });
    var response = send("", "{\"query\":\"test\"}").andExpect(status().isOk())
        .andReturn().getResponse();
    JsonNode view = json.readTree(response.getContentAsByteArray());
    assertEquals(2, view.size());
    assertEquals(31, view.get("id").asLong());
    assertEquals(5, view.get("questions").size());
    for (var q : view.get("questions")) {
      assertEquals(2, q.size());
      assertTrue(q.get("question").isTextual());
      assertEquals(4, q.get("options").size());
    }
  }

  @Test
  void serverGradesAndRefusesSecondSubmission() throws Exception {
    send("/31", "[0,1,1,3,0]").andExpect(status().isOk())
        .andExpect(jsonPath("$.score").value(4))
        .andExpect(jsonPath("$.questions[2].correctAnswer").value(2))
        .andExpect(jsonPath("$.questions[2].source.note").value(17))
        .andExpect(jsonPath("$.answers[2]").value(1));
    send("/31", "[0,1,2,3,0]").andExpect(status().isConflict());
    verify(exams).save(exam);
    assertEquals("[0,1,1,3,0]", exam.answers);
  }

  @ParameterizedTest
  @ValueSource(strings = {"[1]", "[0,1,2,3,0,1]", "[null,1,2,3,0]", "[-1,1,2,3,0]",
      "[4,1,2,3,0]", "[0.5,1,2,3,0]", "[\"0\",1,2,3,0]", "{\"score\":5}", "bad"})
  void rejectsInvalidAnswersWithoutSaving(String body) throws Exception {
    send("/31", body).andExpect(status().isBadRequest()).andExpect(jsonPath("$.message").isString());
    verify(exams, never()).save(any());
    assertNull(exam.submitted);
  }

  @Test
  void accessAndOwnershipCheckedBeforeScoring() throws Exception {
    mvc.perform(post(path + "/31").contentType("application/json").content("[]"))
        .andExpect(status().isUnauthorized());
    when(tutor.context(7, "Bearer student", null, false)).thenReturn(new Context(9, null));
    send("/31", "[0,1,2,3,0]").andExpect(status().isNotFound());
    verify(exams).findByIdAndCourseAndStudent(31L, 7L, 9L);
    verify(exams, never()).save(any());
  }

  @Test
  void concurrentUpdateReturnsConflict() throws Exception {
    when(exams.save(any())).thenThrow(new OptimisticLockingFailureException("race"));
    send("/31", "[0,1,2,3,0]").andExpect(status().isConflict());
  }

  @Test
  void invalidQueryAndMissingSources() throws Exception {
    send("", "{\"query\":\" \"}").andExpect(status().isBadRequest());
    var offline = new Tutor(new org.springframework.mock.env.MockEnvironment(), json);
    var error = assertThrows(ResponseStatusException.class, () -> offline.generate("test", List.of()));
    assertEquals(422, error.getStatusCode().value());
    assertEquals(5, offline.generate("test", List.of(note)).size());
    verifyNoInteractions(exams);
  }

  @Test
  void ambiguousStemsAreSkippedEvenWhenAlternativesAreOutsideModelInput() {
    var facts = new LinkedHashMap<String, Source>();
    var keys = json.createArrayNode();
    var lines = new ArrayList<String>();
    String ambiguous = "Alpha belongs to this course.";
    lines.add(ambiguous);
    for (String word : note.text().split(" ")) {
      keys.add(word);
      String line = word + " is used for task " + facts.size() + ".";
      lines.add(line);
      facts.put(line, new Source(note.title(), line, 17));
      String alternative = word + " belongs to this course.";
      facts.put(alternative, new Source("other.pdf", alternative, 18));
    }
    var paper = Tutor.buildPaper("test", lines, facts, keys);
    assertEquals(5, paper.size());
    for (var q : paper) {
      String stem = q.question().split(" · ")[1];
      assertFalse(stem.contains("belongs to this course"));
      var supported = q.options().stream()
          .filter(option -> facts.containsKey(stem.replace("____", option))).toList();
      assertEquals(List.of(q.options().get(q.correctAnswer())), supported);
    }
    assertThrows(IllegalArgumentException.class,
        () -> Tutor.buildPaper("test", lines.subList(0, 5), facts, keys));
  }

  @Test
  void oneAlternativeInAnotherPassageIsNeverOffered() {
    var facts = new LinkedHashMap<String, Source>();
    var keys = json.createArrayNode();
    for (String word : note.text().split(" ")) {
      keys.add(word);
      String line = word + " is used for task " + facts.size() + ".";
      facts.put(line, new Source(note.title(), line, 17));
    }
    var lines = List.copyOf(facts.keySet());
    facts.put("Additional supporting context.",
        new Source("extra.pdf", "Additional supporting context. BRAVO is used\nfor task 0.", 18));
    var paper = Tutor.buildPaper("test", lines, facts, keys);
    assertEquals(Set.of("Alpha", "Charlie", "Delta", "Echo"), Set.copyOf(paper.get(0).options()));
  }

  @Test
  void correctOptionsRestoreFiveDifferentOriginalSentences() {
    var facts = new LinkedHashMap<String, Source>();
    var keys = json.createArrayNode();
    for (String key : note.text().split(" ")) {
      String line = key + " is the selected term for section " + facts.size() + ".";
      facts.put(line, new Source(note.title(), line, 17));
      keys.add(key);
    }
    var lines = List.copyOf(facts.keySet());
    var paper = Tutor.buildPaper("test", lines, facts, keys);
    assertEquals(5, paper.size());
    assertEquals(5, paper.stream().map(Question::source).distinct().count());
    assertEquals(5, paper.stream().map(Question::question).distinct().count());
    for (var q : paper) {
      assertEquals(4, new HashSet<>(q.options()).size());
      assertEquals(q.source().text(),
          q.question().split(" · ")[1].replace("____", q.options().get(q.correctAnswer())));
    }
    var invalid = json.createArrayNode().add("Alpha").add("Alpha").add("invented");
    assertThrows(IllegalArgumentException.class, () -> Tutor.buildPaper("test", lines, facts, invalid));
  }
}
