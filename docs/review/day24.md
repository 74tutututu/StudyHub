# C · 12 月 24 日本地后端验收

隔离项目 studyhub-c24 使用本地构建的 Learning 和 Review、PostgreSQL 16、ActiveMQ、WeKnora 与 Ollama。基于 b1e14dc 的本地修改通过 Review 的 25 项测试。此前模型选词不足导致出题失败，现从同一批原句补选重复术语。提交时间统一为微秒，交卷响应与数据库读回记录完整一致。

在本地 18081、18082 启动 live 模式的 Learning 和 Review，使用 Python 3 与 requests，传入含 UDP 和 TCP 的传输层 PDF。每次创建三个测试账号、一门课并保留资料。以下是 HTTP 验收，浏览器和团队部署待联调。

    python -X utf8 docs/review/day24.py '传输层.pdf'

    PASS: JWT, invite, shared PDF, guest denied
    PASS: READY, citations and private history ['1', '1', '2']
    PASS: public fields, pending stats, ownership and incomplete answers
    PASS: concurrent 200/409, one stored result, 5 verified sources, score 1

两个并发请求提交不同选项，脚本独立重算成功请求的分数，检查五题答案均能还原对应来源句。分数随选项顺序变化。非成员返回 403，同课其他学生交卷返回 404，未交卷的题目只含题干和选项。
