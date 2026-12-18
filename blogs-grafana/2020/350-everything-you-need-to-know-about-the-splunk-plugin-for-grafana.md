# 关于 Grafana 的 Splunk 插件，你需要知道的一切

> 原文标题：Everything you need to know about the Splunk plugin for Grafana
> 原文链接：https://grafana.com/blog/everything-you-need-to-know-about-the-splunk-plugin-for-grafana/
> 发布日期：2020-02-19

---

## 核心要点

- Splunk 插件让 Grafana 直接查询 Splunk 里的日志，而不必把日志搬进另一套存储——采集、存储、索引仍然全部由 Splunk 负责。
- 它是 Enterprise 插件，面向拥有 Grafana Cloud 账号或 Grafana Enterprise 授权的客户；本文更新过一次，以反映它在 Grafana Cloud 用户中可用性的变化。
- 查询编辑器有两种模式：raw 模式直接写 Splunk 的 Search Processing Language（SPL），visual 模式用下拉菜单拼查询。
- 数据源配置里的 **Advanced options** 可以打开 Splunk 专有的搜索性能档位（Fast、Verbose、Smart）和 streaming。
- 查询结果不只能画成 metric 或 table，还能用 Logs panel 把日志行和同期的图表面板并排看，再配合 Explore 的分屏对比两个数据源。

## 导读

这篇回答的是一个很实际的问题：团队已经在 Splunk 上投了钱、日志也在里面，还要不要为了统一视图再搬一次数据？作者给出的答案是「不用搬」——通过 Grafana 的 Splunk 插件，把 Splunk 当作 Grafana 的一个数据源直接查询，日志留在原地，可视化统一到 Grafana。文章除了说明这个思路，还给了几条配置层面的实操建议：性能档位怎么选、权限怎么控、日志面板和 Explore 分屏怎么用。读完你能判断这套组合适不适合自己的环境，以及启用它需要什么授权前提。

---

> *本文已更新，以反映 Splunk 数据源插件在 Grafana Cloud 用户中可用性的变化。*

*上周在 Slack 上：*

*Eldin：嘿 Christine，你还记得你第一次看日志文件是什么时候吗？*

*Christine：当然记得。我当支持工程师的时候用过 Splunk，印象很深。你呢？*

*Eldin：我记得是 2000 年代初。我在装 Slackware，还为了做一个 DIY 路由器插了几张网卡，那时候日志是决定性的。*

