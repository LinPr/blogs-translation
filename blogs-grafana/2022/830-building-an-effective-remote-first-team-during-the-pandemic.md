# 疫情期间如何带出一支高效的远程优先团队

> 原文标题：Building an effective remote-first team during the pandemic
> 原文链接：https://grafana.com/blog/building-an-effective-remote-first-team-during-the-pandemic/
> 发布日期：2022-01-08

---

## 核心要点

- 作者 2020 年 12 月加入 Grafana Labs 时工程组织约 150 人，一年后翻倍到 300 多人，他本人带的 Grafana Enterprise Operations 团队从 3 人扩到 10 人、分布在 5 个国家。
- 入职时主动选择「工程经理 + 工程师」双线并行：既参与 issue 里的具体工作建立技术可信度，也同步观察、倾听、规划团队方向。
- 新团队不是靠外部招聘直接起盘，而是从既有团队抽调两名成员做种子，理由是当时项目压力大、需要立刻能产出的人。
- 第一个新人到岗后，团队把 onboarding 当作头等大事：用现成的 onboarding plan 骨架、公司每月 virtual bootcamp、以及跨部门「buddy」机制，让新人在第一周就觉得自己是团队一员。
- 2021 年无法线下团聚，改为 3 天、每天 2.5 小时的线上 retreat，最终产出了团队共识的行事规则（ground rules）。
- 一年下来团队进入 Tuckman 模型的 performing 阶段，并用 Team Topologies 的框架自评：稳定、stream-aligned、跨职能。

## 导读

这不是一篇工具文，而是一名工程经理对「如何在疫情里从零带一支远程团队」的复盘。它给出的可操作细节比大多数管理文章都实在：新团队怎么起盘、第一个新人怎么接、线上 retreat 怎么排时间才不把人耗死。如果你正在带一个跨时区的团队，或者正准备接手一个刚拆分出来的新组，这篇里的取舍值得对照自己的处境读。

---

我是 Grafana Labs 的一名工程经理，在 Grafana Enterprise Operations 团队。我 2020 年 12 月加入 Grafana Labs，刚刚过完在公司的第一年。

过去 12 个多月里，我经历了职业生涯中最令人兴奋、最有收获的一段时光，充满了新的机会与学习。更重要的是，我很幸运地遇到并共事于 Grafana Labs 这些出色的人。

