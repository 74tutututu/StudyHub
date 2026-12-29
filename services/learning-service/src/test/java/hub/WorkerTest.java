package hub;

import static org.awaitility.Awaitility.await;
import static org.junit.jupiter.api.Assertions.*;

import java.time.Duration;
import java.util.Map;
import java.util.concurrent.*;
import org.apache.activemq.broker.BrokerService;
import org.apache.activemq.command.ActiveMQQueue;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.core.env.Environment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jms.core.JmsTemplate;
import org.springframework.test.context.*;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.transaction.support.TransactionTemplate;

class WorkerTest extends HttpTestBase {
  // Observe the worker thread before entering the synchronous HTTP client.
  @TestConfiguration
  static class Probe {
    @Bean
    @Primary
    ObservedClient observedClient(JdbcTemplate db, Environment env) {
      return new ObservedClient(db, env);
    }
  }

  static class ObservedClient extends WeKnoraClient {
    volatile boolean transactionActive = true;

    ObservedClient(JdbcTemplate db, Environment env) {
      super(db, env);
    }

    @Override
    synchronized void process(long id) throws Exception {
      transactionActive = TransactionSynchronizationManager.isActualTransactionActive();
      super.process(id);
    }
  }

  @Autowired ObservedClient observed;
  static KnowledgeStub stub;
  @Autowired BrokerService broker;
  @Autowired JmsTemplate bus;
  @Autowired TransactionTemplate tx;

  @DynamicPropertySource
  static void live(DynamicPropertyRegistry r) throws Exception {
    stub = new KnowledgeStub();
    stub.configure(r);
    r.add("worker", () -> "true");
    r.add("worker.poll-ms", () -> "40");
    r.add("worker.retry-ms", () -> "120");
  }

  @AfterAll
  static void stop() {
    stub.close();
  }

  String state(long id) {
    return db.queryForObject("select state from notes where id=?", String.class, id);
  }

  void duplicate(long id) throws Exception {
    var stats = broker.getDestination(new ActiveMQQueue("index.notes")).getDestinationStatistics();
    long count = stats.getEnqueues().getCount();
    tx.executeWithoutResult(s -> bus.convertAndSend("index.notes", Long.toString(id)));
    await().atMost(Duration.ofSeconds(5)).until(() -> stats.getDequeues().getCount() == count + 1);
  }

  @Test
  void uploadReturnsWhileParsingAndDuplicateDeliveryIsHarmless() throws Exception {
    var user = register("owner");
    var c = course(user);
    int uploads = stub.uploads.get();
    stub.block(KnowledgeStub.Stage.POLL);
    stub.errors = 0;
    long id;
    try {
      long start = System.nanoTime();
      id = upload(user, c, "async.txt", "Java".getBytes(), 200).required("id").asLong();
      long elapsed = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - start);
      assertTrue(stub.entered.await(5, TimeUnit.SECONDS));
      assertFalse(observed.transactionActive);
      // A second connection can see the committed note while remote parsing is blocked.
      assertEquals("QUEUED", state(id));
      assertEquals(
          "doc" + (uploads + 1),
          db.queryForObject("select remote_id from notes where id=?", String.class, id));
      System.out.printf("HTTP %d ms, index.notes payload %d, QUEUED while parsing%n", elapsed, id);
    } finally {
      stub.release.countDown();
    }
    await().atMost(Duration.ofSeconds(5)).until(() -> "READY".equals(state(id)));
    duplicate(id);
    stub.hits = "{\"knowledge_id\":\"doc" + (uploads + 1) + "\",\"content\":\"Java\"}";
    var hits =
        call(user, "POST", c.path() + "/sources", Map.of("query", "Java"), 200).required("sources");
    assertEquals(1, hits.size());
    assertEquals(id, hits.get(0).required("note").asLong());
    call(user, "DELETE", c.path() + "/notes/" + id, null, 200);
    duplicate(id);
    assertEquals(0, db.queryForObject("select count(*) from notes where id=?", Integer.class, id));
    assertEquals(uploads + 1, stub.uploads.get());
  }

  Map<String, Object> indexingFields(long id) {
    return db.queryForMap(
        "select c.kb,n.remote_id,n.parse_deadline,n.state,n.attempts,n.due,n.body"
            + " from notes n join courses c on c.id=n.course where n.id=?",
        id);
  }

  @ParameterizedTest
  @CsvSource({"CREATE,0,0,0", "UPLOAD,0,1,0", "POLL,0,1,1", "POLL,1,1,1"})
  void archiveDuringIndexingStopsFurtherWork(
      KnowledgeStub.Stage stage, int errors, int uploads, int polls) throws Exception {
    var owner = register("owner");
    var c = course(owner);
    int previousLibraries = stub.libraries.get();
    int previousUploads = stub.uploads.get();
    stub.polls.set(0);
    stub.errors = errors;
    stub.block(stage);
    long id;
    Map<String, Object> before;
    try {
      id = upload(owner, c, "archive.txt", "test".getBytes(), 200).required("id").asLong();
      assertTrue(stub.entered.await(5, TimeUnit.SECONDS));
      assertFalse(observed.transactionActive);
      call(owner, "DELETE", c.path(), null, 200);
      before = indexingFields(id);
      assertEquals("QUEUED", before.get("state"));
    } finally {
      stub.release.countDown();
    }
    // Wait for acknowledgement of both the blocked delivery and a post-archive duplicate.
    duplicate(id);
    assertAll(
        () -> assertFalse(stub.timedOut, "archive must finish before the HTTP response"),
        () -> assertEquals(previousLibraries + 1, stub.libraries.get()),
        () -> assertEquals(previousUploads + uploads, stub.uploads.get()),
        () -> assertEquals(polls, stub.polls.get()),
        () -> assertEquals(before, indexingFields(id)));
  }

  @ParameterizedTest
  @CsvSource({"2,READY", "3,FAILED"})
  void retriesFromDatabase(int failures, String expected) throws Exception {
    var user = register("owner");
    var c = course(user);
    stub.polls.set(0);
    stub.errors = failures;
    int uploads = stub.uploads.get();
    long id = upload(user, c, "retry.txt", "test".getBytes(), 200).required("id").asLong();
    await().atMost(Duration.ofSeconds(6)).until(() -> expected.equals(state(id)));
    assertEquals(
        failures, db.queryForObject("select attempts from notes where id=?", Integer.class, id));
    duplicate(id);
    await()
        .during(Duration.ofMillis(500))
        .atMost(Duration.ofSeconds(3))
        .until(() -> stub.polls.get() == 3);
    assertEquals(uploads + 1, stub.uploads.get());
    System.out.printf("note=%d attempts=%d state=%s polls=3%n", id, failures, expected);
  }
}
