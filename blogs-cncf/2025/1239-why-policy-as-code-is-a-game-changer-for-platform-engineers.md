# 为什么 Policy as Code 对平台工程师是一场变革

> 原文标题：Why Policy as Code is a Game Changer for Platform Engineers
> 原文链接：https://www.cncf.io/blog/2025/07/08/why-policy-as-code-is-a-game-changer-for-platform-engineers/
> 发布日期：2025-07-08

---

## 核心要点

- Policy as Code（PaC）把策略写成代码并放进版本控制，让「谁在什么时候改了哪条规则」变成可查的提交历史，这是审计与排障的基础。
- PaC 与 IaC 是互补关系而非替代：IaC 提供自动化，PaC 提供护栏，两者合起来才撑得住开发者自助服务。
- 把检查左移到开发阶段（提交即校验），问题在进入生产之前就反馈给开发者，比事后救火便宜得多。
- 手工执行策略在基础设施规模增长后不可持续；PaC 让策略管理随环境数量线性扩展，而不需要线性增加人力。
- 合规要求（GDPR、HIPAA、PCI-DSS）可以翻译成代码，把「证明合规」从人工核对变成自动化检查。
- 作者用 Kyverno 作为落地 PaC 的代表项目。

## 导读

平台工程的核心矛盾是：既要给开发者自助能力，又不能让他们把集群搞坏。作者的答案是 Policy as Code——把安全、合规、命名、资源限制这些约束写成代码，让它们跟着 IaC 流水线一起走，而不是躺在 Confluence 文档或某位架构师的记忆里。本文是篇观点短文，没有代码也不谈实现细节，但把 PaC 带来的七个具体收益挨个过了一遍。读完你能判断自己团队现在卡在哪一环：是检查太晚、还是根本没人执行。

---

平台工程师们，我们来聊聊一个正在彻底改变内部开发者平台构建与管理方式的根本性转变：Policy as Code（PaC，策略即代码）。这不是又一个流行词，它是构建可扩展、安全、高效运营体系的关键，也是让开发者真正被赋能的关键。我们开始吧！

### **用更快的反馈赋能开发者**

PaC 能显著改善开发者体验。把策略检查放到开发流程的早期（即「左移」，shifting left），开发者能即时得到潜在问题的反馈。这阻止了问题流入生产环境，也降低了心智负担，让他们专注于创新，而不是被合规的麻烦事缠住。

### **实现安全的自助服务**

平台工程的核心是给开发者自助能力。基础设施即代码（IaC）提供了自动化，而策略即代码（PaC）提供了关键的护栏。开发者可以在既定的「黄金路径」（golden path）内申请资源、部署应用，在保持敏捷的同时不牺牲安全性或合规性。

> 💡 **译注**：为什么 IaC 单独存在时不够？因为 IaC 只保证「你写什么就创建什么」，它不判断「你写的这个东西该不该被创建」。一个开发者完全可以用 Terraform 起一个公网可访问、无加密的 S3 桶——语法合法、执行成功、IaC 尽职了。PaC 补的正是这一层判断：它把「不许明文存储」「不许开 0.0.0.0/0」这类组织约束变成可执行的检查，插在 IaC 的执行路径上。所以 IaC 解决的是效率，PaC 解决的是效率放开之后的安全边界，两者缺一，自助服务要么慢要么危险。

### **获得前所未有的透明度**

以代码形式编写的策略存放在版本控制里，形成清晰的变更历史。这种可审计性对排障和证明合规至关重要。代码本身就是面向所有利益相关方的透明化说明。

### **提升效率与可扩展性**

手工执行策略是不可持续的。PaC 自动化了策略管理，让你能在基础设施不断增长的情况下高效管理策略，而不必增加人工投入。

### **确保环境一致与标准化**

跟配置漂移（configuration drift）和那句令人害怕的「在我机器上是好的」说再见。PaC 让你把最佳实践、配置标准和架构模式写成代码，并在所有环境中强制执行。这带来了更少的意外和更可预测的开发环境。

### **自动化治理与安全**

不用再靠手工检查清单和散落各处的脚本，PaC 把治理与合规规则直接嵌入流水线。自动化执行安全策略、资源限制和命名规范，既省下时间，也降低了出错风险。

### **加固安全态势**

PaC 是主动防御的有力工具。把安全配置、访问控制和数据处理要求定义成代码，并自动强制执行。这能大幅减少错误配置，从整体上强化安全性。

### **轻松简化合规工作**

合规不必成为瓶颈。把 GDPR、HIPAA、PCI-DSS 这类复杂法规要求翻译成代码，就得到了一种可审计、自动化的方式来确保符合标准。

### **平台的未来是 Policy as Code**

Policy as Code 是有效平台工程的基础构件。通过采纳 PaC，你可以构建出健壮、合规、对开发者友好的平台，在保持必要控制与治理的同时加速创新。

Policy as Code 就是正在发生的未来，而 [Kyverno](https://github.com/kyverno) 这样的项目可以帮助你落地它。

### **进一步了解平台工程**

- [Platform Engineering for Cloud Teams – DZone](https://dzone.com/articles/platform-engineering-for-cloud-teams)
- [The Guide to Platform Engineering: 7 Steps to Get It Right | Pulumi Blog](https://www.pulumi.com/blog/the-guide-platform-engineering-idp-steps-best-practices/)
- [What is Policy as Code (PaC)? | Wiz](https://www.wiz.io/academy/policy-as-code)
- [Best practices to work with a platform engineering team – Port IO](https://www.port.io/blog/work-with-platform-engineering-team)
- [What is Policy as Code (PaC)? – CrowdStrike](https://www.crowdstrike.com/en-us/cybersecurity-101/cloud-security/policy-as-code/)
- [What Is Policy-as-Code? – Palo Alto Networks](https://www.paloaltonetworks.com/cyberpedia/what-is-policy-as-code)

---

## 总结

- **PaC 的价值不在「写策略」，而在「策略有了生命周期」**：版本控制带来变更历史，变更历史带来可审计与可回滚，这才是它区别于一堆散落脚本的根本。
- **与 IaC 的分工要讲清**：IaC 负责「把资源创建出来」，PaC 负责「判断这次创建是否越界」；只上 IaC 等于给了自助能力却没收护栏。
- **左移的收益是可量化的**：检查越靠前，修复成本越低；等到生产环境才发现策略违规，代价是回滚加事故复盘。
- **适用边界**：PaC 适合那些「有明确是非判断」的规则（命名规范、资源上限、加密要求、镜像来源），不适合需要人工权衡的架构决策；把模糊判断硬写成策略，只会让开发者绕路。
- **落地建议**：先挑一条高频、低争议的规则（例如禁止 `latest` 镜像标签）作为试点，跑通「策略代码 → CI 校验 → 准入拒绝」的链路，再逐步扩面。

一句话概括：PaC 让平台团队从「人肉守门」变成「规则运营」，这是自助服务能放开的唯一前提。