我刚加入时，工程组织大约 150 人。我们一直在积极招聘（[现在还在招](https://grafana.com/about/careers/?pg=blog&plcmt=in-text)），自那以后人数翻倍，超过 300 人。

在一家公司的高速增长期加入，自有它的挑战。回头看，我非常感谢从第一天起就得到的支持——尤其是在疫情期间从零搭建一支远程优先的新团队这件事上。

## 我当初为什么加入 Grafana Labs？

首先，我从 Grafana 的早期就在用[这个产品](https://grafana.com/oss/?pg=blog&plcmt=in-text)，要说为什么喜欢它，我不需要想太久。

更让我着迷的是 Grafana 背后的团队——他们做业务的方式，以及那套[格外打动我的文化](https://grafana.com/blog/2020/12/09/the-7-cultural-values-that-drive-grafana-labs/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text)。我关注 Grafana Labs 的历程已经有几年了。在 [GrafanaCONline 2020](https://grafana.com/about/events/grafanacon/2020/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text) 上，我参加了一场分享，Grafana Labs 的 CEO 兼联合创始人 Raj Dutt 和人才副总裁 Alice Farrell 聊了公司的[人与业务](https://grafana.com/go/grafanaconline/2020/the-business-of-grafana-labs-conference-closing/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text)。那场分享里展现出的透明度，正是我说服自己、去申请一个空缺岗位所需要的最后一块验证。

在与团队交流并完成[面试](https://grafana.com/about/careers/interviewing/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text)之后，我了解了前方的挑战与机会，没多久就决定加入 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text) 团队。

## 一开始是怎么起步的

在全球疫情期间开始一份新工作并不容易。而加入一家远程优先的公司，又给这件事添了别样的味道。

我的入职计划给了我大致的方向——如何适应新的工作环境、我的团队和我的职责；同时我也能按自己的需求与能力，去调整最初几周怎么过。

我给那些即将进入新团队的工程经理的建议是：先决定好，你到底是以「工程经理」的身份入职，还是以「工程师」的身份入职。两种情形各有取舍，很大程度上取决于当下的需求与机会。

以工程师身份入职，能让你很快积累技术知识与可信度，这有助于你更好地理解技术挑战，从第一天起就能支持团队。反过来，以工程经理身份入职，意味着把[管理职责](https://vtorosyan.github.io/engineering-manager-readme/)放在首位——例如思考并维护团队的长期愿景，设定并给出清晰的上下文让成员能成事，在公司需求与个人需求之间做连接，等等。

在 Grafana Labs，对我最有效的方式是同时扎进两种角色：我直接上手，通过给团队正在推进的 issue 做贡献来支持路线图；与此同时，我也有机会去见同事、倾听、观察、规划下一步。

我刚来时，有两个团队相互配合着做 Grafana Enterprise 产品：一个专注 Enterprise 插件开发，另一个做 Grafana Enterprise 的核心功能。

随着客户数量增长，以及我们想为所有客户交付最高价值的野心，我们决定重新审视现有的团队拓扑。为了让每个人的影响力最大化，我们的目标是每个团队大约 8 到 10 名工程师——于是我们意识到，是时候再开一个新团队了。

## 组建一个新团队

对这支新团队，我们考虑了几种方案：

- 只用新招的工程师起盘
- 把现有团队一拆为二
- 用现有团队成员做种子

这些方案各有优劣。考虑到当时的情况与后续的项目，我们决定用我自己加上 Grafana Enterprise 团队的两位成员——[Alexander Zobnin](https://twitter.com/alexanderzobnin) 和 [Emil Tullstedt](https://twitter.com/sakjur)——来做种子。

于是，Grafana Enterprise Operations 团队诞生了。我们的使命是为 [Grafana Enterprise](https://grafana.com/products/enterprise/grafana/?pg=blog&plcmt=in-text) 构建能力与功能，让企业客户能够以安全、可靠的方式更好地运维、治理和管理他们的 Grafana Enterprise 实例。

## 把团队扩起来

一起工作了几个月之后，我们三个很幸运地迎来了第一位新同事。我们自己也是一支新团队，很清楚必须保证这位新的 Grafanista 有一段顺利、愉快的过渡，所以我们相应地把 onboarding 体验放在了优先级最高的位置。

Grafana Labs 的工程总监 David Kaltschmidt 在他的[博客文章](https://grafana.com/blog/2021/02/19/what-ive-learned-managing-engineers-and-my-own-work-life-balance-during-the-pandemic/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text)里讲过通用的 onboarding 实践，你也能在那里找到一份[入职计划的骨架](https://docs.google.com/document/d/1XdKA6kwi-nfag5EXxkR6Pq5Pn4XYXp-Xd7hhL8R2YnY/edit)，我们团队采用的就是它。

在我入职第一天，我拿到了一份专门的入职计划，列清了我在上岗初期要成功所需的一切信息。从搭好工位到了解 Grafana Labs 的工程原则，我需要的东西都能自助获取。

除此之外，People Ops 团队每个月都会为所有新员工办一系列线上 bootcamp。我就是在那里有机会更深入地了解公司和文化，也认识了来自组织各处、世界各地的 Grafanistas——他们同样是新加入的。另外，Grafana Labs 还会给新员工配「buddy」（也就是公司其他部门的在职员工），任何问题都可以找他们。

多亏了这些有帮助的机制，我在第一周结束时就已经觉得自己是 Grafana 大家庭的一员了。

作为 Grafana Enterprise Operations 团队入职流程的一部分，我们还会专门花时间把最初几周的工作职责与目标讲透，并分别列出前 60 天和 90 天的高层目标。

我们的最终目标是帮新同事摸清各种运维任务的门道，同时从一开始就把团队内部的预期对齐。两个月后，我们给这位新入职的工程师做了一次 onboarding 问卷，收到了非常宝贵的反馈。这帮助我们显著改善了后来者的体验。

自团队去年成立以来，我们每两个月就扩充一次。现在我们已经是一支 10 人团队，分布在 5 个国家。我为取得的进展感到高兴！

## 办一场线上 retreat

在 Grafana Labs，我们尽量每年线下见一到两次。由于疫情持续，2021 年我们没能把 Grafana Enterprise Operations 团队聚到一起，于是改为组织了一次线上 retreat。

这场 retreat 的目的，是回顾团队一起经历的挑战、为每个人庆祝，并加深成员之间的关系。此外，我们也想坐下来，就「我们希望以什么方式作为一个团队运转」建立共识。

远程工作的挑战之一是盯着屏幕的时间太长，而一场线上 retreat 意味着要额外承诺更多的久坐与盯屏（而且这次摄像头全程开着）。为了平衡这一点，我们决定把 retreat 办成 3 天、每天 2.5 小时的形式。

整体上这场 retreat 是成功的，给了我们更深入了解彼此的机会。我们还顺带做出了几个重要决定，比如对齐并确认今后要遵循的行事规则（ground rules）。

> 💡 **译注**：这里「3 天、每天 2.5 小时」的排法值得单独说一下为什么。远程会议的疲劳并不与总时长线性相关，而与「连续盯屏时长」和「镜头前表演的压力」强相关。把 7.5 小时拆成三个 2.5 小时的短段，等于每天都留出恢复窗口，同时用「跨天」换取反思时间——第一天的共识可以在第二天被重新检视。反过来，如果压缩成一整天的线上马拉松，后半程的决策质量通常会很差，而 retreat 里最贵的产出恰恰是那些需要反复讨论才能达成的共识（比如 ground rules）。

## 往前看

去年我们在成长中经历了不少起伏。每来一位新成员，我们都会重走一遍 [Tuckman 的组建—震荡—规范—执行四阶段](https://en.wikipedia.org/wiki/Tuckman%27s_stages_of_group_development)，并持续做增量改进，着眼于把团队带大、建立信任、学会如何一起出成绩。

在我最喜欢的一本讲团队与组织建设的书 [Team Topologies](https://teamtopologies.com/book) 里，作者 Matthey Skelton 和 Manuel Pais 会把我们现在的团队描述为：稳定（长期存在）、stream-aligned（有持续的工作流）、跨职能（与业务目标对齐）。走到今天这条路并不笔直——我们还有一些挑战没跨过去——但我确信，我们成功地为一支高效、强壮的团队打下了地基。

今年，我们期待更好地理解客户与用户的需求，更多地与 [Grafana 社区](https://community.grafana.com/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text)协作，并据此调整自己，从而找到交付价值、产生影响的最优方式——而且是以一个团结的整体去做。

*想加入我们吗？Grafana Labs 还在持续招聘！去看看我们的* *[招聘页面](https://grafana.com/about/careers/?pg=building-an-effective-remote-first-team-during-the-pandemic&plcmt=in-text)* *，了解在招岗位。*

---

## 总结

- **新团队起盘方式要跟着项目节奏选**：作者列出的三种方案（全招新人 / 拆旧队 / 老人做种子）没有普适最优，当时客户压力大、要求立刻产出，所以选了「种子 + 逐步补人」。
- **入职身份是个真实的取舍**：以工程师身份入职换技术可信度，以经理身份入职换长期愿景与上下文建设；作者选了双线并行，代价是前期更累，但换来了对团队真实状态的第一手判断。
- **onboarding 是可以工程化的**：现成骨架 + 月度 bootcamp + 跨部门 buddy + 两个月后的问卷复盘，这套组合把「新人体验」从靠人带变成了可迭代的流程。
- **线上 retreat 要按屏幕成本设计**：3 天 × 2.5 小时的核心不是总时长，而是留出恢复与跨天反思的窗口，共识类产出才会真正落地。
- **扩团队的隐性成本是反复重走 Tuckman 四阶段**：每加一个人，团队都要重新震荡一次；把这一点当成常态预期，比指望「加人不影响节奏」更现实。
- **一句话概括**：远程优先团队的有效性，来自流程（onboarding、目标分层）与关系（buddy、retreat、ground rules）两条腿同时走，任何一条缺了都会在扩张时暴露。
