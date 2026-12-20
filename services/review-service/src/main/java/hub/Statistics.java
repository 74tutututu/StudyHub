package hub;

import java.util.*;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/review/{course}")
class Statistics {
  final Practice practice;

  Statistics(Practice practice) {
    this.practice = practice;
  }

  @GetMapping("/stats")
  Map<?, ?> stats(@PathVariable long course, @RequestHeader("Authorization") String token)
      throws Exception {
    var results = practice.results(course, practice.user(course, token));
    var wrong = Practice.wrong(results);
    int count = results.stream().mapToInt(r -> r.answers().length).sum();
    int correct = results.stream().mapToInt(Practice.Result::score).sum();
    return Map.of(
        "mode",
        practice.tutor.model == null ? "offline" : "live",
        "results",
        results,
        "wrong",
        wrong,
        "count",
        count,
        "correct",
        correct,
        "topics",
        wrong.stream().map(Question::topic).distinct().toList());
  }

  @PostMapping("/advice")
  Map<?, ?> advice(@PathVariable long course, @RequestHeader("Authorization") String token)
      throws Exception {
    var wrong = Practice.wrong(practice.results(course, practice.user(course, token)));
    String advice =
        wrong.isEmpty()
            ? "暂无错题，尝试新的练习。"
            : practice.tutor.model == null
                ? "建议重读 " + wrong.get(0).source().title() + "，重点回顾 " + wrong.get(0).topic() + "。"
                : practice.tutor.complete("根据错题给出三条具体复习建议。", wrong.stream().limit(5).toList());
    return Map.of("advice", advice);
  }
}
