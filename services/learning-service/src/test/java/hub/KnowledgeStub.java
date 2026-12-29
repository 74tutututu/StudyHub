package hub;

import com.sun.net.httpserver.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.test.context.DynamicPropertyRegistry;

class KnowledgeStub implements AutoCloseable {
  final AtomicInteger uploads = new AtomicInteger(),
      polls = new AtomicInteger(),
      libraries = new AtomicInteger();
  volatile int errors;
  volatile String status = "completed";
  volatile String hits = "";

  enum Stage {
    CREATE,
    UPLOAD,
    POLL
  }

  private volatile Stage blocked;
  volatile boolean timedOut;
  volatile CountDownLatch entered = new CountDownLatch(0), release = new CountDownLatch(0);

  void block(Stage stage) {
    entered = new CountDownLatch(1);
    release = new CountDownLatch(1);
    timedOut = false;
    blocked = stage;
  }

  private void pause(Stage stage) throws IOException {
    if (blocked != stage) return;
    entered.countDown();
    try {
      if (!release.await(15, TimeUnit.SECONDS)) {
        timedOut = true;
        throw new IOException("gate timeout");
      }
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw new IOException(e);
    }
  }

  private final HttpServer server;

  KnowledgeStub() throws IOException {
    server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
    server.createContext("/api/v1/", this::handle);
    server.start();
  }

  void configure(DynamicPropertyRegistry r) {
    r.add("MODE", () -> "live");
    r.add("WEKNORA_URL", () -> "http://127.0.0.1:" + server.getAddress().getPort());
    for (String key : java.util.List.of("WEKNORA_KEY", "SUMMARY_ID", "EMBEDDING_ID"))
      r.add(key, () -> "stub");
  }

  void handle(HttpExchange exchange) throws IOException {
    try (exchange) {
      exchange.getRequestBody().transferTo(OutputStream.nullOutputStream());
      var path = exchange.getRequestURI().getPath();
      String data;
      if (path.endsWith("/knowledge-bases")) {
        data = "{\"id\":\"kb" + libraries.incrementAndGet() + "\"}";
        pause(Stage.CREATE);
      } else if (path.endsWith("/knowledge/file")) {
        data = "{\"id\":\"doc" + uploads.incrementAndGet() + "\"}";
        pause(Stage.UPLOAD);
      } else if (path.endsWith("/hybrid-search")) data = "[" + hits + "]";
      else if (path.matches("/api/v1/knowledge/doc[0-9]+")) {
        if (exchange.getRequestMethod().equals("DELETE")) {
          exchange.sendResponseHeaders(204, -1);
          return;
        }
        int poll = polls.incrementAndGet();
        pause(Stage.POLL);
        if (poll <= errors) {
          exchange.sendResponseHeaders(503, -1);
          return;
        }
        data = "{\"parse_status\":\"" + status + "\"}";
      } else {
        exchange.sendResponseHeaders(404, -1);
        return;
      }
      var body = ("{\"data\":" + data + "}").getBytes(StandardCharsets.UTF_8);
      exchange.getResponseHeaders().set("Content-Type", "application/json");
      exchange.sendResponseHeaders(200, body.length);
      exchange.getResponseBody().write(body);
    }
  }

  public void close() {
    release.countDown();
    server.stop(0);
  }
}
