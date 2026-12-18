# 我们如何把 Loki 设计成既能当微服务、又能当单体跑

> 原文标题：How We Designed Loki to Work Easily Both as Microservices and as Monoliths
> 原文链接：https://grafana.com/blog/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/
> 发布日期：2019-04-16
> 原文作者：Michelle Tan

---

## 核心要点

- Loki 是单个二进制、零外部依赖的程序，可以在没有联网的笔记本上直接跑起来，开发、部署、试用都不需要先搭一套基础设施。
- 同一份代码既能以单体形态运行，也能按 `-target` 拆成 distributor、ingester、querier 等微服务角色，用户从 1 个节点扩到 100 个节点、从 1 个服务扩到 10 个服务是平滑的。
- 架构灵感来自 Thanos：不是 Cassandra 那种「每个进程完全相同」的均质模型，而是「每加一个服务就多一份能力」，但各服务共享同一份代码。
- 微服务的代价是配置管理：10 个组件出故障时，「哪个组件在出问题」本身就成了诊断难题，所以 Loki 保留单进程模式作为过渡。
- 推荐路径是先跑单节点 Loki、观察哪里会坏，再按需横向拆出对应角色，而不是一开始就上微服务。

## 导读

这篇是 Grafana Labs 团队（VP Product Tom Wilkie、工程师 Edward Welch 和 Goutham Veeramachaneni）对 Loki 架构取舍的复盘。它回答一个问题：为什么云原生日志系统一定要在「单体好上手」和「微服务好扩展」之间二选一？Loki 的答案是都不选——用同一份二进制、靠运行时参数决定角色，让两种形态共存。读完你能理解这个设计的三个支柱（易部署、简单架构、易扩展），也能明白它的边界在哪里：拆分之后配置复杂度和故障定位难度会上升，这也是为什么官方建议先单机跑起来。

---

近年来，随着微服务的流行，单体架构逐渐失宠。主流观点认为微服务乃至整个分布式系统都很难运维：依赖和可调参数太多、活动部件太多、运维复杂度太高。

