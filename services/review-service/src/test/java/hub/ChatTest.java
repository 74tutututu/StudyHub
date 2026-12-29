package hub;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

class ChatTest {
  final ObjectMapper json = new ObjectMapper();
  final Chats chats = mock(Chats.class);
  final AtomicInteger calls = new AtomicInteger();
  HttpServer server;
  MockMvc mvc;
  Tutor tutor;
  volatile String selection = "{\"rows\":[3,1]}";
  volatile boolean slowModel;
  volatile List<Source> sources =
      List.of(new Source("a.pdf", "One. Two.", 5), new Source("b.pdf", "Three [99]", 6));

  @BeforeEach
  void setup() throws Exception {
    server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
    server.createContext("/", exchange -> {
      String path = exchange.getRequestURI().getPath();
      int status = 200;
      Object result = Map.of();
      if (path.equals("/chat/completions")) {
        calls.incrementAndGet();
        if (slowModel) {
          try {
            Thread.sleep(1500);
          } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
          }
          exchange.close();
          return;
        }
        result = Map.of("choices", List.of(Map.of("message", Map.of("content", selection))));
      } else if (!"Bearer student".equals(exchange.getRequestHeaders().getFirst("Authorization"))) {
        status = 403;
      } else if (path.equals("/api/courses/7/sources")
          && json.readTree(exchange.getRequestBody()).equals(json.readTree("{\"query\":\"test\",\"exam\":false}"))) {
        result = new Context(8, sources);
      } else if (path.equals("/api/courses/7/access")) {
        result = Map.of("user", 8);
      } else status = 404;
      byte[] bytes = json.writeValueAsBytes(result);
      exchange.getResponseHeaders().set("Content-Type", "application/json");
      exchange.sendResponseHeaders(status, bytes.length);
      exchange.getResponseBody().write(bytes);
      exchange.close();
    });
    server.start();
    String url = "http://127.0.0.1:" + server.getAddress().getPort();
    var env = new MockEnvironment().withProperty("LEARNING_URL", url)
        .withProperty("UPSTREAM_READ_TIMEOUT_MS", "500")
        .withProperty("MODE", "live").withProperty("LLM_URL", url)
        .withProperty("LLM_MODEL", "test").withProperty("LLM_KEY", "test");
    tutor = new Tutor(env, json);
    mvc = MockMvcBuilders.standaloneSetup(new Practice(null, chats, tutor, json)).build();
  }

  @AfterEach
  void stop() {
    server.stop(0);
  }

  org.springframework.test.web.servlet.ResultActions ask(String token) throws Exception {
    return mvc.perform(post("/review/7/chat").header("Authorization", "Bearer " + token)
        .contentType("application/json").content("{\"query\":\"test\"}"));
  }

  @Test
  void adviceUsesModelOnlyForPendingMistakes() throws Exception {
    var exams = mock(Exams.class);
    var stats = new Statistics(new Practice(exams, chats, tutor, json));
    assertEquals("暂无错题，尝试新的练习。", stats.advice(7, "Bearer student").get("advice"));
    assertEquals(0, calls.get());
    var exam = new Exam();
    exam.id = 19L;
    exam.questions = json.writeValueAsString(List.of(new Question(
        "Name the instrument", List.of("a", "b", "c", "d"), 0, "reason", "weather", sources.get(0))));
    exam.answers = "[1]";
    when(exams.submitted(7, 8))
        .thenReturn(List.of(new SubmittedExam(exam.id, exam.submitted, exam.questions, exam.answers)));
    selection = "Review the weather instruments.";
    assertEquals(selection, stats.advice(7, "Bearer student").get("advice"));
    assertEquals(1, calls.get());
  }

  @Test
  void liveAndOfflinePreserveSqlParametersAndSplitRealQuestions() throws Exception {
    String sql = "Prepared statements bind ? placeholders safely.";
    var notes = List.of(new Source("jdbc.txt", sql + " Why use transactions? "
        + "Indexes speed up searches! Cursors fetch rows. Constraints validate data.", 17));
    selection = "{\"terms\":[\"Prepared\",\"transactions\",\"Indexes\",\"Cursors\",\"Constraints\"]}";
    for (var paper : List.of(Tutor.offline(notes), tutor.generate("Prepared", notes))) {
      assertEquals(5, paper.size());
      var first = paper.get(0);
      assertEquals(sql, first.question().split(" · ", 2)[1]
          .replace("____", first.options().get(first.correctAnswer())));
      assertEquals("原文：" + sql, first.explanation());
      assertEquals(notes.get(0), first.source());
      assertTrue(paper.stream().anyMatch(q -> q.explanation().equals("原文：Why use transactions?")));
    }
  }

  @Test
  void modelTermsMustComeFromTheRetrievedNotes() throws Exception {
    var notes = List.of(new Source("transport.pdf",
        "UDP preserves datagram boundaries. TCP provides ordered delivery. "
            + "HTTP defines request methods. DNS resolves domain names. "
            + "SMTP transfers electronic mail.", 17));
    selection = "{\"terms\":[\"UDP\",\"TCP\",\"HTTP\",\"DNS\",\"SMTP\"]}";
    assertEquals(5, tutor.generate("protocols", notes).size());
    selection = "{\"terms\":[\"UDP\",\"TCP\",\"HTTP\",\"DNS\",\"invented\"]}";
    var error = assertThrows(org.springframework.web.server.ResponseStatusException.class,
        () -> tutor.generate("protocols", notes));
    assertEquals(502, error.getStatusCode().value());
    assertEquals(2, calls.get());
    var repeated = new Source("transport.pdf", notes.get(0).text()
        + " SMTP is a mail protocol.", 17);
    var paper = tutor.generate("protocols", List.of(repeated));
    assertEquals(5, paper.size());
    assertTrue(paper.stream().noneMatch(q -> q.options().contains("invented")));
  }

  @Test
  void answerAndHistoryUseOriginalSourceOrder() throws Exception {
    ask("student").andExpect(status().isOk())
        .andExpect(jsonPath("$.answer").value("Three ［99］ [2]\nOne. [1]"))
        .andExpect(jsonPath("$.sources[1].note").value(6));
    var saved = org.mockito.ArgumentCaptor.forClass(Chat.class);
    verify(chats).save(saved.capture());
    assertEquals(8, saved.getValue().student);
    assertEquals(7, saved.getValue().course);
    when(chats.findTop50ByCourseAndStudentOrderByIdDesc(7, 8)).thenReturn(List.of(saved.getValue()));
    mvc.perform(get("/review/7/chat").header("Authorization", "Bearer student"))
        .andExpect(status().isOk()).andExpect(jsonPath("$[0].sources[1].text").value("Three [99]"));
  }

  @Test
  void rankingPreservesOriginalSourceIndex() throws Exception {
    sources = List.of(new Source("a.pdf", "Other.", 5), new Source("b.pdf", "Test result.", 6));
    selection = "{\"rows\":[1]}";
    ask("student").andExpect(status().isOk())
        .andExpect(jsonPath("$.answer").value("Test result. [2]"))
        .andExpect(jsonPath("$.sources[1].note").value(6));
  }

  @Test
  void deniedBeforeModelAndStorage() throws Exception {
    ask("outsider").andExpect(status().isForbidden());
    mvc.perform(get("/review/7/chat").header("Authorization", "Bearer outsider"))
        .andExpect(status().isForbidden());
    verifyNoInteractions(chats);
    assertEquals(0, calls.get());
  }

  @Test
  void modelReadTimeoutHasSafeResponseAndNoHistory() throws Exception {
    slowModel = true;
    var response = ask("student").andExpect(status().isBadGateway())
        .andExpect(jsonPath("$.message").value("资料或模型服务暂不可用，请稍后再试")).andReturn();
    assertInstanceOf(java.net.SocketTimeoutException.class,
        org.springframework.core.NestedExceptionUtils.getMostSpecificCause(response.getResolvedException()));
    assertEquals(1, calls.get());
    verifyNoInteractions(chats);
  }

  @Test
  void noSourcesSkipsModel() throws Exception {
    sources = List.of();
    ask("student").andExpect(status().isOk()).andExpect(jsonPath("$.sources").isEmpty())
        .andExpect(jsonPath("$.answer").value(org.hamcrest.Matchers.containsString("未找到")));
    assertEquals(0, calls.get());
  }

  @ParameterizedTest
  @ValueSource(strings = {"oops", "{}", "{\"rows\":[0]}", "{\"rows\":[4]}", "{\"rows\":[1.5]}"})
  void invalidSelectionNeverSaved(String raw) throws Exception {
    selection = raw;
    ask("student").andExpect(status().isBadGateway());
    assertEquals(1, calls.get());
    verifyNoInteractions(chats);
  }
}
