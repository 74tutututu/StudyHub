# B08 · Learning Service 构建与 CI 交接

[Issue #9](https://github.com/74tutututu/StudyHub/issues/9) · [PR #11 检查](https://github.com/74tutututu/StudyHub/pull/11/checks) · [D 的工作流基线](https://github.com/74tutututu/StudyHub/blob/08e935b331d74a72cba1645ec690d8d0a5f491a2/.github/workflows/ci.yml)

## D 如何从干净副本复现

在待验证提交的仓库根目录用 Bash 操作。需要 JDK 17（CI）或 21、Maven 3.9 和可访问的 Docker Engine。首次运行需要下载 Maven 依赖、PostgreSQL 16 Alpine 和 Testcontainers 辅助镜像。无需启动 Compose、准备 .env 或填写服务密钥。

```bash
git rev-parse HEAD
mvn -version
docker info --format '{{.ServerVersion}}'
(
  set -e
  unset DB_URL DB_PASSWORD JWT_SECRET MODE WEKNORA_URL WEKNORA_KEY WEKNORA_PARSE_TIMEOUT_SECONDS
  unset EMBEDDING_ID SUMMARY_ID LLM_URL LLM_KEY LLM_MODEL SPRING_APPLICATION_JSON SPRING_PROFILES_ACTIVE
  out=$(mktemp -d)
  echo "两轮证据保存在 $out"
  for n in 1 2; do
    mvn -B -f services/learning-service verify >"$out/verify-$n.log" 2>&1 ||
      { tail -n 50 "$out/verify-$n.log"; exit 1; }
    grep -E 'Tests run:|BUILD SUCCESS' "$out/verify-$n.log"
    cp -R services/learning-service/target/surefire-reports "$out/surefire-$n"
  done
)
```

当前每轮应有 7 个测试类、16 项通过，失败、错误、跳过均为 0。两轮独立计数。逐类比较两份 TEST-*.xml 的 tests、failures、errors、skipped，避免把单类结果和模块汇总相加。原始日志或 XML 可能含本机路径和环境信息，分享前脱敏。

- TransactionTest 关闭 Worker，通过独立连接和队列消费者验证提交与回滚。WorkerTest 开启 Worker，验证消费、重试、重复投递。分别在 verify 前加 `-Dtest=TransactionTest` 或 `-Dtest=WorkerTest` 可定位问题。
- 每轮使用 Testcontainers 的临时 PostgreSQL，启用预备事务。各测试类的 ActiveMQ 存储和 Atomikos 事务日志使用 JUnit 临时目录，HTTP 端口随机。需要远程协议的测试只访问本机 HTTP 替身。

## 在 GitHub 核对同一版本

1. 比对 PR 最新提交和 Actions 运行的 head SHA。定位该次 PR checks 的 `java (learning-service)`，在 Maven verify 末尾读取模块汇总。PR 检查可检出 GitHub 生成的临时合并提交，运行关联的分支提交仍应与 PR 头一致。
2. 在运行 Summary 的 Artifacts 下载 `learning-service-reports`，查看 `verify.log`、`target/surefire-reports/` 和 `target/site/jacoco/index.html`。本地路径以 `services/learning-service/` 为起点。当前测试由 Surefire 执行，没有 Failsafe 报告属正常情况。
3. D 的工作流对两个 Java 模块分别执行 verify，归档保留 14 天。失败时若 verify 已运行且作业未取消，也会尝试归档。若没有匹配的运行或报告，分别标明哪项待验证。

| 现象 | 如何区分 |
|---|---|
| Learning 编译或测试失败 | 先看 Maven 第一处错误，再对照对应类的 Surefire 报告和单类复现结果 |
| 仅 frontend 或 review-service 失败 | 单列相应 Job 及错误步骤。保留 Learning 结果，整个 PR 仍未全绿 |
| Runner 或依赖故障 | 检查 checkout、JDK、Docker 连接、镜像拉取及下载日志。先恢复运行环境再重试，未执行的测试不能计为通过 |

## 端口和健康检查

仅在需要本地服务冒烟检查时执行。先完成 verify 生成 JAR，在独立开发副本用 Docker Compose v2 和 OpenSSL 启动离线服务。确保 18081 空闲。

```bash
sh init.sh
export MODE=offline REGISTRY=studyhub-b08 TAG=local
docker compose -p studyhub-b08 up -d --build learning
curl --retry 30 --retry-delay 1 --retry-all-errors -fsS http://127.0.0.1:18081/actuator/health
docker compose -p studyhub-b08 down
```

宿主机 127.0.0.1:18081 映射到容器 8081。Compose 内访问 `http://learning:8081/actuator/health`。预期 HTTP 200 且 status 为 UP。若启动失败，在 down 前查看 `docker compose -p studyhub-b08 logs --tail 60 learning`。down 默认保留演示卷。

**答辩自测**　本地 verify 证明当前环境能构建并通过用例。PR 检查验证候选变更在 CI 的结果。main 发布成功表明镜像和版本清单已产生。确认部署还需要目标环境的运行版本、部署记录和健康检查。
