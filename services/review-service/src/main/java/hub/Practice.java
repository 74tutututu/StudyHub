package hub;

import static org.springframework.http.HttpStatus.*;

import com.fasterxml.jackson.databind.*;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.time.Instant;
import java.util.*;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingRequestHeaderException;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/review/{course}")
class Practice {
  final Exams exams;
  final Chats chats;
  final Tutor tutor;
  final ObjectMapper json;

  Practice(Exams exams, Chats chats, Tutor tutor, ObjectMapper json) {
    this.exams = exams;
    this.chats = chats;
    this.tutor = tutor;
    this.json = json;
  }

  @ExceptionHandler(RestClientException.class)
  @ResponseStatus(BAD_GATEWAY)
  Map<?, ?> unavailable() {
    return Map.of("message", "资料或模型服务暂不可用，请稍后再试");
  }

  @ExceptionHandler({MethodArgumentNotValidException.class, HttpMessageNotReadableException.class})
  @ResponseStatus(BAD_REQUEST)
  Map<?, ?> invalidRequest() {
    return Map.of("message", "请检查请求格式，主题应为 1 至 500 个字符");
  }

  @ExceptionHandler(MissingRequestHeaderException.class)
  @ResponseStatus(UNAUTHORIZED)
  Map<?, ?> missingToken() {
    return Map.of("message", "请先登录");
  }

  @ExceptionHandler(OptimisticLockingFailureException.class)
  @ResponseStatus(CONFLICT)
  Map<?, ?> alreadySubmitted() {
    return Map.of("message", "试卷已提交，请查看成绩");
  }

  @ExceptionHandler(ResponseStatusException.class)
  org.springframework.http.ResponseEntity<?> problem(ResponseStatusException e) {
    return org.springframework.http.ResponseEntity.status(e.getStatusCode())
        .body(Map.of("message", Objects.toString(e.getReason(), "请检查课程权限")));
  }

  record Ask(@NotBlank @Size(max = 500) String query) {}

  record Turn(String question, String answer, Source[] sources) {}

  @PostMapping("/chat")
  Turn ask(
      @PathVariable long course,
      @RequestHeader("Authorization") String token,
      @Valid @RequestBody Ask a)
      throws Exception {
    var ctx = tutor.context(course, token, a.query, false);
    var c = new Chat();
    c.course = course;
    c.student = ctx.user();
    c.question = a.query;
    c.answer = tutor.answer(a.query, ctx.sources());
    c.citations = json.writeValueAsString(ctx.sources());
    chats.save(c);
    return new Turn(a.query, c.answer, ctx.sources().toArray(Source[]::new));
  }

  long user(long course, String token) {
    return tutor.context(course, token, null, false).user();
  }

  @GetMapping("/chat")
  List<Turn> history(@PathVariable long course, @RequestHeader("Authorization") String token)
      throws Exception {
    var turns = new ArrayList<Turn>();
    for (var c : chats.findTop50ByCourseAndStudentOrderByIdDesc(course, user(course, token)))
      turns.add(new Turn(c.question, c.answer, json.readValue(c.citations, Source[].class)));
    Collections.reverse(turns);
    return turns;
  }

  @PostMapping("/exams")
  Map<?, ?> generate(
      @PathVariable long course,
      @RequestHeader("Authorization") String token,
      @RequestBody @Valid Ask a)
      throws Exception {
    var ctx = tutor.context(course, token, a.query, true);
    return create(course, ctx.user(), tutor.generate(a.query, ctx.sources()));
  }

  Map<?, ?> create(long course, long student, List<Question> questions) throws Exception {
    if (questions.isEmpty()) throw new ResponseStatusException(UNPROCESSABLE_ENTITY, "暂无错题");
    var exam = new Exam();
    exam.student = student;
    exam.course = course;
    exam.questions = json.writeValueAsString(questions);
    exams.save(exam);
    return Map.of(
        "id", exam.id, "questions", questions.stream().map(Question::publicView).toList());
  }

  @PostMapping("/exams/{id}")
  Result submit(
      @PathVariable long course,
      @RequestHeader("Authorization") String token,
      @PathVariable long id,
      @RequestBody JsonNode answers)
      throws Exception {
    var exam =
        exams
            .findByIdAndCourseAndStudent(id, course, user(course, token))
            .orElseThrow(() -> new ResponseStatusException(NOT_FOUND, "找不到这份试卷"));
    if (exam.submitted != null) throw new ResponseStatusException(CONFLICT, "已提交");
    if (!answers.isArray() || answers.size() != json.readTree(exam.questions).size())
      throw new ResponseStatusException(BAD_REQUEST, "请完成所有题目");
    for (var answer : answers)
      if (!answer.isInt() || answer.intValue() < 0 || answer.intValue() > 3)
        throw new ResponseStatusException(BAD_REQUEST, "每题请选择一个选项，编号为 0 至 3 的整数");
    // Match PostgreSQL timestamp precision so the response survives a database round trip.
    exam.submitted = Instant.now().truncatedTo(java.time.temporal.ChronoUnit.MICROS);
    exam.answers = json.writeValueAsString(answers);
    exams.save(exam);
    return grade(new SubmittedExam(exam.id, exam.submitted, exam.questions, exam.answers));
  }

  record Result(long id, Instant submitted, int score, Question[] questions, int[] answers) {}

  Result grade(SubmittedExam e) throws Exception {
    Question[] qs = json.readValue(e.questions(), Question[].class);
    int[] answers = json.readValue(e.answers(), int[].class);
    int score = 0;
    for (int i = 0; i < qs.length; i++) if (answers[i] == qs[i].correctAnswer()) score++;
    return new Result(e.id(), e.submitted(), score, qs, answers);
  }

  List<Result> results(long course, long user) throws Exception {
    var results = new ArrayList<Result>();
    for (var e : exams.submitted(course, user))
      results.add(grade(e));
    return results;
  }

  static List<Question> wrong(List<Result> results) {
    record Item(long note, String stem, String answer) {}
    var seen = new HashSet<Item>();
    var wrong = new ArrayList<Question>();
    for (var r : results)
      for (int i = 0; i < r.questions.length; i++) {
        var q = r.questions[i];
        var item = new Item(q.source().note(), q.question(), q.options().get(q.correctAnswer()));
        if (seen.add(item) && q.correctAnswer() != r.answers[i])
          wrong.add(q);
      }
    return wrong;
  }

  @PostMapping("/retry")
  Map<?, ?> retry(@PathVariable long course, @RequestHeader("Authorization") String token)
      throws Exception {
    long user = user(course, token);
    return create(course, user, wrong(results(course, user)).stream().limit(5).toList());
  }
}
