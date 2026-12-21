package hub;

import static org.junit.jupiter.api.Assertions.*;

import org.apache.activemq.ActiveMQConnectionFactory;
import org.apache.activemq.broker.BrokerService;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.*;
import org.testcontainers.containers.PostgreSQLContainer;

@org.springframework.test.annotation.DirtiesContext
@SpringBootTest(properties = {"worker=false", "JWT_SECRET=01234567890123456789012345678901"})
class TransactionTest {
  static final PostgreSQLContainer<?> pg =
      new PostgreSQLContainer<>("postgres:16-alpine")
          .withUsername("learning")
          .withCommand("postgres", "-c", "max_prepared_transactions=100");

  @DynamicPropertySource
  static void config(DynamicPropertyRegistry r) {
    pg.start();
    String broker = "test-" + java.util.UUID.randomUUID();
    r.add("broker.name", () -> broker);
    r.add("broker.directory", () -> "target/" + broker);
    r.add("DB_URL", pg::getJdbcUrl);
    r.add("DB_PASSWORD", pg::getPassword);
  }

  @Autowired JdbcTemplate db;
  @Autowired UploadQueue uploads;
  @Autowired BrokerService broker;
  @Autowired WeKnoraClient index;

  @Test
  void rollbackCommitAndRedelivery() throws Exception {
    db.update("insert into users(name,hash) values('test','test')");
    db.update("insert into courses(title,owner,code) values('test',1,'test')");
    try (var con =
            new ActiveMQConnectionFactory(broker.getVmConnectorURI() + "?create=false")
                .createConnection();
        var session = con.createSession(false, 1);
        var consumer = session.createConsumer(session.createQueue("index.notes"))) {
      con.start();
      byte[] bytes = "JMS delivers events".getBytes();
      assertThrows(IllegalStateException.class, () -> uploads.enqueue(1, 1, "a.txt", bytes, true));
      assertEquals(0, db.queryForObject("select count(*) from notes", Integer.class));
      assertNull(consumer.receive(500));
      long id = uploads.enqueue(1, 1, "a.txt", bytes, false);
      assertEquals("" + id, consumer.receive(2000).getBody(String.class));
      index.process(id);
      index.process(id);
      assertEquals(1, index.search(1, "JMS", false).size());
      assertTrue(index.search(1, "absent", false).isEmpty());
      assertTrue(index.search(2, "JMS", false).isEmpty());
    }
  }
}
