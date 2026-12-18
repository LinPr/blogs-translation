# Grafana Cloud 推出 Kubernetes Monitoring：一个视图看穿整个集群

> 原文标题：Introducing Kubernetes Monitoring in Grafana Cloud
> 原文链接：https://grafana.com/blog/introducing-kubernetes-monitoring-in-grafana-cloud/
> 发布日期：2022-07-14

---

## 核心要点

- Grafana Cloud 上线 Kubernetes Monitoring：在集群里装上 Grafana Agent，几分钟内 kube-state metrics 就会写进云端 Prometheus，指标、日志、Kubernetes 事件与预制 dashboard / 告警开箱即用。
- 新增「集群导航」视图，支持集群 → namespace → workload → pod 逐层下钻；pod 级可直接看状态、流式日志、Kubernetes 事件与容器细节。
- 预制 dashboard 覆盖集群、namespace、workload、pod 四个层级的 CPU 用量，以及运行中的 pod 与存储操作。
- 所有 Grafana Cloud 用户（含免费层）都能用；已经在用旧版 Kubernetes 集成的账号会自动获得新方案，无需任何额外配置。
- 下一步是把 trace 也做成一键配置，直接发到托管的 Grafana Tempo 端点。

## 导读

Kubernetes 早已是规模化部署的默认底座，但「知道集群里正在发生什么」这件事并没有随之变简单。Grafana Cloud 这次给出的答案不是再堆一个 dashboard，而是一个自顶向下的导航界面：从集群到 namespace、再到 workload 和单个 pod，每一层都能看到该层的资源消耗与异常状态，并且随时横跳到相关的 dashboard 与日志查询。整条链路只需要在集群里部署一次 Grafana Agent。如果你正在评估「自建 kube-prometheus-stack 还是买托管」，这篇发布公告给出了 Grafana 侧的产品边界和下一步路线。

---

Kubernetes 已经成为开发者与公司部署大规模应用、快速迭代、管理海量服务时的标准容器编排技术。

在 Grafana Labs，我们意识到用户需要更强大的能力，才能成功盯住集群内部发生的一切。无论你是在滚动发布新变更的应用开发者、想找到更好方式排查基础设施故障的 SRE，还是维护集群底层裸金属服务器的 DevOps 管理员，我们都想帮上忙。

这就是 [Kubernetes Monitoring in Grafana Cloud](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)——面向组织内所有 Kubernetes 使用层级的完整方案。Kubernetes Monitoring 对所有 [Grafana Cloud](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 用户开放，包括慷慨的免费层用户。（如果你还没有 Grafana Cloud 账号，可以[现在注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！）

Grafana Cloud 用户只需把 Grafana Agent 装到自己的 Kubernetes 集群上，几分钟内 kube-state metrics 就会被送到 Prometheus 和 Grafana。此后，Grafana Cloud 用户就能开箱获得 Kubernetes 基础设施的指标、日志、Kubernetes 事件，以及预制的 dashboard 和告警。

*注意：已经在用现有 Kubernetes 集成接收数据的 Grafana Cloud 用户，账号会自动获得新的 Kubernetes Monitoring 方案，不需要额外配置。*

![一次安装完成全部采集：Grafana Agent 从 kube-state-metrics 与 kubelet 侧取指标、抓容器日志与 Kubernetes 事件，remote_write 到 Grafana Cloud 的 Prometheus，再由集群导航视图与预制 dashboard 统一呈现。](/images/posts/grafana/968-introducing-kubernetes-monitoring-in-grafana-cloud/01-data-flow.svg)

## Kubernetes Monitoring：集群导航来了

随着 Kubernetes Monitoring 方案发布，我们很高兴推出**集群导航视图**——一个全新的界面，用来在每一层级上可视化 Kubernetes 对象。

用户可以快速跳到指定的 namespace，看正在运行的 Kubernetes pod 有多少个、实时观察 deployment 的推进，或者筛出那些 pod 处于非预期状态的 workload。

你还可以继续深入 workload，一眼看到 CPU 使用率、pod 状态，或者在新窗口里跳转到相关 dashboard 和日志查询。

最后，借助集群导航，用户可以下钻到 pod 级别，查看 pod 状态、流式 pod 日志、Kubernetes 事件、容器细节，以及快速判断应用状态所需的其他重要信息。

> 💡 **译注**：这里要区分两类「Kubernetes 指标」。kube-state-metrics 监听的是 Kubernetes API 里的**对象状态**（deployment 期望副本数 vs 实际就绪副本数、pod 的 phase、重启次数），回答的是「集群认为事情应该是什么样」；而 kubelet / cAdvisor 暴露的是**运行时资源用量**（CPU、内存、网络、磁盘 IO），回答的是「实际消耗了多少」。集群导航里「workload 是否健康」靠前者，「用了多少资源」靠后者，两边缺一不可，这也是为什么只装一个 Agent 却要同时抓两类端点。

## 为 Kubernetes Monitoring 预制的 Grafana dashboard

除了集群导航视图，安装 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 还会带给你一批预制的 Kubernetes dashboard 与告警，用于在集群、namespace、workload、pod 四个层级监控 CPU 使用率。因此 Grafana Cloud 用户可以直接在 dashboard 里开始跟踪资源用量、运行中的 pod 和存储操作。

## 进一步了解 Kubernetes Monitoring

我们非常兴奋能分享这套完整的 Kubernetes Monitoring 方案，各个层级的 Kubernetes 用户都能从中受益。

这次发布只是个开始。我们还在做开箱即用的配置，好把 trace 直接发到托管的 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 端点，请留意后续更新。我们很想听听你对 Grafana Cloud 里 Kubernetes Monitoring 的看法，以及接下来希望看到哪些功能。欢迎来 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=introducing-kubernetes-monitoring-in-grafana-cloud&plcmt=in-text) 直接找我们聊。

想了解如何上手 Grafana Cloud 里的 Kubernetes Monitoring，请访问 [Kubernetes Monitoring 方案页](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，并查阅 [Kubernetes Monitoring 文档](https://grafana.com/docs/grafana-cloud/kubernetes-monitoring/?pg=blog&plcmt=body-txt)。

*如果你还没用上 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**，享不限量指标、日志、trace 与用户数，长期保留，以及一个 Enterprise 插件。*

---

## 总结

- **产品定位**：Kubernetes Monitoring 把采集（Grafana Agent）、存储（云端 Prometheus）、呈现（集群导航 + 预制 dashboard/告警）打包成一个托管方案，替代自建 kube-prometheus-stack 的运维负担。
- **交互核心是下钻而非堆图**：先看集群整体，再按 namespace / workload / pod 逐级定位，每一层都能横跳到对应的 PromQL 或 LogQL 查询——这是排障路径，不是浏览路径。
- **落地成本极低**：一次 Agent 安装即可；存量使用旧集成的账号自动迁移，不需要改配置。
- **边界要看清**：2022 年这次发布覆盖的是指标、日志、Kubernetes 事件与 CPU 维度的预制告警；trace 只是路线图上的下一项，别把「即将支持」当成已可用。
- 一句话：它卖的不是 dashboard，而是「从集群到 pod 的一条连续视线」。
