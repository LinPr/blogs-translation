# 认识 Grafana Labs 团队：为 Grafana 写插件的 Stephanie Closson

> 原文标题：Meet the Grafana Labs team: Stephanie Closson, who writes plugins for Grafana
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-stephanie-closson-who-writes-plugins-for-grafana/
> 发布日期：2020-05-09

---

## 核心要点

- Stephanie Closson 是 Grafana Labs 插件/集成团队的开发者，时区为 Mountain Time（MST/MDT）。
- 她的开源作品集中在两个自研插件：OPC UA 数据源插件和 Grafana DIV panel，同时也参与 Strava 插件的开发。
- 访谈时她正在做的是 InfluxDB Flux 插件，这是她当时在 Grafana Labs 的主要工作内容。
- 她的技术兴趣有明确方向：用更直观的方式可视化地理空间数据，以及把 Grafana 带进依赖 OPC 技术传数据的工业领域。
- 工作之外她爬了 17 座山峰（2019 年），2020 年目标是 25 座，并和配偶一起用约 22 小时 15 分完成了 Canadian Death Race（限时 24 小时）。

## 导读

这是 Grafana Labs 的周五团队介绍系列之一，采访对象是插件/集成团队的开发者 Stephanie Closson。文章本身不谈架构也不谈版本，价值在于它勾勒出 Grafana 插件生态的一条真实入口：一个从数据源插件和 panel 插件开始贡献、最终进入 Grafana Labs 做 InfluxDB Flux 插件的开发者路径。读完你能知道 Grafana 插件体系里「数据源」和「panel」这两类插件分别在解决什么问题，也能看到一个工业协议（OPC UA）如何被接入 Grafana 的观测视野。

---

随着 Grafana Labs 不断壮大，我们希望让你认识我们的团队成员。以下是本周五团队介绍的最新一篇。

## 认识 Stephanie！

**姓名：** Stephanie Closson

**目前所在地/时区**

MST、MDT 或 Mountain Time。

**你在 Grafana Labs 做什么？**

我是插件/集成团队的一名开发者。为什么是这个团队？因为我是这个产品的超级粉丝！我是说，真的超级粉。我承认我有点像个追星族。（这个词现在还有人用吗？）

**你参与哪些开源项目？**

我一直在忙 [OPC UA 插件](https://github.com/srclosson/grafana-opcua-datasource)和 [Grafana DIV panel](https://github.com/srclosson/grafana-div-panel)（后者是最近才开始的），同时也一直在给 [Strava 插件](https://grafana.com/grafana/plugins/grafana-strava-datasource?pg=meet-the-grafana-labs-team-stephanie-closson-who-writes-plugins-for-grafana&plcmt=in-text)贡献代码。我对「用更有信息量的方式可视化地理空间数据」非常感兴趣，同时也特别想把 Grafana 带给那些依赖 OPC 技术传输数据的工业领域——他们现在完全错过了这些。目前我在做我们的 InfluxDB Flux 插件。

> 💡 **译注**：这里提到的两类插件正好对应 Grafana 插件体系的两个扩展点。**数据源插件**（datasource）负责把外部系统的数据翻译成 Grafana 的统一数据帧，OPC UA 和 InfluxDB Flux 都属于这一类；**panel 插件**负责把数据帧画成图形，Grafana DIV panel 就是自己渲染 HTML/CSS 的自定义面板。之所以要专门提 OPC UA，是因为工业场景的数据通常锁在 PLC 和 SCADA 里，用 OPC 协议对外暴露，把它们接进 Grafana 意味着运维团队不用再为一套 OT 数据单独买可视化工具——这也是 Grafana 从「云原生监控」往「工业可观测」延伸的一条真实路径。

**你的 GitHub 账号是？**

GitHub：[srclosson](https://github.com/srclosson)。

**空闲时间你喜欢做什么？**

除了写代码？！我喜欢爬山和越野跑。去年我和儿子一共登顶 17 座山，今年我们要冲 25 座。每次冒险我们都会自拍，这里放几张。

**工作时你怎么进入「心流」状态？**

我会对自己比较宽容。通常我本身就挺有动力，状态自然就来了。其他时候，我需要留心去处理一些重要的事情。往往是生活里其他部分被照顾好、达到平衡之后，我才更容易回到电脑前进入状态。

**你最喜欢的食物是什么？**

千层面！（加菲猫，你小心点。）

**你最出名的事/最大的成就是什么？**

我和配偶一起完成了 [「Canadian Death Race」](https://www.canadiandeathrace.com/)。我们是手牵手冲过终点的。整个过程花了大约 22 小时 15 分钟。（完赛时限是 24 小时。）

**你有什么隐藏天赋吗？**

嗯，读计算机学位是没法辅修音乐的，但我还是把音乐辅修的要求都修完了。我会吹中音萨克斯（至少很久以前会）。

---

## 总结

- **这是一篇人物访谈，不含技术方案**：读它的收益是了解 Grafana 插件生态里的一线开发者视角，而不是获取可落地的配置或版本信息。
- **插件是外部系统进入 Grafana 的唯一正规入口**：数据源插件负责协议转换，panel 插件负责呈现方式，两者组合起来才能覆盖一个新场景。
- **OPC UA 这个细节值得留意**：它说明 Grafana 的使用边界已经越过云原生，进入以 OPC 为数据总线的工业环境。
- **访谈中的时间点需要固定**：文中「去年 17 座、今年 25 座」和「目前在做 InfluxDB Flux 插件」都是 2020 年 5 月的状态，之后她参与的项目可能已经变化，不要把这段描述当成长期事实引用。
