# Grafana OnCall OSS 发布：给开源社区的值班管理工具

> 原文标题：Introducing Grafana OnCall OSS, on-call management for the open source community
> 原文链接：https://grafana.com/blog/introducing-grafana-oncall-oss-open-source/
> 发布日期：2022-06-15

---

## 核心要点

- Grafana OnCall 以 **1.0.0** 版本开源发布，成为 Grafana Labs 继 Grafana、Loki、Tempo、Mimir 之后第 5 个开源项目，补齐了自托管/本地部署场景的值班管理能力。
- 该产品 2021 年 11 月随收购 Amixr Inc. 亮相时只提供 SaaS 形态，2022 年 2 月才在 Grafana Cloud 上 GA；免费套餐含 3 个 Grafana OnCall 活跃用户。
- 先做 SaaS 而非先开源的关键理由：值班管理系统必须与被监控的基础设施**解耦**，故障发生时才有「指定幸存者」可用；Grafana Cloud 还有 7×24 团队持续验证 SMS、Slack 等通知通道是否连通。
- 开源前团队用 Grafana k6 在 Grafana Cloud 上做了大规模压测，并打磨了自托管可运维性，因此敢于直接以 1.0.0 发布而不是 0.x 预览。
- 自托管用户仍可把 Grafana Cloud 当作 SMS/电话的发送网关，并用 Grafana Cloud 反过来监控自己的 OnCall 安装。
- 首次 Grafana OnCall 社区会议定于 2022 年 6 月 22 日 14:00 UTC。

## 导读

这是 Grafana Labs 在 GrafanaCONline 2022 开幕主题演讲上同步发布的一篇产品公告，回答的是「为什么过去半年一直被追问的那件事终于发生了」：Grafana OnCall 开源了。文章没有停在版本号上，而是把决策链条讲清楚了——先做 SaaS 是因为值班系统需要独立于被监控系统，后开源是因为社区在安全合规、敏感数据、弱网远程环境上确实需要自托管。读完你会知道 1.0.0 这个版本号背后做了哪些准备，以及自托管之后哪些能力仍然依赖 Grafana Cloud。

---

去年 11 月，我们发布了 [Grafana OnCall](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text)，一款易用的值班（on-call）管理工具，通过为开发者量身定制的简化流程和界面来减少重复劳动。

