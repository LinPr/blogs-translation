# 认识 Grafana Labs 团队：Kyle Brandt

> 原文标题：Meet the Grafana Labs Team: Kyle Brandt
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-kyle-brandt/
> 发布日期：2019-08-31

---

## 核心要点

- Kyle Brandt 是 Grafana 团队的后端工程师，工作地点在美国佛罗里达，时区 EST/EDT，与欧洲团队有 5–6 小时时差。
- 他此前的开源经历集中在监控告警方向：写过 **scollector**（监控数据采集 agent），并参与 **Bosun**（Stack Exchange 开源的告警系统）。
- 他的注意力从「采集 + 告警」转向「可视化前端所依赖的后端」，2019 年时在 Grafana 上做的是纯后端工作。
- 关于代码风格的提问，他的回答不是站队空格或制表符，而是 `go fmt`——即交给工具强制统一。

## 导读

这是 Grafana Labs 周五团队介绍系列中的一篇，对象是后端工程师 Kyle Brandt。文章是标准的问答快照：所在时区、在公司的职责、参与的开源项目、GitHub/Twitter 账号，以及几个生活化的问题。它的信息量不大，但对理解 Grafana 2019 年的工程分工有用——你能看到 Bosun 这类「告警系统」背景的人进入了 Grafana 后端，也能看到他对待代码风格问题的态度：不辩论，用工具固化。

---

随着 Grafana Labs 不断壮大，我们希望你能认识这些正在打造你所用产品的团队成员。以下是本周五团队介绍的最新一期。

## 认识 Kyle！

**姓名：** Kyle Brandt

**当前所在地/时区：** 美国佛罗里达（EST/EDT）。

**你在 Grafana Labs 做什么？** 我是 Grafana 团队的软件开发人员，专注后端。

**你为哪些开源项目做贡献？** 过去我做过 scollector 和 [Bosun](https://bosun.org/)。现在我在做 Grafana。

> 💡 **译注**：scollector 与 Bosun 是同一套体系的两半，理解这点才能看出他的技术轨迹。scollector 跑在被监控主机上，负责采集指标并推给后端；Bosun 则是 Stack Exchange 开源的告警与监控系统，用一套表达式语言对时序数据做判定、再按依赖关系抑制噪声告警。也就是说，他过去的经验集中在「怎么采数据」和「什么时候该响」，而 Grafana 的后端要解决的是「怎么把查询、告警、持久化这些能力做稳」。这条从采集侧走到查询/展示侧的路径，在 2019 年的 Grafana Labs 并不少见——它需要的正是懂时序数据形状的人。

**你的 GitHub 和 Twitter 账号是？** GitHub 上是 [kylebrandt](https://github.com/kylebrandt)，Twitter 上是 [@kylembrandt](https://twitter.com/kylembrandt)。

**空闲时间你喜欢做什么？** 目前我在尝试学钢琴，所以占掉了不少工作之外的时间。我也喜欢有声书，听了很多科幻类的。

**你最近一口气追完的是什么？**《好兆头》（*Good Omens*）。我以前就很喜欢它的有声书，这部新剧我也很喜欢。

**空格还是制表符？** 一致性，以及 `go fmt`。

## 总结

- 这是一篇人事向的团队介绍，技术价值只在于「谁在做 Grafana 后端」以及他此前在监控告警领域的积累，不涉及产品细节。
- scollector + Bosun 的组合说明他熟悉时序数据的采集端与判定端；这类背景在 Grafana 做后端（查询、告警）是可以直接迁移的。
- 关于空格还是制表符的回答值得记一笔：`go fmt` 把风格问题交给工具裁决，团队就不必在 review 里反复争论格式——这在 Go 项目里几乎是默认共识。
- 时区信息（佛罗里达 EST/EDT）比看起来重要：它决定了这位后端工程师与 Grafana 欧洲同事的协作窗口只有半天重叠。
- 想跟进他的工作，看 `grafana/grafana` 的后端提交即可；文中提到的 `kylebrandt` 账号下也还能找到 scollector 时期的痕迹。
