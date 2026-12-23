# StudyHub · B 亲手验收与答辩练习

从仓库根目录操作。先开两个标签页，分别查看本手册和[快速调用](B-api-quickstart.md)。按 B01–B08 顺序操作，所有终端命令共用一个 Bash 会话。演示用临时用户和合成文件，截图裁掉密码、邀请码、请求头、令牌及个人信息。

**只验一次正常路径和回滚**　按下方启动步骤操作，依次执行[快速调用](B-api-quickstart.md)的三个代码块。Alice 建课、Bob 加入、Charlie 被拒绝。Bob 上传后 Alice 下载显示 MATCH，等到 READY，核对 sources 里的 note 与上传 ID 一致。接着直接跳到 B05，执行两条命令，比较 commit 和 rollback after send。最后填写本页末尾的同伴复现表并清理。完整验收时从启动步骤开始跟随各章，避免把同一文件上传两次。

[八项实测对照](evidence/B09-results.md) · [英文报告和四张图](B-report.md) · [4 分 30 秒答辩与问答](B-defence.md) · [五阶段 AI4SE](ai4se/11-B09.md)

## 选择演示模式

| 模式 | 使用方式 | 可验证的边界 |
|---|---|---|
| 离线服务 | 下方 Compose，MODE=offline | 真实 HTTP、JWT、PostgreSQL 和 ActiveMQ。PDFBox 或本地文本提取，关键词检索 |
| 模拟外部服务 | WorkerTest、RetrievalTest 在临时进程环境中使用 live 客户端连接本机 HTTP 替身 | 可控制 503、解析超时和跨课混入。无需真实模型或密钥 |
| 真实服务 | 与 C 另建隔离环境，按 B06 联调 | 只有核对真实 PDF、外部解析结果和引用后才能记录；当前待验收 |

## 启动和准备

新环境用下列命令取得副本。已有同版本干净副本时直接从仓库根开始。准备 Bash、Git、curl 7.82+、jq、OpenSSL、Maven 3.9、JDK 17 或 21、Docker Engine 和 Compose v2。首次下载 Maven 依赖和镜像需要网络。

```bash
git clone --branch dev/b-learning --single-branch https://github.com/74tutututu/StudyHub.git StudyHub-B09
cd StudyHub-B09
git rev-parse --short HEAD
docker info --format '{{.ServerVersion}}'
```

在本地开发副本运行。已有 .env 时先确认使用的是本地测试环境。此处用独立 Compose 项目和离线模式，避免读写团队数据。若 18081 已被占用，先查清占用来源。

```bash
mvn -B -f services/learning-service verify
sh init.sh
export COMPOSE_PROJECT_NAME="studyhub-b09-$(openssl rand -hex 4)"
export MODE=offline REGISTRY="$COMPOSE_PROJECT_NAME" TAG=manual
echo "演示项目 $COMPOSE_PROJECT_NAME"
docker compose up -d --build learning
curl --retry 20 --retry-delay 1 --retry-all-errors -fsS http://127.0.0.1:18081/actuator/health
```

等待健康状态 UP。连接失败时查看 `docker compose logs --tail 60 learning`。自动化测试会单独启动临时数据库，无需手动启动 Compose。每章提到的测试类都可以代入以下命令，单独执行一次。

```bash
mvn -B -f services/learning-service -Dtest=AuthTest verify
```

## B01 · 登录与身份

先在同一终端完成[快速调用](B-api-quickstart.md)的账号准备，保留变量。用以下命令对比状态码。

```bash
curl -s -o /dev/null -w '%{http_code}\n' "$base/courses"
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $alice" "$base/courses"
account register "Alice$suffix" | jq .status
```

预期依次为 401、200、409。截取这三行。若第二次仍是 401，检查登录响应和令牌有效期。AuthTest 还验证 72 字节上限，24 个“汉”刚好达到上限，追加一个英文字符就应返回 400。

**为什么登录后不用服务器会话？** 在 Auth.java 中，Bean Validation 先检查输入，BCrypt 用带盐的单向哈希核对密码，登录后签发有效期 8 小时的 JWT。Spring Security 每次验证签名和时效，再从 subject 读取用户 ID。令牌内容可读，不能放密码。

> Spring Security validates the signed token on each request. Course membership can still change after login.

实测结果 ______　截图 ______　我的结论 ______

## B02 · 成员权限随时变化

接着执行快速调用的建课和加入步骤。下方先让 Bob 重复加入，查看成员列表中只有两个 ID。用 Charlie 的令牌访问应为 403。保持 Bob 的令牌不变执行以下步骤。

