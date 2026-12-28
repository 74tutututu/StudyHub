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
    var sparse = assertThrows(ResponseStatusException.class,
        () -> offline.generate("test", List.of(note)));
    assertEquals(422, sparse.getStatusCode().value());
    verifyNoInteractions(exams);
  }

  @Test
  void offlineHandoutHasFiveDistinctStemsWithoutCrossQuestionHints() {
    var handout = new Source("network.pdf",
        "TCP uses acknowledgements to support reliable delivery. "
            + "UDP sends datagrams without a delivery guarantee. "
            + "DNS maps domain names to IP addresses. "
            + "HTTP defines requests and responses for web resources. "
            + "Routers forward packets between networks.", 17);
    var paper = Tutor.offline(List.of(handout, handout));
    assertEquals(5, paper.size());
    assertEquals(5, paper.stream().map(Question::question).distinct().count());
    for (var q : paper) {
      var key = q.options().get(q.correctAnswer());
      assertEquals(4, new HashSet<>(q.options()).size());
      assertTrue(paper.stream().noneMatch(other ->
          other.question().toLowerCase(Locale.ROOT).contains(key.toLowerCase(Locale.ROOT))));
      String stem = q.question().split(" · ")[1];
      assertEquals(List.of(key), q.options().stream()
          .filter(o -> handout.text().contains(stem.replace("____", o))).toList());
    }
  }

  @Test
  void offlineClassroomUsesTheSameChoicesAsTheBrowserHandoutCheck() throws Exception {
    var lines = List.of(
        "TCP uses acknowledgements to support reliable delivery.",
        "UDP sends datagrams without a delivery guarantee.",
        "DNS maps domain names to IP addresses.",
        "HTTP defines requests and responses for web resources.",
        "Routers forward packets between networks.");
    var sources = lines.stream().map(line -> new Source("transport.txt", line, 17)).toList();
    assertEquals(422, assertThrows(ResponseStatusException.class,
        () -> Tutor.offline(sources.subList(0, 1))).getStatusCode().value());
    when(tutor.context(7, "Bearer student", "TCP", true)).thenReturn(new Context(8, sources));
    when(tutor.generate("TCP", sources)).thenCallRealMethod();
    when(exams.save(any())).thenAnswer(call -> {
      Exam saved = call.getArgument(0);
      saved.id = 31L;
      exam.questions = saved.questions;
      return saved;
    });
    var response = send("", "{\"query\":\"TCP\"}").andExpect(status().isOk()).andReturn().getResponse();
    var questions = json.readTree(response.getContentAsByteArray()).get("questions");
    assertEquals(5, questions.size());
    var answers = json.createArrayNode();
    for (var q : questions) {
      assertEquals(2, q.size());
      String stem = q.get("question").asText().split(" · ", 2)[1];
      int answer = -1;
      for (int i = 0; i < 4; i++) {
        if (lines.contains(stem.replace("____", q.get("options").get(i).asText()))) {
          assertEquals(-1, answer);
          answer = i;
        }
      }
      assertTrue(answer >= 0);
      answers.add(answers.isEmpty() ? (answer + 1) % 4 : answer);
    }
    send("/31", answers.toString()).andExpect(status().isOk()).andExpect(jsonPath("$.score").value(4));
  }

  @Test
  void offlineRepeatedStemsDoNotCreateAnAmbiguousPaper() {
    var repeated = new Source("notes", "Alpha belongs here. Bravo belongs here. "
        + "Charlie belongs here. Delta belongs here. Echo belongs here.", 17);
    assertEquals(422, assertThrows(ResponseStatusException.class,
        () -> Tutor.offline(List.of(repeated))).getStatusCode().value());
  }

  @Test
  void offlinePunctuationVariantsCannotMakeFiveQuestions() {
    var lines = List.of("Alpha belongs here.", "Bravo belongs here!", "Charlie belongs here?",
        "Delta belongs here！", "Echo belongs here。");
    var separate = lines.stream().map(s -> new Source("demo", s, 17)).toList();
    var together = List.of(new Source("demo", String.join(" ", lines), 17));
    for (var sources : List.of(separate, together))
      assertEquals(422, assertThrows(ResponseStatusException.class,
          () -> Tutor.offline(sources)).getStatusCode().value());
  }

  @Test
  void punctuationVariantsShareAStemEvenWithEnoughUnrelatedOptions() {
    var lines = List.of("Alpha belongs here.", "Bravo belongs here？", "Charlie is third.",
        "Delta is fourth.", "Echo is fifth.", "Foxtrot is sixth!");
    var facts = new LinkedHashMap<String, Source>();
    var keys = json.createArrayNode();
    for (String line : lines) {
      facts.put(line, new Source("notes", line, 17));
      keys.add(line.split(" ")[0]);
    }
    var paper = Tutor.buildPaper("test", lines, facts, keys);
    assertEquals(5, paper.size());
    assertEquals(1, paper.stream().filter(q -> q.question().contains("belongs here")).count());
    assertEquals("Foxtrot is sixth!", paper.get(4).source().text());
    assertEquals("原文：Foxtrot is sixth!", paper.get(4).explanation());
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
        new Source("extra.pdf", "Additional supporting context. BRAVO is used\nfor task 0 ！？Next.", 18));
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
