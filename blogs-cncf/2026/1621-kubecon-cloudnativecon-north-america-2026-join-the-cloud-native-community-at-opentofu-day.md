# KubeCon + CloudNativeCon North America 2026：来 OpenTofu Day 加入云原生社区

> 原文标题：KubeCon + CloudNativeCon North America 2026: Join the cloud native community at OpenTofu Day
> 原文链接：https://www.cncf.io/blog/2026/10/02/kubecon-cloudnativecon-north-america-2026-join-the-cloud-native-community-at-opentofu-day/
> 发布日期：2026-10-02
> 原文作者：Sebastian Stadil（OpenTofu）

---

## 核心要点

- OpenTofu Day 于 2026 年 11 月 9 日在盐湖城作为 KubeCon + CloudNativeCon North America 的同期活动举办，单轨议程，核心维护者全天在场。
- OpenTofu 已从 Terraform 的 fork 成长为 CNCF Sandbox 项目，截至 2026 年 10 月下载量超过 1000 万次。
- 近期版本新增了客户端状态加密、provider 配置上的 `for_each`、OCI registry 支持等自有能力，不再是纯粹的「换个内核」。
- 迁移的真正难点不在 CLI：OpenTofu 定位是 Terraform 的 drop-in 替代，难点在于 pipeline、状态管理、策略和访问控制这套外围体系。
- 两条迁移路径——替换引擎保留工作流，或借机重新设计平台交付方式——在风险、投入和长期灵活性上各有取舍，会上由两类团队分别复盘。

## 导读

KubeCon 的大多数议程都默认集群已经存在，OpenTofu Day 补的正是集群之前和周围的那部分：云账号、网络、托管服务，以及集群本身。这篇文章是一份参会公告，但它顺带把 OpenTofu 当下的处境讲清楚了——从 2023 年 Terraform 改协议后匆忙建起的社区，到 2024 年巴黎首办、此后每届 KubeCon 欧美站都不缺席，再到如今带着自己的特性演进。对正在评估迁移的团队，最有价值的不是「该不该迁」，而是那批已经迁完的人愿意公开讲清楚代价。

---

KubeCon + CloudNativeCon 的大部分内容都默认集群已经存在。[OpenTofu Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/opentofu-day/) 覆盖的则是集群之前和周边所有必须先被创建出来的东西：云账号、网络、托管服务，以及集群本身。

