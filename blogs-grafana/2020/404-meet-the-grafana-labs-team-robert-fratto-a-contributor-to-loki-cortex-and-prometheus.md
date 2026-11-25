# 认识 Grafana Labs 团队：Loki、Cortex 与 Prometheus 贡献者 Robert Fratto

> 原文标题：Meet the Grafana Labs team: Robert Fratto, a contributor to Loki, Cortex, and Prometheus
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-robert-fratto-a-contributor-to-loki-cortex-and-prometheus/
> 发布日期：2020-05-02

---

## 核心要点

- Robert Fratto 常驻奥兰多（佛罗里达），在 Grafana Labs 的后端工程团队工作，重点是 Grafana Agent。
- 他的开源提交集中在 Grafana 系项目：Loki、Cortex、Grafana Agent 和 Prometheus。
- 他近期的具体工作方向是复用 Cortex 的 ring（哈希环）来实现 Grafana Agent 实例的集群化，从而做水平扩展。
- 他加入的动机是想为「自己也会用的开发者工具」写代码，而不是抽象地做基础设施。
- GitHub 是 [@rfratto](https://github.com/rfratto)，Twitter 是 [@robertfratto](https://twitter.com/robertfratto)。

## 导读

这是一篇周五团队档案式的短访谈，信息密度集中在「他在做什么」这一段。真正值得读的不是他的业余爱好，而是那句「复用 Cortex 的 ring 让 Grafana Agent 可以水平扩展」——它点出了 2020 年前后 Grafana 系项目的一条共同技术路线：把已在 Cortex 里验证过的分布式协调组件（ring）抽象出来，复用到更多采集侧进程上。读完你会知道 Grafana Agent 当时的能力边界（单实例）、它要变成集群还缺什么，以及为什么 Grafana Labs 的工程师会同时出现在 Loki、Cortex、Prometheus 三个项目的提交记录里。

---

随着 Grafana Labs 持续成长，我们希望你能认识我们的团队成员。来看看最新一期周五团队档案。

## 认识 Robert！

**姓名：** Robert Fratto

**当前位置/时区**

我常驻奥兰多！我这辈子都住在佛罗里达，但仍然没习惯这里的炎热，我在想可能很快该换个地方了。

**你在 Grafana Labs 做什么？**

我在 Grafana Labs 的后端工程团队，最近主要在做 Grafana Agent。我加入 Grafana Labs 一方面是因为我本来就是这些软件的粉丝，但更主要的原因是我希望为一家「给开发者做我自己也会用的工具」的公司工作。

**你参与哪些开源项目？**

我的开源贡献基本都围绕 Grafana：你可以在 Loki、Cortex、Grafana Agent 和 Prometheus 里找到我的提交。最近我大部分时间花在复用 Cortex 的 ring 上，目的是让用户能把多个 Grafana Agent 实例组成集群来做水平扩展。这件事让我很兴奋，很快我应该能分享更多。

> 💡 **译注**：这里的「复用 ring」值得多说一句。ring（哈希环）是 Cortex 用来在多个实例之间分配分片归属的机制，配合 memberlist 或 Consul 做成员发现与故障检测；Grafana Agent 原本是单机的采集进程，一台机器一个实例，配置与目标发现都在本地，没有「谁负责哪部分」的概念。把 ring 搬过来，意义不是「让 Agent 之间通信」，而是让它能对 scrape 目标做一致的归属划分——否则多个 Agent 抓同一批 target 就只是重复采集，横向扩展无从谈起。这也解释了为什么他在同一段里同时提到 Loki、Cortex 和 Prometheus：Grafana 系的可观测性组件在分布式协调这一层是共用同一套原语的。

**你的 GitHub 和 Twitter 账号是？**

GitHub 上是 [@rfratto](https://github.com/rfratto)，Twitter 上是 [@robertfratto](https://twitter.com/robertfratto)。

**空闲时间你喜欢做什么？**

我的空闲时间通常分给三件事：做 side project、打游戏、读书。我最大的 side project 是一个 [Twitch.TV](http://Twitch.TV) 的克隆（纯为好玩，不为赚钱 :））；最近在通关非常好的《Final Fantasy VII: Remake》，同时在读《Wheel of Time》系列。

**这份工作最好的部分是什么？**

我真的很喜欢和我共事的人。这是我共事过最聪明的一群人，能每天向他们学习让我很兴奋。

**你最喜欢的食物是？**

不那么尴尬的答案是「披萨」，但更诚实也更尴尬的答案是 Oreo 饼干。我真的很喜欢 Oreo。

---

## 总结

- **访谈的价值在技术那一段**：Grafana Agent 的集群化不是新写一个分布式系统，而是把 Cortex 的 ring 复用过来解决 target 归属问题。
- **注意时间边界**：这是他 2020 年 5 月的状态——「即将分享更多」意味着当时 Agent 的集群能力还在路上，别把这段当作已交付功能的说明。
- **Grafana 系项目的重叠是刻意的**：Loki、Cortex、Prometheus 在 WAL、ring、chunk 这些底层机制上共享同一套原语，所以同一个工程师会同时出现在三个项目的提交里。
- **不要从这篇里找产品结论**：它是人物速写，除了 Grafana Agent 的方向之外没有可引用的技术细节或数字。
- 一句话：一篇让你知道 2020 年 Grafana Agent 正朝「可集群、可水平扩展」走的短访谈。
