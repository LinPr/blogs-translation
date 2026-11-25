# 在轨道上的 Kubestronaut：Willem Berroubache

> 原文标题：Kubestronaut in Orbit: Willem Berroubache
> 原文链接：https://www.cncf.io/blog/2025/03/19/kubestronaut-in-orbit-willem-berroubache/
> 发布日期：2025-03-19

---

## 核心要点

- Willem Berroubache 常驻巴黎，在 Orange 担任云原生与安全架构师，2018 年从私有云项目进入 Kubernetes。
- 第一个项目是把应用迁到 Kubernetes 支撑 CaaS（Containers as a Service），并搭起监控体系，目标是 **99.9%** 的服务可用性。
- 当前主力工具链：**Kubernetes、Prometheus、Cilium、Calico、OpenSearch、Trivy、Kyverno、Kubespray**。
- 目前最看重的项目是 **5G 网络的安全监控**，把电信与云原生两套技术栈叠在一起。
- 已取得 5 张认证（CKA、CKAD、CKS、KCNA、KCSA），下一个目标是 **Golden Kubestronaut**，需集齐 14 张。
- 备考建议里最实用的一条：`kubectl` 要练到「手比脑子快」，因为考试时间要留给检索文档和排查，而不是回想命令。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的人物访谈，对象是巴黎的云原生与安全架构师 Willem Berroubache。访谈里有两处信息密度较高：一是他给出的认证路径——五张基础认证之后还要集齐十四张才能拿到 Golden Kubestronaut，这实际上勾勒出了 CNCF 认证体系的完整地图（从可观测性到 GitOps 到服务网格）；二是他的备考六条，其中「把 `kubectl` 练到不用想」这条，说清了 CKA 类考试真正的难点不是知识点而是时间。对正在准备认证、或者想知道云原生认证体系长什么样的人，这份访谈是个不错的索引。文中产品与项目名称均保留英文。

---

### 认识一下 Willem

Willem Berroubache 是一位云原生与安全架构师，常驻法国巴黎，目前在 Orange 工作。多年来，他参与过私有云安全用例与电信云转型项目，用 Kubernetes 与云原生方案来改造基础设施、驱动创新。

Willem 成为 Kubestronaut，是为了让自己的技术专长在更大范围内得到认可，同时也是为了挑战自己和朋友 Frédéric Klein（他也是一位 Kubestronaut！）——方式是去获取那些覆盖云原生技术多个方面的认证。这些认证让他在 Kubernetes 管理、应用开发、安全等领域加深了知识，同时展示了他应对云原生生态中复杂挑战的能力。

> 💡 **译注**：Kubestronaut 是 CNCF 的称号体系，需要集齐 CKA、CKAD、CKS、KCNA、KCSA 五张认证。它之所以被设计成一个「打包称号」而不是单张证书，是因为云原生的岗位边界本身是模糊的——一个只会管集群的人做不好安全，只懂安全的人不理解调度。这个称号相当于用一个组合来声明「我在这五个交叉面上都有实证能力」，也因此下文提到的 Golden Kubestronaut（14 张）会被视为更完整的覆盖。

### 你是何时开始接触 Kubernetes 和/或云原生的？第一个项目是什么？

我是在 2018 年开始接触 Kubernetes 与云原生技术的，当时在为 Orange 做私有云项目。我的第一个项目是部署 Kubernetes 集群来支撑 CaaS（Containers as a Service）。这个项目包括把应用迁移到 Kubernetes、保证高可用，以及实现监控工具来维持 99.9% 的服务可用性。这个项目是我对 Kubernetes 的入门，也点燃了我对云原生技术的热情。

### 你今天主要在做或使用哪些 CNCF 项目？职业生涯里你最喜欢哪些项目？

目前我大量使用 Kubernetes、Prometheus、Cilium、Calico、OpenSearch、Trivy、Kyverno 与 Kubespray。在我职业生涯中最喜欢的项目里，最有成就感的一个是用 Kubernetes 构建私有云，它让我得以改造基础设施、落地可扩展的容器化方案。

