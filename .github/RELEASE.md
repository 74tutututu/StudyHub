# StudyHub 镜像发布与清单获取

## 发布条件

`publish.yml` 仅处理本仓库的 main 推送。工作流共用并发组 `studyhub-ghcr-publish`。新的推送不会取消正在执行的发布。默认只保留一个等待中的运行，后来的推送可以替换它，因此不能假定每次提交都有可部署版本。

三个模块全部构建和验证成功后，发布矩阵才会开始推送。每个任务将 Buildx 返回的摘要写入各自的 `image-digest-<服务名>` Artifact。推送没有跨镜像事务，失败时 GHCR 可能已有部分标签。单个标签、单份摘要或 PR 检查通过都不能作为部署依据。

汇总任务只读取同一次运行的三个摘要。重跑失败任务时，已成功的任务可以沿用同一 Run ID 和提交的记录，重跑的任务只替换自己的记录。最终清单按运行和尝试次数区分，保留 30 天。

## Phase 4 本地读取流程（设计，尚未部署）

从固定仓库 `74tutututu/StudyHub` 获取数据。下列路径均相对于 GitHub REST API 的 `/repos/74tutututu/StudyHub`。

1. 查询 `GET /actions/workflows/publish.yml/runs?branch=main&event=push&status=success`，按目标完整提交 SHA 选择运行。自动跟随 main 时应先读取 main 的目标 SHA，避免将旧提交的重跑误当作新版本。
2. 用 `GET /actions/runs/{run_id}` 复核工作流路径、事件、分支及 `head_sha`，要求 `status=completed` 且 `conclusion=success`。记录当前 `run_attempt`。
3. 查询 `GET /actions/runs/{run_id}/artifacts`，只接受一个未过期且名称精确匹配 `release-manifest-{run_id}-{run_attempt}` 的 Artifact。用 `GET /actions/artifacts/{artifact_id}/zip` 下载，并将 ZIP 的 SHA-256 与 Artifact 元数据的 `digest` 比对。只读取 ZIP 根目录的 `release-manifest.json`。
4. 核对清单中的 `run_id`、`run_attempt`（十进制字符串）、`release_sha`（40 位）和 `published_at`（UTC）。`images` 必须恰好包含 `web`、`learning`、`review`。每项的 `name` 必须是 `ghcr.io/74tutututu/studyhub/<服务名>`，`sha` 必须等于目标 SHA，`digest` 必须以 `sha256:` 开头并跟随 64 位小写十六进制字符。
5. 用每项的 `name@digest` 拉取并核对远端摘要。三个镜像都可用、运行仍为同一次成功尝试且目标 SHA 未变化时，才允许进入部署。任何检查失败、清单过期或下载失败都保留当前运行版本，禁止回退到猜测的标签。

GitHub API 读取使用仅授予该仓库 **Actions: read** 的短期 GitHub App 安装令牌。查询 main 引用还需 **Contents: read**。GHCR 公共镜像可匿名拉取，私有镜像还需要独立的包读取授权。仓库 Actions 读取权限不等于私有包读取权限。Phase 4 实施前需确认包可见性与本机认证方案，不向本机转存发布工作流的 `GITHUB_TOKEN`。
