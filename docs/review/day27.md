# C · 第七天演示卡

本页保留基于 b1e14dc 的个人后端排练结果。脚本和记录已随 25b5935 进入 #27，在 0951279 合入 main。该提交尚未确认为团队部署版本。团队展示请按[第 7–9 页讲稿](defence.md)计时。

## 现场顺序（4 分 30 秒）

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

在 18081 和 18082 运行隔离的 live 服务，确保本机 WeKnora 与 Ollama 可用。使用 Python 3、requests 和自备传输层 PDF。每次在本机创建三个账号、两门课程和一份资料。不要公开真实文件、令牌和终端中的私人路径。

    python -B docs/review/day27.py '传输层.pdf'

本轮 HTTP 检查结果如下。引用检查逐段比对，三项事实为关键词检查。组题检查核对单一空位、四个选项、正确选项还原原句及来源。仍需现场判断其他选项有无歧义。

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

直接打开 [英文离线演示](offline.html)，说明 “This is a standalone simulation using fictional notes and browser-side scoring.” 展开来源，点击 Start quiz，按 **B、C、B、D、B** 作答，得到 4/5。重练第三题选 A，显示 1/1，累计 5/6，待练清空。Empty course 展示空态。Restart 清空进度。该文件内含样例答案，仅供演示。真实服务端保密性以 HTTP 验收为准。

证据索引：[24 日三账号与并发](day24.md) · [25 日错题与基线](day25.md) · [26 日对比](day26.md) · [AI 记录](../ai4se/c-review.md)。A 的录屏使用本地离线服务，团队站点的在线验收见[待办清单](verification.md)。
