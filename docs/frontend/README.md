# A · 前端交付与联调记录

[团队英文报告](StudyHub-Report.pdf) · [团队报告正文](team-report.md) · [离线彩排计时页](rehearse.html) · [五阶段 Git 证据](../ai4se/A-git/)

## 12 月 29 日 · 英文答辩

[英文 PPT](StudyHub.pptx) · [英文 PDF](StudyHub-Slides.pdf) · [中文 PPT](StudyHub-zh-CN.pptx) · [中文 PDF](StudyHub-Slides-zh-CN.pdf) · [七道双语答辩题](rehearse.html#questions)

两版各 18 页，页码和讲者备注逐页对应。产品截图和原始测试记录保留原文。PowerPoint 分为 A、B、C、D 四节。按[英文讲稿](defence.md)讲 18 分钟，留 2 分钟切换。封面暂用 A、B、C、D 占位，提交时在私有副本填入姓名和学号后重新导出 PDF。

| 页码 | 讲者与证据 |
| --- | --- |
| 1–7 | 第 2 页从软件工程课程中的知识复用解释选题。第 3 页展示同一套讲义如何支持[引用问答和出题](https://github.com/74tutututu/StudyHub/blob/c4cfdc2/docs/review/day27.md)，以及如何根据错题给出[复习建议](https://github.com/74tutututu/StudyHub/blob/a1e90ae/services/review-service/src/main/java/hub/Statistics.java)。第 4 页先画出 [Vue 工作区](../../frontend/src/courses/Workspace.vue)的组件关系，再讲课内切换和跨课切换的区别。第 5–7 页讲引用组件、错题与统计两个视图、交卷后找回成绩。[学生录屏](evidence/student.mp4)使用离线检索。 |
| 8–10 | B 的[服务架构、数据库和上传事务](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/B-report.md#4-architecture-and-storage)来自 #11。第 8 页直接渲染 [B 的 Figure 1](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/B-report.md#figure-1--service-boundaries)，第 9–10 页展示核心表关系与 Swagger 调用、JMS 和 JTA 的[故障对照](https://github.com/74tutututu/StudyHub/blob/f19e00a/docs/evidence/B09-results.md)。 |
| 11–13 | C 演示 SE4AI。[PR #33 的本机复测](https://github.com/74tutututu/StudyHub/blob/c4cfdc2/docs/review/day27.md)过滤了带摘要标记的结果。并发交卷返回 200 和 409，只保存一份成绩。[统计接口首次对照](https://github.com/74tutututu/StudyHub/blob/a1e90ae/docs/review/day26.md)吞吐量提高 4.6%，P95 增加 0.04 毫秒。[单页讲义复测](https://github.com/74tutututu/StudyHub/blob/c4cfdc2/docs/review/day26.md)吞吐量提高 0.6%，P95 降低 0.43 毫秒。 |
| 14–18 | D 的[部署与监控证据](https://github.com/74tutututu/StudyHub/blob/62f513e/docs/devops/evidence.md)涵盖合并拦截、12 月 27 日部署及隔离恢复。99.9 秒来自隔离演练。第 17 页取自 12 月 21 日低负载窗口。第 18 页由 D 总结全组成果。 |

第 18 页按[分工文档第四节](../StudyHub-四人分工与工作流程.md#四十项工程亮点与取舍)列出十个有验证记录的工程加分项，附贡献者和对应页码。综合测试由 A、B、C 共同完成，微服务由 B、C 共同完成。AI4SE 记录团队如何使用 AI 开发并复核，SE4AI 展示如何在产品中约束和验证模型输出。各项测试所用版本与环境见讲者备注的来源链接。

## 12 月 29 日 · 离线出卷与交卷联调

[C 在 #29 提出的联调请求](https://github.com/74tutututu/StudyHub/pull/29#issuecomment-8154909491)已在 [A 的 cfb2987](https://github.com/74tutututu/StudyHub/commit/cfb29873a0b601f7ae007bbc0575ea995821429a) 落实。旧版 `transport.txt` 只有一句，三项交卷测试在出卷时均收到 HTTP 422。新版保留文件名和 TCP 首句，补齐 UDP、DNS、HTTP 和路由器四条原句。测试先检查出卷返回 200，再检查五道题和交卷结果。

在 `main@0951279` 上用 `git merge-tree` 临时组合 [Learning #11](https://github.com/74tutututu/StudyHub/pull/11) 的 `f19e00a` 和 [Review #29](https://github.com/74tutututu/StudyHub/pull/29) 的 `8eaf364`。两个 Java 服务均以 offline 模式运行，分别使用临时 PostgreSQL 17.7 实例中的独立数据库。两个健康检查均为 UP。在 `frontend/` 运行 `STUDYHUB_E2E=offline PW_CHANNEL=chrome npm test -- --workers=2`，由 Vite 转发请求。

| 测试版本 | 实测结果 |
| --- | --- |
| A 的 #22，前端和测试为 `cfb2987` | 离线 9/9 通过（24.1 秒）。交卷响应丢失恢复、重复提交定位、交卷期间统计刷新均通过。另通过 lint、生产构建、模拟 API 3/3 和模拟浏览器 9/9 |
| 额外包含 B 的 #31 `0933a32` 和 D 的 #32 `b3858ec` 的临时副本 | 离线 10/10 通过（33.5 秒），增加课程改名、转让、取消及软删除用例。#31 的五句资料与 #22 一致 |

两轮均覆盖共享 PDF、非成员拒绝、引用问答、五题交卷、错题重练和统计。[#11 删除课程后仍可能发起上传](https://github.com/74tutututu/StudyHub/pull/11#discussion_r5073136974)和 [#31 多窗口角色同步](https://github.com/74tutututu/StudyHub/pull/31#discussion_r5073138778)仍按各自评审跟进。团队确定最终合并提交后，需在独立测试库重跑并记录该提交。部署站点和 live 模型另行验收。

## 12 月 26 日候选版本

前端版本 `ccd7cd3`，录制用例 `544e69f`，截图及视频 `770c440`，站点验收用例 `70abe65`。本轮通过 Git 合并预检把 [B 的 Learning](https://github.com/74tutututu/StudyHub/commit/33d1279) 和 [C 的 Review 及检索](https://github.com/74tutututu/StudyHub/commit/25b5935) 放进独立测试目录，未改写协作者分支。Chrome 159.0.8154.113、Node 24.14.0、JDK 21、PostgreSQL 17，两个 Java 服务采用 offline 模式。

| 范围 | 本轮观察 |
| --- | --- |
| 前端检查 | lint 和生产构建通过。3 项模拟接口测试、9 项模拟浏览器测试和 9 项真实后端浏览器测试全部通过 |
| 代理 | Nginx 1.28.3 按 [D 的路由](https://github.com/74tutututu/StudyHub/blob/cf30b68/infrastructure/nginx/default.conf) 提供生产构建。静态目录改为本机 dist，容器 DNS 换为回环地址，代理端口 5173。首页和两个健康接口均返回 200，双服务均为 UP |
| 站点检查 | 另以 site 模式对本机代理复测一次双账号主流程，核对 Review 的实际模式为 offline。此项复用主流程，未重复计入 21 项。见[测试站点步骤](../../frontend/README.md#已部署的测试站点) |
| 演示 | [37 秒学生录屏](evidence/student.mp4)和 11 张截图已更新，包含[课程成员](evidence/members.png)和[复习建议](evidence/advice.png)。测试账号随机生成，邀请码已遮挡。Chrome 离线播放通过。计时页已检查两种模式、换人及保存，不代替线下彩排 |
| 团队证据 | [B 的事务故障对照](https://github.com/74tutututu/StudyHub/blob/33d1279/docs/evidence/B09-results.md)、[C 的在线 HTTP 检查](https://github.com/74tutututu/StudyHub/blob/25b5935/docs/review/day24.md)与 [k6 对比](https://github.com/74tutututu/StudyHub/blob/25b5935/docs/review/day26.md)、[D 的镜像发布](https://github.com/74tutututu/StudyHub/actions/runs/51927383529)分别来自各自测试环境。发布提交 49e9fd9 与当前本地候选包不同 |

本目录的 10 页报告供 B 和全员复核，5 页用户手册可独立分发。下载源码并解压后，打开 `rehearse.html`，保留同目录下的 PDF 和 evidence 文件夹。

[运行说明](../../frontend/README.md) · [前端报告与用户手册](StudyHub-Frontend.pdf) · [可编辑正文](report.md) · [演示录屏](evidence/student.mp4) · [英文 PPT](StudyHub.pptx) · [幻灯片 PDF](StudyHub-Slides.pdf) · [英文讲稿与彩排](defence.md) · [AI4SE 记录](../ai4se/03-frontend.md)

## 12 月 23 日复核与增量联调

本次在隔离的 PostgreSQL 测试库上启动了 B 的 [Learning 87dd6c8](https://github.com/74tutututu/StudyHub/commit/87dd6c8) 和与 [主线 08e935b](https://github.com/74tutututu/StudyHub/commit/08e935b) 相同的 Review 服务。两个 Java 服务均运行在 `offline` 模式。前端代码版本为 [2b9e708](https://github.com/74tutututu/StudyHub/commit/2b9e708)。

| 场景 | 复核结果 |
| --- | --- |
| [成员](../../frontend/tests/members.offline.spec.ts)与[权限](../../frontend/tests/access.offline.spec.ts) | 显示可检索笔记数，创建者可确认移除成员，普通成员可退出。成员切换课程功能时检查权限，失去权限后移除该课及其缓存。页面闲置时不会收到实时移除通知 |
| [笔记](../../frontend/tests/notes.offline.spec.ts) | 验证点赞和收藏的保存与取消、其他用户看到的状态、作者确认删除及 360 像素宽度下的操作区 |
| [交卷](../../frontend/tests/submit.offline.spec.ts) | 交卷响应丢失后从个人历史按 ID 恢复。重复提交返回 409 时仍能区分两份试卷。交卷期间已打开的统计会更新 |
| [错题建议](../../frontend/tests/course.offline.spec.ts) | 学生在错题本获取引用本次 PDF 的离线建议，随后答对重练题。模拟服务另测建议请求超时和重试 |
| [登录和切课](../../frontend/tests/preview.mock.spec.ts)与[试卷](../../frontend/tests/review.mock.spec.ts) | 损坏的会话可回到登录页。无效邀请码在弹窗内提示。取消切课后保留选项。无 ID、选项格式异常或提前给出答案的试卷不会展示 |

`npm run lint`、`npm run build` 通过。模拟接口单测 3/3，Chrome 模拟用例 9/9，Chrome 真实离线服务用例 9/9。复现命令见[浏览器回归](../../frontend/README.md#浏览器回归)。[12 月 21 日原始证据](https://github.com/74tutututu/StudyHub/tree/7d770bb/docs/frontend)保留在 Git 历史中。

## 12 月 21 日实测环境与版本

2026-12-21 的本地验证基于团队主线 `d4d5a51`，前端与回归测试版本为 [b4a1d96](https://github.com/74tutututu/StudyHub/commit/b4a1d96)。服务代码沿用主线。截图及视频取自同一业务流程的录制运行，见 [9971c9b](https://github.com/74tutututu/StudyHub/commit/9971c9b)。此版本可供复现，团队最终冻结版本由 D 确认。

- Windows，Node 24.14.0，Playwright 1.66.1，Chrome 159.0.8154.58。桌面录制 1360 × 900，窄屏自动检查宽度 360 像素。
- Java 21.0.8，Maven 3.9.11，PostgreSQL 17.7，两个独立数据库，开启预备事务，Learning 内嵌 ActiveMQ。两个 Java 服务的健康检查均返回 UP。通过 Vite 代理直接访问，未在本机使用 Compose 或 Nginx。
- 检索及练习采用 `MODE=offline`。PDFBox 提取正文，Learning 进行关键词检索，Review 生成五道填空单选题并判分。录屏中的示例账号均由测试临时生成。
- [第一阶段 CI](https://github.com/74tutututu/StudyHub/actions/runs/50807982049) 和 [第二阶段 CI](https://github.com/74tutututu/StudyHub/actions/runs/50811474709) 的前端与两项 Java 检查均通过。浏览器用例在本地独立运行。

## 验收结果

| 检查 | 实际结果 | 证据 |
| --- | --- | --- |
| 登录、建课与上传 | 注册后退出，错误密码被拒绝，正确密码重新登录。上传 [网络讲义](../../frontend/tests/fixtures/network-notes.pdf) 后状态变为可检索，同名文件被拒绝 | [登录页](evidence/login.png) · [创建者视图](evidence/upload.png) |
| 同课共享 | 乙输入无效码得到提示，改用正确码加入，下载字节与上传一致。乙的课程页不显示邀请码 | [加入](evidence/join.png) · [资料](evidence/shared.png) |
| 权限 | 未入课账号已登录。笔记列表、文件下载、问答历史、统计和出题请求均为 HTTP 403 | [真实服务用例](../../frontend/tests/course.offline.spec.ts) |
| 问答与隔离 | 乙查 TCP，展开引用，核对原文中的 acknowledgements。无匹配时无引用。甲的个人问答仍为空 | [引用](evidence/citation.png) |
| 考试 | 交卷前五题均只含题干和四个选项。未答完禁止交卷，切换标签保留选项。按序提交，服务端判为 4/5 | [试卷](evidence/quiz.png) · [判分](evidence/grade.png) |
| 重练与统计 | 一道错题重练答对后待练归零。累计 5/6，四舍五入为 83% | [错题](evidence/retry.png) · [统计](evidence/stats.png) |
| 模拟异常 | 覆盖请求超时后保留输入、无效引用编号、试卷带答案、解析失败、空课及窄屏切课 | [复习异常](../../frontend/tests/review.mock.spec.ts) · [手机宽度](../../frontend/tests/preview.mock.spec.ts) |

`npm ci`、`npm run lint`、`npm run build` 均通过。模拟请求单测 1/1，浏览器模拟场景 5/5。运行 `PW_CHANNEL=chrome STUDYHUB_E2E=offline npm test -- --repeat-each=3 --workers=1`，同一端到端用例使用不同账号与随机试卷连续三次通过。每次运行后可通过 `npx playwright show-report` 查看最近一次报告。

## 待团队确认

| 项目 | 联调人 | 复测方法 |
| --- | --- | --- |
| 在线知识库与大模型 | A、B、C | 配置本地私有参数后改用 live。核对 PDF 文档归属、原文引用、五道题及无资料响应。离线测试不用于评价模型质量 |
| 部署环境 | A、D | 在目标版本经 Nginx 跑双账号流程，记录镜像版本及服务状态。确认录屏可脱网播放 |
| 答辩与提交 | 全员 | B 复核汇总报告，在私有副本中填写实名和学号，完成两轮英文彩排与投影检查。以 Canvas 实际要求为准 |
