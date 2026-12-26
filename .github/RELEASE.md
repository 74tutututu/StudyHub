# StudyHub 镜像发布与清单获取

## 发布条件

`publish.yml` 仅处理本仓库的 main 推送。工作流共用并发组 `studyhub-ghcr-publish`。新的推送不会取消正在执行的发布。默认只保留一个等待中的运行，后来的推送可以替换它，因此不能假定每次提交都有可部署版本。

三个模块全部构建和验证成功后，发布矩阵才会开始推送。每个任务将 Buildx 返回的摘要写入各自的 `image-digest-<服务名>` Artifact。推送没有跨镜像事务，失败时 GHCR 可能已有部分标签。单个标签、单份摘要或 PR 检查通过都不能作为部署依据。

汇总任务先用 `actions: read` 查询当前 Run 的 Artifact 列表。每个服务必须有唯一、未过期、归属当前 Run、分支与 SHA 的摘要 Artifact。随后按三个 ID 下载，保留各自目录，并启用摘要不匹配时报错。查询列表不完整、摘要缺失或同名重复时，汇总失败。每次发布使用固定服务名上传，`overwrite: true` 仅用于替换该服务的已有 Artifact，同一次 Run 中此前成功服务的记录可用于汇总。最终清单按 Run 与生成清单的 attempt 命名，保留 30 天。

每个 `image.json` 包含 Run ID 和生成该记录的 `run_attempt`。汇总要求三个镜像同一 SHA 和 Run ID，各镜像 attempt 必须为正十进制字符串，且不大于生成清单的 attempt。最终清单在 `images.*.run_attempt` 保留这三个值。跨 attempt 可以组合，例如在汇总 attempt 2 中使用 web 1、learning 2、review 1。

## Phase 4 本地读取流程（设计，尚未部署）

从固定仓库 `74tutututu/StudyHub` 获取数据。下列路径均相对于 GitHub REST API 的 `/repos/74tutututu/StudyHub`。

1. 查询 `GET /actions/workflows/publish.yml/runs?branch=main&event=push&status=success`，按目标完整提交 SHA 选择运行。自动跟随 main 时应先读取 main 的目标 SHA，避免将旧提交的重跑误当作新版本。
2. 用 `GET /actions/runs/{run_id}` 复核工作流路径、事件、分支及 `head_sha`，要求 `status=completed` 且 `conclusion=success`。记录当前 `run_attempt`。
3. 查询 `GET /actions/runs/{run_id}/artifacts`，只接受一个未过期且名称精确匹配 `release-manifest-{run_id}-{run_attempt}` 的 Artifact。用 `GET /actions/artifacts/{artifact_id}/zip` 下载，并将 ZIP 的 SHA-256 与 Artifact 元数据的 `digest` 比对。只读取 ZIP 根目录的 `release-manifest.json`。
4. 核对清单中的 `run_id`、`run_attempt`（十进制字符串）、`release_sha`（40 位）和 `published_at`（UTC）。`images` 必须恰好包含 `web`、`learning`、`review`。每项的 `name` 必须是 `ghcr.io/74tutututu/studyhub/<服务名>`，`sha` 必须等于目标 SHA，`digest` 必须以 `sha256:` 开头并跟随 64 位小写十六进制字符。
5. 用每项的 `name@digest` 拉取并核对远端摘要。三个镜像都可用、运行仍为同一次成功尝试且目标 SHA 未变化时，才允许进入部署。任何检查失败、清单过期或下载失败都保留当前运行版本，禁止回退到猜测的标签。

GitHub API 读取使用仅授予该仓库 **Actions: read** 的短期 GitHub App 安装令牌。查询 main 引用还需 **Contents: read**。GHCR 公共镜像可匿名拉取，私有镜像还需要独立的包读取授权。仓库 Actions 读取权限不等于私有包读取权限。Phase 4 实施前需确认包可见性与本机认证方案，不向本机转存发布工作流的 `GITHUB_TOKEN`。


## 格式兼容与跨 attempt 验证

Phase 4.1 读取端接受两种完整格式。旧清单的三条记录均无
`run_attempt`，镜像来源 attempt 视为未知。新清单的三条记录均须提供合法
`run_attempt`。部分记录缺少字段时拒绝。顶层 attempt、Run ID、SHA、
Artifact 完整性、Digest 固定引用的规则一致。4.2 和 4.3 复用同一读取端，
部署记录和 Compose 覆盖格式无需迁移。先更新本地读取程序，再接受
新版清单。

离线复现使用 `python3 -B .github/scripts/test_release_manifest.py -b`。
正向场景包含同一 attempt 和两条旧 attempt 加一条新 attempt。负向场景
包含过期、缺失、重复、错误身份及不合法 attempt。使用 Phase 3.3
正式 ZIP 验证了旧格式，正式 Run 的只读 Artifact 列表也通过 ID 选择。

真实重跑需在独立测试仓库验证。把本目录的
`scripts/fixtures/attempt-validation.yml` 放入该测试仓库的
`.github/workflows/`，同时提供 `.github/scripts/release_manifest.py`。
首次手动运行时，web 和 review 上传合成记录，learning 在上传前失败。
从 GitHub 界面只重跑失败任务，核对汇总步骤下载三个 Artifact，并确认
`web=1, learning=2, review=1`、同一 Run ID 和 SHA。该模板不包含镜像构建、
GHCR 权限或生产发布步骤。本轮未启用远端测试工作流，因此真实跨 attempt
可见性仍待验证。

准备产物保留 1 天。若跨 attempt 重跑时所需的准备产物或摘要已过期，
需要在授权窗口重新运行包含生成这些产物的上游任务。不要改用旧 SHA、
猜测标签或其他 Run 的 Artifact。
