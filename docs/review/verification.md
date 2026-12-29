# C · 复习服务测试报告与团队证据索引

## 12 月 29 日交接

[#29](https://github.com/74tutututu/StudyHub/pull/29) 已合入 `a1e90ae`。[A 在 cfb2987 更新五句样例并复测](https://github.com/74tutututu/StudyHub/blob/9fe7891/docs/frontend/README.md)，含 #29 的离线组合通过 9/9，附加 #31 和 #32 的另一组合通过 10/10。下方配套补丁是此前的联调记录，已有相同修改的分支无需重复应用。

| 负责人 | 代码位置 | 可展示的结果 |
|---|---|---|
| C · 选句和异常处理 | [Tutor.answer](../../services/review-service/src/main/java/hub/Tutor.java) 和 [ChatTest](../../services/review-service/src/test/java/hub/ChatTest.java) | [空课、模拟超时、五种错误引用](day26.md) |
| C · 服务端判分、错题与并发交卷 | [Practice](../../services/review-service/src/main/java/hub/Practice.java) 和 [Exam 的版本字段](../../services/review-service/src/main/java/hub/Review.java) | [三账号、两次并发提交、逐题核对及重练](day27.md) |
| C · 统计查询 | [Exams 与 SubmittedExam](../../services/review-service/src/main/java/hub/Review.java) 和 [统计断言](stats.js) | [同一数据库轮换两版的两轮测试](day26.md) |

<a id="joint-33-11"></a>

### 12/29 · #33 与 #11 联合验证

在独立目录导出 [#33 的 1b7688f](https://github.com/74tutututu/StudyHub/commit/1b7688f11d737d1d051ddcf58b659f1f04f48aa1) 和 [#11 的 ea7ff0d](https://github.com/74tutututu/StudyHub/commit/ea7ff0debc1afcaf0d86fd5c808aee043de69c31) 的临时合并树。无文本冲突。树对象为 `42837e916a4a7f126f45aebfd5a1631df1d70e6f`，没有合并远端分支。两个服务都从这棵树重新构建。

在包含两个提交的仓库执行以下 PowerShell 命令复现。需要 Docker、JDK、Maven 及 Python 的 requests 依赖。本机使用 Temurin 24 和缓存的 Maven 依赖，构建时另加 `-o`。

```powershell
$tree = git merge-tree --write-tree 1b7688f ea7ff0d
if ($LASTEXITCODE -ne 0 -or $tree -ne '42837e916a4a7f126f45aebfd5a1631df1d70e6f') { throw 'Check merge inputs' }
$dir = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
git archive -o "$dir/joint.tar" $tree services docs/review
tar -xf "$dir/joint.tar" -C $dir
mvn -B -ntp -f "$dir/services/learning-service" verify
mvn -B -ntp -f "$dir/services/review-service" verify
python -B "$dir/docs/review/test_rehearsal.py"
```

| 检查 | 本机结果 |
|---|---|
| Learning | 29/29，含 WeKnoraClientTest 7 项、RetrievalTest 3 项和 WorkerTest 7 项。使用 HTTP 替身覆盖建库、上传、轮询期间归档及重试写入，验证解析期限、课程隔离和缺少类型时的兼容行为 |
| Review | 36/36，ChatTest 13 项、ExamTest 23 项。两个模块均无失败、错误或跳过 |
| 演示检查脚本 | 11/11，离线验证引用及试题匹配逻辑 |

**另用真实服务验证 HTTP 流程。** 在独立 PostgreSQL 17 容器上以 live 模式启动两个 JAR，连接本机 WeKnora 和 Ollama。依照 [单页流程](day27.md) 使用 day24.run 创建三账号和新课程，以 day27.check_answer 和 check_paper 对照 PDF，并用 day25.exercise 重练。

1. 共享 PDF 成功，非成员被拒绝。问答引文 3/3、试题原句 5/5 匹配 PDF。并发交卷返回 200 和 409，仅保存一份。首卷答对 1/5，模型建议非空，待练 4 → 1 → 0，累计 5/10。
2. 普通成员删除课主笔记返回 403，课主删除返回 200，重复删除 404。新问答无来源，新出卷返回 422。已交卷历史仍可读取。
3. 在这门测试课程上调用 `DELETE /api/courses/{id}`，普通成员收到 403，课主收到 200。归档后，使用原课主和成员各自的原令牌请求课程检索、问答、统计及出卷，八次均为 403。此处检验归档后的访问权限，索引中途归档由上面的 WorkerTest 覆盖。

本次联合验证限于上述后端组合，浏览器测试另列版本。未测试旧版回滚或团队部署环境。

### WeKnora 删除和检索回归（联合验证前）

原始删除回归使用 Learning `62f513e`、Review `8eaf364`。本机隔离库中使用三个临时账号。课主上传一份新的 PDF 副本，等到 READY 后让同课成员下载并与上传字节比对。仅操作本轮新建的测试资料。

| 操作 | 结果 |
|---|---|
| 普通成员和未加入者分别删除课主的笔记 | 均为 403。WeKnora 文档查询仍为 200，混合检索仍有 5 条命中 |
| 课主删除，随后同课成员重新下载 | 删除 200，下载 404，笔记列表和课程检索为空，再次删除 404 |
| 根据本轮数据库映射查验 WeKnora | 文档查询 404，同一检索请求中该文档命中数为 0 |

过滤修复版 `36faf2d` 执行 `mvn -B -ntp -f services/learning-service verify`，本机使用缓存加 `-o`。事务测试 1 项、[WeKnoraClientTest](../../services/learning-service/src/test/java/hub/WeKnoraClientTest.java) 6 项通过。新增测试覆盖远程删除失败时保留本地笔记、纯摘要和混合命中。修复后的 [PDF 对照](day27.md) 另行复测。

### Chrome 连接本机真实检索和模型

使用 [A 的 e81629f](https://github.com/74tutututu/StudyHub/blob/e81629f/frontend/tests/course.offline.spec.ts)、本分支 `36faf2d` 的 Learning 和 #29 的 Review。两个 Java 服务均以 live 模式连接本机 WeKnora 和 Ollama，数据库使用独立 PostgreSQL 容器。本机 Vite 将 `/api`、`/review` 转发到 18081、18082，并将 `/health/learning` 和 `/health/review` 分别转到这两个服务的 `/actuator/health`。

在 A 的前端目录设置 `STUDYHUB_E2E=site`、`STUDYHUB_EXPECT_MODE=live`、`STUDYHUB_TEST_ORIGIN=http://127.0.0.1:5173` 和 `PW_CHANNEL=chrome`，执行 Playwright 的 `test --workers=1`。测试文件名包含 offline，实际走 site/live 分支并断言统计接口的模式。

- 1/1 通过，用例 32.4 秒，含启动共 34.8 秒。该时间覆盖整个用例。
- 两名学生共享测试 PDF，第三账号对笔记、问答、统计和出卷请求均收到 403。学生提问 TCP，页面引用和回答均包含讲义中的 acknowledgements。
- 五题交卷前只有题干与选项。按讲义故意答错第一题得到 4/5，查看复习建议并重练 1/1，待练清空，累计 5/6，页面显示 83%。

这次使用前端自带的五句 PDF。此前的录屏仍为离线模式。最终合并版本、#11 的改动以及部署站点的 Nginx 路径未在本次组合中验证。

## 此前的离线联调背景

下方记录从 `0951279` 开始，包含当时本地离线组题修改。该版本号只标识主线基准。

## 本轮复测

从仓库根目录执行 `mvn -o -B -ntp -f services/review-service verify`。本机使用 Maven 3.9.9、Temurin 24 和已缓存依赖。首次构建需联网获取依赖，去掉 `-o`。[本轮 Maven 摘录](verify-review.txt)保留了测试计数和构建结果。原始报告在 `services/review-service/target/surefire-reports/`，每次构建都会刷新。

| 范围 | 结果 | 主要断言 |
|---|---|---|
| [ChatTest](../../services/review-service/src/test/java/hub/ChatTest.java) | 13 通过 | 拒绝无权限请求，保留引用编号，非法选择和模型超时不写入历史 |
| [ExamTest](../../services/review-service/src/test/java/hub/ExamTest.java) | 23 通过 | 出卷字段、交卷输入、并发冲突、错题归属、离线组题与判分 |
| Maven verify | 36 通过，失败、错误、跳过均为 0 | 生成 Review JAR 和 JaCoCo 报告 |

新增用例按 A 的五句网络讲义分别构造五个来源，使用真实离线组题逻辑和 MockMvc，模拟 Learning 返回值与试卷仓储。逐题寻找唯一能还原讲义的选项，故意答错第一题，交卷为 4/5。另一用例把讲义作为重复的整段输入，检查答案不会直接出现在其他题干中。仅一句和重复题干均返回 422。

### 给 A 的联调说明

核对 [A 的 classroom.ts](https://github.com/74tutututu/StudyHub/blob/79777fa/frontend/tests/classroom.ts) 后发现，共用的 transport.txt 只有一句。采用此次后端修改后，[三个交卷用例](https://github.com/74tutututu/StudyHub/blob/79777fa/frontend/tests/submit.offline.spec.ts) 会在生成试卷时被 422 阻断。接口字段不变，离线练习需要至少五个可独立出题的句子和足够的干扰项。

[配套补丁](classroom.patch) 仅把测试文本换成与 PDF 测试相同的五句话，保留文件名和 TCP 首句。已在 A 的 79777fa 隔离副本上应用并核对内容。应与后端变更一起联调，避免只更新服务。若 A 已调整样例，先比较内容。

在包含 A 的测试文件和本补丁的集成分支根目录运行以下命令。启动对应的离线测试服务后，按 A 的环境配置跑浏览器回归。

```sh
git apply --check docs/review/classroom.patch
git apply docs/review/classroom.patch
cd frontend
STUDYHUB_E2E=offline npm test -- tests/submit.offline.spec.ts tests/course.offline.spec.ts
```

### 12 月 29 日 · #29 复测

评审样例中的五句仅主语及句末标点不同。修复前五题均可组出，每题四个选项都有原文支持。现在题干去重与候选还原共用标点归一化规则，保留引用原文。分开输入或组合成一段均返回 422。另测有足够备选句时跳过重复题干并保留原句末尾的感叹号。

新增在线（模拟模型）与离线回归测试。核对 Prepared statements bind ? placeholders safely. 的题干可还原完整原句、解释和引用保留原文，随后真正的问句仍单独成题。

本地隔离组合为 A 的 79777fa 加 classroom.patch、B 的 f19e00a、C 的 32911e2 加本次 SQL 占位符修复。使用两个临时 PostgreSQL 17 数据库、两个离线 Java 服务、Vite 和 Chrome。在 frontend 目录设置 STUDYHUB_E2E=offline 和 PW_CHANNEL=chrome，运行 `npm test -- --workers=2 --reporter=list`。

[Playwright 结果](verify-browser.txt)共 9 项通过，用时 22.4s。包括双账号共享 PDF、非成员拒绝、问答引用、五题交卷与错题重练，另有交卷响应丢失恢复、重复提交定位原试卷和统计刷新三项专项测试。补丁只应用于本地副本，A 的分支仍需同步。这里没有验证团队部署、WeKnora 或在线模型。旧录屏中的具体选项可能与新试卷不同。

## 历史实测

| 验证问题 | 环境与结果 | 可复核证据 |
|---|---|---|
| 引用能否回到原文 | 本机 WeKnora、Ollama 和传输层 PDF。抽查 3/3 条引用及 UDP 三项事实，空课无虚构来源，出题 422 | [演示记录](day27.md) |
| 别人能否交卷 | 本地 live HTTP，非成员 403，同课其他学生提交他人试卷 404，两个并发提交返回 200 和 409，仅存一份 | [三账号验收](day24.md) |
| 重练是否覆盖原成绩 | 待练 5 → 1 → 0，答对后移出，累计历史保留 | [错题与基线](day25.md) |
| 统计查询是否更快 | 同一学生、三份历史，4 个虚拟用户，预热 5 秒、采样 20 秒。吞吐量 1656.77 → 1733.40 请求/秒，P95 2.98 → 3.02 ms，均无 HTTP 失败 | [k6 记录](day26.md) · [断言](stats.js) |

该对照只测统计接口。单次本地样本无法推断线上容量、模型响应速度或稳定的延迟改善。

## 团队交付索引

| 负责人 | AI4SE 与验证材料 | 证据范围 |
|---|---|---|
| A | [前端记录](https://github.com/74tutututu/StudyHub/blob/79777fa/docs/ai4se/03-frontend.md) · [浏览器与录屏](https://github.com/74tutututu/StudyHub/blob/79777fa/docs/frontend/README.md) | A 的候选分支，Java 离线模式，使用 C 的 25b5935 |
| B | [五阶段记录](https://github.com/74tutututu/StudyHub/blob/33d1279/docs/ai4se/11-B09.md) · [权限、事务和检索](https://github.com/74tutututu/StudyHub/blob/33d1279/docs/evidence/B-verification-summary.md) | B 的候选分支，外部 API 测试使用替身 |
| C | [五阶段与选择依据](../ai4se/c-review.md) · [英文报告和讲稿](defence.md) | 分开记录本轮模拟测试和历史在线 HTTP 检查 |
| D | [监控记录](../ai4se/03-monitoring.md) · [部署记录](../ai4se/04-deployment.md) · [定时预览](../scheduled-deployment.md) | 预览、发布和实际部署是不同步骤，核对主机上的镜像摘要 |

## 冻结前联合验收

- [x] 本地隔离副本已通过离线浏览器套件。
- [x] A 同步五句样例并在候选组合复跑，C 核对本机 live 模式的引用、选项、判分、重练和空课。
- [ ] A 在最终合并版本复跑浏览器测试。
- [ ] D 记录实际部署的提交、镜像摘要和两服务模式。A 和 B 用两个学生账号上传并共享真实 PDF，第三人访问应被拒绝。
- [ ] C 在实际演示环境复核当场生成的引用及题目。若只能离线展示，在录屏及报告中注明。
- [ ] 保存脱敏的时间、版本、实测结果和录屏路径。对照 A 的 7–9 页核对截图，完成计时与断网两轮彩排。
