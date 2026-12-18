# 用全新的 Grafana Cloud 集成轻松监控并告警 Kubernetes 集群

> 原文标题：Easily monitor and alert on your Kubernetes clusters with the new Grafana Cloud integration
> 原文链接：https://grafana.com/blog/easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/
> 发布日期：2021-05-20

---

## 核心要点

- Grafana Cloud 上线 Kubernetes 原生集成：用 Grafana Agent 采集集群指标，开箱即可监控与告警。
- 过去要手动配 Prometheus Operator，或写一堆自定义配置让 Agent 去抓 `kubelet` 和 `cadvisor`，耗时且容易出错。
- 现在几次点击就能把预配置好的 Grafana Agent 部署进集群，自动抓取 `cadvisor` 与 `kubelet` 端点。
- 覆盖四层指标：cluster / namespace / pod / container（网络带宽、CPU、内存），kubelet 指标（操作速率、节点 CPU 与内存），以及 persistent volume 的磁盘与 inode 使用率。
- 附带 6 个预配置 dashboard、1 条 recording rule，并支持多集群视图。

## 导读

这篇是 Grafana Cloud Kubernetes 集成的发布公告，回答的是「在 Grafana Cloud 上看 K8s 集群，还需要自己搭采集链路吗」。结论是不需要：集成把 Grafana Agent 的部署、`cadvisor`/`kubelet` 的抓取配置、面板和 recording rule 一起打包，用户只要点几下。读完你会知道这个集成具体采了哪几类指标、省掉了过去哪一步最容易出错的手工配置，以及多集群场景下该怎么用。

---

今天我们很高兴推出面向 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 的 [Kubernetes 集成](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-kubernetes/?pg=blog&plcmt=body-txt)。Grafana Cloud 是我们可组合的可观测性平台，用 Grafana 把指标、日志和链路汇聚到一起。Grafana Cloud 用户现在可以借助 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=body-txt) 轻松监控并对核心 Kubernetes 集群指标告警。Grafana Agent 是我们轻量的可观测性数据采集器，针对向 Grafana Cloud 发送指标、日志和链路数据做了优化。

## 为简单而生

过去，在 Grafana Cloud 上搭 Kubernetes 监控，要么用 Prometheus Operator，要么用 Grafana Agent 配一套繁琐的自定义配置与部署流程。这涉及配置 `kubelet`、`cadvisor` 之类的抓取端点，既费时又容易出错。所以我们想把它变简单。

这正是 Kubernetes 集成要做的事。只需几次点击，它就能让你：

- 快速把一个预配置好的 Grafana Agent 部署进集群，由它抓取 `cadvisor` 与 `kubelet` 端点。
- 监控并对 cluster、namespace、pod、container 级指标告警，例如网络带宽、CPU 使用率、内存使用率等。
- 监控并对 kubelet 指标告警，例如操作速率、节点 CPU 与内存使用率。
- 监控并对 persistent volume 指标告警，例如磁盘与 inode 使用率。
- 用多集群视图可视化这些指标。
- 使用 6 个预配置 dashboard 和 1 条 recording rule。

![Kubernetes 集成的采集链路：预配置的 Grafana Agent 在集群内抓取 cadvisor 与 kubelet 端点，把指标发往 Grafana Cloud，再由预置面板与告警消费。](/images/posts/grafana/662-easily-monitor-and-alert-on-your-kubernetes-clusters-with-the-new-grafana-cloud-integration/01-agent-scrape-path.svg)

> 💡 **译注**：`cadvisor` 与 `kubelet` 是两类互补的指标来源。`kubelet` 的 `/metrics` 暴露节点与控制面视角的数据（节点 CPU/内存、卷、容器运行时操作速率），`cadvisor` 的 `/metrics/cadvisor` 才暴露每个容器的资源用量。把它们放在同一个集成里，是因为只抓 kubelet 时你看到的是「节点忙」，但看不到「哪个 pod 在忙」——排障时这两层缺一不可。也正因为要看容器粒度，Agent 必须能就近访问每个节点上的这两个端点，否则采集本身就会先被网络问题拖垮。

## 开始使用

与 Kubernetes 的原生集成现已面向 Grafana Cloud 用户开放。

如果你还没在用 Grafana Cloud，我们提供了新的免费与付费方案，适配各种场景——[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。这是开始观测指标、日志、链路和 dashboard 最省事的方式。

想进一步了解 Grafana Cloud 的 Kubernetes 集成，请查看[我们的 Kubernetes 集成文档](https://grafana.com/docs/grafana-cloud/reference/integrations/integration-kubernetes/?pg=blog&plcmt=body-txt)和 [Kubernetes 解决方案页](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt)，那里有该集成的最新更新与内容。

## 告诉我们你的想法

告诉我们你希望 Kubernetes 集成支持什么！你可以在 [Grafana Labs Community Slack](https://grafana.slack.com/?pg=blog&plcmt=body-txt) 的 [#integrations](https://grafana.slack.com/archives/C02258LJ6HY) 频道与 Cloud Integrations 团队交流。

*Grafana Cloud 是上手指标、日志、链路和 dashboard 最省事的方式。我们提供慷慨的永久免费层，以及适配各种场景的付费方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

## 总结

- **省掉的是「配置」而不是「能力」**：集成没有新增指标源，它把 Prometheus Operator 或手工 Agent 配置那一步固化成模板，降低的是部署门槛与出错概率。
- **采集范围决定了你能回答什么问题**：cluster/namespace/pod/container + kubelet + PV 三组指标，分别对应「谁在吃资源」「节点是否健康」「存储是否要满」三类问题。
- **多集群视图是给平台团队用的**：单集群看 pod，多集群看集群间负载与容量差异，这也是集成和裸 Prometheus 配置最不一样的地方。
- **开箱面板不等于开箱告警策略**：6 个 dashboard 和 1 条 recording rule 是起点，阈值仍要按自己的业务基线调。
- 一句话：这是一个「点几下就把 K8s 采集链路接上」的托管集成，适合不想维护 Prometheus Operator 又需要标准 K8s 指标的团队。
