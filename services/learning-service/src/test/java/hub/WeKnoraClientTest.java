package hub;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.junit.jupiter.api.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.web.server.ResponseStatusException;

class WeKnoraClientTest {
  final JdbcTemplate db = mock(JdbcTemplate.class);
  HttpServer server;
  WeKnoraClient client;
  volatile String response;

  @BeforeEach
  void start() throws Exception {
    server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
    server.createContext("/api/v1/knowledge-bases/course7/hybrid-search", exchange -> {
      byte[] bytes = response.getBytes(StandardCharsets.UTF_8);
      exchange.getResponseHeaders().set("Content-Type", "application/json");
      exchange.sendResponseHeaders("test".equals(exchange.getRequestHeaders().getFirst("X-API-Key")) ? 200 : 401, bytes.length);
      exchange.getResponseBody().write(bytes);
      exchange.close();
    });
    server.start();
    var env = new MockEnvironment().withProperty("MODE", "live")
        .withProperty("WEKNORA_URL", "http://127.0.0.1:" + server.getAddress().getPort())
        .withProperty("WEKNORA_KEY", "test");
    client = new WeKnoraClient(db, env);
    when(db.queryForList(contains("course=? and state='READY'"), eq(7L)))
        .thenReturn(List.of(Map.of("title", "lecture.pdf", "id", 17L, "remote_id", "doc")));
    when(db.queryForObject(anyString(), eq(String.class), eq(7L))).thenReturn("course7");
  }

  @AfterEach
  void stop() {
    server.stop(0);
  }

  @Test
  void filtersBeforeLimitingAndUsesLocalMetadata() {
    response = """
        {"data":[
          {"knowledge_id":"other","content":"private"},
          {"knowledge_id":"doc","content":"   "},
          {"knowledge_id":"doc","content":"one","title":"untrusted"},
          {"knowledge_id":"doc","content":"one"},
          {"knowledge_id":"doc","content":"two"},
          {"knowledge_id":"doc","content":"three"},
          {"knowledge_id":"doc","content":"four"},
          {"knowledge_id":"doc","content":"five"}]}
        """;
    var hits = client.search(7, "UDP", false);
    assertEquals(4, hits.size());
    assertEquals(new WeKnoraClient.Source("lecture.pdf", "one", 17L), hits.get(0));
    assertEquals("four", hits.get(3).text());
    assertEquals(5, client.search(7, "UDP", true).size());
  }

  @Test
  void excludesGeneratedSummariesBeforeLimitingChatAndExamSources() {
    response = """
        {"data":[
          {"knowledge_id":"doc","chunk_type":"summary","content":"Generated paraphrase."},
          {"knowledge_id":"doc","chunk_type":"text","content":"# Summary\\nAuthor's original."},
          {"knowledge_id":"doc","content":"two"},
          {"knowledge_id":"doc","content":"three"},
          {"knowledge_id":"doc","content":"four"},
          {"knowledge_id":"doc","content":"five"}]}
        """;
    var expected = List.of("# Summary\nAuthor's original.", "two", "three", "four", "five");
    assertEquals(expected.subList(0, 4),
        client.search(7, "UDP", false).stream().map(WeKnoraClient.Source::text).toList());
    assertEquals(expected,
        client.search(7, "UDP", true).stream().map(WeKnoraClient.Source::text).toList());
  }

  @Test
  void missingChunkTypeIsNotProofOfVerbatimText() {
    // Legacy hits still need a ready document and nonblank text. Do not infer type from a heading.
    response = """
        {"data":[
          {"knowledge_id":"other","content":"Outside this course."},
          {"knowledge_id":"doc","content":"  "},
          {"knowledge_id":"doc","content":"# Summary\\nUntyped passage."},
          {"knowledge_id":"doc","chunk_type":" Summary ","content":"Generated passage."}]}
        """;
    var expected = List.of(new WeKnoraClient.Source("lecture.pdf", "# Summary\nUntyped passage.", 17L));
    assertEquals(expected, client.search(7, "UDP", false));
    assertEquals(expected, client.search(7, "UDP", true));
  }

  @Test
  void summaryAloneProvidesNoEvidence() {
    response = """
        {"data":[{"knowledge_id":"doc","chunk_type":"summary","content":"Generated text."}]}
        """;
    assertTrue(client.search(7, "UDP", false).isEmpty());
    assertTrue(client.search(7, "UDP", true).isEmpty());
  }

  @Test
  void remoteDeletionRequiresAuthorOrOwnerAndPreservesLocalNoteOnFailure() {
    when(db.queryForList(contains("select author,remote_id"), eq(17L), eq(7L)))
        .thenReturn(List.of(Map.of("author", 2L, "remote_id", "doc")));
    var calls = new java.util.concurrent.atomic.AtomicInteger();
    server.createContext("/api/v1/knowledge/doc", exchange -> {
      boolean valid = "DELETE".equals(exchange.getRequestMethod())
          && "test".equals(exchange.getRequestHeaders().getFirst("X-API-Key"));
      exchange.sendResponseHeaders(!valid ? 400 : calls.incrementAndGet() == 1 ? 503 : 200, -1);
      exchange.close();
    });
    var forbidden = assertThrows(ResponseStatusException.class, () -> client.delete(7, 17, 3, 1));
    assertEquals(403, forbidden.getStatusCode().value());
    assertEquals(0, calls.get());
    assertThrows(org.springframework.web.client.HttpServerErrorException.class,
        () -> client.delete(7, 17, 2, 1));
    verify(db, never()).update("delete from notes where id=?", 17L);
    client.delete(7, 17, 1, 1);
    assertEquals(2, calls.get());
    verify(db).update("delete from notes where id=?", 17L);
  }

  @Test
  void malformedResponseIsNotAnEmptyCourse() {
    response = "{\"success\":false}";
    var error = assertThrows(ResponseStatusException.class, () -> client.search(7, "UDP", false));
    assertEquals(502, error.getStatusCode().value());
  }

  @Test
  void emptyCourseAndInvalidQuery() {
    assertTrue(client.search(8, "UDP", false).isEmpty());
    assertThrows(ResponseStatusException.class, () -> client.search(7, " ", false));
  }
}
