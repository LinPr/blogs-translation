# 认识我们的 Golden Grot Awards 大奖得主！

> 原文标题：Meet our Golden Grot Awards grand prize winners!
> 原文链接：https://grafana.com/blog/meet-our-golden-grot-awards-grand-prize-winners/
> 发布日期：2023-06-16

---


## 核心要点

- Grafana 这个月就满 10 岁了，我们用 GrafanaCON 2023、Grafana 10 的发布以及我们有史以来第一届 Golden Grot Awards来庆祝！
- Nicky 今年 25 岁，住在荷兰，正在鹿特丹伊拉斯姆斯经济学院攻读定量金融硕士学位
- Raymond 住在南非约翰内斯堡，在 IT 领域工作约 25 年
- 「通过提供实时洞察与指标，我们减少了日常巡检、日常报表等工作的人力投入，」他说
- Raymond 的仪表盘提供系统健康的高层概览，但各个小部件会链接到许多包含更多技术数据的详细仪表盘

## 导读

Grafana 这个月就满 10 岁了，我们用 [GrafanaCON 2023](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)、[Grafana 10 的发布](https://grafana.com/about/events/grafanacon/2023/session/grafana-10-deep-dive/?pg=blog&plcmt=body-txt)以及我们有史以来第一届 [Golden Grot Awards](https://grafana.com/about/events/grafanacon/2023/golden-grot-awards/?pg=blog&plcmt=body-txt)来庆祝！Golden Grot Awards 是一种方式，用来突出社区在过去十年中创造的出色 Grafana 仪表盘。投稿先由 Grafana Labs 的专家组筛选，然后交由社区投票。（全文分 2 个小节展开。）

---

本周早些时候的 GrafanaCON 主题演讲中揭晓了大奖得主。他们是……

### **个人仪表盘类别：** Nicky Sonnemans

Nicky 今年 25 岁，住在荷兰，正在鹿特丹伊拉斯姆斯经济学院攻读定量金融硕士学位。他用 Grafana 大约三年半了。谈到他获奖的仪表盘，他说：「我的主要动机是展示 Grafana 可以当作商业智能工具使用，而不只是用于技术监控与服务器监控。」

### **专业仪表盘类别：** Raymond Sowden

Raymond 住在南非约翰内斯堡，在 IT 领域工作约 25 年。他是 RadixTrie PTY LTD 的 CNC 团队负责人，专精 Oracle 的 JD Edwards EnterpriseOne ERP（JDE）。他创建这个获奖 Grafana 仪表盘，是为了解决工作中的一个重大可观测性问题：「当时没有一块统一的玻璃面板（single pane of glass）来监控 JDE，所以我们的仪表盘提供了对 JDE 整体健康状况与性能的无与伦比的洞察。」

继续读下去，了解更多关于他们以及他们的仪表盘为何如此特别的内容。

> 💡 **译注**：文中反复出现的 **single pane of glass**（常译「单一玻璃面板」或「一块屏幕看全部」）是可观测性与运维领域的惯用语，指把分散在多个系统里的信息汇聚到**同一个界面**，从而不必在多个工具之间来回切换。它和「仪表盘」不是同义词：仪表盘是呈现形式，single pane of glass 强调的是**整合与替代**——把原本需要开五个系统才能回答的问题，收拢到一处回答。Raymond 说的「没有 single pane of glass 来监控 JDE」，本质上是说监控信息散落在 JDE Server Manager、操作系统、WebLogic、Oracle Enterprise Manager 等多个入口，缺乏统一视图。

下图示意 Raymond 的仪表盘如何把多个异构数据入口收拢成一块面板：

```
   分散的原始入口（改造前）              统一面板（改造后）
 ┌────────────────────┐
 │ JDE Server Manager │──┐
 ├────────────────────┤  │
 │ 操作系统（脚本）   │──┤      ┌──────────────────────────┐
 ├────────────────────┤  ├─────▶│  Grafana 仪表盘          │
 │ WebLogic           │──┤      │  · 各组件红/绿健康状态   │
 ├────────────────────┤  │      │  · 用户体验/性能/可用性  │
 │ Oracle Enterprise  │──┤      │  · Zendesk / Opsgenie    │
 │ Manager            │──┤      │  · 天气                  │
 ├────────────────────┤  │      └──────────┬───────────────┘
 │ Zendesk / Opsgenie │──┘                 │ 下钻
 └────────────────────┘                     ▼
                                  ┌──────────────────────┐
                                  │ 多张细分技术仪表盘   │
                                  └──────────────────────┘
```

关键在于「先红绿、再细节」：面板顶部先给出每个组件的总体健康状态，需要时再逐层下钻到技术细节。

## 认识 Nicky

Nicky 的仪表盘[监控欧洲能源基础设施的当前状态](https://grafana.sonnem.nl/d/uCV3CiPVz/european-energy-infastructure-golden-grot?orgId=2)，具体包括天然气储气、欧洲境内天然气的物理流向、发电量以及能源价格的当前与历史信息。

他创建这个仪表盘的灵感，是想把能源数据集中可视化到一个地方，这样就能轻松实时发现任何异常并收到必要的告警。他的技术栈包括自托管的 Airflow 与 Grafana 实例，运行着众多围绕大宗商品、能源、天气与船舶等主题的数据抓取器。

### 评委怎么说

「Nicky 真正抓住了这场比赛的精神：把复杂的数据集转化为美丽的可视化，并且真正产生现实世界的影响。」**—— Jake Swiss，高级产品营销经理**

「欧洲很多人目前都在关注清洁能源与传统能源发电，以及能源基础设施。看到一个色彩丰富的 Grafana 仪表盘，能有效地呈现来自开放数据的大量能源基础设施数据，非常棒。Nicky 创造性地运用了 Grafana 最新的 geomap 与 histogram 面板，做出了视觉上惊艳且信息丰富的展示。尽管信息量很大，仪表盘依然不杂乱、易于理解。」**—— Ward Bekker，高级首席解决方案工程师**

「我反复回去看这张仪表盘，了解我的国家以及整个欧洲的能源基础设施。它极好地运用了 Grafana 的各种特性，比如模板变量、转换、行（rows）以及多种可视化，让数据变得超级易懂、赏心悦目。而且，我通过它学到了很多关于欧洲各国如何发电的知识。」**—— Ivana Huckova，可观测性日志团队软件工程师**

### 仪表盘细节

**搭建方式：** 数据抓取器由 Airflow 编排，每 15 到 30 分钟取一次数据。数据存入 PostgreSQL 数据库，Grafana 实例托管在一台 4 vCPU / 16GB RAM 的服务器上，通过 NGINX 对外暴露。

**解决的问题：** 「关于欧洲能源基础设施，尤其是天然气市场一侧，透明度其实并不高，」Nicky 说，他希望用这张仪表盘支撑自己的硕士论文。他补充道，在有数据的地方，呈现方式也不友好。「这就是我试图用 Grafana 解决的问题。在这张仪表盘上，你可以看到一张漂亮的地图，看清天然气从哪来、流向哪里。」

**强大的回报：** 「在天然气市场上，我注意到一些有趣的模式，比如某个国家在缓慢降低天然气产量，同时又在从储气库额外抽取天然气。看到这种情况，我就会买入一些与天然气市场相关的资产，赚一点钱。这种事不常发生。」

**仪表盘设计头号建议：** 「认真学好 SQL。如果你把它和 Grafana 结合起来，就真的能为你的每个问题找到答案。而且，如果你配置得当，组织里每个人都能访问它，这比只放在你本地桌面上要好太多了。」

**个人兴趣：** 「我的热情在于数据、大宗商品、可视化与定量建模的交汇处，」Nicky 说。他在能源与大宗商品公司 Vitol 兼职做炼厂分析师，经常使用 Grafana。「业余时间，我也喜欢收集数据，然后用 Grafana 可视化。数据大量围绕大宗商品市场，但也有天气、住房数据、机票价格、海上交通以及公司数据。」

想了解更多 Nicky 的工作，请看他的[完整仪表盘集合](http://grafana.sonnem.nl/)，或在 [GitHub](http://github.com/nhcb) 上找到他，看看他还在做什么。

## 认识 Raymond

Raymond 的仪表盘提供系统健康的高层概览，但各个小部件会链接到许多包含更多技术数据的详细仪表盘。「取决于你想多深入，你可以下钻到多种技术与多张仪表盘，」他说。这张仪表盘被公司的 JDE 技术人员、客户方的技术人员，乃至高管层使用。「通过提供实时洞察与指标，我们减少了日常巡检、日常报表等工作的人力投入，」他说。

这张仪表盘还让用户获得了对自身系统的洞察力——他们能查看的指标包括与用户体验、性能、可用性以及阈值相关的指标。「这让我们能在趋势与问题演变成事件之前就捕获它们，」他说。他补充道，只需扫一眼，「我们就能看出瓶颈或问题在哪里，而无需去翻查 JDE Server Manager、操作系统、WebLogic 或 Oracle Enterprise Manager。」

### 评委怎么说

「这个类别里有太多出色的参赛作品，所以让 Raymond 的仪表盘脱颖而出的是他系统概览可视化的完整性。信息如此之多，而设计让每个区块都易于消化，最终形成了一张真正有效、漂亮的系统鸟瞰图。」**—— Jake Swiss**

「这极好地展示了 Grafana 如何成为企业级的综合性 single pane of glass 方案。它整合了来自各种来源的数据，并以如此细致的程度呈现，以至于成为运维团队的首选仪表盘。我喜欢 Raymond 的仪表盘在展示更多运维指标与细节之前，先用一个面板指示每个系统组件的整体红/绿健康状态。除了基础设施与应用数据，这张仪表盘还提供 Zendesk 与 Opsgenie 的信息，甚至还有当前天气。」**—— Ward Bekker**

### 仪表盘细节

**搭建方式：** 这张 Grafana 仪表盘是专门为 JD Edwards 构建的，但 JD Edwards 运行在 Oracle 与 Web 应用服务器之上。Raymond 用 Docker 上的 [Grafana OSS](https://grafana.com/oss/grafana/?pg=meet-our-golden-grot-awards-grand-prize-winners&plcmt=in-text) 构建了仪表盘，并依赖监控软件——包括在操作系统、Oracle 数据库、WebLogic 以及应用自身（通过提供的 REST API）上原生运行的专有脚本。「我们也为 SQL Server 铺开了仪表盘，所以使用它的不只是我的 JD Edwards 团队，」Raymond 说。「而是整个 RadixTrie 公司。」

**神奇的顿悟时刻：** 「我们的顿悟时刻，是能在 Grafana 仪表盘里实时看到后端与前端正在发生什么。那时我们知道自己做出了一些特别的东西。」

**仪表盘设计头号建议：** 「屏幕空间就那么一点，所以你确实需要挑拣想展示什么，」他说。诀窍是挑出最重要的指标来可视化，然后放在黄金位置。「作为习惯西方语言的人，我们是从左往右读的，所以左上角就是你最重要的屏幕位置，」他解释道。「把你最重要的指标放在那里。」

**团队精神：** Raymond 利用了 Grafana 的一大优势——它是开源产品。「我能做成的大部分事情都要感谢社区，别人在我之前已经踩过这些坑，」他说。「如果没有那样一个都经历过同样挑战的社区，我就会一直在工单系统里提单、在 GitHub 上开 issue 了。」

**极客渊源：** 「我记得打开我爸的 IBM 工作电脑，拨动开关进入图形模式，这样我就能玩 Formula 1 Grand Prix，我很小就上瘾了。」

**获奖心态：** 「被 Grafana 和评委认可，让我非常谦卑。」

*错过了 GrafanaCON 2023？别担心！你仍然可以[按需](https://grafana.com/about/events/grafanacon/2023/?pg=blog&plcmt=body-txt)观看全部议程，包括主题演讲中的颁奖环节。*

---

## 总结

**关键结论**

- Grafana 这个月就满 10 岁了，我们用 GrafanaCON 2023、Grafana 10 的发布以及我们有史以来第一届 Golden Grot Awards来庆祝！
- Nicky 今年 25 岁，住在荷兰，正在鹿特丹伊拉斯姆斯经济学院攻读定量金融硕士学位
- Raymond 住在南非约翰内斯堡，在 IT 领域工作约 25 年

**行文脉络**

- 认识 Nicky
- 认识 Raymond

*（本段由正文结构与核心要点自动整理。）*
