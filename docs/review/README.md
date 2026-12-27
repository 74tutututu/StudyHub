# C · AI 与复习后端

[综合测试和团队证据](verification.md) · [英文报告与答辩](defence.md) · [AI4SE 五阶段记录](../ai4se/c-review.md) · [现场演示卡](day27.md)

## 12/21 任务验收（12/23 补测）

## 真实服务检查

历史验证使用本地 44 页课程资料，对照第 9 页。原文件与摘录均留在本机。公开版脚本接受自备 PDF、问题与预期关键词。可把 examples.json 中五道题的 source.text 按顺序排成一页 PDF，用 PowerShell 7 从仓库根目录运行以下示例。

```powershell
./docs/review/check-local.ps1 -Pdf '星桥观测站手册.pdf' -Query '观测站用什么记录风速？' -Expected '风速仪'
```

首次运行在本机 WeKnora 建立独立测试库并上传，保留库和文档供复测。再次运行请追加 `-KnowledgeBase <库ID> -Document <文档ID>`，两者取自首次输出。复测按 ID 检索，不会重新上传。公开版检查模型所选行是否包含预期关键词。自编示例实测解析完成，检索命中两条，模型选择第 1 行，关键词校验通过。下表记录原本地双行测试结果。

| 检查 | 实测结果 |
|---|---|
| WeKnora 建库、上传、查询 | 返回文档 ID，中文文件名正确，parse_status 为 completed |
| bge-m3 混合检索 | 按传输层相关问题检索，match_count 12，vector_threshold 0.45。按 knowledge_id 筛选后实际返回 18 条，首条包含第 9 页公式 |
| 本机 Ollama qwen2.5:3b | 从首条命中的讲解部分选择证据行，脚本核对两行并拼接原文及引用，连续复测 3/3 通过 |

**AI 使用记录**　最初要求用一句话回答并引用，模型误判了长度字段的含义。核对原文后拒用。要求先写公式仍出现字段数错误。改用行号选择，将引用与实际命中绑定。验收答案为 4 个字段、8 字节，Length 包含头部。页码由人工对照 PDF 得到。固定断言仅用于回归检查，不能证明模型对其他问题也可靠。

本次直接调用本机服务，未经过 Spring、身份校验、数据库或前端。未验证团队部署主机。B 分支已改动解析截止时间，后续对接保留其逻辑，参见 #7。

## A · 接口样例

[examples.json](examples.json) 按现有 Practice 和 Tutor 的字段编写，统一携带 Authorization Bearer 令牌。问答、五题及交卷均使用自编的虚构观测站资料，ID 和时间均为示例。完整文件含答案，仅用于开发对照。

| 样例键 | POST 路径 | 检查点 |
|---|---|---|
| chat | /review/7/chat | [1] 对应 sources[0]，note 为 Learning 笔记 ID |
| generate | /review/7/exams | 交卷前每题只返回 question 和 options |
| submit | /review/7/exams/31 | 直接传下标数组，0 至 3。第三题答错，得 4/5，返回解析和来源 |

交卷选项不完整返回 400，重复提交 409，无可出题资料 422，上游调用异常 502。详见 #14。这里记录代码约定，尚未进行 HTTP 联调。

## D · 构建和配置

从根目录运行 `mvn -B -f services/review-service verify` 和 `mvn -B -f services/learning-service verify`。Learning 集成测试依赖 Docker。Compose 内 Review 8082、Learning 8081，宿主机分别为 18082、18081。

- Learning 使用 MODE=live、WEKNORA_URL、WEKNORA_KEY、EMBEDDING_ID、SUMMARY_ID。
- Review 使用 MODE=live、LLM_URL、LLM_KEY、LLM_MODEL、LEARNING_URL、DB_URL、DB_PASSWORD。Compose 从 REVIEW_PASSWORD 提供数据库密码。
- 检查脚本读取本地 .env，将容器主机名映射至回环地址，使用 8080 和 11434/v1。不要提交 .env。

## 12/22 · 客户端与引用问答（12/23 补测）

