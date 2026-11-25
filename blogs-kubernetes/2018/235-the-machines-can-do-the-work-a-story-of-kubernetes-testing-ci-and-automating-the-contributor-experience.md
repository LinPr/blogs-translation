# 机器可以干活：Kubernetes 测试、CI 与贡献者体验自动化的故事

> 原文标题：The Machines Can Do the Work, a Story of Kubernetes Testing, CI, and Automating the Contributor Experience
> 原文链接：https://kubernetes.io/blog/2018/08/29/the-machines-can-do-the-work-a-story-of-kubernetes-testing-ci-and-automating-the-contributor-experience/
> 发布日期：2018-08-29
> 原文作者：Aaron Crickenberger（Google）、Benjamin Elder（Google）

---

## 核心要点

- Kubernetes 把 GitHub 当成工作流的唯一底座（issue、文档、博客、团队结构都在上面），结果项目规模迅速超出人类的处理能力，只能让机器接管。
- Prow 是整套自动化的中枢：它把每个 GitHub 事件当成控制循环的输入，用内置的命令与插件库完成打标签、分派、超龄清理、自动合并、跑 CI。
- 配套工具各有分工：Boskos 管资源池、ghProxy 做 GitHub API 缓存、Greenhouse 加速 bazel 构建、Splice 批量测试、Tide 按查询而非队列合并。
- 测试数据以 GCS 为唯一事实来源，再由 Gubernator、Kettle、Testgrid、Triage、PR dashboard 从五个角度消费。
- 规模数字：125 个仓库、5 个 org、31 个 SIG、10 个 WG；过去一年 13,800 名独立开发者参与；工作日的 Prow 实例每天跑 10,000+ 个 CI job，2017 年 3 月到 2018 年 3 月共跑了 430 万个 job。
- CNCF 宣布 Google Cloud 把项目云资源的所有权与管理权移交社区贡献者，项目基础设施也开始按开放治理模式运营。

## 导读

这篇文章讲的不是某个功能，而是 Kubernetes 项目自己怎么被「运维」：当 1,000 多人同时提 PR、每天上万次 CI 跑在真实集群上时，靠人盯是不可能的。作者的答案是 Prow 加一圈专用工具，把 PR 流程、triage、项目健康度全部变成可自动执行的规则。读完之后你会理解为什么 Kubernetes 的机器人比人多，以及一套「推送/轮询控制循环 + 无状态松耦合服务」的自动化架构长什么样。

---

