# 平台编排：行业格局的改变者？

> 原文标题：Platform orchestration: an industry game-changer?
> 原文链接：https://www.cncf.io/blog/2024/01/25/platform-orchestration-an-industry-game-changer/
> 发布日期：2024-01-25

---

## 核心要点

- Platform Orchestration 的核心是「读抽象关系」：开发者只声明 workload 需要什么（如 Postgres、文件存储、DNS），编排器按上下文（staging / prod）选 recipe 并动态生成应用与基础设施配置。
- 收益被量化成三个数字：配置面减少 **95%**、部署频率提升 **4 倍**、开发者侧负载归零；运维岗位从「接工单」转为平台工程。
- 复杂度的来源被定位在 IaaS 层的配置选项数量——同一个资源在大型组织里会有上百种略微不同的配法；解法是把「所有可能选项」收敛到 **4–5 个** Recipe / Resource Definition。
- 关键推论：基础设施即服务（IaaS）层的差异化正在消失，跨云门槛只剩数据库层与迁移成本，专有 serverless 的锁定承诺基本失败。
- 作者预判 hyperscaler 竞争的新维度：运营模型效率、GTM 效率、开发者体验，以及「谁拥有第一名平台编排系统」。

## 导读

这是一篇立场鲜明的行业观点文，来自 Humanitec CEO Kaspar von Grünberg。他要回答的问题是：为什么云原生让运维团队越来越庞大，而答案不是「技术太复杂」，而是「配置选项太多且按 workload 逐个配置」。作者的解法是引入 workload specification 这一层抽象，让编排器在每次部署时按上下文套用固定数量的 recipe，从而消灭配置漂移。文章给出了成本结构（初始配置、安全治理、云账单、维护）与组织影响（Ops 转平台工程、开发者自负其责），并对 IaaS 格局做出预测。读的时候建议保留一分怀疑：所有数字都来自厂商自述，且「配置面减少 95%」的度量口径并未说明。

---