不过，我觉得更令人兴奋的是我现在正在做的项目——聚焦 5G 网络的安全监控。这个角色把电信与云原生技术结合在一起，既具挑战性，也极具推动力。

除了技术工作，我还在组织内部积极推广云原生技术，并给集团内不同团队的同事做 Kubernetes 使用培训。

### 认证或 CNCF 对你的职业发展有什么帮助？

CNCF 认证在我的职业中起了关键作用：它们验证了我在 Kubernetes 与云原生技术上的专长，也给了我承担复杂项目的信心。CKA、CKAD、CKS 这类认证让我在 Kubernetes 管理、应用开发与安全三个方面都达到了熟练。

除了强化技术能力，这些认证也提升了我的职业可信度，让我能够主导项目、带团队，并为云原生社区做贡献。它们还在组织内部带来了新机会，使我得以在云原生采用与转型中承担战略性角色。此外，它们让我能通过培训同事、推广最佳实践来分享知识。

### 对于想从事 k8s 相关工作的人，你推荐哪些书、网站或课程？

如果你想入门 Kubernetes，把理论知识与动手实践结合起来是必须的。Kubernetes 乍看可能很复杂，但选对资源可以帮你快速打好基础、扩展专长。

以下是我推荐给所有 Kubernetes 初学者的优质材料：

书籍：

1. 《Kubernetes Up & Running》，作者 Kelsey Hightower、Brendan Burns、Joe Beda
2. 《Kubernetes Security and Observability》，作者 Brendan Creane、Amit Gupta

课程：

1. Introduction to Kubernetes（LFS158）（免费！！）
2. Kubernetes and Cloud Native Essentials（LFS250）
3. Udemy 上的 Kubernetes: Getting Started

网站：

1. Kubernetes.io，官方文档与教程
2. CNCF 的博客与资源，用于跟踪更新与最佳实践
3. Medium.com，可以看到不同视角、读到有意思的实践案例

这些资源能提供对 Kubernetes 及其生态的完整理解。记住，Kubernetes 是一段旅程，持续学习才是掌握它的关键！

### 你空闲时间做什么？

空闲时我喜欢研究新兴技术，尤其是 AI——这个领域演进之快、对行业的改造潜力之大，总让我着迷。我也是个汽车迷，这些年拥有过好几辆运动型车，喜欢跟进汽车世界的最新创新。除此之外，我还是个铁杆足球爱好者——看比赛、争论谁是最好的球员，或者在我支持的球队进球时（有时喊得实在太大声）庆祝。如果你看到我戴着耳机，那多半是在听法国说唱，尤其是 Rohff（是的，他全部 11 张专辑我都真的背得下来），或者在跟着美国说唱的经典摇摆，特别是 Tupac、Dr. Dre、Ice Cube、Snoop Dogg、Warren G、Nate Dogg 这些西海岸传奇。这些爱好不仅让生活保持兴奋与能量，也给了我一个完美的理由退后一步、充电、享受完全不同的东西。

### 对刚刚开始 K8s 认证之旅的人，你会说什么？有什么技巧或窍门？

如果你刚刚开始 Kubernetes 认证之旅，别担心——你不是一个人！我和同事 Frédéric Klein 一起，把我们的经验与技巧写成了一篇文章，帮你走完这个过程、为成功做好准备。

无论你的目标是 CKA、CKAD 还是其他 CNCF 认证，我们的建议都基于「对我们有效的做法」——以及那些「希望早点知道的事」。以下是我们给起步者的要点速览：

