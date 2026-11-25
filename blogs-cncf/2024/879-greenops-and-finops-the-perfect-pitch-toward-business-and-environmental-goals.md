# GreenOps 与 FinOps：通往商业与环境目标的同一套逻辑

> 原文标题：GreenOps and FinOps: the perfect pitch toward business and environmental goals
> 原文链接：https://www.cncf.io/blog/2024/07/25/greenops-and-finops-the-perfect-pitch-toward-business-and-environmental-goals/
> 发布日期：2024-07-25
> 原文作者：Graziano Casto

---

## 核心要点

- ICT 行业单独就贡献了全球约 **1.4%** 的排放；Gartner 预测两年内 **75%** 的组织会替换掉没有可持续目标与时间表的供应商，而企业平均 IT 浪费高达 **45%**。
- GreenOps 与 FinOps 共享同一批动作：right-sizing、存储分层、清理闲置与未挂载资源、按作息调度计算资源——**省下的成本与省下的碳排是同一件事的两个读数**。
- Werner Vogels 的表述可以当作两者关系的锚点：成本是可持续性的一个很近的代理指标。
- 一个具体算例：75 个命名空间的集群，用 [kube-green](https://kube-green.dev/) 在非工作时段挂起 48 个开发/测试命名空间，pod 从 1050 降到 450，每周碳排放从 **222 kg** 降到 **139 kg**（−38%），一年约减 **4000 kg** CO2。
- 让这套逻辑跑起来的前提是「可见性」：[OpenCost](https://www.opencost.io/) 这类成本工具已经开始在云支出之外同时追踪碳排。

## 导读

一篇把 GreenOps 与 FinOps 放在一起讲的方法论文章。作者先分别定义两者——GreenOps 关心云运营的环境足迹，FinOps 关心云支出的财务表现——然后指出它们的交集远大于差异：同一批优化动作，同一个「用多少资源」的抓手，同一个可见性前提。文中段给了一个带具体数字的算例，用 kube-green 在非工作时段挂起开发与测试命名空间，把每周碳排从 222 kg 降到 139 kg。这篇文章的实用价值在于它把「可持续」从价值观话题变成了一个可以被成本指标驱动的工程动作。

---

信息与通信技术（ICT）行业单独就贡献了全球约 [1.4% 的排放](https://ericsson.com/en/reports-and-papers/industrylab/reports/a-quick-guide-to-your-digital-carbon-footprint)，这让可持续性成为当今科技行业的关键议题。[Gartner](https://www.gartner.com/en/newsroom/press-releases/2023-01-31-gartner-predicts-70-percent-of-technology-sourcing-leaders-will-have-environmental-sustainability-aligned-performance-objectives-by-2026) 预测，未来两年内将有 75% 的组织替换掉那些缺乏可持续目标与时间表的供应商。[联合国可持续发展目标](https://sdgcompass.org/)进一步推动组织在 2030 年前创造可持续的产品与服务。而普通企业的 IT 浪费高达 45%，**可持续的数字方案对优化利润与保护环境的重要性已然清晰**。

本文将探讨 GreenOps 与 FinOps 之间的联系，说明把这两套方法整合起来，如何帮助组织在实现商业目标的同时管理其环境影响。

## GreenOps 简要介绍

**GreenOps 代表一种整体性方法，它把商业实践与技术创新结合起来，在提升云效率的同时降低环境影响**。这个模型涵盖了组织为降低其云运营环境足迹所做的一切努力。它包括制定既能提升可持续性、又与商业目标一致的战略，比如减少浪费、转向可再生能源，以及培育一种对环境负责的文化。

在 GreenOps 的运营模型中，组织可以采用[空间转移（spatial-shift）](https://learn.greensoftware.foundation/carbon-awareness/#spatial-shifting)策略，把资源迁移到使用可再生能源的区域，从而削减碳排放。在非高峰时段停用资源之类的做法既能节能，也能降低运营开支。此外，为工作负载建立能效框架可确保资源的最优使用，在最大化性能的同时把浪费降到最低。

更进一步，GreenOps 主张**对云资源进行持续监控与优化，以发现更多改进机会**。这可能包括采用更节能的硬件、优化软件以降低能耗，以及利用高级分析来更高效地预测和管理能源使用。

GreenOps 还强调把可持续目标融入公司的核心价值观与日常运营。这涉及教育员工养成可持续用云的最佳实践、培育绿色技术的创新，以及定期评估并报告公司的环境影响。

通过实施 GreenOps，组织可以获得双重优势：**在推动业务增长与盈利的同时，为环境保护做出贡献**。这种做法有助于满足监管要求与客户对可持续性的期待，并把公司定位为企业社会责任的领导者。

继续阅读

- 走向[衡量 CNCF 项目的可持续性](https://www.cncf.io/blog/2024/03/19/green-reviews-working-group-moving-towards-measuring-the-sustainability-footprint-of-cncf-projects/)
- 回顾[云原生可持续性周](https://www.cncf.io/blog/2024/01/29/cloud-native-sustainability-week-2023-putting-sustainability-on-the-community-radar/)
- [通往绿色软件之路](https://www.cncf.io/blog/2023/01/06/cloud-sustainability-and-the-path-to-green-software/)
- 现在就注册 [KubeCon + CloudNativeCon North American 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## FinOps 一页纸

**FinOps 代表一种战略转型，它把技术、财务与商业实践整合起来，以提升效率并优化云计算基础设施的财务表现**。

考虑到云计算对许多公司而言是一项重要的运营支出，越来越多的企业在采纳 FinOps。通过推动对云成本的共同责任，公司可以**全面理解自身的云支出**，从而优化这些成本、最大化利润、增强竞争优势。

[FinOps 基金会](https://www.finops.org/introduction/what-is-finops/)把这个概念描述为一门不断演进的云财务管理学科与文化实践：它让工程、财务、技术和业务团队围绕数据驱动的支出决策协作，从而帮助组织实现最大商业价值。

本质上，**FinOps 指的是一门学科与一种文化心态，鼓励组织内不同部门协作以优化 IT 支出**。参与 FinOps 的主要团队是财务部门与 DevOps 团队。这种跨职能对话的目标是在平衡速度、成本与质量的前提下，最大化从云服务中获得的价值，同时审慎考量云支出对整体结果的影响。在 FinOps 中，每一个关于云支出的决策都要经过数据驱动的决策过程来评估，**聚焦于优化、成本预测与成本分摊**。

通过采纳 FinOps，组织不仅理顺了云财务管理，也培育出透明与协作的文化，从而带来更好的财务结果与更强的商业价值。

## GreenOps 与 FinOps 之间的协同是什么？

尽管 FinOps 与 GreenOps 是不同的方法，它们却能顺畅地协同工作，帮助公司在优化云使用与成本的同时降低环境足迹。把这两套策略整合起来，企业就能同时获得财务效率与可持续性。**FinOps 是 GreenOps 的一个关键组成部分**。通过确保云资源的最优使用，公司不仅节省成本，也降低了能耗与碳排放，形成双赢局面。这种协同让 FinOps 成为企业强化可持续性努力的必要框架。

**FinOps 聚焦于监控 IT 支出与云相关费用，而 GreenOps 追踪基础设施的碳足迹——无论它完全在云上还是混合模式**。尽管目标不同，这两种方法相互关联，尤其在完整的云环境中，它们共享同一个目标：通过恰当的规格匹配（dimensioning）来优化云资源。

举例来说，一个更强的虚拟机实例不仅更贵，也需要更多电力，从而带来更高的排放。这种相关性凸显了整合 FinOps 与 GreenOps、以有效平衡成本、排放与电力需求的必要性。

从高层视角看，GreenOps 与 FinOps 显得相当相似，它们共享「高效用云」这一终极目标。达到最大效率会带来两个主要结果：**成本降低与碳排放降低**。同样的 FinOps 实践——比如 right-sizing、存储分层、移除闲置与未挂载资源、按作息安排计算资源的停机时间——在 GreenOps 中也被用来减少碳排放。在 AWS re:Invent 的闭幕演讲中，[Werner Vogels](https://www.forrester.com/blogs/aws-silent-nod-to-finops/) 点出了这种联系：成本是可持续性的一个很近的代理指标（cost is a close proxy for sustainability），这确认了 FinOps 与 GreenOps 之间紧密一体的关系。

下图示意这套「一套动作、两个读数」的结构：

{{< figure src="/images/posts/cncf/879-greenops-and-finops-the-perfect-pitch-toward-business-and-environmental-goals/01-finops-greenops.svg"
    caption="同一批资源优化动作，同时作用在成本与碳排两个指标上；OpenCost 这类工具让两个读数可见，才谈得上优化。" >}}

通过理解并实施 FinOps 与 GreenOps，组织可以更好地管理云资源，在削减成本的同时把环境影响降到最低。这种双管齐下的做法不仅满足监管与客户对可持续性的期待，也把公司定位为企业社会责任的领导者。

> 💡 **译注**：为什么「成本是可持续性的代理指标」这个判断成立？因为云账单和碳排量在绝大多数情况下由同一个自变量驱动——**实际占用的资源量乘以占用时长**。账单少了，通常意味着机器跑得少了或跑得短了，能耗与排放自然跟着降。但要注意这个代理关系有边界：它只对「减少用量」成立，对「换用更低碳的电」不成立——把负载迁到可再生能源区域可以降碳而不降成本，甚至可能更贵。所以 FinOps 能驱动 GreenOps，但不能替代 GreenOps 的区域选择与硬件能效这两块。

## 把理论落到实践：一个真实场景

设想这样一个场景：软件交付流水线里常用的所有环境——开发、预发、生产——都在相同的基础设施上以相同的 pod 数量运行，且各自的计算需求还有重叠。**如果让开发和预发环境在工作时间之外保持运行，我们就会在一周的 168 小时里有 128 小时使用不必要的资源。这相当于比必要用量多出约 103%**。从实践上看，工程师实际使用这些环境的时间只有约 23%，这凸显了许多工程公司中严重的资源浪费。

幸运的是，解决这种低效相当直接。只需几行配置，并安装一个叫 [kube-green](https://kube-green.dev/) 的 Kubernetes operator，我们就能大幅减少资源浪费。kube-green 是 Kubernetes 的一个附加组件，它通过一个叫 CRD SleepInfo 的简单配置，自动关闭不必要的资源并在需要时重新启动它们。

考虑一个管理 75 个命名空间的集群：我们希望在非工作时段挂起 48 个命名空间（也就是开发和预发环境），同时保持名为 api-gateway 的 deployment 继续运行。在没有 kube-green 的情况下，这个集群运行约 1050 个 pod，分配了 75 GB 内存与 45 个 CPU，实际消耗 45 GB 内存与 4.5 个 CPU。这种用量导致每周约 222 kg 的 CO2 排放。

用 kube-green 配置 SleepInfo 之后，我们可以把 pod 总数减少 600 个，降到 450 个。分配的资源降到 30 GB 内存与 15 个 CPU。实际资源消耗降到 21 GB 内存与 1 个 CPU，**从而把排放降到每周约 139 kg CO2**。

在这个集群上使用 kube-green 一周，可减少 83 kg CO2 排放，相比正常运行下降 38%。**按一年计算，这相当于减少约 4000 kg CO2**。这不仅对环境有利，也带来可观的成本节省。大多数云厂商按使用的节点数计费，因此在非工作时段减少节点数会降低运营成本。

|  | 无 kube-green | 有 kube-green | 差值 |
| --- | --- | --- | --- |
| 消耗 CPU [cpu] | 5 | 1 | 5 |
| 分配 CPU [cpu] | 40 | 15 | 25 |
| CO2eq/周 [kg] | 222 | 139 | 83 |

> 💡 **译注**：这张表沿用原文数据，但原文的「差值」列本身有一处笔误：消耗 CPU 从 5 降到 1，差值应为 4 而非 5。其余两行（40−15=25、222−139=83）是对得上的。

实施 kube-green 带来双重优势：环境可持续性与财务节省。通过优化资源使用并减少排放，公司可以获得更高效、更具成本效益的云基础设施。

## 收尾

在采纳 GreenOps 的同时引入 FinOps 实践，让我们能把成本作为推动 GreenOps 落地的驱动力，把商业收益与环境优势对齐。借助 kube-green 这类工具，我们可以把 GreenOps 策略无缝整合进现有的工作负载管理方式中，在基础设施成本与可持续性两方面都取得正向效果。

GreenOps 与 FinOps 是紧密交织的概念。很多时候，**当我们从可持续性角度优化资源时，也同时在云支出上实现了节省**。为了做出明智决策，关键是要同时看见集群的成本与 CO2eq 排放。许多成本监控工具，比如 [OpenCost](https://www.opencost.io/)，现在除了追踪云支出，还纳入了碳成本排放的追踪。

**把 FinOps 与 GreenOps 结合起来使用，我们就能提升运营效率、降低环境足迹，而且不需要对工作负载的管理方式做重大改变**。像 [kube-green](https://kube-green.dev/) 这样的工具能够在非高峰时段自动缩容，确保我们只使用必要的资源。这不仅把能耗与排放降到最低，也带来可观的成本节省，因为大多数云服务商按资源用量计费。

同时掌握财务指标与环境指标，能让组织做出兼顾利润与地球的数据驱动决策。提供成本与碳排放完整视图的监控工具，帮助企业平衡效率与可持续性，进一步强化 FinOps 与 GreenOps 之间的共生关系。

本质上，**把 FinOps 与 GreenOps 结合起来，能帮助我们构建更可持续、更具成本效益的云基础设施**，在推动商业成功的同时促进环境责任。

---

## 总结

- **两者的共同抓手是「规格与时长」**：right-sizing、存储分层、清理闲置资源、按作息停机，这些动作同时降低账单与碳排。所以 FinOps 不必另起一套体系去「做绿色」，它本身就是 GreenOps 最主要的执行路径。
- **代理关系有边界**：成本可以代理「用量」，但不能代理「碳强度」。空间转移（把负载挪到可再生能源区域）能让碳降而成本不降甚至上升，硬件换代同理——这两块必须由 GreenOps 单独负责。
- **最容易被忽略的浪费是非生产环境**：算例里开发和预发在 168 小时中只有约 40 小时被真正使用，却按 168 小时占着资源。挂起非生产环境是投入产出比最高的单点动作，代价只是几行 SleepInfo 配置。
- **先从「看见」开始**：没有同时覆盖成本与 CO2eq 的监控（OpenCost 已提供碳排追踪），任何优化都无法验证效果。可观测性在这里不是锦上添花，而是前置条件。
- **数字的读法**：算例中 pod 数 −57%、分配内存 −60%，但碳排只 −38%——因为碳排放并非严格线性于 pod 数，基线负载、节点利用率、云厂商的碳强度都会影响结果。评估收益时要看实测的 CO2eq，而不是拿资源降幅直接换算。
