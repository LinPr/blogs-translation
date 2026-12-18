# 我们如何用 Grafana 和 Prometheus 监控众多 GitHub 仓库的流量

> 原文标题：How we use Grafana and Prometheus to monitor the traffic of our many GitHub repositories
> 原文链接：https://grafana.com/blog/how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories/
> 发布日期：2021-09-21

---

## 核心要点

- GitHub 自带 traffic insights 只保留**最近 14 天**的克隆、访客、引荐来源和热门内容，且必须逐个仓库手动点击查看，仓库一多就不可用。
- k6 团队开源的 **github-traffic** 工具用 GitHub REST API 遍历组织下所有仓库，把流量数据暴露成 Prometheus metrics，监听 `8001` 端口的 `/metrics`。
- 这个工具的聪明之处不是采集本身，而是**复用现有 Grafana Agents 抓取**：它被当成普通 exporter，直接汇入 Grafana Cloud 的 Prometheus 实例。
- 部署只要两步：写一个 `.env`（`GITHUB_TOKEN` + `ORG_NAME`），跑一条 `docker run --env-file .env -p 8001:8001 ghcr.io/grafana/github-traffic`。
- 第一版刻意收窄范围，只做 Views / Clones / Stars，**引荐站点和热门内容尚未纳入**，后续版本再补。
- 配套还发布了 Grafana 看板 **15000**，可作为可视化这批指标的起点。

## 导读

「这个仓库到底有多少人在用」是个看似简单、实际很难持续回答的问题：GitHub 只给你 14 天的窗口，还要求你挨个仓库点进去看。k6 团队的做法是把这件手工活变成一个 exporter——遍历仓库、调 REST API、吐 Prometheus metrics，剩下的交给已经在跑的 Grafana Agents 和 Grafana Cloud。这篇文章的价值不在于工具多复杂，而在于它示范了一个模式：**任何没有原生 metrics 端点的 SaaS 数据，都可以用「自己写 exporter + 复用现有抓取链路」的方式接入可观测体系**。读完你会拿到完整的部署命令，也能判断这套方案缺什么、什么时候该扩展它。

---

如果想了解 GitHub 仓库的受欢迎程度，只看 star 数是不够的。GitHub 明白这一点，所以团队推出了 [traffic insights](https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-traffic-to-a-repository)。

任何对仓库有 push 权限的人都能查看这些洞察，其中包括：完整克隆数、过去 14 天的访客、引荐站点，以及流量图中的热门内容。看数据很简单：进入仓库主页，点击仓库名下方的 Insights，再点左边栏的 Traffic。

就这样！你应该能看到类似这样的图表，挺花哨的。

## 但如果仓库很多呢？

在 [k6](https://k6.io/)，我们有大量开源仓库——集成、扩展、示例、文档都有，而且数量还在持续增长。

我们很想有一种办法来了解这些仓库的受欢迎程度和使用情况，而不必手工去收集统计、一个一个过一遍、再拿笔记下来。

## 介绍 GitHub Traffic 工具

我们设计并构建了 GitHub Traffic 工具，它会以程序化的方式遍历我们所有的仓库，取回流量数据，并把这些数据暴露为 Prometheus metrics。为了让这个工具能拿到组织下的全部仓库以及我们需要的全部流量数据，我们用了 GitHub 提供的 [REST APIs](https://docs.github.com/en/rest/reference/repos#traffic)。

这个做法的妙处在于：我们可以把这个工具当成任何一个普通的服务来对待。我们可以依靠现有的那批 Grafana Agents 去抓取这些 metrics，并把它们送到我们的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories&plcmt=in-text) Prometheus 实例。

下图是这个工具在整条链路里的位置：

![github-traffic 站在 GitHub REST API 与 Prometheus 之间：它把 14 天窗口的仓库流量拉成 metrics，由 Grafana Agent 抓取后写入 Grafana Cloud，看板再从那里查询。](/images/posts/grafana/748-how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories/01-traffic-pipeline.svg)

但只有这些 metrics 还不够。我们需要一种把它们可视化的方式！于是我们做了一块小看板来把这件事办成：

不错不错，但是……这块看板上只有 Views、Clones 和 Stars……引荐站点排行榜呢？每个仓库最热门的内容呢？

眼尖！ :)