又见面了！我们是 Solutions Engineering 的 Eldin 和 Christine——Grafana Labs 里一个热衷于把人和产品连起来的团队——现在回来继续履职。由于我们那篇关于 [ServiceNow 数据源插件](https://grafana.com/blog/2020/02/03/introducing-the-new-servicenow-plugin-for-grafana/?pg=blog&plcmt=body-txt) 的博客反响和互动超出预期，我们决定再次联手，介绍另一个我们最喜欢的 Enterprise 插件：[Splunk](https://grafana.com/grafana/plugins/grafana-splunk-datasource?pg=blog&plcmt=body-txt)！

## Splunk 为什么特别

无论你处在技术栈的哪一层，日志都无处不在，并且为排障和更广泛的业务分析提供了极有价值的洞察。Splunk 是领先的日志管理方案，在各式各样的组织里都被广泛采用，而我们也清楚地听到大家为什么选它：它把这件事做得*真的*很好。（我们也这么认为。）

有了我们的 Splunk 插件，你可以继续享用 Splunk 里你喜欢的一切（日志的采集、存储和索引，一个都不少！），同时不必在「把全部数据源集中可视化在哪里」这件事上妥协（我们希望是 [Grafana](https://grafana.com/oss/?pg=blog&plcmt=body-txt)）。结果是什么？一个灵活的[单一视图](https://grafana.com/blog/2019/06/17/how-grafana-labs-is-democratizing-metrics-now/?pg=everything-you-need-to-know-about-the-splunk-plugin-for-grafana&plcmt=in-text)，把衡量系统健康度的底层指标放在一起，让你能快速做关联和调试，从而缩短 [MTTR](https://grafana.com/go/webinar/opinionated-observability-stack-prometheus-loki-tempo/?pg=blog&plcmt=body-txt)。

举个例子：

配置很简单：装好 Splunk 插件之后，进入 **Configuration > Data Sources > Add data source** 把 Splunk 配成数据源，填上认证信息，数据源就可以查询了。

> 💡 **译注**：这里的「不搬数据」是这套方案最关键的一点。日志量通常是三类遥测信号里最大的，把历史日志从 Splunk 复制到别处，既费存储又费带宽，还会带来一份无法保证一致的第二副本。插件走的是 Splunk 自己的查询接口，Grafana 只做查询下发和结果渲染，所以日志的采集、索引、保留策略、访问控制全部留在原来的系统里。代价也很明确：能不能查、查多快，取决于 Splunk 那边的搜索能力，Grafana 无法替它优化。

我们的查询编辑器支持两种模式：raw 和 visual。raw 模式允许你用 Splunk 的 Search Processing Language 写查询。如果你想用下拉菜单快速找点数据，点一下铅笔图标就能切到 visual 模式。

## 几条小技巧

- 配置数据源时，打开 **Advanced options** 区域，用上 Splunk 专有的功能，比如搜索性能优化档位（Fast、Verbose 和 Smart）以及 streaming。
- 点开 **Permissions** 标签页可以启用[数据源权限](https://grafana.com/docs/grafana/latest/permissions/datasource_permissions/?pg=blog&plcmt=body-txt)，这是一个 Enterprise 功能，用来控制谁能查询这个数据源。
- 想用 metric 和 table 之外的形式看 Splunk 数据？用 [Logs panel](https://grafana.com/docs/grafana/latest/visualizations/logs-panel/?pg=blog&plcmt=body-txt)，把日志行和一张相关进程的图表面板放在一起看。
- 别忘了在 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=blog&plcmt=body-txt) 面板里用 Splunk！配合分屏选项，你可以试查询、查日志，还能并排比较两个数据源。
- 如果你在写 SPL 查询时需要帮助，可以用自动补全。

想了解更多关于 Splunk 插件的信息——它对拥有 Grafana Cloud 账号或 Grafana Enterprise 授权的客户可用——可以看 [Splunk 解决方案页](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt) 或[联系我们的团队](https://grafana.com/contact?about=grafana-enterprise&topic=enterprise-plugin&value=Splunk&pg=blog&plcmt=body-txt)。

## 结语

记住，日志只是[可观测性方程](https://grafana.com/blog/2019/10/21/whats-next-for-observability/?pg=blog&plcmt=body-txt)里的一项。你越能把日志和指标关联起来，越能在 dashboard 里加上数据和[面板链接](https://grafana.com/docs/grafana/latest/linking/panel-links/?pg=everything-you-need-to-know-about-the-splunk-plugin-for-grafana&plcmt=in-text)，团队响应故障、找到根因、复盘改进再往前走的速度就越快。

如果你没用 Splunk，或者想要一个替代的日志方案、同时还能像高手一样调试，可以试试 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)——它是 Grafana 的开源答案，一个高性价比、可水平扩展的日志聚合器，装上就能跑。

好了，今天的时间就到这里，欢迎在 [Twitter](https://twitter.com/grafana/) 上找到我们，分享你对 Splunk 插件的反馈和你的成功案例。下次见！

*如果你还没在用 Grafana Cloud——上手可观测性最省事的方式——**[现在注册，免费试用 Grafana Cloud Pro 14 天](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt&cta=Splunk)**，不限指标、日志、链路和用户数量，长期保留，并且可以使用一个 Enterprise 插件。*

---

## 总结

- **定位是「查询层接入」，不是「数据迁移」**：日志继续留在 Splunk，Grafana 只负责下发 SPL 查询和渲染结果，因此保留策略与访问控制仍在原系统。
- **授权是硬门槛**：这是 Enterprise 插件，面向 Grafana Cloud 账号或 Grafana Enterprise 授权客户；只装插件本身并不意味着能查。
- **性能档位要按场景选**：Fast 优先速度、会减少字段提取，Verbose 做完整的字段提取、最慢，Smart 让 Splunk 自行权衡；默认档位不一定匹配你的面板刷新频率。
- **容易踩的坑**：把 Splunk 当高频刷新的指标源用。它的强项是日志检索，不是秒级时序查询，dashboard 刷新间隔设得太激进只会把两边都拖慢。
- 一句话：这套组合解决的是「日志留在 Splunk、视图统一到 Grafana」，而不是「用 Grafana 替掉 Splunk」。
