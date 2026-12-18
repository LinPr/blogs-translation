# 认识 Grafana Labs 团队：Ryan Geyer，用 dashboard 帮用户快速上手 Grafana Cloud

> 原文标题：Meet the Grafana Labs team: Ryan Geyer, who creates dashboards to help users get started quickly with Grafana Cloud
> 原文链接：https://grafana.com/blog/meet-the-grafana-labs-team-ryan-geyer-who-creates-dashboards-to-help-users-get-started-quickly-with-grafana-cloud/
> 发布日期：2021-06-05

---

## 核心要点

- 这是 Grafana Labs「周五团队介绍」系列的一篇，主角是 Senior Cloud Integrations Engineer Ryan Geyer。
- 他的工作产出是 Grafana Cloud integrations 里那份「拿来即用」的 dashboard，目标是让新用户更快完成 onboarding、更快看到数据。
- 他没有向知名开源项目贡献过代码，但给一个 Pokémon GO 扫描器运营者社区写过工具、做过可 3D 打印的模型。
- 他住在美国加州 Lompoc，紧邻范登堡太空军基地与圣巴巴拉葡萄酒产区；业余爱好是骑行、3D 打印和修车。
- 他认为这份工作最好的部分是帮别人获得「a-ha」的顿悟时刻——这也解释了为什么这个岗位盯的是「首次上手体验」而不是功能开发。

## 导读

这是一篇人物访谈，回答的是「Grafana Cloud 里那些一装上就能看的 dashboard 是谁做的、为什么要专门设一个岗位」。答案落在一个很具体的目标上：让新用户不必先啃 Prometheus 配置和面板搭建，就能在 Grafana Cloud 里看到自己的数据。读完你会知道 Cloud Integrations 这个方向在组织里的位置、它服务的对象是谁，以及这类「产品内的示例内容」为什么值得配一个高级工程师长期维护。它不涉及任何技术细节，价值在于补上产品背后的人和取舍。

---

随着 Grafana Labs 不断壮大，我们希望你能认识那些正在打造你所用产品的团队成员。来看看最新一期周五团队介绍。

## 认识一下 Ryan！

**姓名：** Ryan Geyer

**当前所在地 / 时区**

我住在美国加利福尼亚州的 Lompoc。离范登堡太空军基地只有几英里，那里是西海岸所有面向逆行轨道或极地轨道的 SpaceX 发射任务的所在地。这里也正好在圣巴巴拉葡萄酒产区，就是电影《杯酒人生》（*Sideways*）里拍的那片地方。

**你在 Grafana Labs 做什么？**

我负责构建 [Grafana Cloud integrations](https://grafana.com/docs/grafana-cloud/integrations/?pg=meet-the-grafana-labs-team-ryan-geyer-who-creates-dashboards-to-help-users-get-started-quickly-with-grafana-cloud&plcmt=in-text)，也就是那些容易上手消费的 dashboard，帮人们更顺畅地完成 [Grafana Cloud](https://grafana.com/products/cloud/?pg=meet-the-grafana-labs-team-ryan-geyer-who-creates-dashboards-to-help-users-get-started-quickly-with-grafana-cloud&plcmt=in-text) 的 onboarding，更快体验到 Grafana 那种让人眼睛一亮的强大。

> 💡 **译注**：为什么一家公司要专门安排一位高级工程师去做「示例 dashboard」？因为 SaaS 可观测性产品的流失点往往不在功能，而在「装完 agent 之后屏幕上还是空的」那段时间：用户不确定采集有没有通、不知道该看哪个指标，于是放弃。integrations 把采集配置和 dashboard 一起下发，用户第一次打开就能看到有意义的曲线，这个「首次有价值的时刻」被提前了，试用转化率才有保障。也因此这个岗位考核的不是新功能，而是别人上手有多快。

**你为哪些开源项目做过贡献？**

我没有真正给什么知名项目贡献过代码，不过我给一个 Pokémon GO 扫描器运营者社区提供过一些工具和可 3D 打印的模型。

**你的 GitHub 和 Twitter 账号是？**

GitHub：[rgeyer](https://github.com/rgeyer)

Twitter：[rjgeyer](https://twitter.com/rjgeyer)

**空闲时间你喜欢做什么？**

骑行、3D 打印、折腾汽车。

**你最喜欢的新奇小玩意或科技玩具是什么？**

作为一个长期的化石燃料爱好者，我其实对电动汽车未来的普及**超级**兴奋。新的 Ford F150 Lightning 感觉像是一个转折点，也是我非常感兴趣的东西。

**你工作里最棒的部分是什么？**

能帮别人获得那种「a-ha」的顿悟时刻。

**你最喜欢的食物是什么？**

只要出现在[三明治分类图](https://www.reddit.com/r/AlignmentCharts/comments/83l9jy/sandwich_alignment_chart/)上的都行。

**疫情之后你最想做的第一件事是什么？**

抱抱朋友。

---

## 总结

- **这个岗位的 KPI 是「上手速度」，不是功能数量**：Ryan 的产出全部指向缩短新用户从注册到看见有效数据的时间。
- **integrations 的产品形态是「打包好的内容」**：采集端配置加上开箱即用的 dashboard，用户在控制台点选、在节点上装 agent 即可。
- **示例 dashboard 是易耗品，需要专人维护**：数据源、指标名、面板能力都会随版本变化，没人跟进就会腐烂成过时文档。
- **访谈本身没有技术信息**：想了解 integrations 的机制，应该读同期的产品文章与官方文档，这篇只提供组织视角。
- 一句话：Grafana Cloud 把「第一次成功」当成产品功能来做，所以连示例面板都有专职 owner。
