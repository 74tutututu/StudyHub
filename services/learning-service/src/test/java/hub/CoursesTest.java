package hub;

import static org.junit.jupiter.api.Assertions.*;

import java.util.*;
import org.junit.jupiter.api.Test;

class CoursesTest extends HttpTestBase {
  void denied(User u, Course c) throws Exception {
    for (String path : List.of("/members", "/access", "/notes"))
      call(u, "GET", c.path() + path, null, 403);
    call(u, "POST", c.path() + "/sources", Map.of("query", "text"), 403);
    upload(u, c, "test.txt", new byte[] {1}, 403);
  }

  @Test
  void membershipIsCheckedOnEveryRequest() throws Exception {
    var alice = register("Alice");
    var bob = register("Bob");
    var charlie = register("Charlie");
    var c = course(alice);
    String members = c.path() + "/members";
    assertEquals(
        alice.id(), call(alice, "GET", members, null, 200).required(0).required("id").asLong());
    call(bob, "POST", COURSES + "/join", Map.of("code", "wrong"), 404);
    join(bob, c);
    join(bob, c);
    assertEquals(2, call(bob, "GET", members, null, 200).size());
    assertTrue(call(bob, "GET", COURSES, null, 200).required(0).required("code").isNull());
    assertEquals(
        bob.id(), call(bob, "GET", c.path() + "/access", null, 200).required("user").asLong());
    denied(charlie, c);
    join(charlie, c);
    for (var target : List.of(alice, charlie))
      call(bob, "DELETE", members + "/" + target.id(), null, 403);
    call(alice, "DELETE", members + "/" + alice.id(), null, 403);
    call(charlie, "DELETE", members + "/" + charlie.id(), null, 200);
    denied(charlie, c);
    var id = upload(alice, c, "example.txt", new byte[] {1}, 200).required("id").asLong();
    call(alice, "DELETE", members + "/" + bob.id(), null, 200);
    assertTrue(call(bob, "GET", COURSES, null, 200).isEmpty());
    denied(bob, c);
    call(bob, "GET", c.path() + "/notes/" + id, null, 403);
  }
}
