# Grafana Labs 2021 黑客松：认识 Stonks ‘n Crypto 战队

> 原文标题：Grafana Labs Hackathon 2021: Meet Team Stonks ‘n Crypto
> 原文链接：https://grafana.com/blog/grafana-labs-hackathon-2021-meet-team-stonks-n-crypto/
> 发布日期：2021-10-09

---

## 核心要点

- Stonks ‘n Crypto 战队拿下 Grafana Labs 首届全公司黑客松的**最佳路演奖和总冠军**，在五支决赛队伍于全员大会路演后票数第一。
- 他们的作品是一个**实时股票/加密货币监控平台**，复用 Grafana Cloud 底座的 Loki、Cortex 和 Grafana。
- 核心增量是**OHLC / K 线图**：Grafana v8 的新时间序列面板基于 uPlot，而 uPlot 本身就支持 OHLC，此前缺的就是一个像样的面板插件。
- 团队还顺手推掉了一个**2014 年就提出的三位数编号 issue（#437）**，相关改动在 Grafana 8.1 中发布（PR #35910）。
- 后续计划是把原型做成真正使用「字段到可视映射」新架构的 beta 版 OHLC 面板，**目标版本是 Grafana 8.3**。
- 数据侧把 Twitter 与 r/wsb 的实时流灌进 Loki，用 Grafana Machine Learning 做预测，并试了用 matrix profile 做异常检测。

## 导读

这是一篇赛后访谈：四个人、一周时间，把 Grafana 从 IT 可观测性工具推到金融市场可观测性。文章前半段是「电梯陈述」——为什么股票和加密货币是最像 BI、又最需要实时时序数据的场景；后半段是四位队员分别回答同样一组问题：点子从哪来、队伍怎么凑起来、各自负责什么、最难忘的瞬间、下一步做什么。读它不是为了学某个技术细节，而是看一支跨职能小队如何在黑客松那一周里把「Grafana 缺一个 K 线面板」这件事变成可演示、可投票、还能继续做下去的产品原型。

---

六月底，我们举办了[首届全公司黑客松](https://grafana.com/blog/2021/10/01/highlights-from-grafana-labs-first-company-wide-hackathon/?pg=grafana-labs-hackathon-2021-meet-team-stonks-n-crypto&plcmt=in-text)，跨职能的创造力和团队磨合出来的东西让我们非常惊喜。

Stonks ’n Crypto 战队拿到了最佳路演奖，同时也是整场黑客松的总冠军——五支决赛队伍在公司全员大会上路演之后，他们拿到的票数最多。下面是这支队伍和他们的项目。

*（原文此处配有一张战队合影。）*

## 电梯陈述

Grafana 是时序可视化与开源可观测性事实上的标准。我们也在更好地支持 IT 域之外的用例，比如商业智能（BI），以此拓展 Grafana 的潜力。

那么，什么样的「类 BI」用例/业务，既拥有海量时序数据、又有一群人整天盯着时序图看（理想情况下是右上角那条线），而且最新信息（实时数据！）还至关重要？

=> 没错，就是机构和散户的股票、加密货币交易。

这次黑客松，我们做了一个实时的股票/加密货币监控平台。我们把 Loki、Cortex 和 Grafana 这些支撑着 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-labs-hackathon-2021-meet-team-stonks-n-crypto&plcmt=in-text) 的项目的能力组合了起来。

*（原文此处配有两张平台界面截图。）*

## 战队成员

