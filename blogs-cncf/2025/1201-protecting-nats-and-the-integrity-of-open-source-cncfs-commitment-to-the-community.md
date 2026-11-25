# 保护 NATS 与开源的完整性：CNCF 对社区的承诺

> 原文标题：Protecting NATS and the integrity of open source: CNCF’s commitment to the community
> 原文链接：https://www.cncf.io/blog/2025/05/01/protecting-nats-and-the-integrity-of-open-source-cncfs-commitment-to-the-community/
> 发布日期：2025-05-01

---

## 核心要点

- Synadia 通知 CNCF 要把 NATS 项目「撤出」基金会，并对 NATS.io server 改用 BUSL——一个限制用户自由、并非开源的许可证。
- 争议核心不是分叉，而是**资产归属**：Synadia 要求保留独占治理权与商标、要回 nats.io 域名与 nats-io GitHub 组织的管理权，并以律师函给出「两周内移交」的期限。
- CNCF 章程第 11a 条要求所有捐入项目的商标与 logo 所有权转移给 Linux Foundation；Synadia 早在 2018 年捐入时已书面承诺转让，但因与 MLB 的商标争议延迟，此后一直未履行。
- CNCF 为 NATS 投入七年：两次第三方安全审计（超过 9 万美元）、商标法律工作、向 Synadia 报销 1 万美元注册费用，以及 KubeCon 演讲位、展位与营销资源。
- CNCF 的反制措施包括发起 TOC 健康检查（issue #1632）、公开征集维护者、向 USPTO 申请撤销 Synadia 的冲突商标注册，并继续拒绝移交域名与仓库。
- **2025 年 5 月 1 日更新**：CNCF 与 Synadia 已达成协议，NATS 继续留在 CNCF，Synadia 继续参与并支持项目。

## 导读

这是一起关于「开源项目到底归谁」的公开争议。一家公司把自己发起的项目捐给基金会七年之后，试图以商标持有人的身份把项目、域名、仓库和品牌一并收回，并改用非开源许可证。CNCF 在这篇文章里逐条列出时间线、章程条款与资金投入，说明为什么它认为这是对社区资产的单方面夺取，而不是一次正常的分叉。读它有三个用处：理解基金会治理条款为什么值得在捐入时就抠清楚、看清 BUSL 这类「延迟开源」许可证的实际效果，以及明白商标注册人与商标实际权利人分离时会留下多大的风险窗口。文末附有 5 月 1 日的更新——双方已达成协议，NATS 留在 CNCF。

---

当一家公司把项目贡献给云原生计算基金会（CNCF）时，它分享的不只是代码——它是在向开源社区作出承诺，承诺维护开放协作、社区共同所有权与中立治理。CNCF 的存在就是为了保护这些价值与原则：确保没有任何单一实体能够支配、更换许可证，或把已经交给社区的东西再夺回去。这种有原则的托管带来信任、多样化的贡献与长期的可持续性。

