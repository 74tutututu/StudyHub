package hub;

import static hub.Courses.uid;
import static org.springframework.http.HttpStatus.*;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.media.*;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import java.security.Principal;
import java.util.*;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jms.core.JmsTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

@Service
class UploadQueue {
  final JdbcTemplate db;
  final JmsTemplate bus;

  UploadQueue(JdbcTemplate db, JmsTemplate bus) {
    this.db = db;
    this.bus = bus;
  }

  @Transactional
  public long enqueue(long course, long user, String name, byte[] bytes, boolean simulate) {
    var ids =
        db.queryForList(
            "insert into notes(course,author,title,content) values(?,?,?,?) on conflict do nothing"
                + " returning id",
            Long.class,
            course,
            user,
            name,
            bytes);
    if (ids.isEmpty()) throw new ResponseStatusException(CONFLICT, "该课程已有同名文件");
    long id = ids.get(0);
    bus.convertAndSend("index.notes", Long.toString(id));
    if (simulate) throw new IllegalStateException("rollback demo");
    return id;
  }
}

@SecurityRequirement(name = "bearerAuth")
@ApiResponse(responseCode = "401", description = "缺少有效令牌", content = @Content)
@ApiResponse(responseCode = "403", description = "不是成员或无操作权限", content = @Content)
@RestController
@RequestMapping("/api/courses/{id}")
class Notes {
  final Courses courses;
  final UploadQueue queue;
  final JdbcTemplate db;
  final WeKnoraClient index;

  Notes(Courses c, UploadQueue q, JdbcTemplate db, WeKnoraClient i) {
    courses = c;
    queue = q;
    this.db = db;
    index = i;
  }

  @Operation(summary = "列出课程笔记及处理状态")
  @ApiResponse(responseCode = "200", description = "笔记数组")
  @GetMapping("/notes")
  List<?> list(Principal p, @PathVariable long id) {
    courses.check(id, p);
    return db.queryForList(
        """
        select n.id,n.title,n.state,n.created,n.author,u.name,octet_length(n.content) bytes,
        count(*) filter(where r.kind='like') likes,
        count(*) filter(where r.kind='like' and r.student=?)>0 liked,
        count(*) filter(where r.kind='star' and r.student=?)>0 starred
        from notes n join users u on u.id=n.author left join reactions r on n.id=r.note
        where n.course=? group by n.id,u.name order by n.id desc
        """,
        uid(p),
        uid(p),
        id);
  }

  @Operation(summary = "上传 PDF、MD 或 TXT，最大 10 MiB")
  @ApiResponse(responseCode = "200", description = "笔记 id，后台异步解析")
  @ApiResponse(responseCode = "400", description = "请求字段或文件无效", content = @Content)
  @ApiResponse(responseCode = "409", description = "资源冲突", content = @Content)
  @ApiResponse(responseCode = "413", description = "文件或 multipart 请求过大", content = @Content)
  @PostMapping(value = "/notes", consumes = "multipart/form-data")
  Map<?, ?> upload(Principal p, @PathVariable long id, @RequestParam MultipartFile file)
      throws java.io.IOException {
    courses.check(id, p);
    String name = file.getOriginalFilename();
    if (file.isEmpty()
        || name == null
        || !name.matches("(?i)[^/\\\\\\p{Cntrl}\"]{1,160}\\.(pdf|md|txt)"))
      throw new ResponseStatusException(BAD_REQUEST, "请选择 PDF、MD 或 TXT");
    return Map.of("id", queue.enqueue(id, uid(p), name, file.getBytes(), false));
  }

  @Operation(summary = "下载课程笔记原文件")
  @ApiResponse(responseCode = "200", description = "原始字节")
  @ApiResponse(responseCode = "404", description = "指定课程内找不到文件", content = @Content)
  @GetMapping("/notes/{note}")
  ResponseEntity<byte[]> download(Principal p, @PathVariable long id, @PathVariable long note) {
    courses.check(id, p);
    var files =
        db.queryForList("select title,content from notes where course=? and id=?", id, note);
    if (files.isEmpty()) throw new ResponseStatusException(NOT_FOUND);
    var row = files.get(0);
    return ResponseEntity.ok()
        .contentType(MediaType.APPLICATION_OCTET_STREAM)
        .header(
            "Content-Disposition",
            ContentDisposition.attachment()
                .filename((String) row.get("title"), java.nio.charset.StandardCharsets.UTF_8)
                .build()
                .toString())
        .body((byte[]) row.get("content"));
  }

  @Operation(summary = "作者或所有者删除笔记")
  @ApiResponse(responseCode = "200", description = "已删除")
  @ApiResponse(responseCode = "404", description = "指定课程内找不到文件", content = @Content)
  @ApiResponse(responseCode = "409", description = "资源冲突", content = @Content)
  @DeleteMapping("/notes/{note}")
  void delete(Principal p, @PathVariable long id, @PathVariable long note) {
    long owner = courses.check(id, p);
    index.delete(id, note, uid(p), owner);
  }

  @Operation(summary = "设置点赞或收藏状态")
  @ApiResponse(responseCode = "200", description = "已更新")
  @PostMapping("/notes/{note}/{kind:like|star}")
  void toggle(
      Principal p,
      @PathVariable long id,
      @PathVariable long note,
      @PathVariable String kind,
      @RequestParam boolean on) {
    courses.check(id, p);
    if (on)
      db.update(
          "insert into reactions select id,?,? from notes where id=? and course=? on conflict do"
              + " nothing",
          uid(p),
          kind,
          note,
          id);
    else
      db.update(
          "delete from reactions where note=? and student=? and kind=? and note in(select id from"
              + " notes where course=?)",
          note,
          uid(p),
          kind,
          id);
  }

  record Query(@Schema(example = "Java") String query, boolean exam) {}

  @Operation(summary = "检索本课程 READY 笔记")
  @ApiResponse(responseCode = "200", description = "user 和 sources 数组，每项含 title、text、note")
  @PostMapping("/sources")
  Map<?, ?> search(Principal p, @PathVariable long id, @RequestBody Query query) {
    courses.check(id, p);
    return Map.of("user", uid(p), "sources", index.search(id, query.query, query.exam));
  }

  @Operation(summary = "确认成员身份")
  @ApiResponse(responseCode = "200", description = "当前用户 ID 字段 user")
  @GetMapping("/access")
  Map<?, ?> access(Principal p, @PathVariable long id) {
    courses.check(id, p);
    return Map.of("user", uid(p));
  }
}
