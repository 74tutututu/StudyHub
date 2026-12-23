# B09 · 预期与实测对照

[中文复现](../B-manual-acceptance.md) · [报告插图](../B-report.md) · [答辩练习](../B-defence.md) · [五阶段记录](../ai4se/11-B09.md) · [逐笔 CI 索引](B-verification-summary.md)

2026-12-23，AI 从 [4a261f0](https://github.com/74tutututu/StudyHub/commit/4a261f0c09f1e2954028c73be290aa71d65a3841) 导出干净副本，按 B09 手册执行命令。B09 只修改文档。使用 JDK 21、Maven 3.9.9、Docker、PostgreSQL 16、内嵌 ActiveMQ 和 Chromium。Compose 为本地离线服务，测试另用 Testcontainers。以下是机器观察，数字 ID 来自该次独立环境。人工结果在手册另填。

| 验收项 | 预期 | 实测与验证入口 |
|---|---|---|
| B01 认证 | 匿名拒绝，携令牌可用，重名冲突 | GET 课程 401 → 200，重复注册 409。AuthTest 单跑 3/3 |
| B02 三人权限 | 普通成员重复加入不增加人数，未加入或移除后无权访问 | Alice 建课，Bob 再加入仍为 2 人，Charlie 为 403。移除 Bob 后，原令牌读列表 200 和空数组，原课程 403。CoursesTest 1/1 |
| B03 文件 | 下载逐字节一致，限制越权删除和重名 | 39 字节 TXT 比对 MATCH，重复上传 409，普通成员删除 403，所有者删除 200，随后下载 404。NotesTest 2/2，覆盖大小和跨课路径 |
| B04 JMS | 解析阻塞时 HTTP 可返回，重试有终点 | WorkerTest 单跑 3/3，真实 Broker 与 HTTP 替身。33 ms 时取得 ID，解析仍阻塞。两次异常后 READY，三次 FAILED。重复 ID 未增加上传次数 |
| B05 JTA | 正常提交同时产生行与消息，发送后异常时两者均无新增 | commitBoth 和 rollbackBoth 各 1/1。独立连接看到原 ID 保留，消费者 1000 ms 内未收到额外消息。下附输出 |
| B06 跨课 | 双课成员只查到当前课 READY 笔记，移除只影响一课 | 同查 Java，甲课仅 AlphaGuide（ID 3），乙课仅 BetaGuide（ID 4）。移除后甲课 403，乙课仍返回 ID 4。RetrievalTest 3/3 另用替身验证混入、删除和超时 |
| B07 Swagger | 匿名拒绝，授权后能完成双用户上传、列表及检索 | Chromium 实操 Swagger UI。匿名列表 401，换账号加入、上传、轮询及检索均 200，返回 note 与上传 ID 一致。OpenApiTest 1/1 |
| B08 CI | 同一服务版本的本地和 CI 逐类结果一致 | 本地 7 类共 16/16。基线 [Learning Job](https://github.com/74tutututu/StudyHub/actions/runs/51313615979/job/158518856331) 16/16，[报告](https://github.com/74tutututu/StudyHub/actions/runs/51313615979/artifacts/17655080771) 含 verify.log、Surefire 和 JaCoCo。B09 运行另见 [PR #11](https://github.com/74tutututu/StudyHub/pull/11) |

## 可投屏的故障演示

以下为单独执行手册 B04、B05 后截取的控制台行。每个 Maven 命令都使用自己的临时数据库，ID 只在各自运行内比较。33 ms 仅为一次观测值。

```text
WorkerTest
note=1 attempts=2 state=READY polls=3
note=2 attempts=3 state=FAILED polls=3
HTTP 33 ms, index.notes payload 3, QUEUED while parsing

TransactionTest#commitBoth
commit: rows 0 -> 1, index.notes payload 1, no extra message

TransactionTest#rollbackBoth
commit: rows 0 -> 1, index.notes payload 1, no extra message
rollback after send: rows 1 -> 1 (kept 1), no message within 1000 ms
```

**先问听众**　发送消息后再抛异常，会留下什么？展示最后两行时指出，第一行已提交的是对照笔记，第二行保留的是同一个 ID。没有多出文件或可消费消息。观察窗口为 1 秒，未模拟协调器崩溃。

**运行差异**　首次启动时健康检查曾短暂出现连接重置。手册内置重试后返回 UP。演示结束已清理独立容器、网络、数据卷与临时笔记。

**仍待验证**　同学独立复现、B 本人脱稿讲解及计时、D 独立复现、真实 WeKnora PDF 联调、目标环境部署。团队端到端问答、考试和网页录屏请单独向 A、C 核对版本。
