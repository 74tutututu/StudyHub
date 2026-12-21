package hub;

import static org.junit.jupiter.api.Assertions.*;

import org.junit.jupiter.api.Test;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

class AuthTest extends HttpTestBase {
  @Test
  @org.junit.jupiter.api.extension.ExtendWith(
      org.springframework.boot.test.system.OutputCaptureExtension.class)
  void invalidPasswordStaysOutOfLogs(org.springframework.boot.test.system.CapturedOutput logs)
      throws Exception {
    for (var action : java.util.List.of("register", "login"))
      auth(action, unique("User"), "xTest9", 400);
    assertFalse(logs.getAll().contains("xTest9"));
  }

  @Test
  void loginAndBearer() throws Exception {
    String name = unique("Alice");
    var created = auth("register", name, PASSWORD, 200);
    var login = auth("login", name, PASSWORD, 200);
    assertEquals(created.required("id"), login.required("id"));
    for (var account : java.util.List.of(created, login)) {
      assertEquals(name, account.required("name").asText());
      var user = new User(account.required("id").asLong(), account.required("token").asText());
      assertTrue(user.id() > 0);
      assertTrue(call(user, "GET", COURSES, null, 200).isArray());
    }
    String hash = db.queryForObject("select hash from users where name=?", String.class, name);
    assertNotEquals(PASSWORD, hash);
    assertTrue(new BCryptPasswordEncoder().matches(PASSWORD, hash));
    auth("register", name, PASSWORD, 409);
    auth("login", name, "wrong-test-pass", 401);
    call(null, "GET", COURSES, null, 401);
    call(new User(0, "invalid"), "GET", COURSES, null, 401);
  }

  @Test
  void bothEndpointsEnforceUtf8Limit() throws Exception {
    var name = unique("Bob");
    var limit = "汉".repeat(24);
    for (String action : java.util.List.of("register", "login")) {
      auth(action, "!", PASSWORD, 400);
      auth(action, name, "short", 400);
      auth(action, name, limit, 200);
      auth(action, name, limit + "a", 400);
    }
  }
}
