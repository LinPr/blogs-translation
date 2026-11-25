# Changelog 如何用 Grafana Cloud 监控并优化网站性能

> 原文标题：How Changelog monitors and optimizes website performance with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-changelog-monitors-and-optimizes-website-performance-with-grafana-cloud/
> 发布日期：2021-10-28

---

## 核心要点

- Changelog 是一家独立媒体公司，通过播客与网站服务全球开发者，其 SRE Gerhard Lazu 独自负责整套监控。
- 转折点是放弃「只出告警、没有指标」的旧方案，改用 Grafana + Prometheus 建看板，很快做出五六块看板。
- 加入 Loki 后日志可检索，随后整体迁到 Grafana Cloud 托管，本地只需要跑一个 Grafana Agent。
- 内置的 synthetic monitoring 用全球探针从外部视角探测站点，此前要很久才能发现（甚至从未发现）的故障，现在几分钟内定位。
- MTTR 降低约 3 倍；告警通过 Telegram 等渠道分发，形成多条通知路径。
- 托管带来的真正收益是「心智带宽」：不再维护监控系统本身，基础设施改造因此少了一层顾虑。

## 导读

这是一个小团队做监控的典型案例：没有专职的可观测性团队，只有一位 SRE，却要覆盖跨时区的播客下载与网站访问。文章的重点不在技术选型有多先进，而在于三个决策顺序——先用指标代替纯告警、再加日志、最后把整套东西交给托管服务。读完之后你会明白为什么「少维护一套监控」比「监控得更全」更能提升响应速度，以及合成监控（synthetic monitoring）在什么场景下比内部指标更早发现问题。

---

