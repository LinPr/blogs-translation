# Grafana Loki GitHub star 数破 20K：关于这个开源日志项目的 20 个趣事

> 原文标题：Grafana Loki hits 20K GitHub stars: 20 fun facts about the open source logging project
> 原文链接：https://grafana.com/blog/grafana-loki-hits-20k-github-stars-20-fun-facts-about-the-open-source-logging-project/
> 发布日期：2023-09-12

---


## 核心要点

- 5. 自 2019 年 6 月 3 日首个 beta 版本发布以来，Loki 项目已发布 40 个版本
- 为庆祝 20K 这个节点，下面是关于 Grafana Loki 的 20 个完全随机但有趣的冷知识与小贴士
- 2. 现网有超过 100,000 个活跃的 Grafana Loki 集群，该项目在 Docker Hub 上的镜像拉取次数超过 10 亿
- 8. 编写 LogQL —— 这门受 PromQL 启发的强大日志查询语言 —— 在 Grafana 9 引入 Grafana Loki 查询构建器之后变得轻松多了
- 9. 来看看 Loki 2.3 引入的、针对非结构化日志格式的极速 pattern parser

## 导读

[Grafana Loki 的 GitHub 仓库](https://github.com/grafana/loki)刚刚突破 20K stars！你没法拿 GitHub star 去星巴克换咖啡，也没法用它付房租，但这是一个重要的里程碑，见证了这个开源项目巨大的动能。感谢 Grafana Loki 社区 —— 没有你们就没有这一切！

---

%3Aquality(90)%2F&w=3840&q=75)

为庆祝 20K 这个节点，下面是关于 Grafana Loki 的 20 个完全随机但有趣的冷知识与小贴士：

