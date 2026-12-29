# C · 12/26 统计接口复测

## 12/29 补测

Review `8eaf364` 已随 [#29](https://github.com/74tutututu/StudyHub/pull/29) 合入 `a1e90ae`。Learning 使用 `62f513e`，两个服务的源代码均与合并提交相同。下列结果来自本机隔离环境，未在团队部署主机执行。

### 失败路径

执行 `mvn -o -B -ntp -f services/review-service verify`，ChatTest 13 项、ExamTest 23 项，失败、错误和跳过均为 0。无本地依赖缓存时去掉 `-o`。

| 条件 | 实测结果 | 证据 |
|---|---|---|
| 新建空课程 | HTTP 200，回答提示未找到资料，来源为空。出卷 422。另由模拟测试确认模型调用 0 次 | [day27.py](day27.py) 和 [ChatTest](../../services/review-service/src/test/java/hub/ChatTest.java) 的 noSourcesSkipsModel |
| 模拟模型延迟 1500 ms，测试读取超时 500 ms | 捕获 SocketTimeoutException，返回 502，无历史写入 | modelReadTimeoutHasSafeResponseAndNoHistory |
| 非 JSON、空对象、行号 0、4（超界）及 1.5 | 五例均返回 502，未操作对话仓储 | invalidSelectionNeverSaved |

### 同一组记录下的两版比较

每轮先在新版生成三次交卷，切换到 `6a039ce`，再切回 `8eaf364`。保持 Learning、两个 PostgreSQL 数据库、JWT 配置、学生和课程不变。两版的完整统计相同，另一成员的统计为空，未加入者收到 403。每版用 k6 1.0.0 预热 5 秒，4 个虚拟用户采样 20 秒，仅读取 `GET /review/{course}/stats`。

| 数据 | 版本 | 请求数 | 请求/秒 | 均值 ms | P95 ms | HTTP 失败 / 检查失败 |
|---|---|---:|---:|---:|---:|---:|
| 整章，累计 5/9 | 旧 | 11579 | 578.92 | 6.48 | 12.99 | 0 / 0 |
| 整章，累计 5/9 | 新 | 20407 | 1020.19 | 3.61 | 5.04 | 0 / 0 |
| 第 9 页，累计 5/10 | 旧 | 24337 | 1216.78 | 3.02 | 4.22 | 0 / 0 |
| 第 9 页，累计 5/10 | 新 | 24495 | 1224.62 | 2.99 | 3.79 | 0 / 0 |

单页样本吞吐量增加约 0.6%，P95 降低 0.43 ms。两轮差异较大，运行顺序固定，版本间还包含其他改动。只能说明两版在本次负载下正确返回了相同数据。报告和 PPT 中的 4.6% 来自下方历史样本，不能当成固定提升，也不能用于描述模型速度。

复现时先启动新版，再运行 `python -B docs/review/day26.py UDP-09.pdf k6 --seed-current`。按两次提示切换 Review，确认服务健康后继续。这样可避免旧版交卷时间精度影响初始数据校验。脚本使用 [stats.js](stats.js) 的零错误阈值，并从临时 k6 汇总计算变化量。若首轮恰好全对，需要重新运行以获得错题。

## 原始测量（报告和 PPT 使用）

本地运行 `python -B docs/review/day26.py <传输层PDF> <k6路径>`。先运行 25 日版本，脚本提示后重启更新版 Review 并按回车。保持 Learning、数据库、同一账号、同一课程和三份已交卷记录不变。每组预热 5 秒，随后用 4 个虚拟用户持续 20 秒读取统计。脚本先比对两版完整响应，确认其他成员的统计仍为空、非成员仍被拒绝。

更新版按课程和学生查询已交卷记录，直接读取判分所需的四列，避免加载完整 JPA 实体。每次仍校验权限。两次结果只描述本机小样本。测试覆盖无资料跳过模型、非法引用拒绝保存、模拟模型读取超时返回 502。测试把 UPSTREAM_READ_TIMEOUT_MS 设为 500，默认仍为 60000，适用于 Learning 和模型调用。

## 更新前

```text
PASS: JWT, invite, shared PDF, guest denied
PASS: READY, citations and private history ['1', '1', '1']
PASS: public fields, pending stats, ownership and incomplete answers
PASS: concurrent 200/409, one stored result, 5 verified sources, score 0
PASS: pending 5 -> 1 -> 0, correct/count 5 11
    http_req_failed
    checks_succeeded...................: 100.00% 33139 out of 33139
    http_req_duration.......................................................: avg=2.16ms min=0s med=2.09ms max=9.43ms p(90)=2.64ms p(95)=2.98ms
    http_req_failed.........................................................: 0.00%  0 out of 33139
    http_reqs...............................................................: 33139  1656.770961/s
```

## 更新后

```text
    http_req_failed
    checks_succeeded...................: 100.00% 34672 out of 34672
    http_req_duration.......................................................: avg=2.07ms min=0s med=2.07ms max=6.65ms p(90)=2.62ms p(95)=3.02ms
    http_req_failed.........................................................: 0.00%  0 out of 34672
    http_reqs...............................................................: 34672  1733.403761/s
```
