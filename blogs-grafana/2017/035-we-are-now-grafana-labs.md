# 我们正式更名为 Grafana Labs

> 原文标题：We are now Grafana Labs
> 原文链接：https://grafana.com/blog/we-are-now-grafana-labs/
> 发布日期：2017-03-14
> 原文作者：Torkel Ödegaard

---

## 核心要点

- 2017-03-14，公司 raintank 正式更名为 **Grafana Labs**：项目名即公司名，从此不用再解释「我们是 raintank，就是 Grafana 背后那家公司」。
- `grafana.org`、`grafana.net`、`raintank.io` 三个站点合并到 `grafana.com` 一个入口，统一承载下载、插件与 dashboard 仓库、社区与支持。
- 同日首次公开 **GrafanaCloud**：首批只有两个组件——Hosted Grafana（做分析）与 Hosted Metrics（做存储与转换），定位是「完全开源、可组合」的 SaaS 监控。
- 官方明确 Grafana OSS 项目不受影响，仍保持 100% 开源；Support Subscriptions 与 GrafanaCloud 这类商业产品被描述为加速开源项目的手段。
- 新社区站 `community.grafana.com` 上线（基于 Discourse），原有邮件列表**关闭**。
- 2017 年路线图：SQL 数据源（先 MySQL、Postgres）、Dashboard folder 与权限、Heatmap panel。

## 导读

这篇是 2017 年 3 月的一则公司公告，回答的是「raintank 和 Grafana 到底是什么关系、接下来要做什么」。结论是公司改名 Grafana Labs、三个旧域名并成 `grafana.com`，同时把商业产品 GrafanaCloud 从幕后推到台前——首批只有托管 Grafana 和托管时序存储两块。它同时是一份路线图：SQL 数据源、dashboard 分目录与权限、Heatmap panel 都在这年立项。读完你会理解 SaaS 化为什么被刻意设计成「开源 + 可组合」，以及一个项目名与公司名打架时要付的沟通成本。

---

今天对 Grafana 项目和它背后的公司 **raintank** 都是个大日子。我们正在更名为 Grafana Labs，并同时宣布一件我们做了将近一年的事：GrafanaCloud。

### 先说改名

