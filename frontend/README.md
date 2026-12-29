# StudyHub 前端

[团队日程](../docs/StudyHub-四人分工与工作流程.md) · [A 的任务](https://github.com/74tutututu/StudyHub/issues?q=is%3Aissue+assignee%3Amengxiang1m)

## 双账号主流程

下图是 12 月 24 日的验收目标。用独立的浏览器上下文分别登录甲、乙，另用未入课账号丙检查课程隔离。界面可见性不能代替服务端成员校验。

```mermaid
flowchart TD
    A[甲注册或登录] --> C[创建课程]
    C --> I[甲将邀请码交给乙]
    C --> U[上传本课 PDF]
    U --> P{笔记处理状态}
    P -->|QUEUED 或 PENDING| R[刷新笔记列表]
    R --> P
    P -->|FAILED| F[检查文件与服务后重新上传]
    F --> U
    P -->|READY| N[本课可检索笔记]
    B[乙注册或登录] --> J{输入邀请码}
    I --> J
    J -->|无效| J
    J -->|成功| S[乙打开同一课程]
    S --> Q[乙根据共享笔记提问]
    N --> Q
    Q --> H{有可核对的来源吗}
    H -->|没有| T[更换关键词或补充笔记]
    T --> Q
    H -->|有| V[核对引用的文件与原文]
    V --> E[按主题生成五道单选题]
    E --> D[选择答案并交卷]
    D --> G[查看服务端得分与解析]
    G --> W{有错题吗}
    W -->|有| K[重练待复习题]
    K --> D
    W -->|没有| L[查看本课学习统计]
    X[丙未加入该课] --> Y[直接请求该课笔记或复习接口]
    Y --> Z[拒绝访问且不返回资料]
```

## 浏览器与服务的交接点

| 操作 | 请求 | 界面需要区分的结果 |
| --- | --- | --- |
| 注册、登录 | `POST /api/auth/{register,login}`，传 `name`、`password` | 取得 `id`、`name`、`token`。后续请求使用 Bearer 令牌 |
| 选课、建课、加入 | `GET /api/courses?page=0`，`POST /api/courses` 或 `/api/courses/join` | 每页 50 条。按返回的 `id` 选课，仅所有者可见 `code` |
| 课程管理 | `PATCH /api/courses/{course}` 传 `title`，`PUT /api/courses/{course}/owner` 传 `student`，`DELETE /api/courses/{course}` | 仅所有者可见。转让需确认，新所有者刷新页面查看新邀请码，原所有者可自行退出。删除需确认，全员失去访问权限，历史数据保留，页面不支持恢复。 |
| 成员与权限 | `GET /api/courses/{course}/members`、`GET /api/courses/{course}/access`、`DELETE /api/courses/{course}/members/{student}` | 成员列表按可检索笔记数统计。所有者可移除他人，普通成员可自行退出。切换功能前为所有成员复核权限 |
| 上传、查状态、下载 | `POST /api/courses/{course}/notes`，表单字段 `file`。GET 同路径或追加 `/{note}` | 上传返回 ID，列表给出处理状态。下载返回文件流 |
| 点赞、收藏、删除 | `POST /api/courses/{course}/notes/{note}/{kind}?on=true`，`kind` 取 `like` 或 `star`，取消传 `false`。删除用 `DELETE /api/courses/{course}/notes/{note}` | 点赞数全课可见，收藏按账号区分。笔记作者和课程所有者可确认删除 |
| 引用问答 | `GET/POST /review/{course}/chat`，提问传 `{query}` | 按顺序核对 `sources` 中的 `note`、`title` 和 `text` |
| 出题、交卷 | `POST /review/{course}/exams` 传 `{query}`，向 `/exams/{id}` 提交整数数组 | 交卷前只有题干与选项。选项从 0 起算，交卷后 `score` 是答对题数 |
| 重练、统计 | `POST /review/{course}/retry` 和 `GET /review/{course}/stats` | 重练最多五题，按实际题数展示。答对后重新查询待练列表 |
| 复习建议 | `POST /review/{course}/advice`，无需请求体 | 错题本有待练题时点「复习建议」，请求失败仍可重练 |

遇到交卷响应丢失或重复提交，前端会查询统计并按试卷 ID 找回成绩。没有对应成绩时保留作答并显示错误，不自动再次交卷。未完成考试时，切换课程、建课、加入或退出登录会要求确认。答案只在当前页面内保留，刷新或关闭页面会丢失。

接口依据为 [Learning](../services/learning-service/src/main/java/hub/) 和 [Review](../services/review-service/src/main/java/hub/) 的控制器。真实服务联调结果需单独记录，模拟通过不代表实际接通。

## 构建与部署交接

在 `frontend/` 使用 Node 22，按 CI 顺序执行以下命令。

```sh
npm ci
npm run lint
npm run build
```

默认开发命令 `npm run dev` 在本地使用 Vite（默认 5173）。`/api` 代理至 Learning 的 18081 端口，`/review` 代理至 Review 的 18082 端口。浏览器使用同源相对路径，无需设置前端密钥或模型变量。

构建输出在 `frontend/dist/`。从仓库根目录执行 `docker build -f frontend/Dockerfile -t studyhub-web .`，镜像使用团队的 Nginx 配置。Compose 的 `PORT` 默认为 8096，映射到容器的 80 端口。后端 `MODE=offline` 仍需运行 Java 服务。

## 不启动后端的界面预览

安装依赖后运行 `npm run dev:mock`，用两个浏览器窗口打开 http://localhost:5174 。选林一查看「计算机网络」的示例笔记，选陈雨输入 `net-2026` 加入。也可新建课程，用新邀请码加入。上传非敏感的示例文件，等待两轮刷新后在另一窗口手动刷新并下载。

此模式只供本机预览。Vite 在内存中模拟登录、课程、文件与状态变化，重启即清空，不进行真实身份校验或文档解析。问答仅匹配预置「计算机网络」资料中的 TCP、HTTP 和分层，练习使用五道固定样题。上传的文件不会用于模拟问答或出题。未模拟的请求不会转发给 Java 服务。执行 `npm run test:mock` 可单独验证模拟请求。

## 浏览器回归

以下 Bash 命令在 `frontend/` 执行。Playwright 默认使用 Chromium，若改用已安装的 Chrome，可设置 `PW_CHANNEL=chrome`。在 PowerShell 下用 `$env:STUDYHUB_E2E='offline'` 设置变量，完成后用 `Remove-Item Env:STUDYHUB_E2E` 恢复默认。

```sh
npx playwright install chromium
npm run test:mock
npm test
npx playwright show-report
```

默认测试在 5174 端口启动模拟环境，覆盖手机宽度、错误引用、超时、失败文件、空课程、提前返回答案和错题重练。CI 环境应保持端口空闲。本地会复用同端口的现有服务，请确认该端口运行的是本项目。

### 真实服务的离线模式

与 [Review #29](https://github.com/74tutututu/StudyHub/pull/29) 联调时，离线出卷需要至少五条能独立出题的原句，并且能构造足够的干扰项。[交卷测试](tests/submit.offline.spec.ts)通过 [classroom.ts](tests/classroom.ts) 上传五句版 `transport.txt`。若生成试卷返回 422，请先检查笔记是否可检索、原句是否重复或不足。交卷请求在出卷成功后才会发出。

用仓库根目录的步骤启动专用测试环境，保持 `MODE=offline`，确认 Learning 和 Review 分别可经 18081、18082 访问。双账号主流程会创建三个临时账号和一门课。其余用例各自创建课程与账号，涉及上传、移除成员、删除测试文件、问答和考试记录。请勿指向生产库。测试依赖离线填空格式，在线模型请按主流程另行验收。

```sh
STUDYHUB_E2E=offline npm test -- --workers=2
STUDYHUB_E2E=offline STUDYHUB_CAPTURE=1 npm test -- course.offline
npx playwright show-report
```

第二条命令可选，另需 Playwright 的 FFmpeg（可用 `npx playwright install ffmpeg` 安装）。截图与录屏位于 `test-results/demo/`。后续运行会清空该目录，先将所需材料复制到其他位置。录制模式会遮挡邀请码，分享前仍需检查账号、输入和失败日志。普通模式还检查跨标签保留选项。

### 已部署的测试站点

仅在允许创建三个测试账号、一门课程和一份 PDF 的独立测试站点运行。下面的地址指本机默认 Compose 端口。换用 D 提供的站点时只填写站点根地址，不附带凭据。浏览器会创建测试记录并保留在该站点。live 模式还会使用站点的知识库和模型服务。

```sh
STUDYHUB_E2E=site STUDYHUB_TEST_ORIGIN=http://localhost:8096 STUDYHUB_EXPECT_MODE=offline npm test
```

此模式只跑双账号主流程，包含第三账号权限检查，不启动 Vite。先确认 `/health/learning` 与 `/health/review` 为 UP。建课后检查 Review 的 `stats.mode`，与预期不符即停止。要测在线服务，将 `STUDYHUB_EXPECT_MODE` 改为 `live`，并请维护者确认 Learning 已配置真实 WeKnora。测试不会读取或上传本机的模型密钥。

在线流程等待索引、查找 TCP 及 acknowledgements 原文、按讲义还原五题、交卷、请求建议并重练。若检索没有返回完整的五句材料，保留出题失败结果并检查索引或模型输出。测试不能代替对建议质量的人工判断。归档时记录实际运行版本及服务模式，避免公开账号、邀请码、令牌或原始请求日志。
