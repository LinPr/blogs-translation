# 值得一看：那些公开的 Grafana 看板

> 原文标题：Worth a Look: Public Grafana Dashboards
> 原文链接：https://grafana.com/blog/worth-a-look-public-grafana-dashboards/
> 发布日期：2019-05-17

---

## 核心要点

- GitLab 把云基础设施的内部 Grafana 看板公开在 dashboards.gitlab.com 上，从磁盘统计到机群总览、再到告警上报与分诊都能看。
- Wikimedia 的 grafana.wikimedia.org 直接把维基百科的运营数据摊开，粒度从全球数据中心总览一直到 API 请求速率。
- CNCF 的 DevStats 用看板量化了 Kubernetes 等项目的 GitHub 活跃度：贡献数、贡献者参与深度、issue 打开后多久有人响应、哪个 SIG 响应最快。
- 科研场景同样在用：GridKa（大型强子对撞机所在地）跟踪集群利用率，CERN 的公开实例里能看到数十 Gbps 量级的流量。
- 这批看板的价值不在数据本身，而在于能直接看到真实团队如何组织面板层级——比自己从空白画布开始摸索快得多。
- Grafana Play（play.grafana.org）是最早的公开实例之一，既是功能演示场，也是 Grafana Labs 自己验证 issue 与修复的试验台。

## 导读

这篇是一份「公开实例清单」，回答一个很朴素的问题：在动手搭自己的看板之前，有没有真实世界的高质量样例可以照抄思路。答案是有的，而且覆盖的领域出人意料地广——代码托管、百科、开源基金会、粒子物理、蜂箱气象站、数据库监控。读完之后你至少能拿到两样东西：一张可以逐个点进去看的目录，以及一个判断标准——什么类型的看板适合公开（指标本身不敏感、且能自解释），什么类型不适合。

---

有数不清的 Grafana 看板只会在内部被看到。但也有不少大型组织出于各种用途把看板公开了出来。浏览这些看板挺有意思：你能以内部人的视角看到真实的 Grafana 用户是怎么搭建可视化的，而且背后还挂着真实在跳动的数据。

也许其中某个会激励你动手做自己的 Grafana？

## GitLab

GitLab 以透明著称，过去甚至直播过内部故障。所以他们把一批云基础设施的内部 Grafana 看板公开出来，也就不足为奇了。[GitLab Dashboard](https://dashboards.gitlab.com/) 上有从磁盘统计到机群总览、再到告警上报与分诊的各种图表。

## Wikimedia

作为互联网上最受欢迎的站点之一，[Wikipedia](https://www.wikipedia.org/) 的运行规模确实惊人。它背后的基金会通过 Grafana 看板公开了 [Wikimedia Metrics](https://grafana.wikimedia.org/?orgId=1)。这些看板从全球数据中心总览一直到 API 请求速率都有。看之前记得先做好心理准备，那些数字大得让人发懵。

## Cloud Native Computing Foundation

[CNCF](https://www.cncf.io/) 的 [DevStats 工具](https://devstats.cncf.io/) 提供了对 Kubernetes 以及其他 CNCF 项目 GitHub 活跃度的分析。看板跟踪的指标很多，包括贡献数量、贡献者的参与深度、issue 打开后要多久才有响应，以及哪些特别兴趣小组（SIG）响应最及时。Grafana Labs 是 CNCF 的成员，虽然我们在让 DevStats 跑起来这件事上提供过一些帮助，但 CNCF 为这个开源工具投入了大量精力。他们做出来的东西令人印象深刻。

## Grid Computing Centre Karlsruhe

[GridKa](http://www.gridka.de/cgi-bin/frame.pl?seite=/welcome.html) 是大型强子对撞机的所在之处，它用一套[公开的 GridKa Grafana](https://grafana-sdm.scc.kit.edu/d/jEtLX97mz/gridka-overview?refresh=30m&orgId=1) 来做数据可视化，跟踪的内容从集群利用率一直到各个实验的系统指标。Grafana 在为科学出力。

## CERN

[欧洲核子研究中心](https://home.cern/)运营着世界上最大的物理实验室。在这个[公开的 Grafana](http://monit-grafana-open.cern.ch/d/000000523/home?orgId=16) 上，可以看到成员们在大强子对撞机及其他设施上所做实验的更多细节。注意，他们谈论的是每秒数十 Gb 量级的流量。

## Zabbix Plugin

有一个针对开源网络监控系统 [Zabbix](https://www.zabbix.com/) 的 Grafana 插件，由 Grafana Labs 团队成员 Alexander Zobnin 维护，他的[演练站点](http://play.grafana-zabbix.org/d/000000003/grafana-zabbix-demo?orgId=2)很好地演示了这个插件的用法。

## OGC SensorThings Plugin

这是一个[演示站点](https://demo.linksmart.eu/grafana/d/OUQUMYDmz/ogc-sensorthings?orgId=1&refresh=10s)，展示的是用于互联 IoT 的开源框架的一个插件。图中示例是对一辆接驳巴士的实时追踪。

## Hiveeyes Project

开源项目 [Hiveeyes Project](https://www.hiveeyes.org/) 正在开发一套灵活的蜂箱监控基础设施平台。这个[公开的 Grafana](https://weather.hiveeyes.org/grafana/d/NP0wTOtmk/weather-hiveeyes-org?orgId=1) 可视化的是德国的天气。

## Percona

[Percona 演示站点](https://pmmdemo.percona.com/graph/d/Fxvd1timk/home-dashboard?orgId=1)提供了其 Percona Monitoring and Management 看板的示例。那是一个开源平台，提供基于时间的分析，以确保你的数据尽可能高效地工作。

## Grafana

当然还有 [Grafana Play 看板](https://play.grafana.org/d/000000012/grafana-play-home?orgId=1)。它是最早的公开 Grafana 实例之一，由 Grafana Labs 托管，承担过多种用途。首先，它是让人们了解 Grafana 各项功能与能力的演示站点；我们也会用它来验证 issue 或修复，或者演示某些特定功能。

> 💡 **译注**：这类「公开实例」清单之所以有参考价值，原因在于 Grafana 的看板质量几乎全部取决于**面板组织方式**，而这部分很难从文档里学。文档会告诉你 panel 支持哪些可视化类型、变量怎么定义，但不会告诉你一个真实团队如何把两百个面板拆成十几个可下钻的 dashboard、变量放在顶层还是每一行、总览页放哪几个数字。这些决策只有看真实的成品才能体会。反过来，把看板公开也有约束条件：指标本身不能泄露客户或安全边界（这也是 Verizon 那种把前端放云上、数据留本地的混合方案出现的原因），并且看板要能自解释——外部访问者没有你的口头上下文。

## 总结

- 公开看板是学习「面板如何组织」的最短路径，比从空白画布开始搭效率高得多，也比读文档更直观。
- 清单覆盖的场景跨度很大：代码托管（GitLab）、内容站点（Wikimedia）、开源治理（CNCF DevStats）、粒子物理（GridKa、CERN）、IoT（SensorThings、Hiveeyes）、数据库（Percona）。
- DevStats 特别值得运维之外的团队看：它把「社区健康度」这类模糊概念拆成了贡献数、参与深度、响应时长这些可量化的指标。
- 公开看板的前提是指标不敏感且能自解释；不满足这两条时，宁可按角色分级授权，也不要整站公开。
- Grafana Play 是唯一可以随意点、随意改的实例，适合验证「某个面板配置到底会长成什么样」这类问题。