自我们创办 raintank 以来，Grafana 的增长与势头、以及 Grafana 这个品牌的受欢迎程度都好得难以置信（事实上，加速 Grafana 的增长就是 raintank 的头号使命）。正如我们在 [GrafanaCon](https://grafana.com/grafanacon) 上提到的，我们已经厌倦了每次都要解释 *我们是 raintank，你知道的，就是 Grafana 背后那家公司*。所以，raintank 现在叫 Grafana Labs。

为了进一步简化，我们把网站也合并成一个：**[grafana.org](http://grafana.org)**、**[grafana.net](http://grafana.net)** 和 **[raintank.io](http://raintank.io)** 全部并入 [grafana.com](https://grafana.com) 上的新站点。新站点提供 Grafana 下载、插件与 dashboard 仓库、社区站点与支持，以及我们新的 GrafanaCloud 服务。

> 💡 **译注**：这是开源公司里反复出现的一个坑——公司名和项目名不一致，所有对外沟通都得先解释一遍「我们是谁」。原文后面自己举了四个同款案例：MongoDB（原 10gen）、Puppet（原 Reductive Labs）、Docker（原 dotcloud）、Chef（原 Opscode）。改名之后 raintank 这个词就从产品语境里彻底消失，公司名与用户唯一记得的品牌对齐，域名也从三个缩成一个，等于把「解释成本」一次性清零。

### 介绍 GrafanaCloud

过去一年里，我们在很多用户身上看到同一个模式：他们喜欢用 Grafana，但要维护整套监控栈往往既令人沮丧又耗时。GrafanaCloud 就是我们对 SaaS 监控的设想——用完全开源、且可组合的方式做出来。GrafanaCloud 的首批组件是 Hosted Grafana（用来分析你的 metrics）和 Hosted Metrics（用来存储并转换它们）。

> 💡 **译注**：注意这里只有两块，而不是今天的一整套栈。所谓「可组合」在 2017 年的含义很具体：把监控栈里的**存储**和**可视化**解耦成两个可以分别托管的服务，你可以只买 Hosted Metrics、用自己的 Grafana 去连，也可以只买 Hosted Grafana、接回自建 Prometheus。这种拆法对当时既要摆脱运维负担、又担心被平台锁定的用户是关键卖点——毕竟 Grafana 本体是 MIT 开源的，前端随时能搬走。后续版本才逐步把日志、链路追踪等信号纳进来。

下图是这次改名的站点收敛过程，以及 GrafanaCloud 最初的两个组件：

{{< figure src="/images/posts/grafana/035-we-are-now-grafana-labs/01-rebrand-and-cloud.svg"
    caption="三个旧域名收敛到 grafana.com 单一入口；GrafanaCloud 首批只由 Hosted Grafana（分析）与 Hosted Metrics（存储与转换）两个托管组件构成。" >}}

### 这对 Grafana 意味着什么

对作为 OSS 项目的 Grafana 来说，这没有任何实质影响。它只意味着背后的公司想把品牌简化一下。

我们依然致力于让 Grafana 保持 100% 开源。加速 Grafana 项目正是我们销售 Support Subscriptions、推出 GrafanaCloud 这类商业产品的主要原因之一。

回过头看，我们犯了和很多其他开源公司一样的错误。MongoDB（原名 10gen）、Puppet（原名 Reductive Labs）、Docker（原名 dotcloud）、Chef（原名 Opscode）都是类似的例子。

### 社区站点

配合新站点上线，我们还启动了 [community.grafana.com](https://community.grafana.com)。这个新的社区 / 论坛站点将成为 Grafana 的主要讨论渠道，凡与 Grafana 相关的话题都在这里：Grafana 支持问题、插件话题、FAQ、TSDB 相关话题，以及社区用户想和其他用户分享的其他东西。这也意味着我们会关闭现有的邮件列表。社区站点使用的是优秀的开源项目 [Discourse](http://www.discourse.org/)。

> 💡 **译注**：从邮件列表迁到论坛，实质变化是**内容从私有变公开可搜索**。邮件列表里的问答散落在个人邮箱、无法被搜索引擎索引，新人问同一个问题只能再问一遍；Discourse 的帖子有分类、标签、可引用、可被搜到，还能由社区自己沉淀 FAQ。代价是老用户得换一个收发消息的习惯——这也是公告要专门写一句「邮件列表会关掉」的原因。

### 2017 年可以期待什么

我们对今年有宏大的计划。Grafana Labs 目前刚刚接近盈利，我们正在寻找额外融资（也就是 A 轮）来加速我们的愿景。

我们不仅会扩充 Grafana 核心团队，也计划对 Grafana 做一些呼声很高的改进。要做的清单很长。首先我们会聚焦票数最高的问题：SQL 数据源支持（初期是 MySQL 和 Postgres），以及 Dashboard folder 与权限。另外还有一个非常棒的 Heatmap panel 正在做。

与 Grafana 核心开发并行，我们也在为 Splunk、DataDog、HP Vertica 等商业服务开发许多 premium 插件。这些 Premium Plugins 包含在所有 support subscription 里。

继续画图吧！

Torkel Ödegaard
Grafana 作者、Grafana Labs 联合创始人

---

## 总结

- **改名是为了砍掉沟通成本**：公司名 = 项目名 = 主域名，对外只需说一次「Grafana」，三站合一是同一件事在基础设施上的落地。
- **GrafanaCloud 起手只有两块**：Hosted Grafana 负责分析、Hosted Metrics 负责存储与转换；「可组合」意味着你可以只托管其中一层，另一层留在自己手里。
- **开源承诺与商业化的边界被写清楚了**：Grafana 本体保持 100% 开源，商业收入（support subscription、托管服务）被定位为反哺项目的燃料，而不是功能墙。
- **社区阵地换代**：邮件列表关停、Discourse 论坛接棒，问答从私有邮箱搬到了可搜索的公开网页上。
- **Roadmap 的三件事都带着具体的用户投票依据**：SQL 数据源（MySQL/Postgres）、dashboard folder 与权限、Heatmap panel，都是当时票数最高的 issue。
- 一句话：这一天 Grafana 从一个「有产品的项目」变成了一个「有公司名的品牌」，并且第一次把监控栈拆成可以按层购买的服务。
