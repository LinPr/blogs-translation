# 在轨的 Kubestronaut：Khushboo Khatter

> 原文标题：Kubestronaut in Orbit: Khushboo Khatter
> 原文链接：https://www.cncf.io/blog/2024/06/07/kubestronaut-in-orbit-khushboo-khatter/
> 发布日期：2024-06-07

---

## 核心要点

- Khushboo Khatter 有 8 年以上 IT 从业经验，其中 6 年与 Kubernetes 为伴，2018 年从「单体迁微服务」项目入门。
- 她日常主要使用 Kubernetes、Prometheus、Istio、Helm、Fluentd、OpenTelemetry 六个 CNCF 项目，认为 Kubernetes 是对职业影响最大的一个。
- 她考齐了全套 Kubernetes 认证，理由是验证技能、拓宽职业机会，并借此接入专业社区网络。
- 她推荐的入门资源是《Kubernetes Up & Running》《The Kubernetes Book》、Kubernetes.io 官方文档、Pluralsight 课程与 KillerCoda 动手实验。
- 未来她计划继续考 Prometheus（PCA）、Istio（ICA）、Cilium（CCA）、GitOps（CGOA）、Argo（CAPA）认证。
- 对 Kubernetes 下一个十年，她最期待它在机器学习、AI、数据分析等新负载领域继续扩张。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的一篇人物访谈。Kubestronaut 是 CNCF 给考齐 Kubernetes 全部认证（CKA、CKAD、CKS、KCNA、KCSA）的人的一个称号。文章以问答形式记录了 Khushboo Khatter 的入门经历、常用项目、考证动机、学习资源建议，以及对 Kubernetes 未来十年的判断。读它不会获得技术细节，但能拿到一份被实践者验证过的学习路径清单，以及一个「考证到底有没有用」的现实样本。

---

## **认识一下 Khushboo**

Khushboo Khatter 是一名 IT 从业者，拥有 8 年以上经验，其中 6 年在与 Kubernetes 打交道。她热爱云技术，喜欢探索前沿的 CNCF 工具；对 Kubernetes 尤其有热情，乐于钻研它的复杂性。

如果你想成为像 Khushboo 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

### **你是什么时候开始接触 Kubernetes 的？第一个项目是什么？**

2018 年，我踏上了 Kubernetes 之旅，渴望探索它在云原生计算中的潜力。我早期的一个项目，就是用 Kubernetes 把一个单体应用迁移到微服务架构。

从零开始安装 Kubernetes 当时是个挑战，但它教会了我韧性和解决问题这两件宝贵的事。

随着项目推进，Kubernetes 在编排容器化工作负载、优化资源利用率上变得不可或缺。这个项目点燃了我对云原生技术的热情，也为后续的探索与创新铺好了路。

### **你现在主要使用哪些 CNCF 项目？职业生涯中你最喜欢哪些？**