```bash
join
api "$bob" "$course/members" | jq length
api "$bob" "$course/access"
api "$alice" "$course/members/$bobId" -X DELETE
api "$bob" courses
api "$bob" "$course/access"
join
```

预期重复加入后仍有 2 人，访问检查返回 Bob 的 user，移除后个人列表仍返回数组，原课程返回 403。最后用邀请码重新加入，为文件验收做准备。截图保留移除前后的状态码。若显示 401，检查令牌是否过期。参照 CoursesTest。

**为何需要独立成员表？** Courses.check 使用当前用户和课程共同查表。用户能参加多门课，一门课也有多名用户。members 联合主键防止重复加入。所有者和普通成员的权限随课程变化，单一全局角色不足以表达这种关系。

> A valid JWT identifies Bob. A fresh membership check decides whether Bob can still read this course.

实测结果 ______　截图 ______　我的结论 ______

## B03 · 文件归属和下载

执行快速调用中的文件和检索步骤，截取 MATCH 和列表中的文件大小。再试一次同名上传、普通成员删除和所有者删除。

```bash
api "$bob" "$course/notes" -F "file=@$work/alpha.txt"
api "$charlie" courses/join --json "{\"code\":\"$code\"}"
api "$charlie" "$course/notes/$note" -X DELETE
api "$alice" "$course/notes/$note" -X DELETE
api "$bob" "$course/notes/$note" -o /dev/null
```

期望 409、200、403、200、404。文件上传要让 curl 自行生成 multipart 边界；字段名必须是 file。NotesTest 还用同一个双课用户把甲课笔记 ID 放进乙课 URL，下载和删除均应为 404。

**为什么要查两个 ID？** Notes.upload 接收 MultipartFile，PostgreSQL bytea 保存原始字节，联合唯一约束防止同课文件重名。Notes.download 和 WeKnoraClient.delete 同时验证课程和笔记，删除再看作者或所有者。即使用户在两门课都有权，文件也只能从所属课程访问。

> Membership grants course access. The note must also belong to that course, and deletion requires authorship or ownership.

实测结果 ______　截图 ______　我的结论 ______

## B04 · 证明后台消费与重试

在仓库根运行以下命令，不要在生产队列里手工投递消息。

```bash
mvn -B -f services/learning-service -Dtest=WorkerTest verify
```

截取 HTTP 耗时、index.notes payload、attempts 和测试汇总。测试把解析请求阻塞在本机 HTTP 替身，上传请求仍返回笔记 ID。观察 QUEUED，释放后等待 READY。重复发送相同 ID 仍只有一份命中；删除后再投递也不会复活。再看两组 HTTP 503 实验。

| 连续异常 | 解析请求总数 | attempts | 最终状态 |
|---|---:|---:|---|
| 两次后成功 | 3 | 2 | READY |
| 三次 | 3 | 3 | FAILED |

**消息已经确认，为什么还能重试？** UploadQueue 只发笔记 ID，Worker.poll 从 ActiveMQ 消费。JMSMessageID 是消息标识，消息正文才是笔记 ID。若处理异常，Worker.run 先持久化 attempts 和 due，再确认消息。后续轮询到期的 PENDING 行完成业务重试。确认前连接中断则可能由 Broker 重投，process 只处理 QUEUED 或 PENDING，终态和已删除的 ID 会被忽略。若测试超时，检查 Worker 是否开启、替身是否启动和数据库 due。

> JMS decouples uploads from indexing. The database schedules business retries even after the message is acknowledged.

实测结果 ______　截图 ______　我的结论 ______

## B05 · 亲手对照提交与回滚

分别运行以下命令。TransactionTest 禁用 Worker，以独立 JDBC 连接和 JMS Consumer 观察事务结束后的结果。

```bash
mvn -B -f services/learning-service -Dtest=TransactionTest#commitBoth verify
mvn -B -f services/learning-service -Dtest=TransactionTest#rollbackBoth verify
```

| 控制台标记 | 测试课程笔记数 | 新消息 |
|---|---|---|
| commit | 0 → 1 | 正文等于新笔记 ID，500 ms 内无额外消息 |
| rollback after send | 1 → 1，原 ID 保留 | 1000 ms 内无消息 |

第二条先提交一条作为对照。两条命令各自使用 Testcontainers 隔离库，不会改动浏览器中的课程。测试在消息发送后抛出 rollback demo，断言捕获了指定异常，所以看见 BUILD SUCCESS 才是回滚演示成功。打开 Notes.java 的 UploadQueue.enqueue，在 convertAndSend 后找到模拟异常。截图保留日志中的 ID、前后数量和 BUILD SUCCESS。若出现 prepared transactions are disabled，检查测试 PostgreSQL 启动参数。

