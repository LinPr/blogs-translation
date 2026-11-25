# Prometheus 用户档案：JustWatch 谈白盒监控带来的收益

> 原文标题：Prometheus user profile: JustWatch discusses the benefits of Whitebox monitoring
> 原文链接：https://www.cncf.io/blog/2017/07/10/prometheus-user-profile-justwatch-discusses-benefits-whitebox-monitoring/
> 发布日期：2017-07-10
> 原文作者：Kristen Evans（CNCF）；访谈由 Brian Brazil 于 2016-10-12 首发于 prometheus.io

---

## 核心要点

- 一支 10 人的工程团队维护约 50 个微服务与宏服务、完全 Docker 化并主要跑在 Kubernetes 上，业务覆盖 17 个国家的流媒体搜索，监控方案从 CloudWatch + Pingdom 的黑盒组合换成了 Prometheus 白盒。
- 选 Prometheus 的决定性因素是 label 模型：Nagios、Icinga、Zabbix 这类绑死在「主机 + 服务」上的方案，一旦系统形态出现差异就套不进去——那正是他们一直想要而没找到的东西。
- 迁移成本不高：把 Go client 引入应用、包一层 HTTP handler，再写几个 exporter（node_exporter 与若干云厂商 API exporter），主体工作在几周内以副业形式完成。
- 最快见效的是 Go 运行时开箱即用的指标——仅 goroutine 指标就「多次救场」；Grafana 与 Prometheus 天然契合，成了做看板的首选。
- 集成式服务发现是降低摩擦的关键：Kubernetes 上开箱即用，非 Kubernetes 系统走 Consul；纳管一个应用只需引入 client、暴露 `/metrics`、加一条 annotation。
- 当时的短板在 Alertmanager——缺少前端里交互式创建与编辑告警的能力；后续他们最期待 remote storage、更长的保留期和更容易的扩容。

## 导读

这是一篇用户访谈，回答的问题是「一个 10 人团队在多大规模的容器环境里能把 Prometheus 用成什么样，以及白盒监控相较于黑盒监控到底多给了哪些东西」。结论落在机制上而非功能清单：label 让监控目标自带业务语义，服务发现让「新增一个被监控对象」退化成加一条 annotation，Go 运行时指标让收益在第一天就兑现。读完你能拿到一套可复用的落地顺序（先引入 client 与 exporter，再靠服务发现收敛 target），以及一份 2016 年视角下 Prometheus 的明确短板清单——Alertmanager 的交互、长期存储与扩容。需要注意，文中的评价与期待都是 2016 年 10 月的口径。

---

