# B · 4 分 30 秒英文讲解与中英问答

[报告插图](B-report.md) · [手册 B05](B-manual-acceptance.md) · [实测摘录](evidence/B09-results.md)

上台前打开图 1、图 3、图 4 和回滚输出。提前把两次测试运行完，保留各自的控制台，切勿展示带令牌的请求。下表是 270 秒的目标分配，尚未由 B 计时彩排。现场优先讲清一个 ID 和两种结局。

| 时间 | 屏幕与动作 | English speaking notes |
|---|---|---|
| 0:00–0:30 | 接 A 的上传演示，指向 note ID | Alice and Bob share a course. When Bob uploads a note, the server gives him a number. Alice can download the file immediately, but a search may still return nothing. I will follow that number through our system and show what happens when one part fails. |
| 0:30–1:10 | 图 1，指向 Review 到 Learning 的箭头，再指图 2 的 members | Learning owns the course and the file. Review forwards the student's token to Learning when it needs sources. The token tells us who Bob is. A membership lookup tells us which course he can read today. When Alice removes him, his token still works for his own course list. The same token now gets a 403 on this course. |
| 1:10–2:00 | 图 3，依次指向 insert、send、commit | The upload has two effects. We store the bytes in PostgreSQL and send the new note ID to ActiveMQ. If we committed only the row, the file could wait forever for indexing. If we sent only the message, a worker could look for a missing file. Spring starts a JTA transaction around the upload service. Atomikos coordinates both XA resources so the database and broker can commit together. The broker carries just the ID. |
| 2:00–2:55 | 展示 B05 两行实测。停顿，让听众核对原 ID | Here is the control case. We disabled the worker so it could not consume our evidence. A separate connection saw one new row. The consumer received the same ID. Now look at the second run. It saves a control note first. We then throw an exception immediately after sending another message, before commit. The row count stays at one, the original ID survives, and the queue stays silent during our one-second observation. The test passes because rollback is the expected outcome. |
| 2:55–3:45 | 图 4，指向 PENDING 和 FAILED | After commit, the worker handles parsing. In one test we deliberately blocked the parser. The HTTP response had already returned. When parsing throws an exception, we record a retry time before acknowledging the message. A later database scan picks up the work. Two exceptions followed by success produced READY. Three exceptions produced FAILED. An ordinary processing response follows a separate deadline. This keeps a slow provider from leaving a note pending forever. |
| 3:45–4:15 | 展示跨课对照与一次 AI 修正 | Our test provider returned passages from two courses together. Learning kept only matching documents from ready notes in the requested course. We also caught a testing problem during AI-assisted development. A previous upload had left a message for the rollback test. Isolating broker storage fixed the interference. |
| 4:15–4:30 | 交给 C | We checked this boundary offline and with a local HTTP stub. Live provider validation remains open. Now C will explain how Review uses the authorized sources. |

## 追问练习

**1. 换知识库提供方，要重写哪些部分？ / What changes if we replace the provider?**

替换 WeKnoraClient 的鉴权、建库、上传、轮询、删除、搜索和返回值映射。旧知识库和文档 ID 不能假定通用，需要迁移或重新索引。保留课程权限、上传事务、JMS 消息格式、状态语义和返回给 Review 的 title、text、note。用新替身重跑混入、超时和删除测试。

> Replace the provider adapter and migrate or rebuild its ID mappings. Keep the course checks, the upload transaction and the source contract. Repeat the isolation, timeout and deletion tests.

**2. 为什么已登录仍可能收到 403？ / Why can a signed-in user get a 403?**

登录确认身份，成员表决定当前课程访问权。移除成员时无需等待令牌过期。

> Authentication identifies the user. Authorization checks current membership on each course request.

**3. 消息确认后谁来重试？ / Who retries after acknowledgement?**

Worker 持久化 PENDING、attempts 和 due 后确认消息，定时扫描到期记录。确认前中断还可能触发 Broker 重投。

> A scheduled scan retries due rows. A broker can also redeliver a message if the consumer stops before acknowledging it.

**4. 能保证外部文件永远只上传一次吗？ / Can you guarantee exactly one remote upload?**

不能。已记录的 remote_id 可复用。若远端已接受文件而本地写入 ID 前崩溃，仍可能重复上传。提供方若支持幂等键，可用稳定的笔记 ID 进一步约束。

> We reuse the remote ID once it is saved. A crash before saving it leaves a duplicate-upload window.

**5. JTA 为什么不回滚外部 HTTP？ / Why does JTA stop at the broker?**

数据库和消息代理使用 XA，知识库通过普通 HTTP 调用。解析失败时保留已提交文件，通过状态、重试和截止时间处理。

> The provider is outside our XA transaction. We retain the file and record the outcome of indexing separately.

**6. 如何证明 AI 的建议经过验证？ / How did you check the AI's suggestions?**

举例说明短密码日志泄露。HTTP 已返回 400，日志仍记录被拒绝的值。加入捕获日志的回归测试，修复后再看测试与 CI。证据见[实现记录](ai4se/03-B01.md)。

> We checked both the response and the logs. A regression test caught a rejected password in a warning. After a scoped validation handler was added, we ran the test again and checked CI.
