# Kubernetes 的 2025：这五大趋势与预测你准备好了吗？

> 原文标题：Kubernetes in 2025: are you ready for these top 5 trends and predictions?
> 原文链接：https://www.cncf.io/blog/2025/01/22/kubernetes-in-2025-are-you-ready-for-these-top-5-trends-and-predictions/
> 发布日期：2025-01-22

---

## 核心要点

- Kubernetes 已满 **10 岁**，容器使用率多年增长后稳定在约 **84%**。
- DZone 报告显示 **76%** 的开发者有 Kubernetes 实操经验，**75%** 的组织在运行 K8s 集群。
- 三大主流用例依次是混合/多云（**54%**）、新建云原生应用（**49%**）、改造既有应用（**46%**）；AI/ML 与边缘/IoT 用例预计上升。
- 可观测性方面，**69%** 的受访者已在用工具监控 Kubernetes，工具分布为 Grafana **65%**、Prometheus **62%**、Splunk **24%**、Datadog **21%**；**56%** 的组织已在监控中用上 AI，主要场景是异常检测与性能分析。
- 开发者情绪存在反弹：**25%** 认为 Kubernetes 让成本问题更糟、**15%** 认为架构重构更糟、**13%** 认为安全更糟；预计更多团队会要求托管 K8s 与更易用的部署工具。
- 成本优化 Top 3 手段是流程自动化（**65%**）、容器化（**62%**）、CI/CD（**61%**），IaC 与监控分析并列第四（**59%**）；安全 Top 3 是定期升级 K8s（**67%**）、限制暴露端口（**53%**）、启用 RBAC（**52%**）。

## 导读

十周年是个适合回头看也适合押注的节点：Kubernetes 赢了编排之战，但「赢」并不等于「好用」，成本、安全、架构重构这些维度上开发者的评价并没有随普及度一起变好。这篇来自 Fairwinds 的年度预测把 DZone 的调研数据与一线运维经验拼在一起，覆盖容器、用例、开发者情绪、可观测性、成本与安全五个方向，最后给出五条具体押注（其中 Karpenter 与 VMware 迁移两条最值得留意）。数据本身比结论更有用——它给出了这个生态在 2025 年初的实际分布。

---