*本文为会员社区投稿，原文首发于 [Humanitec 博客](https://humanitec.com/blog/platform-orchestration-the-ultimate-industry-game-changer)，作者 Kaspar von Grünberg（Humanitec CEO）。*

Platform Orchestration 可能还是个相对新的概念，但它将彻底改变我们这个行业。云大战（cloud wars）已经开始了。

## 走向主流

Platform Orchestration 是一个相对较新的概念。在 Humanitec，我们在这上面押注多年，并从 2022 年初开始正式用这个名字称呼它。此后，Thoughtworks 把它放上了[技术雷达](https://www.thoughtworks.com/en-de/radar/techniques/platform-orchestration)，甚至 Microsoft 也在他们的[平台文档](https://learn.microsoft.com/en-us/platform-engineering/developer-self-service#an-example-using-github-actions-or-azure-pipelines)里提到了它。更长的总结在[这里](https://humanitec.com/blog/what-is-a-platform-orchestrator)，但我们先快速回顾一下 Platform Orchestration 到底是什么。

## 什么是 Platform Orchestration？

Platform Orchestration 指的是：Platform Orchestrator 读取由应用开发者提供的、workload 与所依赖资源之间的抽象关系。

基于上下文（我要把这个应用部署到 staging），编排器挑选合适的 recipe，并更新/创建应用与基础设施配置。

它在每次部署时动态地做这件事。如果 recipe 变了，所有受影响的资源都会被更新。如果 workload 多了一个新依赖（比如一个 Postgres 类型的新数据库），它会在所有环境中被自动创建。

这对企业 IT 组织有深远影响，而目前很少有人意识到：

- 忽然之间，为每个资源手写自定义配置成了过去式。一组 workload 可以共用同一份资源定义。这让配置面减少 **95%**——因此所需的运维人员只是「旧」模式下的一小部分。
- 开发者侧负载归零 → 速度（部署频率 **4 倍**）。「你构建它，你运行它」（you build it, you run it）如今真正落地，对内部权力平衡有极大影响。
- 基础设施选择几乎完全自由。你在哪里运行根本不重要。于是我们提出这个问题：这对基础设施即服务（IaaS）格局意味着什么？

这不是理论概念。它早就在企业规模上被使用，影响已在发生。火车已经开走了。

## 你无法消除复杂度，只能把它挪到别处

让我们先理解当下的复杂度从何而来。为什么我们仍然需要庞大的运维团队？简单答案是「因为云原生很复杂」。但如果真正放大来看，这种复杂度主要是 IaaS 层可用配置选项总数的函数。

如果你按 workload 逐个配置数据库，而 AWS 提供了 700 万种不同的配置方式，那复杂度就是惊人的。今天我看任何一家企业团队，都能找到上百种略微不同的方式来配置同一个资源。

{{< figure src="/images/posts/cncf/686-platform-orchestration-an-industry-game-changer/01-config-surface.svg"
    caption="配置面收敛：同一资源在 IaaS 层有海量选项，按 workload 逐个配置导致同源资源出现上百种变体；引入 Recipe / Resource Definition 层后收敛为 4–5 种，再由编排器按上下文展开。" >}}

而巨大的复杂度带来巨大的成本。按影响从小到大排序：

- 初始配置损失的时间（运维团队、工单、开发者的认知负担）
- 治理与修补不安全配置的安全成本
- 低效配置带来的云成本上升
- 维护成本

这个模型有明显缺陷——那我们为什么还在沿用它？可能原因有几个：

- **情感上的**：我们相信只有从零开始配置，才能满足服务运行所需的要求。
- **历史惯性**：我们懒，我们一直都是这么干的。
- **叙事**：厂商与系统集成商（SI）都没有改变这种做法的显著动机。

## 在 staging 里配置 RDS 有多少种方式？

这是个关键问题。我们大概都会同意不是「上百种」。我主张最多也就几种。这就引出问题：我们难道不应该强制规定生产环境里配置 RDS 只有 5 种方式吗？不这么做又能带来什么额外价值？

这正是 Platform Orchestration 所承诺的，即便在这个层面，我们也把复杂度降低了好几个数量级。我们把它从 IaaS 层的「所有可能选项」降到「Recipe」或「Resource Definition」层的 4–5 个选项。

为了彻底消除漂移，正确的 recipe 必须在每一次部署时被强制执行。

要让这件事成立，我们需要具备上下文感知能力，因为资源的定义——即使我们想强制执行——也会因上下文而异。说得更简单些：同一个 workload，staging 的 RDS 配置与 prod 的 RDS 配置并不相同。

这就引出引入额外抽象层的必要性：「workload specification」。如果开发者不必操心资源在每个环境中如何落地，他们就可以只用抽象术语描述 workload 及其依赖。

> 💡 **译注**：这一层抽象之所以关键，是因为它把「what」与「how」彻底切开。workload specification 描述的是意图（我需要一个 Postgres），recipe 描述的是实现（在 staging 用哪个实例规格、备份策略、网络 ACL）。没有这层切分，平台团队就只能提供「填空式模板」，开发者仍然要理解基础设施细节；有了它，平台团队才能对同一个意图在所有环境里做统一治理与合规校验，也才能在 recipe 升级时一次性推平所有 workload 的漂移。

「我的 workload 需要一个 Postgres 类型的数据库、文件存储和一个 DNS」——这就够了。最终我们得到这样一幅图景：

{{< figure src="/images/posts/cncf/686-platform-orchestration-an-industry-game-changer/02-orchestrator-flow.svg"
    caption="一次部署的编排流程：开发者提交 workload specification，编排器结合环境上下文匹配 recipe，生成应用与基础设施配置并下发；recipe 变更时所有受影响资源随之更新。" >}}

## 影响

影响已经非常极端。云原生的蛮荒时代结束了。清理、标准化与整合的时代早已开始。这一变化总体上是积极的，它包括效率提升、等待时间减少、创新增加，以及更短的产品上市时间。

这确实改变了运维团队的画像。他们必须从被动接单的工单式运维，转向主动的[平台工程](https://platformengineering.org/blog/what-is-platform-engineering?__hstc=76492682.c51749761fdd9a1642e2340137064bc5.1706015684264.1706015684264.1706015684264.1&__hssc=76492682.1.1706015684265&__hsfp=87422087)。拥抱这个新范式有多重要，我怎么强调都不为过。如果你的工作是审阅重复的 Terraform 文件，你**必须**为变化做好准备。

另一个重大影响落在 IaaS 层。它的差异化正在显著下降。专有 serverless 层及其锁定承诺本质上已经失败。有了 Platform Orchestration，跨云迁移的唯一门槛只剩数据库层与传输成本。重构应用与再培训人员的必要性几乎被完全消除。于是引出一个有趣的问题：哪家 hyperscaler 会受益？答案大概会沿着以下几点展开：

- 最高效的运营模型
- 最高效的 GTM 模型
- 最好的开发者体验
- 谁拥有第一名的 Platform Orchestration 系统

所以，坐下来，准备点爆米花。云大战的下一阶段才刚刚开始。

---

## 总结

- **问题的定位比解法更值得记住**：作者把运维负担归因于「配置选项数量 × 按 workload 逐个配置」这个乘法，而不是 Kubernetes 本身。这个视角能解释为什么同样的 K8s 在成熟平台团队手里运维成本低得多。
- **Recipe 层是治理抓手**：把 staging 里配置 RDS 的方式从「上百种」压到 5 种，意味着每个变体都能被安全扫描、成本归集与合规校验覆盖；剩下的自由度留给真正需要差异化的场景。
- **数字要打折扣看**：95% 配置面缩减、4 倍部署频率都来自厂商自述，没有给出样本量与度量口径。可迁移的结论是方向（抽象层降低配置面积），不是具体倍数。
- **组织影响大于技术影响**：工单式运维转平台工程、开发者自负其责，这是「you build it, you run it」真正成立的前提；如果团队没有相应的责任划分，编排器只会把复杂度藏起来。
- **对 IaaS 的推论留有余地**：跨云门槛降到「数据库层 + 传输成本」是强判断，实际还受数据重力、合规、网络出口费用与既有合同约束，作者本人也把答案留给了后续竞争。