[JustWatch](https://www.justwatch.com/) 是一个流媒体搜索引擎，帮你在线上和影院合法地找到去哪里看电影和剧集。你可以在 17 个国家里，跨 Netflix、HBO、Amazon Video、iTunes、Google Play 等所有主流流媒体平台搜索影视内容。

作为全球最大的流媒体搜索引擎，它的工程团队只有 10 人，却构建并运维着一套完全 Docker 化的技术栈，包含约 50 个微服务与宏服务，主要跑在 [Kubernetes](https://kubernetes.io/) 上。

在转向 Prometheus 之前，公司主要做的是黑盒监控——用 [CloudWatch](https://aws.amazon.com/cloudwatch/) 覆盖部分最重要的内部指标，再配合 [Pingdom](https://www.pingdom.com/) 之类的外部服务来发现全站故障。但没有任何经典的主机式方案让工程团队满意。Prometheus 让他们豁然开朗：白盒监控和基于 label 的金丝雀发布，收益来得异常容易。

以下内容最初由 [Prometheus](https://prometheus.io/blog/2016/10/12/interview-with-justwatch/) 发布，JustWatch 在文中讲述了他们如何落地 Prometheus、监控了哪些内容，以及期待未来有哪些改进。

> 💡 **译注**：黑盒监控只在外部探测「服务能不能访问」（Pingdom 拨一下 URL、看 HTTP 200 与否），它知道结果坏了，但不知道坏在哪一层；白盒监控则要求应用自己把内部状态（请求耗时、队列长度、goroutine 数、GC 暂停）暴露成指标，再被拉取。二者的成本差异其实不在埋点，而在「归因」：黑盒只能告诉你「站点挂了」，白盒能告诉你「是某个 handler 的 99 分位延迟在 3 分钟前开始爬升」。Prometheus 的 pull 模型（Prometheus 主动去 `/metrics` 拉，而不是应用推）正是为白盒设计的——被拉取方只需要暴露一个 HTTP 端点，无需知道监控系统的存在。

## 访谈：JustWatch

*继续我们的 Prometheus 用户访谈系列。本期由 JustWatch 讲述他们是如何建立自己的监控体系的。*

### 能先介绍一下你自己，以及 JustWatch 做什么吗？

对消费者来说，[JustWatch](https://www.justwatch.com/) 是一个流媒体搜索引擎，帮你在线上和影院合法地找到去哪里看电影和剧集。你可以在 17 个国家里，跨 Netflix、HBO、Amazon Video、iTunes、Google Play 等所有主流流媒体平台搜索影视内容。

对我们的客户——比如电影制片厂或视频点播（Video on Demand）提供商——来说，我们是一家国际化的电影营销公司：从我们的消费者应用中收集全球影迷购买行为与观影偏好的匿名数据，帮制片厂把内容投放给正确的受众，并让数字视频广告在减少无效曝光上更有效率。

自 2014 年上线以来，我们在没花一美元营销费用的情况下，从零做到全球前 2 万个网站之一——不到两年就成为全球最大的流媒体搜索引擎。目前，我们只有 10 名工程师，构建并运维着一套完全 Docker 化的技术栈，包含约 50 个微服务与宏服务，主要跑在 [Kubernetes](https://kubernetes.io/) 上。

### 用 Prometheus 之前，你们的监控是什么样的？

在之前的公司里，我们中不少人用过市面上几乎所有的开源监控产品。我们对 [Nagios](https://www.nagios.org/)、Icinga、[Zabbix](http://www.zabbix.com/)、[Monit](https://mmonit.com/monit/documentation/)、[Munin](http://munin-monitoring.org/)、[Graphite](https://graphiteapp.org/) 以及其他几套系统都颇有经验。在其中一家公司，我帮忙用 Puppet 搭过一套分布式 Nagios。那套东西的好处是新服务会自动出现在系统里，但要把实例摘掉依然痛苦。只要你的系统形态有一点差异，基于主机和服务的监控套件就恰好不太合身。Prometheus 采用的基于 label 的做法，正是我一直想要却没在别处找到的东西。

### 为什么决定来看看 Prometheus？

在 JustWatch，Prometheus 的公开宣告来得正是时候。公司最初的几个月里，我们主要做黑盒监控——用 [CloudWatch](https://aws.amazon.com/cloudwatch/) 覆盖部分最重要的内部指标，再配合 [Pingdom](https://www.pingdom.com/) 之类的外部服务来发现全站故障。而且，没有任何经典的主机式方案让我们满意。在容器与微服务的世界里，Icinga、[Thruk](https://www.thruk.org/) 或 Zabbix 这类主机式工具显得过时，不足以承担这份工作。当我们开始研究白盒监控时，团队里有几位恰好去了那场 Golang Meetup，Julius 和 Björn 在那里宣布了 Prometheus。我们很快搭起一台 Prometheus server，开始给 Go 服务埋点（后端几乎全是 Go）。这件事容易得令人惊讶——它的设计让人感觉「面向云、面向服务」是第一原则，而且从不碍事。

### 迁移是怎么做的？

迁移并不难，从时机上说我们很幸运：我们是从「没有相关监控」直接跳到 Prometheus 的。

迁移到 Prometheus 主要是把 Go client 引入我们的应用，并包一层 HTTP handler。我们还编写并部署了几个 exporter，包括 [node_exporter](https://github.com/prometheus/node_exporter) 和几个针对云厂商 API 的 exporter。以我们的经验，监控与告警是一个永远做不完的项目，但主体工作在几周内作为副业就完成了。

自部署 Prometheus 以来，每当我们漏掉了什么，或者在从零设计新服务时，都会习惯性地先去看指标。

把 PromQL 与 label 概念的优雅之处完全吃透花了一些时间，但这份投入确实值回了票价。

### 切换之后看到了哪些改善？

Prometheus 让我们豁然开朗：白盒监控和基于 label 的金丝雀发布，收益来得异常容易。针对许多 Go 语言层面（HTTP Handler、Go Runtime）的开箱即用指标，让我们很快就拿到了投资回报——仅 goroutine 指标就多次救场。此前我们唯一真正喜欢的监控组件——[Grafana](http://grafana.org/)——与 Prometheus 天然契合，让我们做出了一些非常有用的看板。我们很欣赏 Prometheus 没有试图重新发明轮子，而是与市面上最好的方案完美配合。相较前代产品的另一项巨大改进，是 Prometheus 对「把数学做对」的坚持（比如分位数）。在其他系统里，我们从来不确定它提供的那些运算是否讲得通。尤其是分位数，它是推理微服务性能时如此自然、如此必要的方式，而它在这里得到了一等公民的待遇，感觉很好。

集成的服务发现让抓取目标的管理变得超级简单。对 Kubernetes，一切都是开箱即用的。对一些还没跑在 Kubernetes 上的系统，我们采用基于 [Consul](https://www.consul.io/) 的方案。要让一个应用被 Prometheus 监控，所要做的只是引入 client、暴露 `/metrics`，再在 Container/Pod 上加一条简单的 annotation。这种低耦合消解了开发与运维之间的许多摩擦——很多服务从一开始就构建得井井有条，因为这件事既简单又有趣。

下图示意这条链路上三段各自负责什么：

{{< figure src="/images/posts/cncf/012-prometheus-user-profile-justwatch-discusses-benefits-whitebox-monitoring/01-flow.svg" caption="白盒监控的关键在中间那一段：目标列表来自服务发现（Kubernetes 或 Consul）而不是静态配置，因此「加一条 annotation」就等于完成纳管；Prometheus 按固定周期主动拉取，label 随指标一起落库，聚合与告警才有业务语义可用。" >}}

时间序列与巧妙的函数组合，造就了强大的告警超能力。聚合在服务端运行，并把时间序列、时间序列的组合、乃至作用在这些组合上的函数都当作一等公民，让告警变得轻而易举——往往还是事后追认式的轻而易举。

### 你认为 JustWatch 与 Prometheus 的未来会怎样？

我们非常看重 Prometheus 不在意「看起来炫」，而在意「真的能用、真的交付价值，同时部署与运维还算容易」——不过尤其是 Alertmanager，还有很大的改进空间。只要有一些简单的改进，比如在前端里支持交互式地创建和编辑告警，就能让告警工作轻松得多。

我们非常期待存储层（包括 remote storage）上持续进行的改进。我们也希望 [Project Prism](https://github.com/weaveworks/prism) 和 [Vulcan](https://github.com/digitalocean/vulcan) 中采用的一些做法能被回移到 Prometheus 主线。目前我们最感兴趣的话题是 GCE 服务发现、更容易的扩容，以及长得多的保留期（即使代价是更冷的存储，以及对较老事件长得多的查询时间）。

我们也期待把 Prometheus 用到更多非技术部门。我们想把大部分 KPI 都用 Prometheus 覆盖，让每个人都能做漂亮的看板，也能配告警。我们目前甚至在计划把那个出色的告警引擎「挪作他用」，支撑一个新的内部业务项目——敬请期待！

## 总结

- 判断要不要换监控方案，先看目标模型是否匹配：主机/服务绑定型方案在容器与微服务环境下会持续产生摩擦，label + 服务发现把「新增对象」的成本压到一条 annotation。
- 收益要尽早兑现：先把 Go client 与 runtime 指标接上，goroutine、GC、HTTP handler 这几类指标几乎零成本，却能覆盖大量真实故障。
- 落地顺序建议「应用埋点 → 平台 exporter → 服务发现自动化 → 看板/告警」，JustWatch 的主体工作确实能在数周内完成，剩余部分是长期迭代。
- 评估时要区分「核心稳定」与「周边薄弱」：Prometheus 当时的主体被认为设计正确（尤其是分位数语义），而 Alertmanager 的交互、长期存储与扩容是明确短板。
- 不要把「白盒」理解成「更多指标」。白盒的价值在于能回答「哪一层出了问题」，指标数量本身不是目标；而没有服务发现与统一埋点约定时，白盒监控的运维成本会迅速反噬。
