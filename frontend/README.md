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
| 选课、建课、加入 | `GET /api/courses?page=0`，`POST /api/courses` 或 `/api/courses/join` | 每页 50 条。按返回的 `id` 选课，仅创建者可见 `code` |
| 上传、查状态、下载 | `POST /api/courses/{course}/notes`，表单字段 `file`。GET 同路径或追加 `/{note}` | 上传返回 ID，列表给出处理状态。下载返回文件流 |
| 引用问答 | `GET/POST /review/{course}/chat`，提问传 `{query}` | 按顺序核对 `sources` 中的 `note`、`title` 和 `text` |
| 出题、交卷 | `POST /review/{course}/exams` 传 `{query}`，向 `/exams/{id}` 提交整数数组 | 交卷前只有题干与选项。选项从 0 起算，交卷后 `score` 是答对题数 |
| 重练、统计 | `POST /review/{course}/retry` 和 `GET /review/{course}/stats` | 重练最多五题，按实际题数展示。答对后重新查询待练列表 |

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