**本地数据库事务为何不够？** 数据库单独回滚无法撤销 Broker 已提交的消息。Spring 代理拦截对 @Transactional 方法的调用，Atomikos 作为 JTA 事务管理器，通过 Resources.java 中的两个 XA 资源协调数据库和消息。两阶段提交先让参与者准备，再按协调器的决定提交或回滚。PostgreSQL 的 max_prepared_transactions=100 允许保存准备好的事务。当前演示验证正常提交与应用异常回滚，未模拟协调器崩溃恢复。

**为什么不在事务内等待解析？** WorkerTest 在同步 HTTP 客户端入口检查线程事务状态，同时阻塞替身，确认另一连接已能读到记录。外部 HTTP 服务不参与 XA，失败时通过持久状态与重试处理。

> Atomikos coordinates PostgreSQL and ActiveMQ through XA. The worker calls the external service after commit.

实测结果 ______　截图 ______　我的结论 ______

## B06 · 两门课的检索边界

B03 已删除原文件，重新上传。用同一位 Bob 在两门课查询相同关键词。

```bash
api "$bob" "$course/notes" -F "file=@$work/alpha.txt"
second=$(api "$alice" courses --json '{"title":"Second Lab"}' | jq -er .id)
other=courses/$second
invite=$(api "$alice" courses | jq -er --argjson id "$second" '.[]|select(.id==$id)|.code')
api "$bob" courses/join --json "{\"code\":\"$invite\"}"
printf 'BetaGuide explains Java interfaces.\n' > "$work/beta.txt"
api "$bob" "$other/notes" -F "file=@$work/beta.txt"
for c in "$course" "$other"; do api "$bob" "$c/notes" | jq '.[]|{id,title,state}'; done
```

等列表都变成 READY，可重复最后一行。再运行以下命令。

```bash
search() { api "$bob" "$1/sources" --json '{"query":"Java","exam":false}' | jq .; }
search "$course"
search "$other"
api "$alice" "$course/members/$bobId" -X DELETE
search "$course"
search "$other"
```

应依次只看到 AlphaGuide、只看到 BetaGuide、移除成功、403、仍只看到 BetaGuide。对比 note 与列表 id 截图。空结果先查 state 和关键词，再查是否处在预期模式。

**外部服务混入其他课程怎么办？** WeKnoraClient.search 先按课程和 READY 建立本地候选集，再按 knowledge_id 匹配 remote_id。HTTP 替身会故意返回跨课、未完成、已删除的命中。RetrievalTest 验证它们不会出现在结果中。

**外部服务一直处理中怎么办？** 第一次保存 remote_id 时同时写入 parse_deadline，老记录在下次处理时补齐。Learning 进程环境变量 WEKNORA_PARSE_TIMEOUT_SECONDS 默认 600，必须为正整数，测试用 2。修改 Compose 部署时需将变量传入容器。到期后下次检查置 FAILED，实际显示时间还受调度和进行中的 HTTP 请求影响。处理中不计为异常。已有 remote_id 就只轮询，远端接受上传但本地还没保存 ID 时崩溃仍有重复上传风险。

> We filter remote hits against ready notes in the current course. A stored deadline bounds polling across restarts.

**待 C 联调**　以上操作可验证离线版。与 C 在单独副本准备独立数据库和卷，先停掉占用 18081 的离线服务。在该副本本地 .env 配置 MODE=live、WEKNORA_URL（容器可访问，不带 /api/v1）、WEKNORA_KEY、EMBEDDING_ID、SUMMARY_ID。新 Bash 会话用独立项目名启动 Learning，避免继承上文 MODE=offline。重新建账号、建双课、加入，改用两份有可选中文本且含不同标记的合成 PDF，重复双课实验，比对 PDF 原文、标题、笔记 ID 与检索片段。用有权限的账号通过 DELETE 删除两份远端笔记，确认成功后再清理本地卷，与 C 核对远端测试知识库。不要把密钥或实际材料写进报告。

实测结果 ______　截图 ______　我的结论 ______

## B07 · 从空浏览器完成 Swagger 演示