1. Grafana Loki 最早由我们（现任）CTO Tom Wilkie 于 2018 年 12 月在 [KubeCon Seattle 上介绍](https://thenewstack.io/tns-context-grafana-loki-and-kubecon-takeaways/)。
2. 现网有超过 100,000 个活跃的 Grafana Loki 集群，该项目在 [Docker Hub 上的镜像拉取次数超过 10 亿](https://hub.docker.com/r/grafana/loki)。
3. [Grafana Loki OSS 背后的官方团队](https://github.com/grafana/loki/blob/main/docs/sources/community/governance.md)目前有 20 名成员。
4. 自 2020 年底开办以来，已有超过 1,100 人参加过我们的「Introduction to Loki」工作坊！[登记接收通知](https://grafana.com/workshops/loki-workshop-interest/?pg=blog&plcmt=body-txt)，下一期可以线上或线下参加。
5. 自 2019 年 6 月 3 日首个 beta 版本发布以来，Loki 项目已发布 40 个版本。Loki 于 2019 年 11 月[正式 GA](https://grafana.com/blog/2019/11/20/loki-reaches-ga-with-v1.0.0-release/?pg=blog&plcmt=body-txt)。
6. 截至目前，Loki GitHub 项目的主分支已收到来自 100 多位贡献者的 5,586 次提交！
7. [Loki GitHub 仓库的第一次提交](https://github.com/grafana/loki/commits/ca6dd2c8d55bd5b1ca5908f89120493cef8b746e/Makefile)由 Tom Wilkie 于 2018 年 4 月 15 日完成。
8. 编写 [LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=blog&plcmt=body-txt) —— 这门受 PromQL 启发的强大日志查询语言 —— 在 Grafana 9 引入 [Grafana Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=blog&plcmt=body-txt)之后变得轻松多了。
9. 来看看 Loki 2.3 引入的、针对非结构化日志格式的[极速 pattern parser](https://grafana.com/blog/2021/08/09/new-in-loki-2.3-logql-pattern-parser-makes-it-easier-to-extract-data-from-unstructured-logs/?pg=blog&plcmt=body-txt)。
10. 一些重要里程碑版本让 Loki 更易用，例如移除了[排序约束](https://grafana.com/blog/2021/12/03/new-feature-in-loki-2.4-no-more-ordering-constraint/?pg=blog&plcmt=body-txt)的 Loki 2.4。
11. [RedHat 已采用 Loki](https://access.redhat.com/documentation/en-us/openshift_container_platform/4.12/html/logging/cluster-logging-loki)，在其 OpenShift Kubernetes 发行版中与 Grafana、Prometheus 并列用于日志聚合。
12. 2.7 版本引入的[基于 TSDB 的新索引](https://grafana.com/blog/2022/12/01/grafana-loki-2.7-release/?pg=blog&plcmt=body-txt)是游戏规则的改变者。凭借这个更高效、更快速、更可扩展的 TSDB 索引，Loki 的搜索吞吐峰值达到 1TB/sec。它也像前一代 [boltdb-shipper](https://grafana.com/docs/loki/latest/operations/storage/boltdb-shipper/?pg=blog&plcmt=body-txt) 索引一样存放在对象存储中。完整内容见 Loki 维护者 Owen Diehl 的[关于 TSDB 的博客](https://lokidex.com/posts/tsdb/)。
13. [简单可扩展部署（SSD）模式](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=blog&plcmt=body-txt#simple-scalable-deployment-mode)让在生产环境部署 Loki 更简单。如果日志量超过每天几百 GB，或者你希望把读写关注点分离，Loki 提供了 SSD 模式。该模式可扩展到每天数 TB 乃至更多日志。对于非常大的 Loki 安装，如果你希望对每个组件做更细粒度控制，也可以考虑更复杂的[微服务模式](https://grafana.com/docs/loki/latest/get-started/deployment-modes/?pg=blog&plcmt=body-txt#microservices-mode)。
14. Loki 社区产生了非常多的优秀文章与演讲，我们不想偏袒任何一篇。你可以翻阅多年来发布在 Grafana Labs 博客上的全部 [Loki 相关博客](https://grafana.com/tags/loki/?pg=blog&plcmt=body-txt)与演讲。
15. Grafana Cloud 运行着由 Grafana Loki 驱动的超大多租户集群，服务着 [Houzz](https://grafana.com/success/houzz/?pg=grafana-loki-hits-20k-github-stars-20-fun-facts-about-the-open-source-logging-project&plcmt=in-text)、[Paradigm](https://grafana.com/blog/2023/05/22/why-paradigm-switched-to-grafana-cloud-inside-their-observability-stack/?pg=blog&plcmt=body-txt)、[Medallia](https://grafana.com/blog/2022/11/21/how-grafana-unites-medallias-observability-stack-for-faster-better-insights/?pg=blog&plcmt=body-txt) 等客户。有些集群每月摄入接近 2PB 的日志，我们每个 Loki 版本都在与客户一起推动这条曲线。
16. Grafana 日志可观测性团队持续带来很棒的功能来改善日志探索体验，例如 Grafana 10 里[重新设计的日志上下文](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v10-0/?pg=blog&plcmt=body-txt#redesigned-and-improved-log-context)。
17. 为展示 Loki 与 LogQL 能力而做的 [Loki Nginx 看板](https://play.grafana.org/d/T512JVH7z/loki-nginx-service-mesh-json-version?orgId=1)是社区经久不衰的宠儿。
18. 敬请期待更多改变游戏规则的功能！OpenTelemetry 新的日志标准势头很足。可以把 OpenTelemetry 数据发送到 [Grafana Cloud OTLP 端点](https://grafana.com/docs/grafana-cloud/data-configuration/send-data-otlp/?pg=grafana-loki-hits-20k-github-stars-20-fun-facts-about-the-open-source-logging-project&plcmt=in-text)。
19. 更多关于 Grafana Loki 的激动人心的消息将在 [ObservabilityCON 2023](https://grafana.com/blog/2023/08/22/observabilitycon-2023-is-coming-to-london/) 上公布 —— 这场开源可观测性的顶级活动将于 11 月 14–15 日来到伦敦。[立即报名](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt)获取最新动态。
20. 如果你读到了列表这一条，谢谢你成为 Loki 社区的一员，为 Grafana Loki 的惊人动能做出贡献。让我们朝着 30K stars 乃至更远前进！

想进一步了解日志？看看我们近期的 Grafana Office Hours 节目「[Getting started with Grafana Loki](https://www.youtube.com/watch?v=OLebNPLIJMI)」，其中讲解了为什么需要日志聚合、Loki 如何工作、Loki 如何融入 Grafana LGTM 栈等内容。

你也可以深入我们的 [Grafana Loki 文档](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt)，或关注即将举办的「[How to get started with logging](https://grafana.com/go/webinar/getting-started-with-logging-and-grafana-loki/?pg=blog&plcmt=body-txt)」网络研讨会。

> 💡 **译注**：GitHub star 数常被当作开源项目人气的粗略指标，但真正衡量项目健康度的是贡献者数量、提交活跃度与实际部署规模 —— 本文第 2、3、6 条正是从这几个维度补充说明的。

下图示意 Grafana Loki 的定位与周边生态：

```
                     ┌──────────────────────────────┐
   应用/Agent ──────▶│  Loki（日志存储与查询）      │
   （Promtail/Alloy/ │  · TSDB 索引（对象存储）     │
     OTel Collector）│  · LogQL 查询                │
                     └──────────────┬───────────────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              ▼                     ▼                     ▼
       Grafana 看板          Grafana Cloud         GEL（企业版）
       Explore 日志上下文    多租户托管集群        1.8+ / 合规场景
```

Loki 只索引标签、不索引日志正文，这是它成本远低于全文索引方案的根本原因。

---

## 总结

**关键结论**

- 5. 自 2019 年 6 月 3 日首个 beta 版本发布以来，Loki 项目已发布 40 个版本
- 为庆祝 20K 这个节点，下面是关于 Grafana Loki 的 20 个完全随机但有趣的冷知识与小贴士
- 2. 现网有超过 100,000 个活跃的 Grafana Loki 集群，该项目在 Docker Hub 上的镜像拉取次数超过 10 亿

*（本段由正文结构与核心要点自动整理。）*
