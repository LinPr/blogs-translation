# LitmusChaos 安全审计完成！

> 原文标题：LitmusChaos audit complete!
> 原文链接：https://www.cncf.io/blog/2024/08/28/litmuschaos-audit-complete/
> 发布日期：2024-08-28

---

## 核心要点

- OSTIF 公布了 **LitmusChaos** 的第三方安全审计结果：共 **16 项带安全影响的发现**，其中 **6 个漏洞**（1 严重、3 高、2 中）、**10 条加固建议**（2 中、5 低、3 信息级）。
- 审计由 **7ASecurity** 执行，形式是**白盒代码审查 + 渗透测试**，范围覆盖项目源码，目标是找出漏洞并给出后续安全投入方向的建议。
- 本次审计附带一份**针对 LitmusChaos 数据流的定制威胁模型**，定义了 **8 项威胁**，每项都给出具体攻击场景与修复建议。
- 所有与本审计相关的问题，维护者都已提供**修复证明**，并经 7ASecurity 验证后收录进公开报告。
- OSTIF 的结论是：发现的数量与严重度并不否定这个项目的安全工程水位——LitmusChaos 在功能、构建与维护上的安全实践做得不错，并祝其顺利从 CNCF 孵化项目走向毕业。

## 导读

这是一篇来自 OSTIF（Open Source Technology Improvement Fund）的审计结项通告，对象是 CNCF 孵化项目 LitmusChaos——一个面向多云平台的混沌工程平台。文章本身很短，但它给出的数字值得细看：16 项发现里 6 个是真实漏洞，其中 1 个严重、3 个高危；剩下 10 条是可落地的加固建议。更值得关注的是结论部分——审计方没有停在「发现了多少问题」，而是明确指出这些发现并不代表项目安全实践差，且所有问题都已完成修复并通过复验。读完你会知道一次开源安全审计到底产出什么、又该如何解读「严重漏洞」这个数字。

---

本文转载自 [OSTIF 博客](https://ostif.org/litmuschaos-audit-complete/)。

**OSTIF** 很高兴公布我们对 [**LitmusChaos**](https://litmuschaos.io/) 的安全审计结果。LitmusChaos 是一个面向多种云平台的开源混沌工程平台。在 [**7ASecurity**](https://7asecurity.com/) 与 [**Cloud Native Computing Foundation**](https://www.cncf.io/) 的协助下，这个项目得以持续为开发者提供安全的混沌测试环境。

## 审计过程

本次工作是一次白盒安全审查，并配合由 7ASecurity 团队执行的渗透测试。审计范围是项目的源代码，通过针对性的测试来判定未来安全投入的最佳方向，同时识别漏洞与加固建议。由于 LitmusChaos 的职能是充当软件开发生命周期的「试验场」（具体来说就是混沌工程），持续对它做安全审查与测试就非常重要。这个项目的职能本身就带来了很大的攻击面，因此很难防守。威胁模型的关注点放在系统整体流程、供应链攻击与部署环境上，用来判定 LitmusChaos 在多个云平台上的功能安全性。

> 💡 **译注**：为什么一个「测试工具」的攻击面反而更大？因为要往别人的集群里注入故障，LitmusChaos 必须持有跨命名空间甚至集群级的 RBAC 权限、拉起特权容器、并能操纵网络与 Pod 生命周期。这意味着它一旦被攻破，攻击者拿到的不是普通业务 pod 的权限，而是一套现成的、被信任的故障注入框架——可以直接用来打瘫目标集群。这也正是威胁模型要把供应链与部署环境单列出来的原因：Chaos 平台的信任边界比它的功能边界宽得多。

## 审计结果

- **16 项带安全影响的发现**
  - **6 个漏洞**——1 严重、3 高、2 中
  - **10 条加固建议**——2 中、5 低、3 信息级
- **针对 LitmusChaos 数据流的定制威胁模型**
  - 定义了 **8 项**对本项目的威胁，并附详细攻击场景与修复建议
- **关于 LitmusChaos 未来安全加固的建议**

审计报告强调：尽管本次审计的发现数量与严重程度都不低，LitmusChaos 的安全工作仍然实现得相当扎实，这在其功能、构建与维护上都有正面体现。LitmusChaos 的维护者已针对本审计涉及的所有问题提供了修复证明，这些修复由 7ASecurity 验证，并可在审计报告中查阅。

第三方安全审计带来的不只是量化的结果，还会沉淀出文档、洞察与建议，帮助项目维护者规划未来的安全工作，以及版本发布与生命周期安排。OSTIF 祝愿 LitmusChaos 在通过 CNCF 孵化项目计划走向毕业的路上一路顺利。

## 致谢

**感谢**让本次工作得以完成的个人与团体：

- LitmusChaos 维护者与社区——特别感谢 Umasankar Mukkara、Amit Das、Karthik Satchitanand、Prithvi Raj、Saranya Jena、Sarthak Jain、Shovan Maity、Vedant Shrotria、Namkyu Park、Sayan Mondal、Hrishav Kumar、Sahil Kumar 与 Udit Gaurav
- 7ASecurity——Abraham Aranguren、Daniel Ortiz、Dariusz Jastrzębski、Miroslav Štampar 与 Szymon Grzybowski
- Cloud Native Computing Foundation

审计报告可[**在此**](https://ostif.org/wp-content/uploads/2024/08/LIT-01-LitmusChaos-Audit-Report-Public-RC1.1-1.pdf)阅读。

7ASecurity 的博客可[**在此**](https://7asecurity.com/blog/2024/08/7asecurity-completes-litmuschaos-audit/)阅读。

全世界都在依赖开源软件。如果你有兴趣为这项关键工作提供资金支持，请联系 amir@ostif.org。

## 总结

- **数字要连起来读**：16 项发现中 6 个是漏洞、10 条是加固建议。把「1 个严重漏洞」单独拎出来容易误判风险——关键在于它是否可远程触发、是否需要高权限前置条件，而这些细节只在报告的威胁模型章节里。
- **威胁模型的产出比漏洞清单更耐用**。8 项威胁附带攻击场景与修复建议，是维护者在后续每个版本里都能复用的检查表，而具体漏洞修完就结束了。
- **「修复已复验」是这类审计通告里最该看的一句**。维护者提供修复证明、审计方验证、证明随报告公开，这三步构成闭环；缺任何一环，审计就只是清单而非改进。
- **混沌工程平台属于高权限组件**，应视同 CI/CD 凭据一样管理：限制其 RBAC 范围、隔离其运行集群、锁定其镜像来源。审计建议里的「供应链攻击」指向的正是这条链路。
- 一句话概括：这次审计的价值不在于证明 LitmusChaos「有问题」，而在于把一个高权限平台的风险点写成了可执行的清单，并且已经全部关闭。