1. 用隐私窗口打开 [Swagger UI](http://localhost:18081/swagger-ui/index.html)。每项操作展开后点 Try it out，再点 Execute。先匿名执行 GET /api/courses，记录 401。
2. POST /api/auth/register 填写新的演示用户名和临时密码，再用同样内容 POST /api/auth/login。只复制 token 字符串，点顶部 Authorize，粘贴时去掉引号和 Bearer 前缀，点 Authorize 和 Close。
3. POST /api/courses 填写 `{"title":"Swagger Lab"}`，记下返回的 id。GET /api/courses 查找该课的 code。切换另一个隐私会话或先 Logout，注册、登录并授权第二个账号。POST /api/courses/join 用实际 code 替换示例值。
4. POST /api/courses/{id}/notes 输入课程 ID，在 file 中选择写有 Java Swagger upload 的 TXT。记下笔记 id。GET 同一列表刷新到 READY，POST /api/courses/{id}/sources 发送 `{"query":"Java","exam":false}`，核对 note。
5. 截图仅保留状态码和脱敏响应体。Swagger 自动生成的 curl 可能含令牌，不能直接贴进报告。若看不到授权按钮，检查是否运行了最新打包的服务，并用 OpenApiTest 验证 /v3/api-docs。

**文档公开为什么业务仍需登录？** Learning.java 声明 HTTP Bearer，Courses 和 Notes 的 SecurityRequirement 描述请求头。Swagger 依此构造请求。真正执行认证的是 Auth.java 的 SecurityFilterChain，业务授权仍由 Courses.check 和资源归属校验执行。

> OpenAPI describes authentication. Spring Security enforces it, and the service checks resource ownership.

实测结果 ______　截图 ______　我的结论 ______

## B08 · 核对 CI

按 [B/D 交接](B-ci.md)比对 PR 头提交和运行的 head SHA，打开 Learning Job 的 Maven verify 末尾，再用报告里的 Surefire XML 逐类核对。当前预期 7 类、16 项，失败、错误、跳过均为 0。历史运行和产物见[证据索引](evidence/B-verification-summary.md)。记录自己的运行时间、SHA 和实际计数，报告过期可查日志或在同一提交重新运行本地验证。

## 故障排查

| 现象 | 先检查什么 |
|---|---|
| Maven 看不到 Docker | 运行 `docker info`，检查守护进程、当前用户权限和镜像拉取。只启动 Compose 不能替代 Testcontainers |
| 镜像构建找不到 JAR | 确认仓库根的 verify 成功，模块 target 下有 learning-1.0.jar |
| 端口冲突或健康检查失败 | `docker compose ps`，检查 18081，再看 learning 和 learning-db 日志。勿停用他人的服务 |
| 401、403 或 404 | 依次核对登录账号、当前成员关系、课程 ID 与笔记归属。切勿打印令牌排错 |
| 检索为空或长期 PENDING | 先查笔记列表，再查 `docker compose logs --tail 60 learning`。区分无匹配、未完成、远端错误和超时，先记录现场再清理 |

## 同伴复现记录

请一名未参与本轮操作的同学只按本手册和随附命令执行。以下表格留给同学和 B 共同填写，自动化实测另见[结果表](evidence/B09-results.md)。

| 日期、环境和提交 | 场景 | 预期 | 亲眼看到的结果 | 差异、修复或复测记录 |
|---|---|---|---|---|
| ______ | 正常上传 | MATCH，READY，来源 ID 正确 | ______ | ______ |
| ______ | 发送后异常 | 原记录保留，1 秒内无新消息 | ______ | ______ |

B 合上代码解释两个问题。消息已确认后，谁负责下一次尝试？远端 HTTP 失败时，为什么笔记仍然存在？个人结论 ______

## 清理本次离线演示

先保存脱敏证据并退出 Swagger 授权。以下命令删除本次随机项目的容器、网络和卷，包括临时账号和笔记。需要保留数据时去掉 `--volumes`。若终端已关闭，先从终端记录和 `docker compose ls` 核对项目名。不要对团队项目执行此清理。

```bash
if [[ ${COMPOSE_PROJECT_NAME:-} =~ ^studyhub-b09-[a-f0-9]{8}$ ]]; then
  docker compose -p "$COMPOSE_PROJECT_NAME" down --volumes
fi
if [[ -n ${work:-} ]]; then
  rm -f -- "$work/alpha.txt" "$work/beta.txt" "$work/copy.txt"
  rmdir -- "$work"
fi
unset alice bob charlie pw code invite work MODE REGISTRY TAG COMPOSE_PROJECT_NAME
```

本地 .env 和构建镜像仍保留在演示机。临时副本不再使用时可移除该副本新生成的 .env。请保留已有的个人配置。