Kubernetes 已经[十岁](https://www.fairwinds.com/blog/kubernetes-decade-container-orchestration)了，它已经牢牢确立了作为云原生部署基石的地位。这意味着，现在在招聘要求里写「十年 Kubernetes 经验」终于算是合理的了！Kubernetes 无疑很复杂，但它也允许组织按各自的业务需求去实现与定制。展望 2025 年，我们预计 Kubernetes 与云原生生态会继续增长与演化。结合我们自身的经验与 [DZone 的《Kubernetes in the Enterprise》报告](https://www.fairwinds.com/dzone-kube-in-enterprise-email)，以下是未来一年我们认为 Kubernetes 生态会聚焦的五件事。

## 1. 容器与容器管理

2013 年 [Docker](https://www.docker.com/) 出现时，容器的人气爆发式增长，人们常常把 Docker 和容器当作同义词混用。关键区别在于，Docker 还提供了一套容器管理的生态。随后 Kubernetes 在 2014 年作为容器编排系统登场。[容器](https://www.fairwinds.com/blog/kubernetes-basics-tutorial-ensure-containers-do-not-run-as-root)至今仍是现代软件架构的支柱，因为它打包了应用运行所需的一切（包括库、系统工具、代码与运行时），使跨不同环境的一致部署变得更容易。容器的使用率多年来持续增长，目前稳定在约 84%。**随着技术与生态成熟，Docker 与 Kubernetes 在开发与生产环境中的使用预计会继续上升。**

## 2. Kubernetes 的用例

读到这里你大概已经知道，[Kubernetes](https://kubernetes.io/)能在集群范围内自动化容器化应用的部署、扩缩与管理。这保证了高可用与容错，也是 K8s 成为生产环境中最常用容器管理技术的原因。DZone 报告显示，76% 的开发者有使用 Kubernetes 的个人经验，这一比例与表示自己在运行 K8s 集群的组织比例（75%）几乎完全一致。受访者分享了许多常见用例，其中排名前三的是混合/[多云](https://www.fairwinds.com/blog/how-to-operate-kubernetes-in-a-multi-cluster-multi-cloud-world)（54%）、新建云原生应用（49%）与改造既有应用（46%）。**预计这些用例会保持稳定，而**[**人工智能（AI）/ 机器学习（ML）**](https://www.fairwinds.com/blog/4-best-practices-cloud-native-infrastructure-ai-workloads)**以及边缘 / 物联网（IoT）用例会在未来一年上升。**

## 3. 开发者情绪

开发团队在某些方面仍在与 Kubernetes 较劲。尽管他们喜欢它带来的可扩展性、高可用与容错，但许多开发者发现搭建、配置与[管理 Kubernetes](https://www.fairwinds.com/blog/when-why-hand-keys-kubernetes-infrastructure)既费时又费资源。最新调研显示，在部分领域超过一半的受访者认为 Kubernetes 改善了开发者的处境（CI/CD、一般性部署、自动扩缩、构建微服务）。但也有一些领域它并没有帮上忙：超过一半的受访者表示，K8s 对架构重构、安全、应用模块化与整体系统设计既没有改善也没有恶化。而在某些领域——尤其是成本（25%）、架构重构（15%）与安全（13%）——开发者认为 Kubernetes 实际上让事情变糟了。**未来一年，开发团队会抵制「必须学 K8s」这一要求，转而要求**[**托管式 Kubernetes-as-a-Service**](https://www.fairwinds.com/managed-kubernetes)**与**[**相关工具**](https://www.fairwinds.com/insights)**，让部署到 Kubernetes 基础设施更容易，从而把精力放回构建应用与服务上。**

> 💡 **译注**：为什么「成本」会成为开发者情绪里最负面的项（25% 认为变糟）？因为 Kubernetes 把资源计费的单位从「一台机器」变成了「一个 requests/limits」，而这些值是由开发者在 manifest 里随手写的。节点利用率与 request 总量之间的差距——也就是超配与碎片——直接变成云账单，却没有任何一个角色天然对它负责：平台团队管集群不看账单，财务看账单不懂 manifest。这正是 FinOps 与 Karpenter 这类按工作负载形态动态选机的方案在 2025 年被反复提及的现实动因。

## 4. 监控与可观测性

Kubernetes 是动态且分布式的环境，这让洞察应用性能、健康度与资源利用率变得更困难。[监控与可观测性](https://www.fairwinds.com/blog/top-9-questions-kubernetes-monitoring)让定位性能瓶颈、故障或配置错误的根因变得更容易。多数 DZone 受访者（69%）已经在使用工具监控 Kubernetes，并依赖多种工具来监控云原生与容器化应用（Grafana 65%、Prometheus 62%，其后是 Splunk 24%、[Datadog](https://www.fairwinds.com/blog/prevent-risk-monitor-kubernetes-fairwinds-datadog) 21%，以及其他许多工具）。今年，多数受访者（56%）表示其组织也在用 AI 做监控与可观测性。**目前 AI 最常见的用途是异常检测与性能分析，但随着越来越多公司采用 AI 赋能的工具来最大化其 Kubernetes 投资回报，我们预计这种用法会发生变化。**

## 5. K8s 对其他开发趋势的影响

Kubernetes 既影响软件开发体系、工具与实践，也受其影响。DZone 报告聚焦其中三个领域：成本优化技术、安全与微服务。

### 成本优化

Kubernetes 可以通过自动化资源分配、按需扩缩以及在各节点间高效分布工作负载来帮助[成本优化](https://www.fairwinds.com/blog/6-kubernetes-cost-control-strategies-you-need-for-2025)。在云环境中开支可能快速上涨，而在这些短生命周期的环境里，既难判断成本从何而来，也难做归属分摊。受访者分享的 Top 成本管理与优化手段是：手工流程自动化（65%）、容器化（62%）、CI/CD（61%），基础设施即代码（IaC）与监控分析并列第四（59%）。**2025 年，我们预计 IaC 与云优化（当前 56%）会显著上升，故障转移与灾难恢复（当前 33%）同样如此。**

### 安全

Kubernetes 安全可能很有挑战，但保护[容器化](https://insights.docs.fairwinds.com/first-steps/container-security/)应用与基础设施免受未授权访问、漏洞与潜在恶意攻击很重要。组织必须实施网络策略、加固容器镜像，并定期[升级 Kubernetes](https://www.fairwinds.com/blog/upgrading-kubernetes) 本身以及所有相关插件、API 与其他组件，以把入侵与数据泄露的风险降到最低。受访者分享的三大 K8s 安全管理手段是：定期升级 Kubernetes（67%）、阻断或限制对暴露端口的[网络访问](https://www.fairwinds.com/blog/nsa-hardening-guide-locking-down-network-access-with-fairwinds-insights)（53%）、启用[基于角色的访问控制](https://www.fairwinds.com/blog/kubernetes-security-policy)（52%）。幸运的是，只有 25% 的受访者表示过去一年因安全顾虑而需要重新评估原定的 Kubernetes 和/或容器生产部署计划。**尽管多数组织在 2024 年可能没有遇到 Kubernetes 安全问题，但随着企业把越来越多关键业务应用部署到生产，预计恶意攻击者会更集中地瞄准 K8s 基础设施。**

### 微服务

许多团队已经在 Kubernetes 上运行微服务，以享受复杂应用管理的简化以及更好的可扩展性与可靠性。Kubernetes 自动化微服务的部署、扩缩与监控，因此每个服务独立运行，可以在不影响其他微服务的前提下被更新、扩缩或重启。DZone 报告显示，87% 的受访者使用微服务，其中 95% 的人在 Kubernetes 上运行微服务。**2025 年，除非出现改变游戏规则的新技术，预计 K8s 上微服务的使用情况会维持现状。**

## Fairwinds 对 2025 年的五条预测

作为帮助客户管理过数百个集群的 Kubernetes 实践者，以下是我们基于一线经验对来年的另外五条预测：

1. [Karpenter](https://www.fairwinds.com/blog/aws-karpenter-readiness-6-ways-to-make-sure-youre-ready-for-the-move) 的使用量会爆发式增长，帮助用户在 AWS 环境中依据应用工作负载形态同时提升应用可用性与集群效率。
2. 使用 Kubernetes 的组织会合并集群，以提升效率、简化管理。
3. 我们的客户以及其他依赖 K8s 基础设施的组织，会在多云与混合策略以及本地/裸金属部署上做更多试验。
4. VMware 客户会因成本上升、许可变更、支持顾虑与厂商锁定而开始迁出该平台。寻求替代方案的人现在已有成熟稳健的虚拟化选择，能够支撑向云原生与容器化的转型。选择迁移到 Kubernetes 的人会发现这段旅程值得。
5. 现代 DevOps 团队会用[外部专业能力](https://www.fairwinds.com/managed-kubernetes)来补强队伍，让关键 SRE 有时间专注于应用调优、可靠性以及开发者体验。

## Kubernetes 的 2025

2025 年，Kubernetes 会进一步巩固其作为企业软件开发关键技术的地位。它在跨多种环境实现可扩展、可移植、高效的容器与微服务编排方面的作用，将确保它作为现代应用部署与管理不可或缺工具的位置。随着生态继续演化，我们可以预期易用性、安全性以及对 AI/ML、边缘计算等新兴用例的支持都会改善。

如果你的组织准备在 2025 年把精力放在构建差异化能力、优化开发流程与发布时间上，而不是维护基础设施，欢迎[联系我们](https://www.fairwinds.com/fairwinds-managed-kubernetes-request)。Fairwinds Managed Kubernetes-as-a-Service 可以为你设计、构建并维护 Kubernetes 基础设施，让你专注于最擅长的事。

---

## 总结

- 普及度已经封顶：84% 的容器使用率、75% 的集群运行率意味着增长空间不在「有没有用」，而在「用得好不好」。
- 数据里最刺眼的一处是成本——25% 的开发者认为 K8s 让成本问题更糟，而成本优化手段里 IaC 与监控分析只排到第四（59%），说明工具与责任归属还没对齐。
- 可观测性栈高度集中在 Grafana（65%）与 Prometheus（62%），这与 CNCF 生态的默认组合一致；AI 用于监控虽已达 56%，但用途仍停留在异常检测与性能分析这类浅层场景。
- 安全上的「侥幸」值得警惕：只有 25% 的组织因安全顾虑调整过生产部署计划，这更像是尚未被大规模针对，而不是防线牢固。
- 五条预测里最具操作性的是 Karpenter 与 VMware 迁移：前者直接改善集群效率与可用性，后者是许可变更驱动的确定性外流。
- 一句话概括：2025 年 Kubernetes 的竞争点从「能不能跑」转向「谁来承担复杂度」——托管服务、IaC 与平台工具是主要出口。