Grafana OnCall 源自 Grafana Labs [对 Amixr Inc. 的收购](https://grafana.com/about/press/2021/11/09/grafana-labs-previews-future-of-observability-at-observabilitycon-2021/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text)，最初是一个纯云端方案，今年 2 月才[向所有 Grafana Cloud 用户正式可用](https://grafana.com/blog/2022/02/02/grafana-oncall-is-now-generally-available-on-grafana-cloud-with-a-generous-free-tier/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text)，付费版和免费版都覆盖。DevOps 和站点可靠性工程（SRE）团队可以轻松把值班管理接进现有的 Grafana 部署、告警源和监控工具。结果如何？在统一视图里监控事件响应，让故障解决得更快。

但我们也意识到，托管方案并不是对社区里每个人都最合适的值班管理方案。无论是出于安全合规要求、第三方敏感数据、网络受限的远程站点，还是其他原因，自首次发布以来我们收到了大量询问：你们打不打算开源 Grafana OnCall？什么时候？

我们的回答是：会，而且是现在。在今天 [GrafanaCONline 2022 开幕主题演讲](https://grafana.com/go/grafanaconline/2022/keynote-whats-new-in-grafana-9/?pg=blog&plcmt=body-txt)上，我们宣布 [Grafana OnCall 成为 Grafana Labs 最新的开源项目](https://github.com/grafana/oncall)。与 [Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)、[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)、[Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 并列，[Grafana OnCall OSS](https://grafana.com/oss/oncall/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text) 为自管理和本地部署提供了一套开源的值班管理工具，进一步扩展了我们开放、可组合的可观测性栈。

> 💡 **译注**：值班管理（on-call management）不是告警本身，而是告警之后「人」这一层：谁在值班、几点该叫醒谁、几分钟没人响应就升级给谁、事后怎么回溯这次响应。把这一层独立成系统，是为了避免「告警系统和你监控的业务一起挂掉」——这也是下面要讲的「指定幸存者」逻辑的由来。

## 为什么 Grafana OnCall 先在 Grafana Cloud 上做

我们最初把 [Grafana OnCall 作为 SaaS 工具提供](https://grafana.com/blog/2021/11/09/announcing-grafana-oncall/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text)，有几个原因。业界普遍认同的一点是：值班管理系统越独立，对整个运维体系越有利。一旦出问题，会有一个在你基础设施之外的「指定幸存者」帮你定位故障。

但 Grafana OnCall 虽然与你的内部系统保持分离，它自身必须保持稳定连通。[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 提供一支全球范围的 7×24 团队来测试和监控这些连接，因此 Grafana OnCall 用户不必担心通知能否通过 SMS、Slack 或其他 ChatOps 工具送达正确的人。

此外，Grafana OnCall 还帮助 DevOps 和 SRE 团队更高效地协作、优化值班流程、更快地解决故障——同时享受与我们全托管可观测性栈 [Grafana Cloud](https://grafana.com/products/cloud/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text) 的深度集成。

## 面向开源社区的值班管理

把 Grafana OnCall 开源并不算太意外。从我和 Ildar Iskhakov 一起创办 Amixr 起，我们就想让这款值班管理工具开源，让更广泛的社区都能用上。

但在那之前，我们花了很多功夫确保产品足够易于运维，让用户可以毫无摩擦地自行部署。我们还要保证它在自管理环境下足够可靠、足够有韧性。类似于我们[把 Grafana Mimir 扩展到 10 亿活跃序列](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text)时做的事，我们用 [Grafana k6](https://k6.io/) 在 Grafana Cloud 上对软件做了充分压测，而我们对 Grafana OnCall 的整体性能有足够信心，所以直接以 1.0.0 版本发布开源版。

如今，作为社区里少数可用的开源值班管理工具之一，Grafana OnCall OSS 让用户可以灵活地把产品部署在自己的本地环境里，用于业余项目、生产环境乃至更多场景。

即使你选择自托管 Grafana OnCall，Grafana Cloud 的一些能力依然可能对你有用。你可以把 Grafana Cloud 当作发送 SMS 和电话呼叫的网关。Grafana Cloud 也可以用来监控你的 Grafana OnCall 安装。

和 Grafana Labs 的其他开源项目一样，从现在起，我们默认把大部分代码、issue 和产品讨论公开出来。我们很期待邀请开源社区一起来折腾、开发功能、反馈意见，在 Grafana OnCall 的未来中扮演更重要的角色——直接影响我们的待办列表，也能更清晰地看到我们的路线图。

你可以在 6 月 22 日（周三）14:00 UTC [参加我们的第一次 Grafana OnCall 社区会议](https://github.com/grafana/oncall/discussions/categories/community-calls)。

对 Grafana Cloud 用户来说，除了继续享受 OnCall OSS 上的所有改进，你们还能使用一些仅限 Cloud 的能力，比如与 Datadog、New Relic、Amazon SNS 等商业系统的集成。

## 现在就试试 Grafana OnCall！

Grafana OnCall 走过了很长一段路：2018 年作为独立创业公司成立，2021 年被 Grafana Labs 收购。此后，能够加速路线图、作为 Grafana Cloud 的一部分帮助更多用户减少值班负担，让我们非常振奋。

现在，我们希望和社区一起打造一款真正易得、负担得起的值班管理工具，让人人都能用。更不用说，让全世界的工程师晚上睡个好觉——因为他们知道（终于！）只有最相关的通知才会到达自己手上。

想进一步了解 Grafana OnCall 的开源版，请访问 [GitHub 仓库](https://github.com/grafana/oncall)，并阅读 [Grafana OnCall 文档](https://grafana.com/docs/oncall/latest/?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text)与 [Grafana OnCall 入门指南](https://grafana.com/docs/oncall/latest/getting-started?pg=introducing-grafana-oncall-oss-open-source&plcmt=in-text)。

如果你想在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上试用 Grafana OnCall，可以[注册一个免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，其中包含 3 个免费的 Grafana OnCall 活跃用户；也可以看看我们针对各种使用场景的套餐。

---

## 总结

- **开源的是什么**：Grafana OnCall 以 1.0.0 开源，补上了自托管场景的值班管理，与 Grafana、Loki、Tempo、Mimir 组成同一套可组合栈。
- **为什么先 SaaS 后开源**：值班系统需要作为「指定幸存者」独立于被监控基础设施存在，而托管形态能保证通知链路本身被 7×24 盯着；这两件事在自托管里需要用户自己承担。
- **1.0.0 不是营销数字**：作者明确说开源前用 k6 在 Cloud 上压测过可运维性与韧性，这是敢跳过大版本预览的原因。
- **自托管不等于完全离线**：SMS/电话网关、以及「监控 OnCall 自己」这两件事，官方建议仍可借 Grafana Cloud 完成；Cloud 专属的 Datadog、New Relic、Amazon SNS 集成不会随开源版下发。
- 一句话：值班管理这一层终于有了开源选项，但它和可观测性后端一样，仍然需要你认真规划「谁来监控监控系统」。
