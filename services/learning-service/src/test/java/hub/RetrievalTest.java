package hub;

import static org.awaitility.Awaitility.await;
import static org.junit.jupiter.api.Assertions.*;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Duration;
import java.util.Map;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.*;

class RetrievalTest extends HttpTestBase {
  static KnowledgeStub stub;
  @Autowired WeKnoraClient index;

  @DynamicPropertySource
  static void live(DynamicPropertyRegistry r) throws Exception {
    stub = new KnowledgeStub();
    stub.configure(r);
    r.add("WEKNORA_PARSE_TIMEOUT_SECONDS", () -> "2");
  }

  @AfterAll
  static void stop() {
    stub.close();
  }

  User alice;
  Course a;

  @BeforeEach
  void setup() throws Exception {
    alice = register("owner");
    a = course(alice);
  }

  long process(Course c, String name, String status) throws Exception {
    long id = upload(alice, c, name + ".txt", name.getBytes(), 200).required("id").asLong();
    stub.status = status;
    index.process(id);
    return id;
  }

  String state(long id) {
    return db.queryForObject("select state from notes where id=?", String.class, id);
  }

  String hit(long id, String text) throws Exception {
    String remote = db.queryForObject("select remote_id from notes where id=?", String.class, id);
    return json.writeValueAsString(Map.of("knowledge_id", remote, "content", text));
  }

  JsonNode search(User user, Course course) throws Exception {
    var result = call(user, "POST", course.path() + "/sources", Map.of("query", "Java"), 200);
    assertEquals(user.id(), result.required("user").asLong());
    return result.required("sources");
  }

  @Test
  void restrictToCurrentReadyDocuments() throws Exception {
    var bob = register("Bob");
    var b = course(alice);
    join(bob, a);
    join(bob, b);
    assertEquals(
        bob.id(), call(bob, "GET", a.path() + "/access", null, 200).required("user").asLong());
    int start = stub.libraries.get();
    long alpha = process(a, "alpha", "completed");
    long failed = process(a, "failed", "failed");
    long pending = process(a, "pending", "processing");
    long other = process(a, "other", "completed");
    long beta = process(b, "beta", "completed");
    assertEquals("FAILED", state(failed));
    assertEquals("PENDING", state(pending));
    assertEquals(start + 2, stub.libraries.get());
    stub.hits =
        String.join(",", hit(beta, "B"), hit(failed, "F"), hit(pending, "P"), hit(alpha, "A"));
    var hits = search(bob, a);
    assertEquals(1, hits.size());
    assertEquals(3, hits.get(0).size());
    assertEquals(alpha, hits.get(0).required("note").asLong());
    assertEquals("A", hits.get(0).required("text").asText());
    assertEquals("alpha.txt", hits.get(0).required("title").asText());
    var second = search(bob, b);
    assertEquals(1, second.size());
    assertEquals(beta, second.get(0).required("note").asLong());
    call(alice, "DELETE", a.path() + "/notes/" + alpha, null, 200);
    assertEquals("READY", state(other));
    assertTrue(search(bob, a).isEmpty());
    call(alice, "DELETE", a.path() + "/notes/" + pending, null, 200);
    call(alice, "DELETE", a.path() + "/members/" + bob.id(), null, 200);
    call(bob, "POST", a.path() + "/sources", Map.of("query", "Java"), 403);
    assertEquals(1, search(bob, b).size());
  }

  @Test
  void resumeWithoutSecondUpload() throws Exception {
    long id = process(a, "resume", "processing");
    int uploads = stub.uploads.get();
    stub.status = "completed";
    index.process(id);
    assertEquals("READY", state(id));
    assertEquals(uploads, stub.uploads.get());
  }

  @Test
  void deadlineSurvivesPolling() throws Exception {
    long id = process(a, "slow", "processing");
    assertEquals("PENDING", state(id));
    int uploads = stub.uploads.get();
    await()
        .pollInterval(Duration.ofMillis(300))
        .atMost(Duration.ofSeconds(5))
        .until(
            () -> {
              index.process(id);
              return "FAILED".equals(state(id));
            });
    assertEquals(uploads, stub.uploads.get());
    assertEquals(0, db.queryForObject("select attempts from notes where id=?", Integer.class, id));
  }
}
