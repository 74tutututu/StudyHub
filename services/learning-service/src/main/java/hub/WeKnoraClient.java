package hub;

import static org.springframework.http.HttpStatus.*;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Duration;
import java.util.*;
import org.apache.pdfbox.Loader;
import org.apache.pdfbox.text.PDFTextStripper;
import org.springframework.core.env.Environment;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.server.ResponseStatusException;

@Service
class WeKnoraClient {
  final JdbcTemplate db;
  final Environment env;
  final RestClient api;
  final int parseTimeoutSeconds;

  WeKnoraClient(JdbcTemplate db, Environment e) {
    this.db = db;
    env = e;
    parseTimeoutSeconds = e.getProperty("WEKNORA_PARSE_TIMEOUT_SECONDS", Integer.class, 600);
    if (parseTimeoutSeconds < 1)
      throw new IllegalArgumentException("WEKNORA_PARSE_TIMEOUT_SECONDS must be positive");
    var f = new SimpleClientHttpRequestFactory();
    f.setConnectTimeout(Duration.ofSeconds(4));
    f.setReadTimeout(Duration.ofSeconds(30));
    api =
        "live".equals(e.getProperty("MODE"))
            ? RestClient.builder()
                .requestFactory(f)
                .baseUrl(e.getRequiredProperty("WEKNORA_URL") + "/api/v1")
                .defaultHeader("X-API-Key", e.getRequiredProperty("WEKNORA_KEY"))
                .build()
            : null;
  }

  static String remoteId(JsonNode node) {
    String id = node.path("data").path("id").asText("");
    if (id.isBlank()) throw new IllegalStateException("Missing knowledge id");
    return id;
  }

  // Lock only for the duration of each SQL statement. A concurrent archive takes the
  // same course row for update, so a late write must recheck deleted_at after waiting.
  static final String ACTIVE_TASK =
      " where id=? and state in ('QUEUED','PENDING')"
          + " and exists (select 1 from courses c where c.id=notes.course"
          + " and c.deleted_at is null for share)";

  private boolean active(long id) {
    return Boolean.TRUE.equals(
        db.queryForObject("select exists(select 1 from notes" + ACTIVE_TASK + ")", Boolean.class, id));
  }

  synchronized void process(long id) throws Exception {
    var rows =
        db.queryForList(
            "select n.*,c.kb from notes n join courses c on c.id=n.course"
                + " where n.id=? and c.deleted_at is null and state in"
                + " ('QUEUED','PENDING')",
            id);
    if (rows.isEmpty()) return;
    var n = rows.get(0);
    String name = (String) n.get("title");
    byte[] bytes = (byte[]) n.get("content");
    if (api == null) {
      String text;
      if (name.toLowerCase().endsWith(".pdf")) {
        try (var pdf = Loader.loadPDF(bytes)) {
          text = new PDFTextStripper().getText(pdf);
        }
      } else text = new String(bytes, java.nio.charset.StandardCharsets.UTF_8);
      if (text.isBlank()) throw new IllegalArgumentException("Empty text");
      db.update(
          "update notes set state='READY',body=?" + ACTIVE_TASK, text.replace("\0", ""), id);
      return;
    }
    String kb = (String) n.get("kb"), remote = (String) n.get("remote_id");
    if (kb == null) {
      kb =
          remoteId(
              api.post()
                  .uri("/knowledge-bases")
                  .body(
                      Map.of(
                          "name",
                          "StudyHub-" + n.get("course"),
                          "type",
                          "document",
                          "embedding_model_id",
                          env.getRequiredProperty("EMBEDDING_ID"),
                          "summary_model_id",
                          env.getRequiredProperty("SUMMARY_ID")))
                  .retrieve()
                  .body(JsonNode.class));
      if (db.update("update courses set kb=? where id=? and deleted_at is null", kb, n.get("course"))
          == 0) return;
    }
    if (remote == null) {
      var form = new LinkedMultiValueMap<String, Object>();
      form.add(
          "file",
          new ByteArrayResource(bytes) {
            public String getFilename() {
              return name;
            }
          });
      if (!active(id)) return;
      remote =
          remoteId(
              api.post()
                  .uri("/knowledge-bases/{kb}/knowledge/file", kb)
                  .body(form)
                  .retrieve()
                  .body(JsonNode.class));
    }
    // Persist once, including legacy uploads. Polls and restarts must not reset the clock.
    if (n.get("parse_deadline") == null) {
      int saved =
          db.update(
              "update notes set remote_id=?, parse_deadline=now()+? * interval '1 second'"
                  + ACTIVE_TASK
                  + " and parse_deadline is null",
              remote,
              parseTimeoutSeconds,
              id);
      if (saved == 0) return;
    } else if (db.update(
            "update notes set state='FAILED'" + ACTIVE_TASK + " and parse_deadline<=now()", id)
        > 0) {
      return;
    }
    if (!active(id)) return;
    String status =
        api.get()
            .uri("/knowledge/{id}", remote)
            .retrieve()
            .body(JsonNode.class)
            .path("data")
            .path("parse_status")
            .asText();
    String state =
        switch (status) {
          case "completed" -> "READY";
          case "failed" -> "FAILED";
          default -> "PENDING";
        };
    db.update(
        """
        update notes set state=case when parse_deadline<=now() then 'FAILED' else ? end,
        due=least(parse_deadline,now()+interval '5 seconds')
        """ + ACTIVE_TASK,
        state,
        id);
  }

