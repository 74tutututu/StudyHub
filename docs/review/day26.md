# C · 12/26 统计接口复测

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
