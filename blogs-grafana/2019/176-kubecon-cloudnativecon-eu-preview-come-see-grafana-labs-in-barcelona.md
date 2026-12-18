# KubeCon + CloudNativeCon EU 前瞻：来巴塞罗那见 Grafana Labs！

> 原文标题：KubeCon + CloudNativeCon EU Preview: Come See Grafana Labs in Barcelona!
> 原文链接：https://grafana.com/blog/kubecon-cloudnativecon-eu-preview-come-see-grafana-labs-in-barcelona/
> 发布日期：2019-04-23

---

## 核心要点

- KubeCon + CloudNativeCon EU 2019 于 5 月 21–23 日在巴塞罗那 Fira Gran Via 举办，预计到场 10,000 名云原生从业者。
- Grafana Labs 在本次大会共有 5 场分享：两场 Cortex 专题（Intro 与 Deep Dive）、一场可观测性未来主题 Keynote、一场 Loki 进展、一场 Kubernetes dashboard 实践。
- Cortex 是 Grafana Cloud 托管 Prometheus 的底层技术，两场分享分别覆盖「如何起步」与「如何以微服务形式运维、选存储、调性能」。
- Tom Wilkie 的 Loki 分享会预告 LogQL 这门新查询语言，此时 Loki 正走向 GA。
- 展台位置：Grafana Labs 在 SE2、Prometheus 在 SE14；`kubecon@grafana.com` 可预约产品会谈。

## 导读

这是一篇典型的大会前瞻公告，回答的是「Grafana Labs 在这次 KubeCon EU 上讲什么、在哪里能找到他们」。它的信息价值不在观点，而在于给出了一张 2019 年上半年的时间切片：Cortex 与 Loki 是当时 Grafana Labs 押注的两个方向，前者解决 Prometheus 的横向扩展与长期存储，后者把 Prometheus 的 label 模型搬到日志上。读完你能知道这几场 talk 分别对应产品的哪个阶段，也能看出 Grafana Labs 与 Weaveworks、Red Hat 在 Cortex 上的合作姿态。

---

KubeCon + CloudNativeCon 的车队这个月要回到欧洲了，预计将有 10,000 名云原生爱好者涌向巴塞罗那的 Fira Gran Via。现在报名还来得及，你仍然可以[注册](https://events.linuxfoundation.org/events/kubecon-cloudnativecon-europe-2019/register/)。

已经订好行程、收拾好行李了？下面是你在大会期间能找到 Grafana Labs 团队成员的地方：

## 演讲与 Keynote

**5 月 21 日（周二）11:05** [Intro to Cortex](https://kccnceu19.sched.com/event/MPhX/intro-cortex-tom-wilkie-grafana-labs-bryan-boreham-weaveworks)：Grafana Labs 的 Tom Wilkie 与 Weaveworks 的 Bryan Boreham 会演示搭建一套自己的 Cortex 集群有多简单——Grafana Cloud 的托管 Prometheus 用的就是这套技术。

**5 月 22 日（周三）15:55** [Deep Dive: Cortex](https://kccnceu19.sched.com/event/MPjK/deep-dive-cortex-tom-wilkie-grafana-labs-bryan-boreham-weaveworks)：Tom 和 Bryan 会往 Cortex 更深处走，讲如何以一组微服务的形式运行它、如何在多种云存储方案之间做选择，以及如何调优 Cortex 拿到最好的性能。

**5 月 23 日（周四）9:58** [Keynote: Metrics, Logs & Traces: What Does the Future Hold for Observability?](https://kccnceu19.sched.com/event/MRzA/keynote-metrics-logs-traces-what-does-the-future-hold-for-observability-tom-wilkie-vp-product-grafana-labs-frederic-branczyk-software-engineer-red-hat)：Tom 与 Red Hat 的 Frederic Branczyk 会一起展望可观测性领域正在冒头的一些进展。

**5 月 23 日（周四）11:55** [Grafana Loki: Like Prometheus, But for Logs](https://kccnceu19.sched.com/event/MPbj/grafana-loki-like-prometheus-but-for-logs-tom-wilkie-grafana-labs)：Tom 会讲 Loki 走向 GA 的进程，包括提前剧透一下新的 LogQL 查询语言。

**5 月 23 日（周四）16:45** [Fool-Proof Kubernetes Dashboards for Sleep-Deprived Oncalls](https://kccnceu19.sched.com/event/MPbv/fool-proof-kubernetes-dashboards-for-sleep-deprived-oncalls-david-kaltschmidt-grafana-labs)：Grafana Labs 的 David Kaltschmidt 会演示社区里为 Kubernetes 提供的最好的那批 dashboard。

## 赞助商展区

**Grafana Labs 展台**位于赞助商展区的 SE2。过来打个招呼吧，工程团队的 David、Tom、Goutham 和 Ganesh 都在。

**Prometheus 展台**位于赞助商展区的 SE14。Grafana Labs 的 Goutham Veeramachaneni 会在场，聊 [Prometheus](https://grafana.com/oss/prometheus/?pg=kubecon-cloudnativecon-eu-preview-come-see-grafana-labs-in-barcelona&plcmt=in-text) 项目的最新进展。

**预约会谈**，和我们的团队聊聊 Grafana Enterprise 与 Grafana Cloud 的更多细节：[在这里登记](https://calendly.com/aude-grafana/kubecon)，或发邮件到 [kubecon@grafana.com](mailto:kubecon@grafana.com)。

期待在巴塞罗那见到你！

> 💡 **译注**：Cortex 与 Loki 是同一套设计思路的两个产物。Cortex 把 Prometheus 的横向扩展拆成 distributor、ingester、querier、store-gateway 等可独立伸缩的微服务，指标块落到对象存储；Loki 则把这套「只索引 label、日志正文压缩后落对象存储」的模型搬到日志上，因此查询语言 LogQL 的语法刻意与 PromQL 对齐。理解这一点，就能看懂为什么同一批人在同一场大会上连讲两场 Cortex、又讲一场 Loki：它们共用存储与索引的底层取舍。

---

## 总结

**关键结论**

- KubeCon + CloudNativeCon EU 2019 于 5 月 21–23 日在巴塞罗那 Fira Gran Via 举办，预计到场 10,000 名云原生从业者
- Grafana Labs 在本次大会共有 5 场分享：两场 Cortex 专题（Intro 与 Deep Dive）、一场可观测性未来主题 Keynote、一场 Loki 进展、一场 Kubernetes dashboard 实践
- Cortex 是 Grafana Cloud 托管 Prometheus 的底层技术，两场分享分别覆盖「如何起步」与「如何以微服务形式运维、选存储、调性能」

**行文脉络**

- 演讲与 Keynote
- 赞助商展区

*（本段由正文结构与核心要点自动整理。）*