> *「大型项目里有大量不那么激动人心、却又很难的工作。我们更看重把时间花在自动化重复劳动上，而不是靠苦干。当工作无法被自动化时，我们的文化是认可并奖励所有类型的贡献。然而，英雄主义是不可持续的。」* —— [Kubernetes 社区价值观](https://git.k8s.io/community/values.md#automation-over-process)

和许多开源项目一样，Kubernetes 托管在 GitHub 上。我们当时判断：如果项目就住在开发者已经工作的地方、用他们早已熟悉的工具和流程，参与门槛会最低。于是项目全面拥抱了这个平台：它是我们工作流的基础，也是我们的 issue tracker、文档、博客平台、团队结构，以及其他一切。

这个策略奏效了。它奏效得如此彻底，以至于项目规模很快就超出了贡献者作为「人」所能承载的容量。随之而来的是一段自动化与创新的奇妙旅程。我们不仅要在一架飞行中的飞机上完成重建、还不能让它坠毁，我们还要把它改造成火箭飞船并送入轨道。我们需要机器来干活。

## 工作

最初我们关注的，是必须支撑 Kubernetes 这样复杂分布式系统所要求的海量测试。真实世界的故障场景必须通过端到端（e2e）测试来演练，才能确保功能正常。不幸的是，e2e 测试很容易出现 flake（随机失败），而且跑一次要花一小时到一整天。

进一步的经验又揭示出其他可以交给机器做的事：

- PR 工作流
  - 贡献者签了我们的 CLA 吗？
  - PR 通过测试了吗？
  - PR 可以合并了吗？
  - 合并提交通过测试了吗？
- Triage
  - 应该由谁来评审这个 PR？
  - 信息够不够，能把 issue 路由给对的人？
  - 这个 issue 还有意义吗？
- 项目健康度
  - 项目里正在发生什么？
  - 我们应该关注什么？

在开发自动化的过程中，我们遵循了几条指导原则：

- 沿用对 Kubernetes 本身有效的 push/poll 控制循环模式
- 偏好无状态、松耦合、只把一件事做好的服务
- 偏好赋能整个社区，而不是赋能少数核心贡献者
- 吃自己的狗粮，避免重复造轮子

## 请出 Prow

这促使我们创建了 [Prow](https://git.k8s.io/test-infra/prow)，作为自动化的中枢。Prow 有点像针对 GitHub 事件的 [If This, Then That](https://ifttt.com/)，自带一套[命令](https://prow.k8s.io/command-help)、[插件](https://prow.k8s.io/plugins)和工具库。我们把 Prow 构建在 Kubernetes 之上，从而摆脱对资源管理与调度的操心，并保证更舒适的操作体验。

下图是 Prow 的基本回路：GitHub 事件进来，Prow 解析成命令或插件动作，触发一次 CI job，产物最终落到 GCS。整条链路是事件驱动的，每个 PR 的每次改动都重新走一遍：

{{< figure src="/images/posts/kubernetes/235-the-machines-can-do-the-work-a-story-of-kubernetes-testing-ci-and-automating-the-contributor-experience/01-prow-loop.svg"
    caption="Prow 的事件驱动回路：webhook 触发命令/插件，插件按需拉起 CI job，job 的日志与结果写回 GCS 供后续分析。" >}}

Prow 让我们可以做这些事：

- 允许社区通过在 issue/PR 下评论命令来做 triage，例如 `/priority critical-urgent`、`/assign mary` 或 `/close`
- 根据改动代码量或涉及的目录自动给 PR 打标签
- 把长时间不活跃的 issue/PR 标记为过期
- 自动合并满足 PR 工作流要求的 PR
- 运行以 [Knative Builds](https://github.com/knative/build)、Kubernetes Pod 或 Jenkins job 形式定义的 CI job
- 强制执行组织级与仓库级的 GitHub 策略，例如[分支保护](https://github.com/kubernetes/test-infra/tree/master/prow/cmd/branchprotector)和 [GitHub 标签](https://github.com/kubernetes/test-infra/tree/master/label_sync)

Prow 最初由构建 Google Kubernetes Engine 的工程效率团队开发，如今由 Kubernetes SIG Testing 的多位成员积极贡献。Prow 已被若干其他开源项目采用，包括 Istio、JetStack、Knative 和 OpenShift。[上手 Prow](https://github.com/kubernetes/test-infra/tree/master/prow#getting-started)只需要一个 Kubernetes 集群和 `kubectl apply starter.yaml`（在 Kubernetes 集群上跑 pod）。

Prow 就位后，我们又撞上其他扩展瓶颈，于是产出更多工具来支撑 Kubernetes 所需的测试规模，包括：

- [Boskos](https://github.com/kubernetes/test-infra/tree/master/boskos)：以池的方式管理 job 资源（例如 GCP project），为 job 借出资源并自动清理（[带监控](http://velodrome.k8s.io/dashboard/db/boskos-dashboard?orgId=1)）
- [ghProxy](https://github.com/kubernetes/test-infra/tree/master/ghproxy)：一个针对 GitHub API 优化的反向代理 HTTP 缓存，确保我们的 token 用量不会撞上 API 限额（[带监控](http://velodrome.k8s.io/dashboard/db/github-cache?refresh=1m&orgId=1)）
- [Greenhouse](https://github.com/kubernetes/test-infra/tree/master/greenhouse)：让我们能用远程 bazel 缓存，为 PR 提供更快的构建与测试结果（[带监控](http://velodrome.k8s.io/dashboard/db/bazel-cache?orgId=1)）
- [Splice](https://github.com/kubernetes/test-infra/tree/master/prow/cmd/splice)：允许我们批量测试并合并 PR，确保合并速度不被测试速度卡住
- [Tide](https://github.com/kubernetes/test-infra/tree/master/prow/cmd/tide)：允许我们合并由 GitHub 查询选出的 PR，而不是按队列顺序合并，配合 splice 可以显著提高合并速度

> 💡 **译注**：Splice + Tide 这一对组合解决的是一个反直觉的瓶颈——合并速度其实取决于测试吞吐。如果每个 PR 都要在最新 master 上重跑一次完整 e2e，那待合 PR 一多，队尾就要等上一天。Splice 把多个 PR 拼成一批一起测，Tide 则放弃「先来先合」，改成每当 master 前进就重新对所有「测试已通过且满足条件」的 PR 做一次筛选。代价是必须假设这些 PR 之间互不冲突（Kubernetes 用 rebase 与文件锁来兜底），收益是合并吞吐与测试吞吐解耦。

## 扩展项目健康度

工作流自动化解决之后，我们把注意力转向项目健康度。我们选择 Google Cloud Storage（GCS）作为所有测试数据的唯一事实来源，这样既能依赖成熟的基础设施，也让社区可以贡献测试结果。随后我们构建了多种工具，帮助个人与整个项目理解这些数据，包括：

- [Gubernator](https://github.com/kubernetes/test-infra/tree/master/gubernator)：展示某个 PR 的结果与测试历史
- [Kettle](https://github.com/kubernetes/test-infra/tree/master/kettle)：把数据从 GCS 搬运到公开可访问的 BigQuery 数据集
- [PR dashboard](https://k8s-gubernator.appspot.com/pr)：一个理解工作流的仪表盘，让贡献者看清哪些 PR 需要关注、以及为什么
- [Triage](https://storage.googleapis.com/k8s-gubernator/triage/index.html)：识别在所有 job 与测试中共同出现的失败
- [Testgrid](https://k8s-testgrid.appspot.com/)：展示某个 job 在历次运行中的结果，并按 job 分组汇总测试结果

下图说明这些工具的分工——同一份 GCS 数据，被五种不同视角消费，回答的是五个不同的问题：

{{< figure src="/images/posts/kubernetes/235-the-machines-can-do-the-work-a-story-of-kubernetes-testing-ci-and-automating-the-contributor-experience/02-data-tools.svg"
    caption="GCS 作为唯一事实来源，Gubernator 看单个 PR、Kettle 转成 BigQuery 数据集、Testgrid 看跨运行的稳定性、Triage 找共同失败、PR dashboard 回答「谁该跟进什么」。" >}}

我们找到云原生计算基金会（CNCF）开发 DevStats，从 GitHub 事件中挖掘洞察，例如：

- [人们最常使用哪些 Prow 命令](https://k8s.devstats.cncf.io/d/5/bot-commands-repository-groups?orgId=1)
- [按时间统计贡献者的 PR 评审量](https://k8s.devstats.cncf.io/d/46/pr-reviews-by-contributor?orgId=1&var-period=d7&var-repo_name=All&var-reviewers=All)
- [PR 工作流各阶段花费的时间](https://k8s.devstats.cncf.io/d/44/pr-time-to-approve-and-merge?orgId=1)

## 走向更远

今天，Kubernetes 项目横跨 5 个 org 的 125 个以上仓库。有 31 个特别兴趣小组（SIG）和 10 个工作组（WG）在协调项目内的开发。过去一年里，项目在 GitHub 上获得了[超过 13,800 名独立开发者的参与](https://k8s.devstats.cncf.io/d/13/developer-activity-counts-by-repository-group?orgId=1&var-period_name=Last%20year&var-metric=contributions&var-repogroup_name=All)。

在任意一个工作日，我们的 Prow 实例[都会跑超过 10,000 个 CI job](http://velodrome.k8s.io/dashboard/db/bigquery-metrics?panelId=10&fullscreen&orgId=1&from=now-6M&to=now)；从 2017 年 3 月到 2018 年 3 月，它跑了 430 万个 job。这些 job 大多会立起一整个 Kubernetes 集群，并用真实场景去演练它。它们让我们能确保所有受支持的 Kubernetes 版本都能跨云厂商、容器引擎和网络插件工作；确保最新版本在开启各种可选特性时能正常工作、能安全升级、满足性能要求，并能跨架构运行。

随着今天 [CNCF 的公告](https://www.cncf.io/announcement/2018/08/29/cncf-receives-9-million-cloud-credit-grant-from-google)——Google Cloud 已开始把 Kubernetes 项目云资源的所有权与管理权移交给 CNCF 社区贡献者——我们很兴奋地踏上另一段旅程。这段旅程让项目基础设施由贡献者社区拥有和运营，遵循与项目其余部分相同、已被验证有效的开放治理模式。觉得这事有意思？来 kubernetes.slack.com 的 `#sig-testing` 找我们聊。

想了解更多？看看这些资源：

- [Prow: Testing the way to Kubernetes Next](https://elder.dev/posts/prow)
- [Automation and the Kubernetes Contributor Experience](https://www.youtube.com/watch?v=BsIC7gPkH5M)

---

## 总结

- **自动化的起点是「把 GitHub 当真相」**：Kubernetes 把 issue、评审、合并、发布全部留在 GitHub 上，才让后续所有机器人有一个统一的事件源，这也是 Prow 能用「事件 → 插件 → job」这种简单结构撑起整个项目的前提。
- **Prow 的本质是控制循环，不是脚本集合**：它沿用 Kubernetes 自己验证过的 push/poll 模式，插件无状态、只做一件事，因此可以水平扩展，也方便社区自己加插件。
- **每个专用工具都在解一个具体的扩展瓶颈**：Boskos 解资源池化、ghProxy 解 API 限额、Greenhouse 解构建慢、Splice+Tide 解合并吞吐；判断是否要自建工具的标准，是这个瓶颈是否已经卡住了人类的吞吐。
- **先有唯一事实来源，再谈仪表盘**：GCS 加上 Kettle 转 BigQuery，让 Gubernator、Testgrid、Triage 这些不同视角的工具可以并存而不互相打架。
- **基础设施本身也要开放治理**：云资源移交 CNCF 社区贡献者，意味着项目不再依赖单一公司的工程效率团队来维护 CI，这也是这套自动化能长期活下去的制度前提。
- 一句话概括：Kubernetes 的成功不只在于调度容器，也在于把「维护一个万人项目」本身变成了一条可自动化的流水线。