这些承诺与原则正受到威胁。Synadia 是 [NATS](https://nats.io/) 项目最初的捐赠方，它已通知 CNCF，打算把 NATS 项目从基金会「撤出」，并对 NATS.io server「采用 Business Source License（BUSL）」——这是一个**非开源许可证**，会限制用户自由，并损害多年的开放开发成果。

> 💡 **译注**：BUSL（Business Source License）常被宣传为「最终会开源」的许可证，但它的机制是：在「变更日期」之前，代码只能用于非生产用途，且不得提供与该软件构成竞争的托管服务；到变更日期后才转为指定的 Change License（此处为 Apache License）。所以关键不是「四年后会不会开源」，而是**这四年里下游能不能用**——对依赖 NATS 做消息总线的生产系统来说，这个差别等于「能不能继续升级」。

说清楚一点：这不是一次寻常的许可证变更或分叉。这是在把一个成熟的、社区驱动的开源项目「收回去」，并在开放治理与 CNCF 托管之下发展了多年之后，把它转成一个专有产品。

Linux Foundation 与 CNCF [此前就曾保护过开源项目的许可证完整性](https://www.linuxfoundation.org/blog/how-open-source-foundations-protect-the-licensing-integrity-of-open-source-projects)。公司出于业务需要去分叉项目、走另一条路线，本来有正当的做法。例如 [Grafana 这家厂商把 CNCF 的 Cortex 项目分叉为 Mimir](https://grafana.com/blog/2022/03/30/qa-with-our-ceo-about-grafana-mimir/)，而原来的 Cortex 项目继续由社区在 CNCF 内维护。Synadia 这次的做法明显不同：它不是以新名字创建 NATS 的分叉，而是想单方面夺取这个项目由社区共同拥有的资产。

## Synadia 近期的动作

与 Synadia 关联的维护者似乎举行了一次非公开投票，决定「退出 CNCF」（见[会议纪要](https://github.com/cncf/foundation/blob/main/documents/nats/NATS.io%20Maintainer%20Minutes%20-%20March%202025.pdf)与[退出提案](https://github.com/cncf/foundation/blob/main/documents/nats/Proposal%20to%20exit%20NATS%20from%20CNCF.pdf)），整个过程既没有透明度，也没有明确的过渡计划，更没有让帮助塑造了 NATS 的广大贡献者社区参与。

这份退出提案明确表示，Synadia 希望「保留对该项目及其未来方向的**完整且排他的治理权**」，进一步声称 Synadia「将继续作为 NATS.io 商标与知识产权的**唯一所有者**」，并「要求归还 NATS.io 域名注册，以及对 GitHub 组织的唯一管理控制权」。

事态进一步升级：Synadia 的法律顾问[以书面形式要求](https://github.com/cncf/foundation/blob/main/documents/nats/Cease%20and%20Demand%20Letter%20from%20Synadia%20Counsel.pdf) CNCF 在**两周之内**交出「**nats.io 域名**与 **nats-io GitHub 仓库**的完整控制权」。考虑到该提案当时尚未提交给 CNCF 技术监督委员会（TOC），也未与更广泛的社区共享，这个时间表格外激进。这些要求是在以下事实之下提出的：

- Synadia 在最初捐赠时已**书面承诺**把 NATS 商标转让给 CNCF；
- CNCF 为 NATS 项目提供了**大量财务、营销、法律与技术上的支持**，持续七年多；
- NATS 品牌已经与 CNCF 及其厂商中立治理的承诺紧密相连；
- NATS 域名与 GitHub 仓库是作为社区基础设施存在的资产，自项目 2018 年被接纳以来一直由 CNCF 管理。

这封要求函还[质疑 CNCF 项目与商标政策的可执行性](https://github.com/cncf/foundation/blob/main/documents/nats/Cease%20and%20Demand%20Letter%20from%20Synadia%20Counsel.pdf)——而这些政策是所有 CNCF 成员公司（包括 Synadia）在签署的成员协议中已经同意的。Synadia 声称 CNCF 的治理文件「过于含糊」，不适用于 NATS 项目——尽管 [CNCF 章程](https://github.com/cncf/foundation/blob/main/charter.md#11-ip-policy)中明确写道：「任何被加入 CNCF 的项目，都必须将其商标与 logo 资产的所有权转移给 Linux Foundation。」

[退出提案](https://github.com/cncf/foundation/blob/main/documents/nats/Proposal%20to%20exit%20NATS%20from%20CNCF.pdf)还列出了 Synadia 的重新许可计划：「离开 CNCF 后，Synadia 将对 NATS.io server 采用 [BUSL]。」Synadia 表示「这一许可证变更并不意味着我们放弃对开源社区的承诺」，并称其「计划在 [BUSL] 中指定 Apache License 作为『Change License』」。

需要理解的是：在 BUSL 之下，无论指定了哪个「change license」，代码都会受到显著的商业限制，并且在相当长的延迟之后才会以开源形式授权——这个延迟最长可达 4 年。

CNCF 已经提出了多条路径，让 Synadia 既能追求自己的目标，又能尊重开源原则与社区治理。Synadia 完全可以停止向现有 NATS 项目做贡献；它也可以自由地分叉 NATS，并以新名字构建一个专有产品。它**不能**做的，是单方面把一个社区项目及其基础设施、资产与品牌收回去。

遗憾的是，Synadia 拒绝与我们合作寻找一个尊重开源原则与 CNCF 社区治理流程的合适方案。

简而言之：Synadia 正试图把一个成功的开源项目转成封闭的商业产品——并把 NATS 社区的名字、信任与基础设施一起带走。试想一下，如果 Google 在 Kubernetes 已经作为中立的开源、社区驱动项目发展了这么多年之后，试图把它收回去，会是什么情形。

## CNCF 的知识产权与商标

开源基金会存在的部分意义，就是保护生态免受单方面许可证变更与其他厂商驱动的「抽地毯」（rug-pull）行为。这也是 CNCF 依据其章程（[第 11a 节](https://github.com/cncf/foundation/blob/main/charter.md#11-ip-policy)）要求所有被贡献的项目把商标与 logo 所有权转移给 Linux Foundation 的原因。这确保了没有哪家厂商日后能借商标权主张对项目的控制。

Synadia 的 CEO 作为 CNCF 管理委员会最初的成员之一，从一开始就知晓这项政策。

2018 年 NATS 被捐入时，Synadia 已经就 NATS 的名称与 logo 提交了商标注册申请。Synadia 的 CEO 明确地、以书面形式承诺：在项目被 CNCF 接纳后转让这些商标。然而，与 Major League Baseball（MLB）就「NATS」这个名字（与 Washington Nationals 有关）的商标争议，使转让被推迟。

为解决这个问题，CNCF 出资聘请法律顾问，在整个 2018–2019 年期间与 Synadia 的商标律师协作。当拟议的和解条款有可能限制社区使用时，CNCF 拒绝了这些条款。随后 CNCF 向 Synadia 提出两条明确的路径：

1. 给开源项目改名，把「NATS」保留为 Synadia 的商业品牌。
2. 与 MLB 解决争议，并在和解后将商标转让给 CNCF。

Synadia 选择了后者。争议解决后，Synadia 请求并获得了 CNCF 支付的 10,000 美元，用于报销 Synadia 的 NATS 商标注册法律费用。虽然 Linux Foundation 最初寄出的是用于商标费用的支票，但应 Synadia 的要求，该支票被作废，改为通过 ACH 转账支付。下图所示即 Synadia 收到的该笔 ACH 付款。

然而，即使在问题已经澄清、款项已经支付之后，Synadia 仍未完成承诺的商标注册转让。

时至今日，尽管有着多年的承诺、财务支持与 CNCF 的积极托管，尽管还有数百家其他组织与个人的重要贡献，Synadia 仍拒绝兑现它的承诺。

Synadia 不仅违背了自己的承诺；它现在还把这份被违背的承诺当作武器，对准了帮助 NATS 取得成功的社区与基金会——声称其作为 NATS 商标注册当前登记持有人的身份，使它有权单方面接管已经由社区拥有七年的项目基础设施与资产。

下图把这场争议的关键节点按时间串起来：

{{< figure src="/images/posts/cncf/1201-protecting-nats-and-the-integrity-of-open-source-cncfs-commitment-to-the-community/01-timeline.svg"
    caption="从 2018 年捐入时的商标转让承诺，到 2025 年 4 月的律师函，再到 5 月 1 日双方达成协议——争议的本质始终是「商标登记人」与「商标实际权利人」的错位。" >}}

## CNCF 对 NATS 的支持

自 NATS 于 2018 年加入 CNCF 以来，基金会提供了大量支持——财务、技术、法律与组织层面——帮助项目成长、成熟，并成为云原生生态中可信赖的一部分。这些支持包括：

- 资助两次第三方安全审计（超过 90,000 美元）
- 支持法律与商标工作
- KubeCon + CloudNativeCon 的演讲位、keynote、展位与营销露出
- 持续的导师计划与贡献者成长项目

得益于这些支持——以及社区的投入——NATS 得以蓬勃发展。下载量、贡献者数量，以及与 CNCF 及第三方项目（如 Helm、Kubernetes、Prometheus、ClickHouse、JetStream 等）的集成都显著增长。尽管 Synadia 确实是一位重要贡献者，但另有 700 多家组织也为该项目做出过贡献。

*图片：CNCF 托管七年间的贡献情况*

NATS 今天的成功与声誉并不只来自一家公司的努力——它是多年社区协作、CNCF 托管与对开放治理的承诺共同的结果。而这正是我们要捍卫的东西。

## CNCF 为保护 NATS 采取的回应与行动

只要社区仍有兴趣，CNCF 将继续以 Apache-2.0 许可证托管并支持 NATS。我们致力于确保 NATS 继续被开放治理、可自由获取，并免于单方面接管。

基于此，CNCF 与 Linux Foundation 针对 Synadia 的法律要求采取以下行动：

- 发起 [CNCF TOC 健康检查 issue](https://github.com/cncf/toc/issues/1632)，评估项目健康状况
- 公开征集支持与更多维护者
- 请求 USPTO 撤销 Synadia 的冲突商标注册（见我们针对 [NATS logo](https://github.com/cncf/foundation/blob/main/documents/nats/Petition%20for%20cancellation%20NATS%20stylized%20Reg%20No%206216924%20final.pdf) 与 [NATS.IO](https://github.com/cncf/foundation/blob/main/documents/nats/Petition%20for%20cancellation%20NATS%20IO%20Reg%20No%206216925%20final.pdf) 的撤销申请）
- 继续拒绝 Synadia 关于移交 NATS 基础设施与资产的要求

我们将继续向 CNCF 社区与生态通报我们保护项目开源许可证与中立治理的工作进展。我们分享这些信息，是为了按照 CNCF 的标准治理流程，在技术监督委员会（TOC）与更广泛社区中公开推动持续讨论。

你可以在 CNCF TOC 仓库中关注或评论[关于 NATS 未来的讨论](https://github.com/cncf/toc/issues/1632)。如果你是 NATS 的用户、贡献者或利益相关方，我们邀请你帮助我们保护这个重要项目的未来。请考虑成为 NATS 维护者，或加大对项目的贡献。

---

## 总结

- **争点不是分叉自由，而是资产归属**：想分叉、想做专有产品都可以，但商标、域名与 GitHub 组织属于捐入时一并转让的社区资产，不能靠「我是登记持有人」单方面收回。
- **承诺的证据链决定了主动权**：书面转让承诺、成员协议、章程第 11a 条，加上 CNCF 支付的律师费与 1 万美元报销，构成了这篇文章最有力的部分——治理争议最终打的是文件。
- **BUSL 的「延迟开源」要看清**：即便指定 Apache-2.0 为 Change License，四年窗口期内代码仍受商业限制，对依赖项目做生产部署的团队等于「冻结升级」。
- **基金会的反制工具箱**：TOC 健康检查、公开征集维护者、USPTO 撤销程序、拒绝移交基础设施，都是流程内的手段，不是公关喊话。
- **结局**：5 月 1 日的更新显示双方已达成协议，NATS 留在 CNCF——但商标转让这个根问题是否彻底解决，文中并未交代。
- **给下游的启示**：评估一个开源依赖时，除了看许可证，还要看商标与域名由谁持有、发起公司的商业产品是否与社区版竞争。
