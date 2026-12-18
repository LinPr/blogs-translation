# Loki 正式 GA：发布 v1.0.0

> 原文标题：Loki Reaches GA with v1.0.0 Release
> 原文链接：https://grafana.com/blog/loki-reaches-ga-with-v1-0-0-release/
> 发布日期：2019-11-21

---

## 核心要点

- Loki 在发布一年后结束 beta，发布 v1.0.0 正式 GA 版本。
- 一年里项目累计超过 137 位贡献者、1,000 次以上提交。
- GA 的直接依据是内部 ops 集群的长期运行数据：自 v0.2.0 起稳定运行，每月存储约 40TB、5,000 亿行日志。
- Grafana Cloud 已在几个月前上线托管 Loki，并开始承载客户的生产数据，这是「敢宣布 GA」的第二个证据。
- 1.0.0 的含义是承诺：破坏性变更会控制在最低限度，且会提前充分沟通、尽量保留向后兼容——但不承诺零破坏性变更。

## 导读

这篇是发布公告，短，但它回答了一个对使用者最实际的问题：一个开源项目宣布 1.0 的时候，到底在承诺什么。Loki 的答案分两层——运维层面的稳定性有数据支撑（40TB/月、5,000 亿行/月跑了多个版本周期），接口层面的稳定性则是有条件的承诺（尽量减少破坏性变更，但不保证为零）。文中没有写任何新功能清单，因为 GA 这次发布的重点是「可以上生产了」，而不是「加了什么」。读完你能判断当时该不该把 Loki 放进生产日志链路，以及这个判断的依据是什么。

---

今天是 [Loki](https://github.com/grafana/loki) 的激动人心的日子——我们决定是时候让 Loki 走出 beta，发布 1.0.0 GA 版本了。

距离我们在西雅图 KubeCon + CloudNativeCon 北美站宣布 Loki 差不多正好一年，这一年里有超过 137 位贡献者做出了 1,000 次以上贡献。

下面看看这个项目今天处在什么位置。

## 稳定性与持久性

几个月前，我们把托管版 Loki 加进了 [Grafana Cloud](https://grafana.com/products/cloud/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text) 的产品线。从 v0.2.0 起，Loki 在我们内部 ops 集群里就已经稳定，每月存储约 40TB、5,000 亿行日志。

我们认为这个数据量和这个持续时长已经足够让我们确信：Loki 能够以稳定可靠的方式运行和扩展。这也是我们把托管服务开放给客户生产数据的原因。我们觉得开源用户在生产环境里运行 Loki 时，也应该有同样的信心。

> 💡 **译注**：「能不能上生产」在存储类项目里从来不是靠功能清单证明的，而是靠「在真实负载下连续跑了多久、丢过多少数据」。Grafana 给出的是两个可验证的量：每月 40TB 与 5,000 亿行的写入规模，以及从 v0.2.0 到 v1.0.0 跨越多个版本的时间跨度。这两者组合起来才排除了「只在演示环境跑得通」的可能——单看容量或单看时长都不够。

## 功能

「稳定性」有几种定义：从运维角度看，我们对 Loki 的稳定性有信心；但我们还应该谈谈 API 和功能层面的稳定性。Loki 在很多方面仍是一个非常年轻的项目，我们计划继续添加大量功能和特性。

1.0.0 这个版本号同时也表达了我们的意图：会非常清醒地对待破坏性变更，并把它压到绝对最低。以这个项目目前的年纪，我很难说以后不会有任何破坏性变更，但我们会尽力把变更充分沟通到位，并尽可能支持向后兼容。

> 💡 **译注**：语义化版本里 1.0.0 的约定是「公开 API 从此稳定」，所以作者特意区分了两种稳定性：运行时稳定（不崩、不丢数据）与接口稳定（升级不破坏你的配置和查询）。前者已经用生产数据证明，后者只是「尽力而为」的承诺——这意味着从 0.x 升到 1.x 时，配置文件、`schema_config`、以及 Loki 的查询语法仍可能变化，升级前要看 release notes 而不是想当然。

更多关于本次发布的信息见[文档](https://github.com/grafana/loki/tree/v1.0.0/docs)。

## 小结

我们对于在生产环境用 Loki 承载自己的日志——以及你的日志——是有信心的，我们也希望你同样有信心。把 Loki 发布为 1.0.0，就是把这件事正式确定下来。

想看更多 [Loki 相关内容](https://grafana.com/categories/loki/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text)，可以浏览博客，其中包括一篇案例研究，讲印度流行的活动门票购买平台 Paytm Insider 如何在生产中使用 Loki，[把日志与监控成本降低了 75%](https://grafana.com/blog/2019/11/19/how-loki-helped-paytm-insider-save-75-of-logging-and-monitoring-costs/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text)。

你也可以读读 Loki 的几个关键特性：

- [loki-canary：及早发现日志缺失](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text)
- [Docker 日志驱动插件与对 systemd 的支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text)
- 用 [pipeline stage](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text) 给非结构化日志加上结构
- 查询优化，[第一篇](https://grafana.com/blog/2019/08/15/lokis-path-to-ga-query-optimization-part-one/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text)、[第二篇](https://grafana.com/blog/2019/08/19/lokis-path-to-ga-query-optimization-part-two/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text)、[第三篇](https://grafana.com/blog/2019/08/20/lokis-path-to-ga-query-optimization-part-three/?pg=loki-reaches-ga-with-v1-0-0-release&plcmt=in-text)

## 总结

- GA 的核心依据是两条可验证事实：内部 ops 集群从 v0.2.0 起稳定运行（每月 40TB、5,000 亿行），以及托管版 Loki 已承载客户生产数据；而不是新增了多少功能。
- 1.0.0 的承诺是分层的：运行时稳定性已被生产数据背书，API / 配置稳定性只是「尽量减少破坏性变更」的意向，升级前必须读 release notes。
- 这次发布没有提出性能或成本上的新数字，Loki 的定位仍然是「只索引 label、日志块走对象存储」，成本优势来自这个架构选择而非版本号。
- 容易误解的一点：项目宣布 1.0 不等于功能完备——作者明确说 Loki 依然年轻、会继续大量加功能，GA 只是把「可以上生产」这件事正式化。
