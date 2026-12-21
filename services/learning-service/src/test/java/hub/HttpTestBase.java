package hub;

import static org.junit.jupiter.api.Assertions.*;

import com.fasterxml.jackson.databind.*;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.*;
import org.testcontainers.containers.PostgreSQLContainer;

@DirtiesContext
@SpringBootTest(
    webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
    properties = {"worker=false", "MODE=offline", "JWT_SECRET=01234567890123456789012345678901"})
abstract class HttpTestBase {
  static final PostgreSQLContainer<?> pg =
      new PostgreSQLContainer<>("postgres:16-alpine")
          .withUsername("learning")
          .withCommand("postgres", "-c", "max_prepared_transactions=100");

  @DynamicPropertySource
  static void config(DynamicPropertyRegistry r) {
    pg.start();
    r.add("DB_URL", pg::getJdbcUrl);
    r.add("DB_PASSWORD", pg::getPassword);
  }

  @LocalServerPort int port;
  @Autowired JdbcTemplate db;
  @Autowired ObjectMapper json;
  final HttpClient client = HttpClient.newHttpClient();
  static final String COURSES = "/api/courses";
  static final String PASSWORD = "test-only-pass";

  record User(long id, String token) {}

  HttpResponse<byte[]> send(
      User user, String method, String path, String type, byte[] bytes, int status)
      throws Exception {
    var req =
        HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
            .timeout(Duration.ofSeconds(20));
    if (user != null) req.header("Authorization", "Bearer " + user.token());
    if (type != null) req.header("Content-Type", type);
    var response =
        client.send(
            req.method(
                    method,
                    bytes == null
                        ? HttpRequest.BodyPublishers.noBody()
                        : HttpRequest.BodyPublishers.ofByteArray(bytes))
                .build(),
            HttpResponse.BodyHandlers.ofByteArray());
    assertEquals(status, response.statusCode(), method + " " + path);
    return response;
  }

  JsonNode call(User user, String method, String path, Object body, int status) throws Exception {
    var bytes =
        send(
                user,
                method,
                path,
                body == null ? null : "application/json",
                body == null ? null : json.writeValueAsBytes(body),
                status)
            .body();
    return json.readTree(bytes);
  }

  JsonNode auth(String action, String name, String password, int status) throws Exception {
    var result =
        call(
            null,
            "POST",
            "/api/auth/" + action,
            Map.of("name", name, "password", password),
            status);
    assertFalse(
        result.has("hash") || result.has("password") || result.toString().contains(password));
    if (status != 200) assertFalse(result.has("token"));
    return result;
  }

  String unique(String prefix) {
    return prefix + UUID.randomUUID().toString().substring(0, 8);
  }

  User register(String name) throws Exception {
    var r = auth("register", unique(name), PASSWORD, 200);
    return new User(r.required("id").asLong(), r.required("token").asText());
  }
}
