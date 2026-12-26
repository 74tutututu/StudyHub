# Learning Service · B01–B09 验证汇总

**B09 交付**　[八项实测与故障演示](B09-results.md) · [报告与架构图](../B-report.md) · [4.5 分钟答辩](../B-defence.md) · [五阶段证据与提交档案](../ai4se/11-B09.md)

[汇总 PR #11](https://github.com/74tutututu/StudyHub/pull/11) · [亲手验收与原理](../B-manual-acceptance.md) · [A/C 调用样例](../B-api-quickstart.md)

[B08 构建交接](../B-ci.md) · [连续验证记录](../ai4se/10-B08.md)

## B08 · PR 测试报告

- [实现 d4a221b](https://github.com/74tutututu/StudyHub/commit/d4a221b0a8408f7c37c0466f5a88edcada37c0c5) · [运行 51313203693](https://github.com/74tutututu/StudyHub/actions/runs/51313203693) · [Learning Job](https://github.com/74tutututu/StudyHub/actions/runs/51313203693/job/158517427277) · [learning-service-reports](https://github.com/74tutututu/StudyHub/actions/runs/51313203693/artifacts/17653059118)
- 三个 Job 均通过。已下载归档，确认 verify.log、7 份 Surefire XML 和 JaCoCo HTML 可读。逐类计数与两轮本地结果一致，每轮 16 项通过，失败、错误、跳过均为 0。报告预计 2027-01-06 到期。
- 这条记录固定到实现提交。后续文档提交的运行和报告链接见 [PR #11](https://github.com/74tutututu/StudyHub/pull/11)。

## B01–B07 构建与证据

基线 fd2a3aa 只有 1 项综合测试。逐笔从仓库根运行 `mvn -B -f services/learning-service verify`，本机 Maven 3.9.9、JDK 21、Docker、PostgreSQL 16 和内嵌 ActiveMQ。下表为每次提交时的全模块累计用例数，不可相加。按提交 SHA 查 PR checks，读取 Java 17 Learning Job 的 Maven 汇总。各次本地与 CI 计数一致，失败、错误、跳过均为 0。Frontend 和 Review Job 同样通过。

| Issue / AI4SE | 工作 | 提交 | 本地 / CI | Actions |
|---|---|---|---|---|
| [#2 · B01](../ai4se/03-B01.md) | JWT 与密码边界 | [`568ea780`](https://github.com/74tutututu/StudyHub/commit/568ea7804d019f3e50908a023ef77b2aba727c40) | 3 / 3 | [50702462146](https://github.com/74tutututu/StudyHub/actions/runs/50702462146) |
| [#3 · B02](../ai4se/04-B02.md) | 课程权限与隔离 | [`6eecc728`](https://github.com/74tutututu/StudyHub/commit/6eecc728d63e7e65bfcb6c56af2f6f20e3b83c2e) | 4 / 4 | [50702734533](https://github.com/74tutututu/StudyHub/actions/runs/50702734533) |
| [#4 · B03](../ai4se/05-B03.md) | 文件和大小边界 | [`e89cd622`](https://github.com/74tutututu/StudyHub/commit/e89cd6221570dd82033c230ed196ce44dd7c69bc) | 6 / 6 | [50702967172](https://github.com/74tutututu/StudyHub/actions/runs/50702967172) |
| [#2 · B01](../ai4se/03-B01.md) | 认证日志脱敏 | [`2c19ce2a`](https://github.com/74tutututu/StudyHub/commit/2c19ce2a04587e55f5e0407e64f8e6cbda174cad) | 7 / 7 | [50703179555](https://github.com/74tutututu/StudyHub/actions/runs/50703179555) |
| [#5 · B04](../ai4se/06-B04.md) | 真实消费与重试 | [`8c057869`](https://github.com/74tutututu/StudyHub/commit/8c057869d011e9340482cb1d3c33a11ed39eebd5) | 10 / 10 | [50703496303](https://github.com/74tutututu/StudyHub/actions/runs/50703496303) |
| [#6 · B05](../ai4se/07-B05.md) | 独立观察联合事务 | [`5c185414`](https://github.com/74tutututu/StudyHub/commit/5c1854144976e3ae695584f9e0f2b3a4b479a548) | 12 / 12 | [50703740581](https://github.com/74tutututu/StudyHub/actions/runs/50703740581) |
| [#7 · B06](../ai4se/08-B06.md) | 检索隔离与截止时间 | [`efacceb2`](https://github.com/74tutututu/StudyHub/commit/efacceb20bc7675d679014691eeafbc91165f732) | 15 / 15 | [50704035718](https://github.com/74tutututu/StudyHub/actions/runs/50704035718) |
| [#8 · B07](../ai4se/09-B07.md) | Swagger 契约 | [`003c943e`](https://github.com/74tutututu/StudyHub/commit/003c943e7d3041f721a91c8f48ce3829337b6789) | 16 / 16 | [50704341716](https://github.com/74tutututu/StudyHub/actions/runs/50704341716) |
| [#5 · B04](../ai4se/06-B04.md) | 清理测试存储 | [`4055efdd`](https://github.com/74tutututu/StudyHub/commit/4055efddb0c7dc79ed66a8cc272f6df999523a61) | 16 / 16 | [50704588702](https://github.com/74tutututu/StudyHub/actions/runs/50704588702) |

本次文档汇总提交的检查结果见 [PR Checks](https://github.com/74tutututu/StudyHub/pull/11/checks)。保留 PR 草稿和全部 Issue，等待 B 决定。

## 独立复查

- 在 4055efdd 上重新生成 JaCoCo 数据。16 项通过，行覆盖 314/335（93.7%），分支覆盖 93/117（79.5%）。明细在模块构建目录 target/surefire-reports 和 target/site/jacoco/index.html。
- 七个测试类依次为 AuthTest 3 项、CoursesTest 1 项、NotesTest 2 项、WorkerTest 3 项、TransactionTest 3 项、RetrievalTest 3 项、OpenApiTest 1 项。另单独执行 WorkerTest、commitBoth、rollbackBoth 均通过。
- Compose 离线演示使用合成数据。带令牌与匿名课程列表分别为 200、401。移除后 403，原始字节比较 MATCH。普通成员删除 403，所有者删除后下载 404。双课检索仅命中各自标记，移除甲课成员后乙课仍可查。
- 以已有数据库重启新版服务，确认新增 notes.parse_deadline 列。另从空演示库启动并复查脚本。Chromium 通过 Swagger UI 创建两名用户并登录、授权、建课、加入、上传、查列表和检索，来源 ID 与上传结果一致。已清理本次专用 Compose 环境。
- 外部 API 使用本机 HTTP 替身，仅验证调用协议与本地状态。真实 WeKnora PDF、生产部署和人工验收未执行。AI 自动验证不代替 B 的个人结论。
