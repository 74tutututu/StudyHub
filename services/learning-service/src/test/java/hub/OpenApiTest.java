package hub;

import static org.junit.jupiter.api.Assertions.*;

import java.util.List;
import org.junit.jupiter.api.Test;

class OpenApiTest extends HttpTestBase {
  @Test
  void publicDocsDescribeRealAuthenticationAndUploadContract() throws Exception {
    send(null, "GET", "/swagger-ui/index.html", null, null, 200);
    var spec = call(null, "GET", "/v3/api-docs", null, 200);
    var scheme = spec.at("/components/securitySchemes/bearerAuth");
    assertEquals("http", scheme.path("type").asText());
    assertEquals("bearer", scheme.path("scheme").asText());
    assertEquals("JWT", scheme.path("bearerFormat").asText());
    assertTrue(spec.path("security").isEmpty());
    var paths = spec.required("paths");
    for (String action : List.of("register", "login")) {
      var op = paths.required("/api/auth/" + action).required("post");
      assertTrue(op.path("security").isEmpty());
      assertTrue(op.required("responses").has("200"));
    }
    for (String path :
        List.of("", "/join", "/{id}/notes", "/{id}/access", "/{id}/sources", "/{id}/members")) {
      assertTrue(paths.has(COURSES + path));
    }
    paths
        .fields()
        .forEachRemaining(
            entry -> {
              if (entry.getKey().startsWith(COURSES))
                entry
                    .getValue()
                    .forEach(
                        op -> {
                          assertTrue(op.at("/security/0/bearerAuth").isArray(), entry.getKey());
                          assertFalse(op.path("summary").asText().isBlank());
                          assertTrue(op.required("responses").has("200"));
                          assertTrue(op.required("responses").has("401"));
                        });
            });
    assertTrue(paths.required(COURSES + "/{id}").has("patch"));
    assertTrue(paths.required(COURSES + "/{id}").has("delete"));
    assertTrue(paths.required(COURSES + "/{id}/owner").has("put"));
    var upload = paths.required(COURSES + "/{id}/notes").required("post");
    var form =
        upload
            .required("requestBody")
            .required("content")
            .required("multipart/form-data")
            .required("schema");
    assertEquals("binary", form.at("/properties/file/format").asText());
    assertEquals("file", form.at("/required/0").asText());
    for (String code : List.of("400", "403", "409", "413"))
      assertTrue(upload.required("responses").has(code));
  }
}