  synchronized void delete(long course, long note, long user, long owner) {
    var rows =
        db.queryForList("select author,remote_id from notes where id=? and course=?", note, course);
    if (rows.isEmpty()) throw new ResponseStatusException(NOT_FOUND);
    var row = rows.get(0);
    if (user != owner && user != (long) row.get("author"))
      throw new ResponseStatusException(FORBIDDEN);
    if (row.get("remote_id") != null) {
      if (api == null) throw new ResponseStatusException(CONFLICT);
      api.delete().uri("/knowledge/{id}", row.get("remote_id")).retrieve().toBodilessEntity();
    }
    db.update("delete from notes where id=?", note);
  }

  record Source(String title, String text, long note) {}

  static int score(String query, String line) {
    var lower = line.toLowerCase(Locale.ROOT);
    return (int)
            Arrays.stream(query.toLowerCase(Locale.ROOT).split("[^a-z0-9]+"))
                .filter(w -> w.length() >= 2 && lower.contains(w))
                .distinct()
                .count()
        + (int)
            query
                .codePoints()
                .filter(c -> Character.isIdeographic(c) && line.indexOf(c) >= 0)
                .distinct()
                .count();
  }

  List<Source> search(long course, String query, boolean exam) {
    if (query == null || query.isBlank() || query.length() > 500)
      throw new ResponseStatusException(BAD_REQUEST);
    var docs =
        db.queryForList(
            "select id,title,remote_id,body from notes where course=? and state='READY' order by id"
                + " desc",
            course);
    if (docs.isEmpty()) return List.of();
    var result = new ArrayList<Source>();
    if (api == null) {
      for (var doc : docs) {
        var text = (String) doc.get("body");
        if (text == null) continue;
        for (String line : text.split("[\\r\\n。！？]+|(?<=\\.)\\s+")) {
          if (line.length() > 3 && (exam || score(query, line) > 0))
            result.add(
                new Source(
                    (String) doc.get("title"),
                    line.substring(0, Math.min(800, line.length())),
                    (long) doc.get("id")));
        }
      }
      result.sort(Comparator.comparingInt((Source s) -> score(query, s.text)).reversed());
    } else {
      String kb = db.queryForObject("select kb from courses where id=?", String.class, course);
      if (kb == null || kb.isBlank()) return List.of();
      var ready = new HashMap<String, Map<String, Object>>();
      for (var doc : docs)
        if (doc.get("remote_id") instanceof String id && !id.isBlank()) ready.put(id, doc);
      if (ready.isEmpty()) return List.of();
      var hits =
          api.post()
              .uri("/knowledge-bases/{id}/hybrid-search", kb)
              .body(Map.of("query_text", query, "match_count", 12, "vector_threshold", 0.45))
              .retrieve()
              .body(JsonNode.class);
      if (hits == null || !hits.path("data").isArray() || !hits.path("success").asBoolean(true))
        throw new ResponseStatusException(BAD_GATEWAY, "检索服务返回异常");
      // Hybrid search can return more than match_count and repeat the same chunk.
      var unique = new LinkedHashSet<Source>();
      for (var hit : hits.path("data")) {
        // Generated summaries are not verbatim evidence for citations or cloze questions.
        if ("summary".equalsIgnoreCase(hit.path("chunk_type").asText().strip())) continue;
        var doc = ready.get(hit.path("knowledge_id").textValue());
        String text = hit.path("content").textValue();
        if (doc == null || text == null || text.isBlank()) continue;
        unique.add(
            new Source(
                (String) doc.get("title"),
                text.substring(0, Math.min(1200, text.length())),
                (long) doc.get("id")));
        if (unique.size() == (exam ? 12 : 4)) break;
      }
      return List.copyOf(unique);
    }
    return result.stream().limit(exam ? 12 : 4).toList();
  }
}
