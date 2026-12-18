# 视频：看这段新 Grafana Enterprise Logs 的初体验 demo

> 原文标题：VIDEO: Watch this first-look demo of the new Grafana Enterprise Logs
> 原文链接：https://grafana.com/blog/video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs/
> 发布日期：2021-02-24

---

## 核心要点

- Grafana Enterprise Logs 是 Grafana Enterprise Stack 的新成员，定位是让大型组织在自己的基础设施上组合并扩展可观测性。
- 它由 Grafana Loki 开源项目驱动，并且由该项目的 maintainers 亲自打造，可自托管、按企业规模安全运行。
- 差异点在三处：日志索引方式、存储方式，以及管理面（administration control）。
- 这段约 3 分钟的 demo 只演示一件事：用 Grafana Enterprise Logs 的管理界面为团队创建实例（instance）与访问策略（access policy）。
- 后续深入内容在 3 月 18 日的同名 webinar，官方文档也同步可查。

## 导读

这是一段三分钟的演示视频的文字说明，回答的是「Grafana Enterprise Logs 的管理面长什么样、日常要为团队做哪些操作」。它不讲架构原理，只把「创建实例 → 配访问策略」这条最常走的管理路径演一遍。读完（或看完）你能确认两件事：这个产品确实是把 Loki 的运维能力产品化成了界面操作，以及它面向的是「多个团队、需要隔离与授权」的自托管场景，而不是单机玩具。

---

我们[最近发布了 Grafana Enterprise Logs](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/?pg=video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs&plcmt=in-text)，它是 [Grafana Enterprise Stack](https://grafana.com/products/enterprise/?pg=video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs&plcmt=in-text) 的最新成员，专为大型组织在自己的基础设施上组合并扩展可观测性而打造。

Grafana Enterprise Logs 由云原生日志聚合开源项目 [Grafana Loki](https://grafana.com/oss/loki/?pg=video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs&plcmt=in-text) 驱动，并由该项目的 maintainers 构建，它在日志索引、存储和管理控制上提供了一套独特的做法，让公司能够安全地大规模运行它。

我做了这段简短的 demo，展示用 Grafana Enterprise Logs 的管理界面为你的团队创建并使用新的实例和访问策略有多么简单。

> 🎬 视频：[Grafana Enterprise Logs - First Look](https://www.youtube.com/watch?v=3_QnLAw4Q4Y)（Grafana 官方 YouTube 频道）

希望你喜欢这次对 Grafana Enterprise Logs 的初体验。想更深入了解，请务必报名 3 月 18 日的 webinar：[「Grafana Enterprise Logs: Logging with security and scale」](https://grafana.com/go/webinar/grafana-enterprise-logs-logging-with-security-and-scale?pg=video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs&plcmt=in-text)。你也可以[在文档里进一步了解 Grafana Enterprise Logs](https://grafana.com/docs/enterprise-logs/latest/?pg=video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs&plcmt=in-text)，如果想试用，请[联系我们](https://grafana.com/contact?about=grafana-enterprise-logs&pg=video-watch-this-first-look-demo-of-the-new-grafana-enterprise-logs&plcmt=in-text)！

> 💡 **译注**：这里「instance 与 access policy」两个概念值得点明——它们是 Loki 多租户模型的两种企业级封装。Loki 里租户由 `X-Scope-OrgID` 头区分，落地到产品上就变成了「实例」这个资源单元；而 access policy 决定哪个 token 能写哪个实例、能查哪些 label，等于把原来靠网关和手配 header 完成的隔离，收进了带审计的管理界面。所以 demo 展示的不是「安装」，而是「把一套 Loki 集群切成多个团队的可用资源」——这正是自托管大型组织最费人力的部分。

---

## 总结

- **定位**：Grafana Enterprise Logs 是 Grafana Enterprise Stack 里的日志组件，自托管、面向大型组织，不是 Grafana Cloud 的替代品。
- **血统**：由 Grafana Loki 的 maintainers 构建、以 Loki 为内核，因此日志索引与存储的取舍延续 Loki 的思路，企业版在此之上补管理面。
- **演示范围很窄**：三分钟只覆盖「创建实例」与「配置访问策略」，读这篇不会学到查询语法或部署拓扑。
- **下一步在别处**：想要架构与规模细节，官方的 3 月 18 日 webinar 和 `/docs/enterprise-logs/` 文档才是入口，本文只是引子。
