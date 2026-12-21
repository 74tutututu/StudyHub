package hub;

import static org.junit.jupiter.api.Assertions.*;

import jakarta.jms.Connection;
import jakarta.jms.JMSException;
import jakarta.jms.MessageConsumer;
import jakarta.jms.Session;
import java.sql.DriverManager;
import java.util.*;
import org.apache.activemq.ActiveMQConnectionFactory;
import org.apache.activemq.broker.BrokerService;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;

class TransactionTest extends HttpTestBase {
  @Autowired UploadQueue uploads;
  @Autowired BrokerService broker;
  @Autowired WeKnoraClient index;
  User user;
  Course course;
  Connection connection;
  MessageConsumer consumer;

  @BeforeEach
  void setup() throws Exception {
    user = register("Owner");
    course = course(user);
    connection =
        new ActiveMQConnectionFactory(broker.getVmConnectorURI() + "?create=false")
            .createConnection();
    var session = connection.createSession(false, Session.AUTO_ACKNOWLEDGE);
    consumer = session.createConsumer(session.createQueue("index.notes"));
    connection.start();
    assertNull(consumer.receive(200));
    assertTrue(visible().isEmpty());
  }

  @AfterEach
  void close() throws JMSException {
    if (connection != null) connection.close();
  }

  List<Long> visible() throws Exception {
    try (var independent =
            DriverManager.getConnection(pg.getJdbcUrl(), pg.getUsername(), pg.getPassword());
        var query = independent.prepareStatement("select id from notes where course=?")) {
      query.setLong(1, course.id());
      try (var rows = query.executeQuery()) {
        List<Long> ids = new ArrayList<>();
        while (rows.next()) ids.add(rows.getLong(1));
        return ids;
      }
    }
  }

  long commit() throws Exception {
    long id =
        uploads.enqueue(
            course.id(), user.id(), "saved.txt", "JMS delivers events".getBytes(), false);
    assertEquals(List.of(id), visible());
    var message = consumer.receive(3000);
    assertNotNull(message);
    assertEquals(Long.toString(id), message.getBody(String.class));
    assertNull(consumer.receive(500));
    System.out.printf("commit: rows 0 -> 1, index.notes payload %d, no extra message%n", id);
    return id;
  }

  @Test
  void commitBoth() throws Exception {
    commit();
  }

  @Test
  void rollbackBoth() throws Exception {
    long previous = commit();
    var failure =
        assertThrows(
            IllegalStateException.class,
            () -> uploads.enqueue(course.id(), user.id(), "rollback.txt", new byte[] {1}, true));
    assertEquals("rollback demo", failure.getMessage());
    assertEquals(List.of(previous), visible());
    assertNull(consumer.receive(1000));
    System.out.printf(
        "rollback after send: rows 1 -> 1 (kept %d), no message within 1000 ms%n", previous);
  }

  @Test
  void duplicateProcessing() throws Exception {
    long id = commit();
    index.process(id);
    index.process(id);
    assertEquals(1, index.search(course.id(), "JMS", false).size());
    assertTrue(index.search(course.id(), "absent", false).isEmpty());
    assertTrue(index.search(course(user).id(), "JMS", false).isEmpty());
  }
}
