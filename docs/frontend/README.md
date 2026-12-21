# A · 前端交付与联调记录

[运行说明](../../frontend/README.md) · [前端报告与用户手册](StudyHub-Frontend.pdf) · [可编辑正文](report.md) · [演示录屏](evidence/student.mp4) · [英文 PPT](StudyHub.pptx) · [幻灯片 PDF](StudyHub-Slides.pdf) · [英文讲稿与彩排](defence.md) · [AI4SE 记录](../ai4se/03-frontend.md)

## 实测环境与版本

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
| 答辩与提交 | 全员 | 在私有副本中填写实名和学号，合并 B 的完整报告及其他成员证据，完成两轮英文彩排与投影检查。以 Canvas 实际要求为准 |