世界各地的开发者都从 [Changelog](https://changelog.com/) 获取资讯。这是一家独立媒体公司，使命是为软件开发者创造鼓舞人心的内容。通过旗下热门播客——包括 [The Changelog](https://changelog.com/podcast)、[Go Time](https://changelog.com/gotime)、[JS Party](https://changelog.com/jsparty) 和 [Ship It!](https://changelog.com/shipit)——Changelog 团队帮助听众跟上这个不断演进的行业里的最新动态、趋势与工具。

每天都有大量来自全球的访客下载播客、跨时区访问网站内容，因此对站点可靠性工程师（SRE）Gerhard Lazu 来说，监控 [Changelog.com](http://Changelog.com) 的性能并快速定位问题是最优先的事。

Gerhard 最初的监控方案只会产生告警，没有任何指标来揭示根因或推动问题解决。他开始自己搭 Grafana 看板，并很快喜欢上 Grafana 与 Prometheus 为 Changelog 整个系统带来的可见性。搭看板太容易了，他一口气做了五六块。「先想清楚我希望看板说什么、要讲一个什么故事——这对我来说是很有效的做法，」Gerhard 说，「而 Grafana 让这件事变得简单。」

*上图：[Changelog.com](http://Changelog.com) 基于 NGINX 日志的 Web 流量看板（原文截图，源链接在抓取时已损坏，故略去）。*

## 用 Grafana Cloud 无痛扩展

在监控方案里加上 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=in-text)——Grafana Labs 的开源日志聚合工具——之后，Gerhard 对 [Changelog.com](http://Changelog.com) 的可见性变得更好、更稳固。

当 Grafana 推出 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text) 的免费额度时，这成了顺理成章的选择。迁到托管服务意味着 Changelog 可以保留原来那套稳健的监控，同时把升级、修 bug 和维护都交给 Grafana，从而省下更多时间。「自己跑这套东西对我们没意义，」Gerhard 说，「倒不是说它难，只是直接跑一个 [Grafana Agent](https://grafana.com/docs/grafana-cloud/agent/?pg=blog&plcmt=in-text) 要容易得多。你只需要这个：把所有东西发给 Grafana Cloud，它就自己运转了。」

下图是迁移后的监控链路：

{{< figure src="/images/posts/grafana/777-how-changelog-monitors-and-optimizes-website-performance-with-grafana-cloud/01-monitoring-path.svg"
    caption="Changelog 的站内监控链路：Grafana Agent 一处采集 NGINX 日志与主机指标，remote_write 到 Grafana Cloud 的 Loki / Prometheus，告警规则在云端求值后经 Alertmanager 分发到 Telegram 等渠道。合成探针走的是另一条外部路径，不经过这个 Agent。" >}}

> 💡 **译注**：为什么「自己也能跑」却仍然选择托管？关键差别不在运维难度，而在于监控系统是「用来发现别人坏了」的那套系统——它自己坏了往往没人告诉你。自建时，Loki 或 Prometheus 的磁盘满了、升级失败、凌晨挂了，你的第一手信息源同时也失效了；托管把这些失效模式转移给了服务方，并额外提供外部探针视角。对于只有一位 SRE 的团队，这是把「监控的可靠性与被监控系统的可靠性解耦」的最省力办法。

## 合成监控与可靠告警的好处

一个巨大的优势是 Grafana Cloud [内置的合成监控（synthetic monitoring）](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=how-changelog-monitors-and-optimizes-website-performance-with-grafana-cloud&plcmt=in-text)。合成监控探针让 Gerhard 能从外部视角了解 [Changelog.com](http://Changelog.com) 的运行状况。借助分布在全球的探针位置，他可以监控各地用户访问 [Changelog.com](http://Changelog.com) 服务时的可用性、性能和正确性。以往需要长得多时间才能解决（甚至根本发现不了）的故障，现在只需几分钟。Gerhard 说，总体来看他的 MTTR（平均修复时间）降低了约 3 倍。

*上图：Changelog 的 Origin Synthetic Monitoring HTTP 看板截图。*

Gerhard 也很欣赏 Grafana Cloud 提供的强大[告警功能](https://grafana.com/docs/grafana-cloud/alerts/grafana-cloud-alerting/alertmanager/?pg=blog&plcmt=in-text)。通过把 [Changelog.com](http://Changelog.com) 的告警接入 Telegram，团队有了多条告警渠道。而有了 Grafana Cloud，他知道整个 Grafana 团队都在背后，随时支持他。

*上图：Changelog.com 的告警看板截图。*

> 💡 **译注**：合成监控（synthetic monitoring）与常规指标监控看的是两件不同的事。常规指标来自系统内部——NGINX 日志、进程状态、主机负载——它们能告诉你「服务器觉得一切正常」；但用户访问不通可能发生在 DNS、TLS、CDN 环节，服务器自己完全感知不到。合成探针模拟真实用户从外部发起请求，因此能覆盖这些「内部视角的盲区」。代价是要额外维护探测目标与阈值，并且只能覆盖预设路径，无法反映长尾用户的真实体验。

## 接下来的路

现在 Gerhard 不必再花那么多时间维护监控方案，他可以换一种思路去考虑 Changelog 的基础设施。监控既然已经在别处处理，基础设施的改造空间就没有上限了。他说，迁到 Grafana Cloud 让事情更灵活、更易获取，也让很多难办的事变简单了。

想了解 Changelog 迁移到 Grafana Cloud 的全部细节，以及他们团队还在做什么，请看[完整成功案例](https://grafana.com/success/changelog/?pg=blog&plcmt=in-text)。

*上手 Grafana、* *[Prometheus](https://grafana.com/oss/prometheus?pg=how-changelog-monitors-and-optimizes-website-performance-with-grafana-cloud&plcmt=in-text)**、* *[Loki 日志](https://grafana.com/oss/loki/?pg=how-changelog-monitors-and-optimizes-website-performance-with-grafana-cloud&plcmt=in-text)** 和* *[Tempo 追踪](https://grafana.com/oss/tempo/?pg=how-changelog-monitors-and-optimizes-website-performance-with-grafana-cloud&plcmt=in-text)* *最简单的方式就是 Grafana Cloud，而我们* *[最近新增了免费方案并升级了付费方案](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-changelog-monitors-and-optimizes-website-performance-with-grafana-cloud&plcmt=in-text)**。如果你还没在用 Grafana Cloud，* *[今天就免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)* *，看看哪个套餐适合你的场景。*

---

## 总结

- **决策顺序比工具选型更重要**：先把「只告警」换成「有指标」，再上日志，最后才考虑托管；顺序对了，每一步都能立刻见效。
- **只有一位 SRE 时，托管的价值是解耦**：监控系统的可靠性不再与被监控系统绑在同一个磁盘、同一套升级流程上。
- **合成监控补的是外部视角**，特别是 DNS / TLS / CDN 这类「服务器自己看不见」的故障段；它和内部指标是互补而非替代关系。
- **MTTR 降低约 3 倍**这个数字的来源是「发现更快」，不等于「修复更快」——原文明确说的是以往要很久才能解决甚至发现不了的故障现在几分钟内定位。
- **告警渠道要多条**：接入 Telegram 只是增加了一条路径，本质是把「通知必达」当作可用性问题来对待。
- 一句话：把监控交出去之后，省下来的不是运维工时，而是改造基础设施时的心理成本。
