# B · Learning Service 开发与验收指南

[团队分工](StudyHub-四人分工与工作流程.md) · [术语表](../GLOSSARY.md) · [开发分支](https://github.com/74tutututu/StudyHub/tree/dev/b-learning)

**先做 [#2 认证测试](https://github.com/74tutututu/StudyHub/issues/2)。** GitHub Issue 属于仓库，B01–B09 是任务代号，和 GitHub 编号相差一位。开发都在 `dev/b-learning` 上进行。建议一个 PR 汇总全部提交，B 验收前保留 Issue，合并由人决定。

## 任务顺序

| 任务 | GitHub | 依赖 | 亲手验证 | 交接 |
|---|---|---|---|---|
| B01 | [#2 认证](https://github.com/74tutututu/StudyHub/issues/2) | 无 | 同一接口带令牌成功，不带令牌返回 401 | A |
| B02 | [#3 课程](https://github.com/74tutututu/StudyHub/issues/3) | B01 | 移除成员后旧令牌仍可访问自己的列表，但不可读该课 | A、C |
| B03 | [#4 文件](https://github.com/74tutututu/StudyHub/issues/4) | B02 | 下载字节相同，跨课路径和越权删除被拒绝 | A |
| B04 | [#5 JMS](https://github.com/74tutututu/StudyHub/issues/5) | B03 | 真实消息消费、重复投递与三次异常后的状态 | C |
| B05 | [#6 JTA](https://github.com/74tutututu/StudyHub/issues/6) | B03 | 对比数据库与队列在成功、异常时的结果 | B |
| B06 | [#7 检索](https://github.com/74tutututu/StudyHub/issues/7) | B02、B04 | 两门课使用不同材料，检索结果相互隔离 | C |
| B07 | [#8 Swagger](https://github.com/74tutututu/StudyHub/issues/8) | B01–B03 | 在 Swagger UI 授权后完成上传 | A、C |
| B08 | [#9 构建](https://github.com/74tutututu/StudyHub/issues/9) | B04–B07 | 比对本地测试和对应提交的 Actions 结果 | D |
| B09 | [#10 交付](https://github.com/74tutututu/StudyHub/issues/10) | B08 | 用手册复现正常路径与一次事务回滚 | 全员 |

时间紧时先完成 B01–B04，把接口交给 A。B06 依赖 C 的外部服务，可先用替身验证协议，等待真实联调时继续 B05、B07。已具备代码且自动检查通过的前置任务可以继续开发，B 最后集中做人工验收。未验证的外部依赖要单独记录。

## 一个 PR 如何覆盖九条任务

1. 从仓库根执行 `git fetch origin`、`git switch dev/b-learning` 和 `git pull --ff-only`。确认无无关修改。阅读当前 Issue 和前置任务对应的提交。
2. 每条任务独立提交，示例为 `test(learning): cover JWT login and access (Refs #2)`。推送前运行 `mvn -B -f services/learning-service verify`，需要 Docker。不要把多个任务压成一笔不可区分的提交。
3. 第一条实现推送后，检查是否已有 B 的 PR。如果没有，[比较 dev/b-learning 与 main](https://github.com/74tutututu/StudyHub/compare/main...dev/b-learning)，以 main 为目标开一个 PR。能建草稿就先用草稿，否则普通 PR 保持不合并。正文使用 Refs #2 等引用，避免自动关闭关键词。
4. 保持 PR 开启。当前 CI 监听 pull_request，开 PR 和后续推送新提交时检查，单独推送一个没有 PR 的分支不会触发。单看提交成功不能证明 CI 通过。核对运行的提交、测试数和错误日志。D 维护工作流，B 只修本模块。
5. B 可以等实现完成后再逐项复现。记录结果，亲自关闭通过的 Issue。未通过就保留原单，在同一分支补交修复。最后检查与主分支的冲突、最新 CI 和团队审查要求，由 B 决定何时合并。若要求组员审查，在汇总 PR 上进行一次。
6. 合并后向 D 核实镜像版本、部署日志和测试环境健康状态。镜像发布不等于完成部署。归档以最终仓库可追溯的提交和实际运行证据为准。

## 给 AI 的首条指令

```text
在 74tutututu/StudyHub 的 dev/b-learning 分支实现 GitHub Issue #2（B01）。
先读 Issue 全文、docs/B-workflow.md 和现有代码。保留已满足需求的逻辑，
只改 Learning Service 及 B 的测试和文档。先写能验证验收条件的测试，再做必要修复。
运行 mvn -B -f services/learning-service verify，失败就查明原因，不跳过测试。
通过后按 Refs #2 提交并推送到 dev/b-learning。不要改 main、合并 PR 或关闭 Issue。
返回提交 SHA、测试明细、未验证项、我能亲手重复的步骤与预期结果，以及原理自测题。
记录 AI4SE 证据，不替我填写人工验收结论。
```

后续按表替换任务代号和 Issue 编号。已开 PR 时继续推送同一分支。第一次推送后由 B 建立汇总 PR，未建立时只能报告本地测试。

## 每条 Issue 的验收记录

```text
Issue / 提交 SHA / 测试环境及模式：
自动化命令、通过数、失败数、跳过数及 CI 链接：
人工操作 → 预期结果 → 实际结果：
我能解释的原理与边界：
证据路径 / 尚未验证的依赖：
B 的结论：通过 / 需修复 / 待联调
```

提交前隐藏用户信息、密码、令牌和真实笔记。AI4SE 记录需要保留提示、答复、取舍、验证与对应提交，不能用计划代替测试结果。
