# KubeCon + CloudNativeCon 北美 2025 同场活动深度解析：Istio Day

> 原文标题：KubeCon + CloudNativeCon North America 2025 Co-located Event Deep Dive: Istio Day
> 原文链接：https://www.cncf.io/blog/2025/09/09/kubecon-cloudnativecon-north-america-2025-co-located-event-deep-dive-istio-day/
> 发布日期：2025-09-09

---

## 核心要点

- Istio Day 是每年举办两次的社区活动，2025 年北美场定于 **11 月 10 日** 在 **佐治亚州亚特兰大** 举行，与 KubeCon + CloudNativeCon 北美 2025 同场。
- 这将是第四届 Istio Day：第一届于 2023 年与 KubeCon 欧洲站在阿姆斯特丹同场举办，它取代了自 2019 年开始的 ServiceMeshCon——那时 Istio 还不是 CNCF 项目。
- 内容主轴有三条：生产环境运行 Istio 的实践经验、ambient 模式的最新进展、以及与维护者的直接交流。
- 议程结构为「主席开场 → 技术分享（案例、新特性、实践配方）→ 茶歇社交 → 收尾总结」，全天穿插专门的社交时段。
- 官方建议的「预习」是：先熟悉 Istio 基础、看日程挑场次、读近期博客与文档更新。
- 面向人群不设门槛，新手与资深用户都能拿到东西，但真正的收益来自主动提问和分享自己的经验。

## 导读

这是一篇活动招募与预告，作者是本届 Istio Day 的两位联合主席。虽然篇幅不长，但把三件对参会决策有用的事讲清楚了：这个活动从哪来（ServiceMeshCon 的接替者）、今年讲什么（生产实践 + ambient 模式）、以及怎样参会才不浪费门票。如果你在评估是否值得为它多留一天，或者想知道该提前补哪些背景知识，下面的信息可以直接拿来用。

---

*2025 年 11 月 10 日
佐治亚州亚特兰大*

[Istio Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/istio-day/) 是面向业界采用最广、功能最丰富的 service mesh 的半年一次社区活动。参会者能听到在生产环境运行 Istio 的经验教训、Istio ambient 模式开发的最新进展，也有机会见到并直接向 Istio 生态中的各位维护者请教。

这将是第四届 Istio Day。[第一届 Istio Day](https://istio.io/latest/blog/2023/istio-at-kubecon-eu/) 与 KubeCon 欧洲 2023 在阿姆斯特丹同场举办。这个同场活动取代了 ServiceMeshCon——后者首届举办于 2019 年，当时 Istio 还不是 CNCF 项目。

> 💡 **译注**：文中反复提到的 ambient 模式，是 Istio 在 sidecar 之外的另一条数据面路线。传统 sidecar 模式给每个 Pod 注入一个代理，好处是隔离彻底，代价是每 Pod 一份 CPU/内存开销、且注入会干扰 Pod 生命周期；ambient 模式把 L4 能力下沉到节点级的 ztunnel、把 L7 能力收进按需启用的 waypoint proxy，从而让「不需要 L7 策略的工作负载」几乎零开销。这正是为什么本届议程把 ambient 单独列为一条主线——它决定了网格的部署成本模型，而不只是多一个开关。

## 谁最适合参加这个活动？

从新手到资深从业者，所有人都能从中获益。无论你是刚开始接触 Istio，还是已有丰富经验，都能获得新的洞察、发现新兴趋势，并有机会与行业专家和同行直接交流。

## 今年有什么新的、不一样的地方？

今年我们精心挑选了一批能提供新鲜、多元视角的 Istio 议题。活动包含新的讲者、新兴技术与真实用例，反映最新的行业趋势，为参会者提供别处找不到的洞察。

## 这一天会是什么样？

活动以主席的欢迎致辞开场，随后是一系列技术分享，覆盖 Istio 的多个方面，包括案例研究、新特性与实用配方。全天设有专门的咖啡与社交休息时段，让参会者有机会与讲者和同行交流。活动以收尾致辞结束，总结关键要点。

## 需要提前做功课吗？

建议参会者先熟悉 Istio 的基础知识，并浏览日程挑出感兴趣的场次。读一读近期的博客或文档更新，也能为讨论提供有价值的背景。

## 找到你的社区！

Istio Day 不只是一场会议，它是一个促进协作与创新的社区聚会。我们鼓励参会者积极参与、提出问题、分享自己的经验，把这个机会用足。

我们很期待看到社区如何接纳 service mesh 技术，也期待从 KubeCon + CloudNativeCon 上多元的场次与讲者中学习。与同行交流、讨论云原生技术的未来，是我们非常期盼的事。

[别忘了注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=www&utm_medium=homepage&utm_campaign=10608228-KubeCon-NA-2025&utm_content=hero&ajs_aid=b4cbcea8-db3a-48a5-b9ca-81b8469a1e6a&__hstc=60185074.8e4b51df8090e8cfa91e680bb9f547c3.1753120388630.1757099605228.1757114301600.188&__hssc=60185074.4.1757114301600&__hsfp=1387625814) KubeCon + CloudNativeCon 北美 2025。

## 总结

- **这是 Istio 专属日的第四届。** 从 2023 年阿姆斯特丹起步，它接替了 2019 年开办的 ServiceMeshCon，本身就是「Istio 从独立项目变成 CNCF 生态核心」的一个侧写。
- **今年的技术焦点是 ambient 模式。** 如果你正在评估 sidecar 与 ambient 两种数据面形态的取舍，这场活动的更新比读文档更直接。
- **议程偏实践而非发布。** 案例研究、实用配方、生产经验教训占了主体，适合带着具体问题去，而不是去听路线图。
- **提前做功课的收益是双向的。** 熟悉基础能让你听懂分享，准备好问题能让你在茶歇和维护者聊到点子上——这正是同类活动最难被线上直播替代的部分。
- 一句话：如果你已经在生产里跑 Istio，或者正在为 2026 年的 service mesh 选型做准备，这一天值得单独留出来。