我经常使用或接触的主要 CNCF 项目包括 Kubernetes、[Prometheus](https://github.com/prometheus)、[Istio](https://github.com/istio)、[Helm](https://github.com/helm/helm)、[Fluentd](https://github.com/fluent/fluentd) 和 [OpenTelemetry](https://github.com/open-telemetry)。这些项目在我的职业中扮演了关键角色，让我能构建可扩展、有韧性的应用。其中 Kubernetes 影响最大，它彻底改变了我们部署和管理容器化应用的方式。

此外，Prometheus、Istio、Helm、Fluentd 和 OpenTelemetry 分别在监控、网络、包管理、日志和可观测性方面进一步增强了我的能力。这些项目合在一起构成了云原生基础设施与应用的主干，让组织能够采纳现代软件实践、交付创新方案。

> 💡 **译注**：这份清单其实覆盖了一条完整的运行闭环——Kubernetes 负责调度，Istio 负责东西向流量，Helm 负责交付，Prometheus 负责指标，Fluentd 负责日志采集，OpenTelemetry 负责统一的遥测协议。所以「熟悉哪些项目」这个问题，实际上是在问「你能不能独立撑起一个平台的最小集合」。

### **是什么促使你考齐了所有 Kubernetes 认证？**

我考 Kubernetes 认证，是职业抱负与个人成长共同驱动的。我认定 Kubernetes 在现代技术中处于枢纽位置，因此希望深化专业能力、验证自己在云原生技术上的水平。拿到这些认证不仅提升了职业前景，也进一步激发了我持续学习、掌握变革性技术的热情。

### **这些认证对你的职业有什么帮助？**

Kubernetes 认证显著推动了我的职业发展：它们验证了我的专业能力，带来了新的工作机会，也拓宽了我的技能面。它们磨砺了我解决问题的能力，并把我接入了一个活跃的专业网络。总的来说，这些认证对我在云原生技术领域的职业进阶起到了关键作用。

### **对于想上手 Kubernetes 的人，你推荐哪些书、网站或课程？**

以下是我推荐用于入门和进阶的一些资源：

书籍：

- Kelsey Hightower、Brendan Burns、Joe Beda 合著的《Kubernetes Up & Running》：全面介绍 Kubernetes 的概念、架构与实际用例。
- Nigel Poulton 的《The Kubernetes Book》：一本易读的指南，覆盖 Kubernetes 基础、部署与运维，适合初学者和有经验的从业者。

在线课程：

- Kubernetes.io 上的 Kubernetes Fundamentals：免费课程，覆盖 Kubernetes 基础，包括安装、架构与核心概念。
- Pluralsight 上的 Kubernetes for Developers：中级课程，聚焦 Kubernetes 的部署、管理与应用开发。

网站：

- Kubernetes 官方文档（kubernetes.io）：官方文档提供全面的指南、教程与参考，用于学习 Kubernetes 概念与最佳实践。
- [CNCF Training](https://www.cncf.io/training/courses/?_sft_lf-project=kubernetes)：CNCF 提供多种培训资源，包括工作坊、网络研讨会和交互式实验，覆盖 Kubernetes 及相关技术。

动手实验：

- KillerCoda：一个交互式学习平台，提供 Kubernetes 动手实验，让用户在沙箱环境中练习部署、管理和排查 Kubernetes 集群。

### **你空闲时间做什么？**

空闲时，我一头扎进不断演进的技术世界，热切地跟进最新进展，动手试验新工具和新特性。

跟上行业脉搏对我来说是种乐趣。我通过大量阅读技术博客、收听有洞见的播客、在论坛和社交媒体上与开发者热烈讨论来保持更新。

但生活不只有屏幕和键盘！我也从户外的简单乐趣中获得极大愉悦。无论是在自然美景中徒步、沿风景路线骑行，还是只是在公园里享受宁静，我都很珍惜与周围世界连接的时刻。

对我而言，在对技术的热情与户外活动带来的恢复力之间找到平衡至关重要。正是这种平衡为我的创造力提供燃料，让生活既充实又完整。

### **如你所知，Kubernetes 今年十岁了。对于未来十年，你最期待什么？**

在 Kubernetes 庆祝其非凡的十年历程之际，我对这项突破性技术在未来十年会带来什么充满期待。

最让我兴奋的一点，是 Kubernetes 作为容器编排事实标准会继续演进。随着它变得更成熟、更健壮，我设想它在塑造云原生计算的未来上会扮演越来越核心的角色。

此外，我渴望看到 Kubernetes 走出传统 IT 领域、扩散到更多场景。

我还预期 Kubernetes 生态会取得重大进展：新工具、新技术、最佳实践不断涌现，进一步简化和增强容器化应用的部署与管理。

同时，我也为 Kubernetes 在机器学习、人工智能和数据分析等领域推动下一波创新而兴奋。通过提供一个可扩展、灵活的平台来运行这些负载，Kubernetes 将帮助组织释放有价值的洞察、驱动变革。

总的来说，我相信 Kubernetes 会继续站在云原生革命的前沿，为世界各地的组织开启一个敏捷、可扩展、高效的新时代。下一个十年将是一段激动人心的创新与发现之旅，我迫不及待想参与其中。

### **对于刚刚开始 Kubernetes 认证之路的人，你有什么建议或技巧？**

对任何踏上 Kubernetes 认证之旅的人，以下几点值得记住：

1. **打好基础**：深入掌握 Pod、Deployment、Service 等核心 Kubernetes 概念，它们是整段旅程的积木。
2. **动手实践**：卷起袖子干！搭自己的集群、部署应用，沉浸在 Kubernetes 的真实挑战里。
3. **读官方文档**：用 Kubernetes 官方文档做深入学习。
4. **接入社区**：连上各处 Kubernetes 社区，寻求建议、分享经验，享受同好之间的情谊。在一起我们更强！
5. **跟上节奏**：把手指搭在 Kubernetes 的脉搏上。关注最新活动、收听有洞见的播客，用最新动态保持领先。旅程在演进，你也是。

### **今天云原生生态早已不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？**

是的，我在考虑 [Prometheus](https://www.cncf.io/training/certification/pca/)、[Istio](https://www.cncf.io/training/certification/ica/)、[Cilium](https://www.cncf.io/training/certification/cca/)、[GitOps](https://www.cncf.io/training/certification/cgoa/) 和 [Argo](https://www.cncf.io/training/certification/capa/) 的认证。

### **你最初是怎么进入云原生和 Kubernetes 领域的？**

我对云原生技术和 Kubernetes 的着迷，始于在快速演进的 IT 格局中对知识与创新的追求。容器化和编排所承诺的可能性吸引了我，于是我踏上旅程，去探索云原生架构的变革潜力。

在技术之旅之外，我也被充满活力的 Kubernetes 社区吸引。我与同好交流、参加论坛、出席 Meetup、为开源项目做贡献。社区的协作精神激励我分享知识、寻求指导、拥抱持续学习。

### **还有什么想补充的？**

CNCF 社区持续产出卓越成果，在云原生领域培育创新与协作。他们的活动提供了宝贵的学习与交流机会，把全球的行业专家和爱好者聚在一起。通过 KubeCon 和 CloudNativeCon 这样的活动，CNCF 社区展示云原生技术的最新进展与最佳实践，激励开发者突破可能性的边界。凭借多样的项目组合与活跃的生态，CNCF 继续引领塑造云原生计算的未来。

如果你想成为像 Khushboo 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

## 总结

- **入门路径可复制**：2018 年从一个「单体迁微服务」的真实项目切入，边踩坑边学，比先啃完文档再动手更有效——她自己把「从零安装」列为最有价值的一课。
- **认证的价值在于验证与网络**：她的表述相当克制——提升前景、验证技能、接入专业网络，而没有把认证等同于能力本身。
- **学习资源分层清晰**：书打概念（《Kubernetes Up & Running》）、官方文档查权威细节、课程补结构化、KillerCoda 补动手。四类资源各司其职，不要用一类替代另一类。
- **技术栈是一条闭环而非清单**：调度、流量、交付、指标、日志、遥测协议各占一环，缺一环平台就不完整。
- 这是访谈而非技术文，适合当学习路线参考；她给出的认证建议与资源推荐可以直接照做，但对具体技术取舍不必当权威结论。