[Ward Bekker](https://grafana.com/author/ward/?pg=grafana-labs-hackathon-2021-meet-team-stonks-n-crypto&plcmt=in-text)，高级首席解决方案工程师

[Willie Engelbrecht](https://www.linkedin.com/in/willie-engelbrecht/)，高级解决方案工程师

Leon Sorokin，高级软件工程师

Yas Ekinci，高级软件工程师

## 他们的黑客松经历

**项目点子从哪来的？**

**Ward：** 我当时在给加密货币做一个最简版的算法交易与回测系统。我用 Loki 灌训练日志，用 Grafana 可视化加密市场信息，并把市场信息与回测事件、回测结果做关联。我发现 Grafana 上还没有一个好用的插件支持 OHLC 可视化。市场信息全是时序数据，而 Grafana 又是时序数据可视化领域领先的开源项目，所以我认为加上 OHLC 能让 Grafana 的潜力再上一个台阶——越过 IT 可观测性，走进金融市场可观测性。

Grafana v8 切换到了基于 [uPlot](https://github.com/leeoniya/uPlot) 的新时间序列面板，uPlot 是 Leon Sorokin 写的一个 JavaScript 可视化库，而他恰好也在 2020 年 10 月加入了 Grafana Labs。uPlot 本来就支持 OHLC。

> 💡 **译注**：为什么这篇访谈值得留意「OHLC 面板」这件小事？因为 Grafana 的插件/面板生态长期有个隐性偏差：通用时序面板（time series）假设数据是「一条线随时间走」，而金融数据的一点是「四元组」——open、high、low、close，一根蜡烛就压缩了整段时间的四个价格。用普通 time series 面板硬画，只能拆成四条线，既占空间也读不出一根 K 线的形态。uPlot 早在底层支持这种绘制原语，缺的是面板层把「字段 → 可视方面」接上，所以 Leon 说的「从 hack 到真正实现」不是谦虚，而是这次改造的关键：面板必须声明「哪个字段充当 open/high/low/close」，而不是在代码里硬编码列名。

黑客松消息一公布，我觉得这是个好机会，可以用一种有说服力的方式展示 Grafana 在金融市场可视化与分析上的巨大潜力。

我写了一小段点子说明，在组队期发到了 #hackathon Slack 频道，又私信了几个人，非常幸运的是 Leon、Willie 和 Yas 都疯到愿意加入。

**你以前参加过黑客松吗？**

**Ward：** 只参加过一次，而那次恰好成了我职业生涯的一个重要转折点，当时我还是个专做微软技术栈的开发者。2004 到 2007 年间，我和别人一起为 [ASP.net](http://ASP.net) 做了一个快速应用开发（RAD）环境的原型。同期荷兰有一场 RAD 比赛，多支队伍要在最短时间内开发出一个目标 CRUD 类型应用。长话短说，我们被一支用当时还很新的 Ruby 框架 Ruby on Rails 的队伍打得落花流水。比赛结束后不久，我买了台 Mac，学了 RoR，然后把 .NET 的工作换成了一份阿姆斯特丹市中心的 Ruby on Rails 工作。

**Leon：** 没有。

**Willie：** 我以前帮客户办过黑客松，但没作为员工参加过。

**Yas：** 参加过，不过大多是 1–2 天的那种。一般用来试可视化，比如搞了一大堆 3D WebGL。

**这个队是怎么凑起来的？**

**Leon：** Torkel［Ödegaard］给我发消息说，Ward 的团队可能对金融用例的可视化感兴趣。

**Willie：** Ward 问我愿不愿意入队，因为我以前玩过加密货币，而且我已经在用 Grafana 追自己的币了。

**Yas：** 我那时还没队，正在找一个有意思的、能拿时序数据做机器学习的项目。联系上 Ward 之后，剩下的就是历史了。

**你们以前合作过或者见过面吗？**

**Willie：** 我和 Ward 在同一个团队（解决方案工程），经常为潜在客户和现有客户一起协作。

**Yas：** 没有。这也正是我加入这支队伍的原因之一。

**说说分工吧。有人带来了什么出人意料的技能或专长吗？**

**Ward：** 我喜欢给 Grafana Labs 的项目做讲解视频，尤其是 Grafana Loki。（顺便打个广告，[去 Grafana Labs 的 YouTube 频道看看](https://www.youtube.com/watch?v=zIdEVNA6YTI&list=PLDGkOdUX1UjqEzcxQrbROMy8DN7MZv_h4)。）所以路演这块，我们显然做了一支漂亮的演示视频，把那五分钟的路演时间榨到最大。

**Leon：** 我拼出了一个 OHLC/蜡烛图的新 Grafana 面板。

**Willie：** 我用软件把 Twitter 和 r/wsb 的数据实时流进 Loki。

**Yas：** 我帮忙用 Grafana Machine Learning 做预测，还试了一种做异常检测的新方法（matrix profile）。

**这一周有什么特别难忘的瞬间吗？**

**Yas：** 项目里我们想要的一个东西，跟 [2014 年一个三位数编号的 Grafana issue](https://github.com/grafana/grafana/issues/437) 有关，Torkel/Leon 参与进来把它推过了终点线（实际上现在已经在 8.1 里[发布](https://github.com/grafana/grafana/pull/35910)了）。

**这个项目接下来做什么？**

**Ward：** 把它做成一个公开可访问的 showcase。和金融市场数据供应商合作，做出能对接他们 API 的 Grafana 数据源插件（并支持新的 Grafana OHLC 面板）。建一个公开的 GitHub 仓库，让任何人都能跑起来、改起来。这是一个很好的参考实现。

**Leon：** 我们在用新的 Geomap 面板和即将推出的 X/Y 面板，反复打磨「如何把用户选择的字段映射到可视化的预定义方面」。这将让我们把原型 OHLC 面板从拼凑出来的实现，变成真正使用新的「字段到可视映射」架构的实现。目标是给 Grafana 8.3 一个像样的 beta 版 OHLC 面板。

**Willie：** 简化 Twitter 和 r/wsb 数据的摄入方式，好把整套东西打进一个 Docker 容器，方便大家直接用。

**Yas：** 把 matrix profile 那部分也加进 Docker 包。而且它大概也会在 Grafana ML 产品里派上用场。

**关于这个项目，你收到的最好的反应是什么？**

**Leon：**「什么时候能发？」

**Willie：** 我们第一次演示的时候，[CEO Raj Dutt] 眼睛都瞪大了，但还在努力保持镇定。

**这次黑客松最棒的部分是什么？**

**Ward：** 看着所有队伍在让人手心冒汗的路演轮次里全力以赴。每天能和这么多有才华的人一起工作，真的让我很自豪。还有就是看到我们的路演在 Grafana Labs 内部引起的共鸣。

**Leon：** 看到其他队伍在做的那些很酷的东西。

**Willie：** 其他一些队伍做的事太有创造力了，解决的是我根本不知道存在的问题。

**Yas：** 点子真的很酷，这么短时间里做出来这么多东西。还有认识了世界各地的 Grafanista。

**这次黑客松你最大的收获是什么？**

**Ward：** 信任团队。看到每个人都把自己那份做到位、而且正好对上自己的专长，这感觉太好了。一开始我还不确定这一切能不能在正确的时间点拼到一起。结果证明，和一群才华横溢、动力十足的人一起干，再加上地平线上有一个明确的靶子，这个团队过程根本不用多想。

**Leon：** Ward 特别会路演！[Billy Mays](https://en.wikipedia.org/wiki/Billy_Mays) 会为他骄傲的。

**Willie：** 有一个扎实的东西当核心理念，同时让每个人用自己的技能在它周围做创新。

**Yas：** +1，Ward 是路演大师。 :) 还有就是，只要给人们空间和时间，他们会想出多有创造力的解法。

*Grafana Labs 正在招人！我们是一支完全远程的团队，分布在六大洲 40 多个国家。* *[点这里看我们的职位空缺](https://grafana.com/about/careers/?pg=grafana-labs-hackathon-2021-meet-team-stonks-n-crypto&plcmt=in-text)**。*

---

## 总结

- **增量价值来自「补上缺的那块」**：Grafana v8 已经换到基于 uPlot 的时间序列面板，而 uPlot 本身支持 OHLC，缺的只是一个正经的面板插件。这类机会的特征是底座能力已经就位，只差最后一层封装。
- **复用平台底座，一周就能出可演示的东西**：Loki 接实时流、Cortex 扛时序存储、Grafana 出图，黑客松团队不需要从零搭基础设施，把时间全花在差异化部分（面板、数据管道、ML）上。
- **「业务域外扩」是个可验证的产品信号**：把 Grafana 从 IT 可观测性推到金融市场可观测性，靠的不是 PPT，而是当场跑起来的 K 线看板加上「什么时候能发」这句反馈。
- **顺手清历史债成本最低的时机，就是做新功能的时候**：他们为了实现目标效果推动了 2014 年的老 issue（#437），改动在 8.1 落地。做功能时遇到的阻碍，往往就是最有说服力的修 bug 理由。
- **原型的下一步是「架构收口」**：从拼凑实现迁到「字段到可视映射」的新架构，才能进 beta 并长期维护——这也是判断一个黑客松项目是否值得继续投入的实际标准。
