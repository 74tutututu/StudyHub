package hub;

import static org.junit.jupiter.api.Assertions.*;

import java.util.*;
import org.apache.activemq.broker.BrokerService;
import org.apache.activemq.command.ActiveMQQueue;
import org.apache.pdfbox.pdmodel.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

class NotesTest extends HttpTestBase {
  @Autowired BrokerService broker;

  @Test
  void filesRoundTripAndRespectCourseAndAuthor() throws Exception {
    var alice = register("Alice");
    var bob = register("Bob");
    var charlie = register("Charlie");
    var a = course(alice);
    var b = course(alice);
    join(bob, a);
    join(charlie, a);
    var pdf = new java.io.ByteArrayOutputStream();
    try (var doc = new PDDocument()) {
      doc.addPage(new PDPage());
      doc.save(pdf);
    }
    for (var file :
        Map.of(
                "a.pdf",
                pdf.toByteArray(),
                "b.md",
                "# heading".getBytes(),
                "c.txt",
                "资料".getBytes(java.nio.charset.StandardCharsets.UTF_8))
            .entrySet()) {
      var name = file.getKey();
      var bytes = file.getValue();
      var id = upload(bob, a, name, bytes, 200).required("id").asLong();
      var path = "/notes/" + id;
      assertArrayEquals(bytes, send(alice, "GET", a.path() + path, null, null, 200).body());
      upload(alice, b, name, bytes, 200);
      for (var method : List.of("GET", "DELETE")) call(alice, method, b.path() + path, null, 404);
      call(charlie, "DELETE", a.path() + path, null, 403);
      call(name.endsWith(".md") ? bob : alice, "DELETE", a.path() + path, null, 200);
      call(bob, "GET", a.path() + path, null, 404);
    }
  }

  @Test
  void rejectedFilesCreateNoNotesOrJobs() throws Exception {
    var user = register("owner");
    var c = course(user);
    var stats =
        broker
            .getDestination(new ActiveMQQueue("index.notes"))
            .getDestinationStatistics()
            .getEnqueues();
    long before = stats.getCount();
    int limit = 10 * 1024 * 1024;
    upload(user, c, "limit.txt", new byte[limit], 200);
    assertEquals(before + 1, stats.getCount());
    upload(user, c, "limit.txt", new byte[] {1}, 409);
    upload(user, c, "empty.txt", new byte[0], 400);
    upload(user, c, "other.exe", new byte[] {1}, 400);
    upload(user, c, "large.txt", new byte[limit + 1], 413);
    upload(user, c, "larger.txt", new byte[limit * 2], 413);
    assertEquals(before + 1, stats.getCount());
    assertEquals(
        1, db.queryForObject("select count(*) from notes where course=?", Integer.class, c.id()));
  }
}