11 月 9 日，OpenTofu Day 将回到盐湖城，作为 [KubeCon + CloudNativeCon North America 2026](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 的同期活动举办。这是一个单轨议程的一天，OpenTofu 的核心维护者从头到尾都在场，在生产环境跑 OpenTofu 的团队会分享他们学到的东西。

## 为什么是现在

许可证变更、厂商整合和不断变化的商业模式，让很多组织重新审视自己基础设施所依赖的工具链。现在不少人更倾向由社区治理的项目。OpenTofu 已经从一个 fork 成长为 CNCF Sandbox 项目，截至 2026 年 10 月下载量超过 1000 万次。最近的版本还加上了它自己的能力，包括客户端状态加密、provider 配置上的 `for_each`，以及 OCI registry 支持。

对大多数团队来说，换掉 CLI 是最容易的部分：OpenTofu 的设计目标就是做 Terraform 的 drop-in 替代。更大的决定是它周边的一切怎么办——也就是基础设施变更所经过的 pipeline、状态管理、策略和访问控制。平台工程师通常在两条路里选：保留现有工作流，只把底下的引擎换掉，把扰动降到最小；或者把这次迁移当作重新做平台、重新设计基础设施变更交付方式的机会。两条路在风险、投入和长期灵活性上都有真实的取舍，哪个更合适取决于组织自身。

听走过这两条路的团队现身说法，是 OpenTofu Day 最有价值的部分之一，而这里正是这类经验被公开分享的地方。

## 回到盐湖城

OpenTofu Day 首次作为 CNCF 主办的同期活动亮相，是在 2024 年巴黎的 KubeCon + CloudNativeCon Europe，距项目发布第一个稳定版大约两个月。此后每一届 KubeCon + CloudNativeCon 欧美站都有它的身影——盐湖城、伦敦、亚特兰大、阿姆斯特丹，往往座无虚席。

这项活动诞生于 Terraform 2023 年改协议之后的几个月，当时围绕它成长起来的社区没有一个厂商中立的地方可以碰头。这至今仍是它的意义所在：维护者和生产用户面对面见面，迁移经验被公开分享，而在规模上运行这个项目的人反过来参与塑造它的路线图。

*「和巴黎那届 OpenTofu Day 相比，变的是问题本身。2024 年人们问的是该不该迁、怎么迁。现在他们问的是别人怎么把它扩到规模、怎么给它加可观测性、怎么在它之上搭平台。」*——Sebastian Stadil，OpenTofu Day 主席

> 💡 **译注**：这句话点出了开源工具成熟度的分水岭——讨论「要不要用」说明大家在评估风险，讨论「怎么在规模上用、怎么观测」说明它已经进入生产运维阶段。对做技术选型的人来说，这是比版本号更可靠的信号。

## 这一天怎么安排

开场是核心团队的项目现状更新，讲发布、增长和路线图。接着是 Ask the Devs 圆桌，参会者可以直接向维护者提问。其余议程是实践者分享：从 Terraform 迁移、规模下的性能与可观测性，以及在平台工程团队里运行 OpenTofu，包括大型组织里的 innersource 采纳模式。中间特意留出了休息时间用于走廊交流——当天很多最有用的交流就发生在这里。

## 适合谁来，能带走什么

这一天是为 DevOps 工程师、平台工程师和基础设施负责人准备的。尤其包括那些在生产环境跑 Terraform、正在评估或规划迁移的团队。他们会带着对迁移全貌的清晰认识离开，包括「保留现有工作流」与「重新做平台」之间的取舍——这些来自已经做完的人。

现有 OpenTofu 用户能了解别人怎么用最近这些能力、怎么在规模上运维。正在搭建内部开发者平台的平台团队，会发现关于基础设施创建与治理的场次可以直接用上。贡献者和潜在贡献者则能拿到与核心团队相处的一整天，并清楚知道项目往哪走、怎么帮上忙。

不需要提前准备。议程默认你有 OpenTofu、Terraform 或类似工具的使用经验。带着自己基础设施的具体问题来的参会者，收获会最大。

## 一个社区，一间屋子

OpenTofu 是公开构建、公开治理的。自成立以来，它得到了一批个人贡献者和公司的支持，包括 [Scalr](https://www.scalr.com)、[Spacelift](https://spacelift.io)、[env0](https://www.env0.com)、[Gruntwork](https://www.gruntwork.io) 和 [Harness](https://www.harness.io)。OpenTofu Day 是每个周期里唯一一次，全世界的维护者、贡献者和用户聚在同一个地方。用户可以把生产问题直接抛给写代码的人，维护者能听到社区接下来需要什么，新人也能找到进来的路。

## 加入我们

OpenTofu Day 将于 2026 年 11 月 9 日在美国犹他州盐湖城举办，是 KubeCon + CloudNativeCon North America 2026 的一部分。

**[立即注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=blog&utm_medium=content&utm_campaign=45192315-KubeCon-NA-2026)**

---

## 总结

- **定位清晰**：KubeCon 讲的是集群里的事，OpenTofu Day 讲的是集群之前与周边的事——云账号、网络、托管服务、集群供给，两者互补而非重叠。
- **迁移的难点在外围**：CLI 换掉几乎无感，真正需要决策的是 state 存放、pipeline、策略与访问控制这套体系要跟着改还是重做。
- **两条路径都要认代价**：「最小扰动」路径省事但保留了旧架构的债；「借机重做平台」灵活但要投入，文章没有给出标准答案，只提供两类团队的一手复盘。
- **值得关注的信号**：客户端状态加密、provider 配置上的 `for_each`、OCI registry 支持说明 OpenTofu 已开始做 Terraform 没有的能力，而不只是兼容。
- **一句话**：如果你正卡在「Terraform 换不换」这个决定上，这一天的价值在于听到别人替你付过的学费。
