# Grafana 的 Zabbix 插件：Grafana Labs 将管理和维护这个广受欢迎的插件

> 原文标题：Zabbix plugin for Grafana: Grafana Labs will manage and maintain the popular plugin
> 原文链接：https://grafana.com/blog/zabbix-plugin-for-grafana-grafana-labs-will-manage-and-maintain-the-popular-plugin/
> 发布日期：2024-01-17

---


## 核心要点

- 而随着代码库增长（插件第一个版本只有 4 个文件、约 1,000 行代码，现在是约 25,000 行），对我来说支持它变得更难了
- 2015 年 5 月我发布了插件的第一个版本，立刻收到大量反馈与功能请求
- 我曾是这个插件唯一的维护者，持续了大约 8 年，而这并不是一个能长期持续的方案
- 代码量从 1,000 行涨到 25,000 行，恰好是「一个人还能撑住」与「必须交给团队」之间的分界线
- 我本人于 2015 年启动了这个项目，目标是给 Zabbix 用户带来更好的 dashboard 体验

## 导读

我很高兴分享一些令人兴奋的消息！Grafana Labs 将接管 Zabbix 插件 —— 多年来 Grafana 最受欢迎的第三方数据源之一。

---

[Grafana 的 Zabbix 插件](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/?pg=zabbix-plugin-for-grafana-grafana-labs-will-manage-and-maintain-the-popular-plugin&plcmt=in-text)让你能可视化来自 [Zabbix](https://www.zabbix.com/) 监控系统的数据，提供一种快速而强大的方式来创建 dashboard。我本人于 2015 年启动了这个项目，目标是给 Zabbix 用户带来更好的 dashboard 体验。

%3Aquality(90)%2F&w=3840&q=75)

本文我们先简要回顾这个插件的历史，然后探讨为什么 Grafana 接管这个项目对我们社区是一场大胜。

# 插件背后的小故事

2015 年我开始做 Zabbix 插件时，职业是系统管理员，监控是我职责之一。我为我们的环境选择了 Zabbix 作为主要监控系统，但那时候它的 dashboard 与绘图能力相当有限。

与此同时，我发现了一个很有前途的开源项目叫 Grafana。那时我在用 Grafana 的早期版本（我从 Grafana 1.9 开始），它还没有后端；dashboard 存在 Elasticsearch 数据库里。漂亮的交互式图表与支持多数据源的灵活 dashboard 让我印象深刻。不幸的是，Zabbix 并不在受支持的数据源之列，于是我开始寻找把数据从那里面搬进 Grafana 的办法。

研究一番之后，我发现最好的方案是做一个 Zabbix 插件。关于怎么做的文档并不多，但多亏开源社区和 Grafana 的创造者、Grafana Labs 联合创始人 Torkel Ödegaard 的大力支持，我得以开工。我决定把所有东西放到 GitHub 上，并在本地 meetup 上分享我的方案。

2015 年 5 月我发布了插件的第一个版本，立刻收到大量反馈与功能请求。看来世界各地的人都有和我一样的困扰，而我们找到了一个解决方案。插件很快就火了，2016 年我收到了加入 Grafana Labs（当时叫 Raintank）的邀请。

%3Aquality(90)%2F&w=3840&q=75)

现在，Zabbix 插件是最受欢迎的第三方 Grafana 插件之一，安装的活跃实例约 6 万个，也是最受欢迎的非核心数据源之一（事实上它排第二，仅次于 [simple-json-datasource](https://grafana.com/grafana/plugins/grafana-simple-json-datasource/?tab=overview&pg=zabbix-plugin-for-grafana-grafana-labs-will-manage-and-maintain-the-popular-plugin&plcmt=in-text)）。

# 这对社区意味着什么？

随着插件越来越受欢迎，我总是有大量工作要做 —— 改进它、添加新功能。而随着代码库增长（插件第一个版本只有 4 个文件、约 1,000 行代码，现在是约 25,000 行），对我来说支持它变得更难了。我曾是这个插件唯一的维护者，持续了大约 8 年，而这并不是一个能长期持续的方案。为保证项目质量所需的工作量，已经不再是适合一个人的副业项目了。所以往前看，我觉得 Grafana Labs 是维护并继续开发 Zabbix 插件的最佳人选。

对社区来说，Grafana Labs 接管这个插件意味着对项目的投入只会继续增长。可靠的未来会让社区成员更放心地转向这个方案，并在长期项目中使用它。

对我个人而言，这个变化给了我机会去做其他有趣的项目、培养新技能，同时不影响插件的发布节奏。话虽如此，我并不打算完全退出这个项目；我仍然对它抱有个人责任感。但我想更多聚焦于插件的未来 —— 制定路线图、定义优先级。

Zabbix 插件仍将[开源](https://github.com/grafana/grafana-zabbix)并免费提供 —— 这一点不会变。所以我认为这对所有各方都是真正的双赢。

感谢多年来为 Zabbix 插件做出贡献的所有社区成员，我期待接下来的发展！

下图把这个项目从个人副业到官方维护的演进历程画出来：

```
  2015-05          2016              2016 ~ 2023        2024-01
     │               │                   │                │
     ▼               ▼                   ▼                ▼
  ┌──────┐      ┌──────────┐      ┌────────────┐   ┌──────────────┐
  │ v1   │      │ 作者加入   │      │ 单人维护     │   │ Grafana Labs │
  │ 4 文件│─────▶│ Grafana   │─────▶│ ~25,000 行  │──▶│ 正式接管      │
  │ 1,000 │      │ Labs      │      │ 6 万活跃实例 │   │ 开源 + 免费   │
  │ 行代码 │      │(Raintank) │      │ 第三方第 2  │   │ 作者转做路线图 │
  └──────┘      └──────────┘      └────────────┘   └──────────────┘
```

代码量从 1,000 行涨到 25,000 行，恰好是「一个人还能撑住」与「必须交给团队」之间的分界线。

> 💡 **译注**：Grafana 的「核心数据源」（core data sources）指随 Grafana 主程序一起发布、由 Grafana Labs 直接维护的那些（Prometheus、Loki、Tempo 等）；其余都算第三方插件，通过插件目录单独安装。插件被官方接管后仍以开源方式发布在 GitHub 上，这与「变成闭源商业功能」是两回事 —— 变化的是维护主体和长期投入，而不是许可协议。

*想进一步了解 Zabbix 插件，可以看[插件概览页](https://grafana.com/grafana/plugins/alexanderzobnin-zabbix-app/?tab=overview&pg=zabbix-plugin-for-grafana-grafana-labs-will-manage-and-maintain-the-popular-plugin&plcmt=in-text)和 [GitHub 仓库](https://github.com/grafana/grafana-zabbix)。* *另外，如果你对 Grafana 的整体历史感兴趣，别错过我们的新纪录片* *[「The Story of Grafana」](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=zabbix-plugin-for-grafana-grafana-labs-will-manage-and-maintain-the-popular-plugin&plcmt=in-text)。*

---

## 总结

**关键结论**

- 而随着代码库增长（插件第一个版本只有 4 个文件、约 1,000 行代码，现在是约 25,000 行），对我来说支持它变得更难了
- 2015 年 5 月我发布了插件的第一个版本，立刻收到大量反馈与功能请求
- 我曾是这个插件唯一的维护者，持续了大约 8 年，而这并不是一个能长期持续的方案

*（本段由正文结构与核心要点自动整理。）*
