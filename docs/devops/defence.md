# Five-minute English defence

## Slide 1 · 0:00–1:35

My role was to make StudyHub reproducible to run, test, release and diagnose. The monitored deployment has seven containers and five named volumes. Nginx serves Vue and routes requests to Learning and Review. Each service owns its PostgreSQL database, and Learning persists its message broker separately.

On every pull request, GitHub Actions runs the frontend check and both Maven verification jobs. The backend jobs upload test reports and logs, including after a test failure. I exercised the main branch gate with PR thirty. One Learning test intentionally failed. GitHub reported that check as required and the PR as blocked. A required review was also outstanding. The exercise was closed without merging.

A push to main starts the publish workflow. It verifies all three modules and publishes three SHA-tagged images to GHCR. The manifest binds those images to immutable digests and records their provenance. Ubuntu WSL retrieves and independently checks the release. This arrangement lets the workstation run deployments using outbound requests. It also gives us a version identity we can check from the CI run to the running application.

## Slide 2 · 1:35–3:30

For the first formal deployment, we paused writes, verified that both database backups could be restored in isolation, and ran Preview before the authorized Apply. The controller deployed revision zero nine five one two seven nine, checked the five HTTP endpoints, and recorded success. The before-and-after snapshots matched for four protected containers and five named volumes.

Recovery was an isolated experiment. We started at revision four seven five f six nine d, switched to the candidate, and injected a real HTTP five-oh-three in that separate stack. The controller confirmed recovery of the baseline in about ninety-nine point nine seconds. The Journal recorded a health timeout and restoration, and the same candidate was blocked on the next attempt. A different isolated experiment used a WSL user timer. Its first tick deployed the release and its second recognized that it was already deployed. The formal Windows Preview task was disabled at inspection.

There is an important release condition. An independent database experiment showed that after soft deletion, three accounts were denied course access. With the same data and the old application, all three regained access, while the deletion marker remained set. Health still returned successfully. We documented the risk and proposed a compatibility bridge with a verified rollback baseline before enabling the new writes.

## Slide 3 · 3:30–5:00

Prometheus scrapes Actuator metrics from both Java services and Grafana presents ten panels. These cover target health, uptime, traffic, response status, latency and JVM resources. In the capture, both targets were up. Learning had a P ninety-five of about five point five milliseconds and Review about eight point one. Each service handled about zero point zero three six requests per second. This is a low-load diagnostic window, so I use it to explain how we trace a symptom to the relevant service and panel.

Across the five AI4SE stages, we recorded requirements, chose an outbound deployment design, implemented artifact and deployment checks, reproduced review findings and archived the final observations. One example came from reviewing Preview: we reproduced its mismatch with Apply before unifying the protected-baseline check. Human review also set the boundary on the first formal Apply and the database compatibility decision. The result is a verifiable record of the formal deployment, isolated recovery and monitoring. Final team integration and the release freeze remain open.

## Bilingual Q&A

| Question | English answer | 中文要点 |
|---|---|---|
| Why verify digests? | The digest identifies exact image content. The manifest ties the images to a successful run and revision. | Digest 固定镜像内容，清单把三份镜像与成功运行及代码版本关联。 |
| What does 99.9 seconds measure? | From the first candidate HTTP 503 event to confirmed recovery within the isolated stack. | 从隔离候选首次记录 503 到确认恢复，约 99.9 秒。 |
| Can a healthy rollback expose deleted data? | Yes. The older service ignored the stored deletion marker. Our probe recorded access changing from 403 to 200. | 旧版忽略删除标记。即使健康接口正常，课程权限也从 403 变成 200。 |
| Was unattended deployment enabled formally? | The test ran on an isolated WSL timer. The formal Windows Preview task was observed Disabled. | 隔离 WSL 定时器完成自动部署试验，正式 Windows Preview 任务读回为 Disabled。 |
| How should the dashboard figures be interpreted? | They illustrate a low-load diagnostic window with both targets up. | 这是一段低负载诊断样本，用于观察采集和指标。 |
| What is left before release? | Verify a compatible rollback baseline, finish cross-module integration and agree on the freeze SHA. | 确认可回滚基线，完成跨模块联调，由团队确认冻结 SHA。 |
