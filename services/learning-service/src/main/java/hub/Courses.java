package hub;

import static org.springframework.http.HttpStatus.*;

import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.security.Principal;
import java.util.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/courses")
class Courses {
  final JdbcTemplate db;

  Courses(JdbcTemplate db) {
    this.db = db;
  }

  static long uid(Principal p) {
    return Long.parseLong(p.getName());
  }

  long check(long id, Principal p) {
    var result =
        db.queryForList(
            "select owner from courses join members on course=id where id=? and student=?",
            Long.class,
            id,
            uid(p));
    if (result.isEmpty()) throw new ResponseStatusException(FORBIDDEN, "无权访问该课程");
    return result.get(0);
  }

  @GetMapping
  List<?> list(Principal p, @RequestParam(defaultValue = "0") int page) {
    return db.queryForList(
        "select id,title,owner,case when owner=student then code end as code from courses join"
            + " members on course=id where student=? order by id desc limit 50 offset ?",
        uid(p),
        Math.max(0L, page * 50L));
  }

  record Title(@NotBlank @Size(max = 100) String title) {}

  @Transactional
  @PostMapping
  Map<?, ?> create(Principal p, @RequestBody @Valid Title t) {
    var id =
        db.queryForObject(
            "insert into courses(title,owner,code) values(?,?,?) returning id",
            Long.class,
            t.title.trim(),
            uid(p),
            UUID.randomUUID().toString().substring(0, 13));
    db.update("insert into members values(?,?)", id, uid(p));
    return Map.of("id", id);
  }

  @PostMapping("/join")
  Map<?, ?> join(Principal p, @RequestBody Map<String, String> body) {
    var ids = db.queryForList("select id from courses where code=?", Long.class, body.get("code"));
    if (ids.isEmpty()) throw new ResponseStatusException(NOT_FOUND, "邀请码无效");
    db.update("insert into members values(?,?) on conflict do nothing", ids.get(0), uid(p));
    return Map.of("id", ids.get(0));
  }

  @GetMapping("/{id}/members")
  List<?> members(Principal p, @PathVariable long id) {
    check(id, p);
    return db.queryForList(
        "select u.id,u.name,count(n.id) as uploads from members m join users u on m.student=u.id"
            + " left join notes n on n.author=u.id and n.course=m.course and n.state='READY' where"
            + " m.course=? group by u.id order by uploads desc,u.id",
        id);
  }

  @DeleteMapping("/{id}/members/{student}")
  void remove(Principal p, @PathVariable long id, @PathVariable long student) {
    long owner = check(id, p);
    if (student == owner || (uid(p) != owner && uid(p) != student))
      throw new ResponseStatusException(FORBIDDEN, "不可移除");
    db.update("delete from members where course=? and student=?", id, student);
  }
}
