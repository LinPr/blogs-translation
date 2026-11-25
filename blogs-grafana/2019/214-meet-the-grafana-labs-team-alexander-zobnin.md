# 认识 Grafana Labs 团队：Alexander Zobnin

> 原文标题：Meet the Grafana Labs Team: Alexander Zobnin
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-alexander-zobnin/
> 发布日期：2019-06-29

---

## 核心要点

- Alexander Zobnin 是 Grafana Labs 的全栈开发者，常驻俄罗斯圣彼得堡（UTC+3），技术背景是系统管理员与监控工程师。
- 他在 Grafana 内部主要负责前端与插件相关的任务。
- 他是 [Grafana Zabbix 插件](https://github.com/alexanderzobnin/grafana-zabbix) 的作者与维护者，Grafana 早期把传统监控系统接进来的数据源插件之一。
- 日常偏好：静默编码、2 空格缩进；业余时间骑山地车、跑步、摄影、剪视频、弹吉他、自己修车。
- 最近入手的设备是 GoPro，他把它当作「保存生活印象与激动瞬间」的方式，而不是严格意义上的 gadget。

## 导读

这是 Grafana Labs 周五团队介绍系列中的一篇，信息量不大，但对理解 Grafana 插件生态的起点有用：Zabbix 插件是很多传统运维团队接入 Grafana 的第一块跳板，而它的作者以「系统管理员 + 监控工程师」的视角进入 Grafana Labs，恰好对应了 2019 年 Grafana 从「画图工具」走向「多数据源可观测性平台」的路径。读完你能知道这个人是谁、他在做什么、以及他为什么会在插件这条线上。

---

随着 Grafana Labs 持续成长，我们希望你能认识那些正在打造你在用的这些酷东西的团队成员。这是最新一期周五团队介绍。

## 认识 Alex！

**姓名：** Alexander Zobnin

*（原文此处配图：Grafana Labs 全栈开发者 Alexander Zobnin）*

**当前所在地 / 时区：** 我在俄罗斯圣彼得堡（莫斯科时区，UTC+3）。

**你在 Grafana Labs 做什么？** 我是一名全栈开发者，背景是系统管理员 / 监控工程师。在 Grafana 我做各种不同的任务，但主要是前端和插件。

**你参与哪些开源项目？** 我是 [Grafana 的 Zabbix 插件](https://github.com/alexanderzobnin/grafana-zabbix) 的创建者与维护者。

> 💡 **译注**：Zabbix 是传统企业监控里最常见的一套系统，它的数据模型（host group / host / item / trigger）和 Prometheus 完全不同。Grafana 的 Zabbix 插件要做的，就是把这套层级结构翻译成 Grafana 的 query 与 template variable，让已经在用 Zabbix 的团队不必换监控系统也能用上 Grafana 的看板能力。这类插件是 Grafana「多数据源」定位的实际支撑。

**你的 GitHub 和 Twitter 账号是？** GitHub 上是 [alexanderzobnin](https://github.com/alexanderzobnin)，Twitter 上是 [@alexanderzobnin](https://twitter.com/alexanderzobnin?lang=en)。

**空闲时间你喜欢做什么？** 空闲时间我喜欢运动。我热衷于山地骑行和跑步。我喜欢和家人（妻子和 7 岁的儿子）一起在我家附近的公园里骑车。另外我对摄影也很有兴趣——你可以在我的 [flickr 账号](https://www.flickr.com/photos/158672244@N04/)里看到一些照片——最近还迷上了视频剪辑。寒冷的夜晚，我喜欢用电子管音箱弹吉他（我以前在一个摇滚乐队里弹过，挺怀念那段时光）。我也喜欢折腾硬件，所以经常能看到我在维护和修理我的自行车。

**你最喜欢的新 gadget 或科技玩具是什么？** 也许它不算严格意义上的 gadget，但绝对是我的新 GoPro。这个小东西让我发现了一个新世界。它是一种保存生活印象与激动瞬间的方式。

**你喜欢在安静中写代码，还是戴着耳机听音乐 / 环境音，还是周围有人说话？** 绝对是安静。

**空格还是 Tab？** 空格（实际上是 2 个空格）。

## 总结

- 这篇是人物侧写，不含技术方案；它的价值在于标注了 Grafana 插件生态的一位关键维护者及其背景。
- Zabbix 插件的存在说明 Grafana 的扩张路径不是替换既有监控系统，而是先把它们接进来再逐步向上做统一视图。
- 他「系统管理员 / 监控工程师」的背景，与数据源插件的实际需求是对得上的：写插件需要先懂被接入的那套监控系统。
- 他自述的工作重心是前端与插件，可见「全栈」在这里指向的是 Grafana 前端加插件开发，而不是后端存储或查询引擎。