1. **打好基础** – 在深入高级主题之前，先确保你理解 Kubernetes 的核心概念，比如 pod、deployment 与 service。
2. **练，练，再练** – 用 Minikube、Kind 或云端演练环境获得动手经验。Killer.sh 这类实验平台对备考很有帮助。
3. **把 `kubectl` 学透** – 熟悉命令，也熟悉如何在 Kubernetes 文档里导航——这对考试是必需的。
4. **合理管理时间** – 考试时先做容易的题，之后再回来处理难题。别卡住！
5. **参与社区** – 加入 Kubernetes 论坛或 Slack 群组，获取技巧、支持与动力。
6. **保持冷静与自信** – 相信你的准备，保持专注，享受这个过程。旅程本身和认证一样有价值。

想了解更多细节和我们完整的历程拆解，可以看我们一起写的那篇文章：

👉 The Road to Kubestronaut Status.

只要持续努力、动手实践，你一定能拿下！

### 今天的云原生生态早已不止 Kubernetes。你打算考更多 CNCF 认证吗？

当然！云原生生态的扩张早已远超 Kubernetes，可探索的机会无穷无尽。到目前为止，我拿到了五张认证——CKA、CKAD、CKS、KCNA 与 KCSA，在 Kubernetes 管理、开发、安全与云原生基础方面打好了底子。

下一步？朝 Golden Kubestronaut 前进，把剩下的 CNCF 认证逐个攻克。这些认证一共 14 张，覆盖很广的主题——从可观测性（PCA、OTCA）与 GitOps（CGOA），到服务网格（ICA），再到 Cilium、Argo、Backstage 这类工具。它们不仅加深云原生方案的专长，也通过 LFCS 强化必备的 Linux 技能。

这是一项令人兴奋的挑战，我有动力继续学习、成长，在这个不断演化的生态里保持领先！

### 在这次专访里，你还想分享什么？

我想强调的是，到目前为止我在云原生生态里的这段旅程有多么令人兴奋、多么有回报。它不只是收集认证——而是深入前沿技术、解决真实世界的挑战，并在这个以闪电速度演进的领域里持续学习。

对我来说最大的亮点之一，是这个了不起的社区。CNCF 与 Kubernetes 社区都非常乐于助人，成为其中一员是巨大的动力。无论是通过 Slack 群组、知识分享，还是参加 KubeCon 这类活动，这种协作精神才是让这个生态真正特别的地方。

对任何正在考虑考认证或探索云原生技术的人，我的建议很简单：直接跳进去。不要低估自己，也不要给自己的成就设上限。很容易觉得「太难了」「太复杂了」，但只要有时间、有坚持、有动手实践，你就会取得进展。一步一步来，保持稳定，相信这个过程——这是一段了不起的旅程，会打开无穷的机会。

如果你想联系我、交流想法或提问，可以通过 CNCF Slack 或 LinkedIn 找到我。我很乐意分享经验、在力所能及的地方帮忙。谁知道呢？也许我们会在某个活动上遇到——或者某天成为同行的 Kubestronaut！

---

## 总结

- **入门路径很典型**：私有云 → 容器化 → 上 Kubernetes → 补监控。他 2018 年的第一个项目就是这个顺序，和大多数人没有区别，区别在于他把可用性目标（99.9%）写进了项目定义里。
- **认证的价值分层**：CKA/CKAD/CKS 负责「能做」，KCNA/KCSA 负责「知道边界」，而 Golden Kubestronaut 要求的 14 张覆盖可观测性、GitOps、服务网格，实际是在逼人走出舒适区。
- **工具链值得抄**：Kyverno（策略）+ Trivy（扫描）+ Cilium/Calico（网络）+ Kubespray（部署）+ Prometheus/OpenSearch（观测），这套组合在电信云场景里已被验证。
- **访谈里最实在的一句是时间管理**：考试先扫易题、`kubectl` 练到条件反射——这两条都是「把时间留给思考」的策略，而不是知识点本身。
- **一个提示**：文中提到的「The Road to Kubestronaut Status」是他与 Frédéric Klein 合写的文章，属于外部链接，站内未收录；想深入看备考细节需要另行查找。
