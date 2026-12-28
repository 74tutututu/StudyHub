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
  void onlyOwnerCanRenameAndTransferToAnotherMember() throws Exception {
    var a = register("Alice");
    var b = register("Bob");
    var guest = register("Guest");
    var c = course(a);
    join(b, c);
    String path = c.path();
    for (var u : List.of(b, guest)) {
      call(u, "PATCH", path, Map.of("title", "Other"), 403);
      call(u, "PUT", path + "/owner", Map.of("student", b.id()), 403);
      call(u, "DELETE", path, null, 403);
    }
    for (var title : List.of("   ", "x".repeat(101)))
      call(a, "PATCH", path, Map.of("title", title), 400);
    call(a, "PATCH", path, Map.of("title", "  Networks  "), 200);
    assertEquals("Networks", call(b, "GET", COURSES, null, 200).at("/0/title").asText());
    for (var invalid : List.of(a.id(), guest.id(), 0L))
      call(a, "PUT", path + "/owner", Map.of("student", invalid), 400);
    call(a, "PUT", path + "/owner", Map.of("student", b.id()), 200);
    assertTrue(call(a, "GET", COURSES, null, 200).at("/0/code").isNull());
    var row = call(b, "GET", COURSES, null, 200).required(0);
    assertEquals(b.id(), row.required("owner").asLong());
    String code = row.required("code").asText("");
    assertFalse(code.isBlank());
    assertNotEquals(c.code(), code);
    call(guest, "POST", COURSES + "/join", Map.of("code", c.code()), 404);
    join(guest, new Course(c.id(), code));
    call(a, "DELETE", path, null, 403);
    call(b, "DELETE", path + "/members/" + b.id(), null, 403);
    call(a, "DELETE", path + "/members/" + a.id(), null, 200);
    denied(a, c);
    call(b, "PATCH", path, Map.of("title", "Lab"), 200);
  }

  @Test
  void archiveRevokesEveryMemberAndInviteButRetainsNotes() throws Exception {
    var a = register("Alice");
    var b = register("Bob");
    var c = course(a);
    join(b, c);
    long note = upload(b, c, "kept.txt", new byte[] {65}, 200).required("id").asLong();
    call(a, "DELETE", c.path(), null, 200);
    for (var u : List.of(a, b)) {
      assertTrue(call(u, "GET", COURSES, null, 200).isEmpty());
      denied(u, c);
      call(u, "GET", c.path() + "/notes/" + note, null, 403);
      call(u, "POST", COURSES + "/join", Map.of("code", c.code()), 404);
    }
    call(a, "DELETE", c.path(), null, 403);
    assertEquals("QUEUED", db.queryForObject("select state from notes where id=?", String.class, note));
    var other = course(a);
    join(b, other);
    call(b, "GET", other.path() + "/access", null, 200);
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
