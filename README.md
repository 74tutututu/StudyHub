# StudyHub

CST3492 Assignment B · 协作式课程笔记与期末复习平台

**[四人分工、每日验收和工作流程图](docs/StudyHub-四人分工与工作流程.md)**

[A 的前端联调记录、英文用户手册、演示录屏和答辩材料](docs/frontend/README.md)

| 负责人 | 目录 | 当前范围 |
|---|---|---|
| A · 前端 | [frontend/](frontend/README.md) | Vue 3 + TypeScript。账号、课程、共享笔记、引用问答、考试判分、错题重练及统计。已联调本地离线服务，在线模型待验证 |
| B · 核心后端 | `services/learning-service/` | Spring Boot、JWT、课程权限、笔记、JMS、JTA、PostgreSQL |
| C · AI 与复习 | `services/review-service/`、Learning 中的 `WeKnoraClient` | 检索、问答、出题、判分、统计接口初版。真实模型和 WeKnora 仍需联调 |
| D · DevOps | `docker-compose.yml`、`infrastructure/`、`.github/` | 基础容器编排、Nginx、PR 检查。自动部署、回滚和监控配置待完善 |

## 本地开发

需要 JDK 17 或 21、Maven 3.9、Node 22、Docker Compose v2、OpenSSL。以下命令在仓库根目录用 Bash 执行。镜像使用本地构建产物，代码变动后先重新构建对应模块。

```bash
sh init.sh
(cd frontend && npm ci && npm run lint && npm run build)
mvn -B -f services/learning-service verify
mvn -B -f services/review-service verify
docker compose up -d --build
```

- 打开 http://localhost:8096 注册新用户。前端开发时可另开终端执行 `cd frontend && npm run dev`，Vite 会代理两个后端。
- Swagger UI 分别在 http://localhost:18081/swagger-ui/index.html 和 http://localhost:18082/swagger-ui/index.html 。Learning 集成测试通过 Testcontainers 使用 Docker。
- 用 `docker compose logs -f learning review` 排查启动问题，`docker compose down` 停止服务并保留数据卷。
- 默认离线模式使用本地文本匹配和填空练习。真实 AI 模式需要单独部署 WeKnora v0.9.1，在本机 `.env` 配置 MODE=live、WEKNORA_URL、WEKNORA_KEY、EMBEDDING_ID、SUMMARY_ID、LLM_URL、LLM_KEY 和 LLM_MODEL。WeKnora 地址不带 /api/v1，模型地址包含 /v1。密钥只放本地或 GitHub Secrets。

## 协作

从 main 新建功能分支，按模块提交 PR，附测试结果和关联 Issue。请另一位组员审查，接口变动同时通知调用方。将脱敏后的 AI 使用记录和验证依据存入 [docs/ai4se](docs/ai4se)。上游组件来源见 [第三方声明](THIRD_PARTY_NOTICES.md)。