第一版我们刻意把范围压小，只取了可用数据的一个子集。在后续迭代中，我们可能会补上缺失的数据和更多花哨的东西。

## 你也可以这么做

可以。这个工具是完全开源的，代码在 [grafana/github-traffic](https://github.com/grafana/github-traffic) 仓库里。

用起来很简单，先创建一个像这样的 `.env` 文件：

```
$ cat .env
GITHUB_TOKEN=your-github-token-goes-here
ORG_NAME=the-name-of-your-organization-goes-here
```

然后启动一个新容器：

```
$ docker run --env-file .env -it -p 8001:8001 ghcr.io/grafana/github-traffic
level=INFO msg="Github traffic is running!"
level=INFO msg="Gather insights" repo="k6" views=163 unique_views=90 clones=406 unique_clones=109 stars=13805
level=INFO msg="Gather insights" repo="postman-to-k6" views=3 unique_views=2 clones=1 unique_clones=1 stars=238
level=INFO msg="Gather insights" repo="jmeter-to-k6" views=1 unique_views=1 clones=2 unique_clones=2 stars=44
...
```

做完之后，访问 <http://localhost:8001/metrics> 就能先睹为快，看到暴露出来的 metrics。

在仓库里，你可以找到关于支持哪些配置项的更多文档。我们还发布了一块 [Grafana 看板](https://grafana.com/grafana/dashboards/15000?pg=how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories&plcmt=in-text)，可以作为可视化这些新 Prometheus metrics 的起点。

> 💡 **译注**：为什么这个方案值得抄，而不是直接用 GitHub 的 API 写个定时脚本？因为「自己写脚本算数」和「进监控体系」是两件事。一旦数据变成 Prometheus metrics，它就自动获得了长期留存（GitHub 只给 14 天）、告警规则、与其它指标做联合查询（join）的能力，以及统一的查询入口。关键在于这个 exporter 不需要新的抓取链路——它暴露标准的 `/metrics`，现有的 Grafana Agent 顺手就抓走了。这也是为什么文中特意强调「可以把它当成任何其他服务」：接入成本接近零，是这套方案能落地的主因。

## 告诉我们你的想法

请期待我们后续关于如何把 Grafana 和 GitHub 深度集成的内容。也欢迎告诉我们你想看到什么！合适的联系渠道是 [GitHub 仓库](https://github.com/grafana/github-traffic)的 issue，或者 Grafana 的 [Community Slack](https://grafana.slack.com/archives/C02258LJ6HY)。

最后，如果你喜欢这篇文章，我建议你看看我们的 [Grafana GitHub 插件](https://grafana.com/grafana/plugins/grafana-github-datasource/?pg=how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories&plcmt=in-text)，并读一读这篇博客：[《我们如何用 Grafana GitHub 插件跟踪待处理的 pull request》](https://grafana.com/blog/2020/09/21/how-we-use-the-grafana-github-plugin-to-track-outstanding-pull-requests/?pg=how-we-use-grafana-and-prometheus-to-monitor-the-traffic-of-our-many-github-repositories&plcmt=in-text)。

*Grafana Cloud 是上手 metrics、logs、traces 和看板最省事的方式。我们提供慷慨的永久免费额度，以及适配各种场景的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**！*

---

## 总结

- **GitHub 原生能力的天花板在「保留期」和「批量性」**：14 天窗口 + 单仓库手动查看，决定了它只能做偶发性的查看，不能做趋势监控。
- **exporter 模式是接入 SaaS 数据的通用解**：任何没有 `/metrics` 端点的服务，都可以写个小程序定时拉 API、转成 Prometheus 格式，剩下的交给既有采集链路。
- **接入成本低的秘密是「不新建管道」**：复用已有的 Grafana Agents 和 Grafana Cloud Prometheus，意味着这个工具在运维上几乎不存在。
- **第一版要敢于收窄**：仅 Views / Clones / Stars，把引荐站点与热门内容留到后续，这是让工具先上线的现实取舍。如果你要基于它扩展，缺的正是这两块。
- **注意权限与频率**：`GITHUB_TOKEN` 需要对仓库有 push 权限才能读 traffic 数据，而 GitHub REST API 有速率限制——仓库数量多时，遍历节奏是要单独设计的。
- 一句话：把「没有 metrics 的数据源」接进可观测体系，最省事的路径往往不是新造一条链路，而是让它长得像一个普通 exporter。
