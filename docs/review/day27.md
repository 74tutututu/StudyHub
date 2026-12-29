# C · 第七天演示卡

## 12/29 真实 WeKnora 与 Ollama 验证

**当前结论：修复后重新生成的五道题，5/5 可直接匹配 PDF 正文。** 之前的 4/5 来自修复前另一份试卷。这里统计的是将正确选项填回题干后，可在 PDF 提取文本中找到的原句数量。比较时忽略空白。它与学生答对几题、检索是否命中属于不同指标。

| 独立运行 | Learning | Review | 问答引文匹配 PDF | 试题原句匹配 PDF |
|---|---|---|---|---|
| 修复前，单页基线 | `62f513e` | `8eaf364` | 3/3 | 4/5，第 5 题来自生成摘要 |
| 修复后，重新上传同一页并出卷 | `36faf2d` | `8eaf364` | 3/3 | 5/5，全部直接匹配 |
| [#33 与 #11 联合复测](verification.md#joint-33-11) | `1b7688f` 与 `ea7ff0d` 的合并树 | 同一合并树 | 3/3 | 5/5，全部直接匹配 |

基线两个模块的源码与 `a1e90ae` 一致。修复后 Learning 使用 [#33 的过滤改动](https://github.com/74tutututu/StudyHub/commit/36faf2dffeb6045378d4787c7f8163fcebb5e6d8)，Review 代码未变。三轮均使用本机独立 PostgreSQL、WeKnora 与 Ollama。按 [day27.py](day27.py) 的匹配规则核对。模型选句、考点和选项可能变化，单次匹配结果不代表其他试卷的准确率。

**固定输入**　从自备的第六章传输层讲义单独导出原第 9 页，保留可检索正文。在新课程只上传这一页。整章曾混入 TCP 头长说明，第 8–9 页曾遗漏两个结论。单页问答核对的是四个字段、固定 8 字节、Length 包含头部。三段引文可来自同一个检索片段。

### 过滤规则和兼容范围

一次真实混合检索返回 4 条 `text` 和 1 条 `summary`。[WeKnoraClient.search](../../services/learning-service/src/main/java/hub/WeKnoraClient.java) 在去重和限额前排除类型为 `summary` 的命中，忽略大小写和首尾空白。问答和考试共用这条规则。

- 缺少 `chunk_type`、字段为 null、空值或未知类型时，仍按原有规则核对当前课程 READY 文档的远端 ID 和非空内容。不能把缺失类型视为正文证明。
- 不根据标题猜测类型，正文中的 `# Summary` 可能是作者写的。上游漏标或误标的摘要仍可能进入候选，演示前须回查 PDF。只有已标记摘要时，检索来源为空。[兼容性测试](../../services/learning-service/src/test/java/hub/WeKnoraClientTest.java) 覆盖问答和考试两条路径。

### 修复后样本

考点为 Source port、Length、Checksum、IP Header 和 demultiplexing。首卷答对 1/5，模型返回非空复习建议，待练 4 → 1 → 0，累计答对 5/10。删除测试笔记后，新问答无来源，出卷 422。

### 修复前样本与问题定位

| 考点 | 人工判断 | 展示建议 |
|---|---|---|
| 源端口 | 正确选项对应头部第一项，其他选项属于 IP 或端口分类 | 可与目的端口一起解释 |
| Length | 只有该选项还原头部加数据长度的公式 | 首选，和问答相互核对 |
| Checksum | 其余选项无法还原校验和原句，中文释义提示明显 | 保留 IPv4 限定 |
| IP Header | 可与 IP Payload 组成原图标注，属于封装背景 | 用来讲分解，不作为 UDP 头字段 |
| OS | 检索来源以 # Summary 开头。系统为进程提供端口接口的说法有讲义支持，整句属于摘要 | 排除出逐字引用示例 |

修复前的五道题都能还原检索片段，但第 5 题无法还原 PDF 原句。脚本列出未匹配的题号，选项是否有同义歧义仍需人工判断。

三账号通过邀请和 PDF 共享检查，未加入者 403，其他成员尝试交卷 404，缺题 400。交卷前题目仅有题干和选项。并发交卷返回 200 和 409，仅保存一份。此次首卷 1/5，重练 3/4 和 1/1，待练 4 → 1 → 0，累计 5/10。空课问答无来源、出题 422。以上数据与 [A 的离线录屏](https://github.com/74tutututu/StudyHub/blob/9fe7891/docs/frontend/evidence/student.mp4) 中的首卷答对 4/5 和累计 5/6 分开使用。

## 个人演示流程（4 分 30 秒）

团队 18 页版本按 [A 的讲稿第 11–13 页](https://github.com/74tutututu/StudyHub/blob/d3e2aff/docs/frontend/defence.md) 计时。下表供单独复演。

| 时间 | 动作 | English cue |
|---|---|---|
| 0:00–0:35 | 展示空课程，无引用，出题返回 422 | With no notes, the service has no evidence to cite. |
| 0:35–1:30 | 切换到已就绪的传输层课程。学生乙提问，点开引用，对照本地 PDF 第 9 页 | Each reference points to a passage from a note shared in this course. |
| 1:30–2:20 | 生成五题，展示交卷前每题仅有题干和四个选项 | The model selects terms. The server checks them against the notes and stores the answer key. |
| 2:20–3:15 | 交卷后展示实际分数与解析，重练错题。全对时说明待练为空 | The latest attempt determines whether a question stays in the retry list. |
| 3:15–4:00 | 展示拒绝非成员和并发交卷检查，再讲一次模型混淆协议的修复 | We verify the selected evidence and reject a second submission. |
| 4:00–4:30 | 展示统计接口测量结论 | Throughput rose by about 4.6 percent in one local run. The 95th percentile was slightly higher. |

固定问题为“UDP 头部有几个字段，共多少字节？Length 字段是否包含头部？”核对 4 个字段、8 字节、总长包含头部。出题主题为“UDP 报文格式和传输层”。题序、选项和模型选句会变，逐题核对原文。若缺少某个要点，打开来源并明确说明遗漏。若考点不足，脚本会提示并改问 TCP 和 UDP 区别、流量控制及拥塞控制。

## 本地复演

在 18081 和 18082 运行隔离的 live 服务，确保本机 WeKnora 与 Ollama 可用。使用 Python 3、requests 和 pypdf。每次创建三个账号、两门课程和一份资料。不要公开真实文件、令牌和终端中的私人路径。

    python -B docs/review/test_rehearsal.py
    python -B docs/review/day27.py UDP-09.pdf

脚本针对本讲义的表述检查关键数字和公式。缺失要点、混入已知的 TCP 头长描述、引用无法还原或判分不一致都会中止。PDF 排版和文本提取也会造成不匹配，须对照实际页面确认。

## 历史 HTTP 记录

以下为 #27 中旧版脚本的输出，基于 b1e14dc 的个人排练。新版检查结果见页首。

```text
PASS: JWT, invite, shared PDF, guest denied
PASS: READY, citations and private history ['1', '1', '2']
PASS: public fields, pending stats, ownership and incomplete answers
PASS: concurrent 200/409, one stored result, 5 verified sources, score 0
Citation matches: 3 of 3
UDP facts (4 fields / 8 bytes / length formula): True True True
Question 1 one blank, four choices, source and explanation
Question 2 one blank, four choices, source and explanation
Question 3 one blank, four choices, source and explanation
Question 4 one blank, four choices, source and explanation
Question 5 one blank, four choices, source and explanation
PASS: pending 5 -> 1 -> 0, correct/count 5 11
PASS: empty course, no fabricated sources, generation rejected (422)
```

## 断网备用

直接打开 [英文离线演示](offline.html)，说明 “This is a standalone simulation using fictional notes and browser-side scoring.” 展开来源，点击 Start quiz，按 **B、C、B、D、B** 作答，首卷答对 4/5。重练第三题选 A，显示 1/1，累计 5/6，待练清空。Empty course 展示空态。Restart 清空进度。该文件内含样例答案，仅供演示。真实服务端保密性以 HTTP 验收为准。

证据索引：[24 日三账号与并发](day24.md) · [25 日错题与基线](day25.md) · [26 日对比](day26.md) · [AI 记录](../ai4se/c-review.md)。A 的录屏使用本地离线服务，团队站点的在线验收见[待办清单](verification.md)。