Review 在 POST /review/{course}/chat 时将原令牌传给 Learning 的 POST /api/courses/{course}/sources，查询历史时调用 GET /api/courses/{course}/access。未授权时中止。检索仅接受当前课程 READY 笔记对应的 knowledge_id，标题和 note 取自本地记录。相同笔记的重复片段只计一次，问答最多返回四段。

在线问答按关键词匹配度排列候选原文，将最多六行交给支持 JSON 对象输出的模型。模型选择至多三行，服务端按原始 sources 顺序生成从 1 开始的引用。模型返回空数组表示证据不足，非法行号或格式返回 502，不保存这次问答。离线模式直接列出带编号的原文。

### 验证记录

| 命令 | 结果 |
|---|---|
| mvn -B -f services/review-service verify | 9 项通过，包含 MockMvc 问答与历史、权限拒绝、无资料、错误引用和排序后的来源映射 |
| mvn -B -f services/learning-service -Dtest=WeKnoraClientTest test | 3 项通过，包含跨文档过滤、去重、条数限制、异常和空课程 |

测试使用 Maven 3.9.9、Temurin 24 和 Java 17 编译目标。JUnit 使用本地 HTTP 替身和模拟数据库。没有运行需要 Docker 的 Learning 全套集成测试。

**真实模型复核**　用本机临时 Java 程序将已上传文档 ID 映射为模拟课程 7 的笔记 17，调用 WeKnoraClient.search 和 Tutor.answer。真实检索返回四段。第一次模型选中无关的表格行，加入候选排序后重测，回答引用 [1] 的 UDP 头部布局、四个字段和 Length 公式，与第 9 页相符。原文摘录能约束回答来源，无法保证每次选中的片段都切题。公开脚本仅检查独立检索和选行流程。真实 JWT、数据库和双账号浏览器流程仍待联调。

## 12/23 · 五题生成与交卷

### 前端联调

POST /review/{course}/exams 发送 `{"query":"星桥观测站值班流程"}`。携带 Authorization Bearer 令牌。返回 id 和五个 questions，每题只有 question 和四个 options。21 日的 examples.json 展示请求与返回字段，实际在线题型为原文四选一填空。

POST /review/{course}/exams/{id} 发送 `[0,1,2,3,0]` 这样的整数数组。选项下标从 0 开始，每题一分。服务端按学生、课程和试卷 ID 查询保存的答案，交卷后返回 score、answers、submitted、id 和带 correctAnswer、explanation、topic、source 的 questions。生成时随机排列选项，样例下标不能当作固定答案。

| HTTP | 处理建议 |
|---|---|
| 400 | 检查主题长度、题数和选项类型。小数、字符串、空值、越界下标均不接受 |
| 401 / 403 | 检查登录状态和课程成员资格 |
| 404 | 该学生在此课程下找不到对应试卷 |
| 409 | 已交卷或并发提交冲突，查看已有成绩 |
| 422 | 没有资料或可用原句不足五条，补充可检索的笔记 |
| 502 | 上游不可用或模型未给出足够的有效术语，重试或调整主题 |

### AI 使用与测试证据

初次直接让 qwen2.5:3b 编写题目、选项和答案时，模型把 TCP 头部长度范围当成 UDP 长度字段的范围。改为让模型从最多 24 句候选原文中选取术语。服务端核对术语、去掉重复题干、生成干扰项并记录原句和正确索引。答案按讲义原文判定，干扰项可能存在近义表达。过短或缺少句末标点的材料可能无法出满五题。

- 本机临时 Java 程序调用 WeKnoraClient.search、Tutor.generate、Practice.generate 与 Practice.submit。使用真实 WeKnora、Ollama 和第六章讲义，模拟课程成员、笔记映射及试卷仓储。12 个命中片段生成 5 题，5 道题填回正确选项后均能在来源中找到。交卷前每题只含两个公开字段。将第三题改错得到 4/5，再交卷返回 409。
- 当前 Review 构建 `mvn -B -f services/review-service verify` 通过 25 项测试。覆盖模型术语与原文匹配、响应字段、试卷归属、判分、重复和模拟并发提交、非法输入和引用问答。Learning 的 3 项检索测试见上节。
- 真实 PostgreSQL 并发写入、JWT 和双账号浏览器联调待验证。没有将模拟结果计为真实部署证据。
