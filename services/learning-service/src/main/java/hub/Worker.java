package hub;

import jakarta.jms.*;
import org.apache.activemq.ActiveMQConnectionFactory;
import org.apache.activemq.broker.BrokerService;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(name = "worker", matchIfMissing = true)
class Worker {
  final JdbcTemplate db;
  final WeKnoraClient index;
  final ActiveMQConnectionFactory factory;
  final long retryMs;

  Worker(
      JdbcTemplate db,
      WeKnoraClient index,
      BrokerService broker,
      @org.springframework.beans.factory.annotation.Value("${worker.retry-ms:10000}")
          long retryMs) {
    this.retryMs = retryMs;
    this.db = db;
    this.index = index;
    factory = new ActiveMQConnectionFactory(broker.getVmConnectorURI() + "?create=false");
  }

  @Scheduled(fixedDelayString = "${worker.poll-ms:1500}")
  void poll() throws JMSException {
    try (var connection = factory.createConnection();
        var session = connection.createSession(false, Session.CLIENT_ACKNOWLEDGE);
        var consumer = session.createConsumer(session.createQueue("index.notes"))) {
      connection.start();
      for (int i = 0; i < 10; i++) {
        var msg = (TextMessage) consumer.receive(100);
        if (msg == null) break;
        run(Long.parseLong(msg.getText()));
        msg.acknowledge();
      }
    }
    for (long id :
        db.queryForList(
            "select n.id from notes n join courses c on c.id=n.course where c.deleted_at is null"
                + " and n.state='PENDING' and n.due<=now() order by n.due limit 10",
            Long.class)) run(id);
  }

  void run(long id) {
    try {
      index.process(id);
    } catch (Exception ex) {
      org.slf4j.LoggerFactory.getLogger(Worker.class)
          .warn("Index task {} failed: {}", id, ex.getClass().getSimpleName());
      db.update(
          "update notes set state=case when attempts>=2 then 'FAILED' else 'PENDING'"
              + " end,attempts=attempts+1,due=now()+? * interval '1 millisecond' where id=? and"
              + " state in ('QUEUED','PENDING')",
          retryMs,
          id);
    }
  }
}
