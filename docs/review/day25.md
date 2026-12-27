# C · 12/25 本地验收

复用 day24 的隔离环境，使用自备传输层 PDF、真实 JWT、PostgreSQL、WeKnora 和 Ollama。运行 `python -B docs/review/day25.py <PDF路径> <k6可执行文件路径>`。每次创建三个测试账号和一门课程。第二个参数省略时只验收业务流程。

错题按笔记、题干和正确选项文本识别。按最近交卷结果判断是否待练。重练计入累计答题数，未交卷的试卷不计入。首次重练刻意保留一道错题，再次重练答对后检查空列表及 422。

本机 k6 对 GET /review/{course}/stats 使用 4 个虚拟用户持续 20 秒，固定同一学生和三份已交卷记录。每次检查累计题数、正确数、历史条数及空错题列表。只读统计，不测模型推理。以下为本次运行摘要。

```text
PASS: JWT, invite, shared PDF, guest denied
PASS: READY, citations and private history ['1', '1', '1']
PASS: public fields, pending stats, ownership and incomplete answers
PASS: concurrent 200/409, one stored result, 5 verified sources, score 1
PASS: pending 4 -> 1 -> 0, correct/count 5 10
    http_req_failed
    checks_total.......................: 27499   1374.904264/s
    checks_succeeded...................: 100.00% 27499 out of 27499
    http_req_duration.......................................................: avg=2.64ms min=0s      med=2.16ms max=25.79ms p(90)=3.98ms p(95)=4.57ms
    http_req_failed.........................................................: 0.00%  0 out of 27499
    http_reqs...............................................................: 27499  1374.904264/s
```
