# Grafana Cloud Synthetic Monitoring 插件里的 traceroute 如何帮助排查网络问题

> 原文标题：How traceroute in the Synthetic Monitoring plugin for Grafana Cloud helps network troubleshooting
> 原文链接：https://grafana.com/blog/how-traceroute-in-the-synthetic-monitoring-plugin-for-grafana-cloud-helps-network-troubleshooting/
> 发布日期：2022-02-01

---

## 核心要点

- Synthetic Monitoring 是黑盒监控：从世界各地以外部请求的方式观测可用性与性能，但只回答「成功还是失败、花了多久」，拿不到白盒工具里的内部指标。
- 新增的 **traceroute** 类型 check 会把请求穿越 Internet 的路径画出来，可可视化网络路径、路径随时间的变化，以及到达目的地的跳数。
- 它的核心价值是划清责任边界：同一个 check 只在部分位置失败、其他位置正常，基本可以判定问题出在你的网络之外，而 traceroute 会指出流量停在哪一跳。
- 配置方式与 Synthetic Monitoring 中的其他 check 完全一致，不需要特殊设置。

## 导读

合成监控能告诉你「从外面看服务是不是活着、响应多快」，却回答不了「为什么慢、卡在哪一段」，因为请求路径上的中间环节对它是不可见的。这篇文章介绍 Grafana Cloud 新增的 traceroute 类型 check：把一次请求经过的网络路径逐跳记录下来，于是路径本身成了可观测对象。对值班工程师来说，它最大的用处不是看拓扑，而是判断故障在网内还是网外——部分探测点失败、部分成功时，这个判断往往是排障的第一个分岔口。文中也说明了这类 check 的配置成本与其他 check 无异。

---

[Grafana Cloud](https://grafana.com/products/cloud?pg=blog%20placement&plcmt=in-text) 里可用的强大工具之一就是 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=blog%20placement&plcmt=in-text)，这是一种黑盒监控方案，能提供其他方式很难获得的洞察。它从外部、从世界各地观测应用的性能与可用性，从而给你一个不同的视角。于是你就能建立起对终端用户真实体验的理解。

但 Synthetic Monitoring 再强大也有局限。由于采集到的数据来自穿越公网的请求，你拿不到传统白盒监控工具里那些信息。

因此，Synthetic Monitoring 通常只用来判断一个请求成功还是失败，以及它花了多久。有了这两条信息，你就能画出服务 up/down 的视图，正如在 Grafana Cloud 的 Synthetic Monitoring 插件中所见。

但如果你还想知道一个请求**为什么**成功或失败呢？

## 更进一步

这时候就该请出新的 Synthetic Monitoring check 类型了：**traceroute**。这个新特性做的是追踪一次请求穿越 Internet 的路径，从而让你对客户端与服务器之间哪些地方可能出了问题多了解一点。于是，配合 traceroute 与 Grafana Cloud，你现在可以做几件事：

可视化一条网络路径；看清这条路径是否随时间发生变化；以及数清到达目的地需要经过多少跳。

> 💡 **译注**：traceroute 能定位到「哪一跳」，靠的是 IP 包头的 TTL（Time To Live）字段。发送端先发出 TTL=1 的探测包，第一台路由器把它减到 0 后丢弃并回一个 ICMP 超时报文，于是这台路由器的地址就暴露了；接着发 TTL=2、TTL=3……每轮多走一跳，最终拼出整条路径。这也解释了它的局限：路径上的设备如果屏蔽 ICMP 或不回包，这一段就会显示为 `*`，所以「某跳超时」不等于「那里坏了」，要看后续跳是否还能到达。

下图示意一次 traceroute check 的输出是如何形成的：

![check 从探针发起，逐跳递增 TTL 得到路径；路径变化反映路由抖动，最后一个能回包的跳决定了故障位置。](/images/posts/grafana/847-how-traceroute-in-the-synthetic-monitoring-plugin-for-grafana-cloud-helps-network-troubleshooting/01-traceroute-path.svg)

## 价值所在

traceroute 是深挖网络问题的理想工具，因为它能告诉你终端用户与应用服务器之间正在发生什么。它不只能让你看到「发生了什么」，还能让你看到「为什么」。

它还能帮你判断问题是源自你的网络内部还是外部，以及为什么在服务器正常运行的情况下客户仍然会遇到问题。如果一个 check 在部分位置失败、在其他位置正常，这就是问题出在你网络之外的一个很好的信号。traceroute 让你能消除这种歧义，因为它会显示流量停在了哪里。这类 check 可以像 Synthetic Monitoring 里的其他 check 一样创建，不需要任何特殊配置。

我们正在积极收集 traceroute 下一步该往哪走的反馈，欢迎在 [GitHub](https://github.com/grafana/synthetic-monitoring-app) 或[社区论坛](https://community.grafana.com/?pg=how-traceroute-in-the-synthetic-monitoring-plugin-for-grafana-cloud-helps-network-troubleshooting&plcmt=in-text)告诉我们它用起来怎么样。

想进一步了解 Synthetic Monitoring，可以看[文档](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=blog%20placement&plcmt=in-text)、[插件安装指南](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?pg=blog%2Bplacement%3Dbody-txt&tab=installation&plcmt=in-text)，或者观看我们的[网络研讨会](https://grafana.com/go/webinar/introducing-synthetic-monitoring/?pg=blog%20placement&plcmt=in-text)。

*Grafana Cloud 是上手 metrics、logs、traces 与 dashboard 最省事的方式。我们提供慷慨的永久免费额度，以及覆盖各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog%20placement&plcmt=in-text)！*

## 总结

- **定位**：traceroute check 不是替代原有合成监控，而是给它补上「路径」这一维度；原有的 HTTP/DNS/Ping 类 check 仍然只回答成功与耗时。
- **最有价值的用法**：多探测点对比。单点失败可能是本地网络抖动，多点中只有部分失败才说明问题在公网侧或目标侧，这个判断直接决定把工单派给谁。
- **读图注意**：路径图上的超时跳（`*`）未必是故障点，要结合后续跳是否可达来判断；路径「变化」本身也不等于故障，可能是正常的路由负载均衡。
- **边界**：它看到的是探测点到目标这一段，不覆盖目标服务器内部的调用链，也不覆盖 DNS 解析与应用层慢查询——那些仍然要靠 traces 或日志。
- 一句话：合成监控回答「好不好」，traceroute 补上一句「不好在哪里」。