所以当 Grafana Labs 构建 [Loki](https://grafana.com/loki?pg=how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths&plcmt=in-text) —— [一个在 Grafana 内原生优化日志搜索、聚合与探索的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths&plcmt=in-text) —— 时，团队就下定决心要兼取两者之长：无论你是想在裸金属上跑一个单进程，还是想在上百台机器上跑微服务，都要用得足够简单。

「Loki 是单个二进制、没有依赖，可以在你自己的笔记本上离线跑起来，」Grafana Labs 产品副总裁 Tom Wilkie 说。「所以它容易开发、容易部署、容易试。」

而如果你想在规模化场景下用微服务方式运行它，Loki 工程师 Edward Welch 补充道：「Loki 可以让你从 1 个节点扩到 100 个、从 1 个服务扩到 10 个，扩展方式相当直白。」

下面是 Grafana Labs 团队如何设计 Loki 的架构、让用户「鱼与熊掌兼得」的拆解，用 Wilkie 的话说。

下图是这两种形态的对照：

![同一个二进制通过运行时 target 参数决定承担哪些角色，因此单体与微服务不是两套代码，而是同一套代码的两种编排方式。](/images/posts/grafana/171-how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/01-compare.svg)

## 1. 易于部署

在看过市面上的其他方案之后，「易部署」就成了 Loki 的优先特性。

在微服务这一侧，「Kubernetes 是出了名的难部署，」Wilkie 说。「它由多个组件构成，每个组件都要单独配置、各干各的活、各有各的部署方式。Hadoop 完全一样。围绕『如何部署 Hadoop』本身就长出了一个庞大的生态。」

同样的批评甚至适用于 Wilkie 的另一个项目 [Cortex](https://github.com/cortexproject/cortex)：它由多个服务组成，依赖 Consul、Bigtable/DynamoDB/Cassandra、Memcached 和 S3/GCS——尽管[他正在积极改进这一点](https://github.com/cortexproject/cortex/pull/1262)。

像 Cassandra 和 Nomad 这类「单进程 + 横向扩展」的模型近来更受欢迎，因为用户能更轻松地上手。「每个节点跑一个二进制就完事了，」软件工程师 Goutham Veeramachaneni 说。

于是团队按这个思路把 Loki 做成了单体：「一个东西部署、一个东西管理、一个东西配置，」Wilkie 说。

「这种低门槛是巨大的优势，因为它能让人真正开始用这个项目，」Welch 说。「当你试用一个开源项目、还不确定它是否适合自己时，你不会愿意在配置和部署上砸下大量时间精力、还要先把最佳实践学一遍。你只想立刻、快速地跑起来。」

## 2. 简单的架构

在 Kubernetes 这样的微服务架构里，「单独跑一个 scheduler 或 API server 是没有价值的。只有把所有组件组合起来跑，Kubernetes 才有意义，」Wilkie 说。

而在光谱的另一端，像 Cassandra 这样的单二进制系统没有任何依赖，系统内每个进程都一模一样。

Loki 的很多灵感其实来自 [Thanos](https://github.com/improbable-eng/thanos) —— 一个用于大规模运行 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths&plcmt=in-text) 的开源项目。Thanos 采用微服务方式，用户必须部署所有服务系统才能工作；但它让每个服务都围绕一个明确的价值主张：想做全局聚合查询，就部署 Thanos querier；想长期存储，就部署 store 和 sidecar；想开始降采样，就部署 Compactor。

「你每加一个服务，能力就增加一点，而 Thanos 不会引入太多依赖，所以你依然能在本地跑它，」Wilkie 说。「同时它又不像 Cassandra 那样把所有活都塞进一个同质的单进程里。」

用 Welch 的话说，Loki 的做法是：「每个实例都可以运行相同的服务、跑相同的代码。我们不部署不同的组件——只有一个二进制。我们要扩展就多部署几个相同组件，然后在运行时指定每个组件干什么。你可以让每个进程只干一件事，也可以让它把所有事都干了。」

所以最终，Loki 用户在这两个维度上都有弹性。「你可以多部署几个相同组件——这更接近 Cassandra 那种系统里每个进程都一样的架构——也可以把它当成一组微服务来跑，」Wilkie 解释道。「你可以把功能一个个拆出去，让每个功能跑在独立的进程、独立的服务里。这种弹性是 Cassandra 给不了的。」

## 3. 易于扩展

最后一个考量是：当用户的系统长大时，这个服务怎么长大？

微服务之所以最流行，是因为把不同功能拆成不同服务后，可以隔离每个服务、使用定制的负载均衡，并用更专门化的方式做扩缩容和配置。

「这就是大家走上微服务架构的原因——它让开发过程中关注点分离变得非常容易，」Wilkie 说。「你可以让一个团队负责一个服务、另一个团队负责另一个。于是某个服务崩溃、内存耗尽、CPU 打满或者遇到麻烦时，它被隔离住了，不一定影响到其他服务。」

但这种方式也有挑战，尤其是多个问题同时出现的时候。「部署一堆微服务会让配置管理变难，」Wilkie 说。「如果你有 10 个不同组件，诊断故障就变得更棘手——你可能根本不知道是哪个组件引起的问题。」

这正是有些工程师偏爱更简单方案的原因。「我非常喜欢单二进制，因为部署分布式系统最大的问题不是『把分布式系统部署起来』，而是获得那种『该修什么、该看什么』的专长，」Veeramachaneni 说。「让它在本地跑、在单节点上跑，亲自踩到这些问题，能帮用户熟悉这套系统。它也会给你一种信心：我能把它部署到生产环境。」

折中方案是：Loki 提供一个单进程、零依赖的横向扩展「模式」，用于降低部署和上手的门槛；同时也允许用户在准备好之后扩展成微服务架构。

「我会先跑一个单节点的 Loki，看看哪里会坏，然后再把坏掉的部分拆出去扩展，」Veeramachaneni 说。然后，「慢慢把那份专长攒起来。」

## 两全其美

「Loki 的好处在于，你可以通过拆出微服务来独立扩展你真正需要的那些部分，」Wilkie 说。「当你想用微服务在极大规模上跑 Loki 时，你可以。你可以把它们全跑成不同的服务，也可以在需要的时候引入对 BigTable、DynamoDB、S3、Memcached 或 Consul 的依赖。」

他补充说，按设计，Loki「让你能轻松启动并学习这套系统，但也能长成微服务所提供的那种企业级架构。」

> 💡 **译注**：这里的关键机制是「同一份二进制 + 运行时角色」。Loki（以及后来的 Grafana Alloy/Loki 的继任者）把 distributor、ingester、querier、query-frontend、compactor 等角色都编译在同一个可执行文件里，启动时用 `-target=all`（单体）或 `-target=distributor` 之类的参数选择要启用哪些角色。这样做的价值不只是省一个部署包：单体模式下本地不需要对象存储和 KV store，`filesystem` + `inmemory` 就能跑，你可以先在笔记本上把整条查询链路跑通；等到要拆微服务时，改的是部署编排而不是代码，行为也保持一致。代价是「单体能跑」不代表「单体适合生产」——单进程模式无法对某个环节单独扩容，一旦写入或查询成为瓶颈，最后还是要拆。

关于 Grafana 中 Loki 的用户界面，可以看这篇[博客](https://grafana.com/blog/2019/01/02/closer-look-at-grafanas-user-interface-for-loki/?pg=how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths&plcmt=in-text)。

## 总结

- 「单二进制」不等于「只能单体」。真正的设计是代码只有一份、角色在运行时决定，部署形态只是编排差异；这也意味着单体模式的配置项在微服务模式下依然适用。
- 学习曲线应该由浅入深：先在本地或单节点跑 `-target=all`，把写入、索引、查询整条链路摸熟，再根据实际瓶颈拆分角色。反过来做（一上来就上 K8s + 对象存储 + 缓存）会同时面对「系统不会用」和「部署不会调」两个问题。
- 拆分之后，配置管理和故障定位是主要成本。组件越多，同一份配置越容易在不同服务间漂移；出故障时也更难快速定位到具体组件，这需要在可观测性上额外投入。
- Loki 与 Thanos 的差异值得注意：Thanos 是「每个服务围绕一个价值主张」，Loki 是「每个服务是同一个程序的另一个角色」，前者天然需要多进程，后者可以合也可以分。
- 这套设计的边界是超大规模：当写入和查询需要完全独立的扩缩容策略、甚至独立发布节奏时，单进程模式就到期了。
