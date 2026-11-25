# Dapr 完成 2023 年安全审计，企业信心进一步增强

> 原文标题：Dapr completes 2023 security audit – increasing enterprise confidence
> 原文链接：https://www.cncf.io/blog/2023/09/06/dapr-completes-2023-security-audit-increasing-enterprise-confidence/
> 发布日期：2023-09-06
> 原文作者：Yaron Schneider

---

## 核心要点

- Dapr 与 ADA Logics、CNCF、OSTIF 联合完成了为期 **3 个月**的 2023 年安全审计，完整报告公开可下载。
- 审计共发现 **7 个问题**：**0 个** critical/high，**4 个** moderate、**2 个** low、**1 个** informational。
- 另有 1 个 CVE 出现在 Dapr 使用的**第三方依赖**（Avro 的 Golang 包）中，已通过升级该依赖修复。
- 截至公告发布，除 1 个被定为 low 的问题外，所有问题均已修复。
- 审计方结论是「高度正面」：Dapr 在设计层面与实现层面都遵循了安全最佳实践，整体安全态势强。
- 最值得项目跟进的一条建议是 **SLSA provenance**：Dapr 目前不生成来源证明（provenance statement），计划按审计建议用 SLSA generator 补上。

## 导读

这是一篇「审计结果公告」，但真正有信息量的不是「我们通过了审计」这句话，而是那 7 个问题分别属于哪一类。它们几乎都不是 Dapr 自身的逻辑漏洞，而是**边界问题**：信任了不该信任的下游、把外部输入整体读进内存、把未净化的参数直接交给驱动。文章按「责任归属 → 依赖 CVE → SQL 净化 → HTTP binding 的 DoS → 供应链证明」五条线索展开，把每条发现翻译成了具体的工程教训，读完之后你会更清楚用 Dapr 时哪些基础设施必须自己加固。

---

[Dapr](https://dapr.io/) 被来自各种规模企业的数千名开发者信任，用来承载他们的关键业务负载，覆盖制造业、汽车业、金融服务业等等。安全始终是 Dapr 工作的重中之重。通过与数据库、消息代理、密钥存储以及其他核心服务等云基础设施交互，Dapr 把身份与访问控制这类概念从网络层和点对点通信扩展到了更大的范围，为开发者提供了面向应用零信任安全的整体思路。而支撑这一切的前提，是 Dapr 代码库与架构具备一套成熟稳固的安全态势。

我们很高兴地宣布，Dapr 在与 [ADA Logics](https://adalogics.com/)、[CNCF](https://www.cncf.io/?s=security+audit) 以及 [OSTIF](https://ostif.org/) 为期 3 个月的联合协作之后，已完成 2023 年安全审计。完整报告与审计发现已在[此处](https://docs.dapr.io/docs/Dapr-september-2023-security-audit-report.pdf)公开。

这次审计的完成对项目而言是一个关键里程碑：它增强了所有 Dapr 终端用户对项目的信心，也为项目未来冲击毕业（graduation）阶段做好了铺垫。

## 摘要

审计方的评估结论是：*「**我们对 Dapr 的整体评估非常正面。Dapr 在设计上和实现上都遵循了安全最佳实践。Dapr 在本次审计中表现良好，展现出很强的安全态势。**」*

**关键发现**：

- ADA Logics 团队共识别出 7 个问题
- 其中没有 critical 或 high 级别的问题
- 4 个问题被定为 moderate，2 个为 low，1 个为 informational
- 在 Dapr 使用的一个第三方依赖中发现了一个 CVE；该依赖已打补丁并修复

这次安全审计非常彻底，覆盖了包含 Dapr runtime 代码的主要仓库，包括其控制平面与数据平面。其中最重要的是 Dapr 的 [components-contrib](https://github.com/dapr/components-contrib) 仓库——它包含了让 Dapr 能够连接并集成各类云基础设施服务的各种实现。截至目前，除 1 个被定为 low 级别的问题外，所有问题均已修复。

Dapr 项目的维护者及其指导委员会（steering committee）感谢 ADA Logics 团队所做的工作，并赞赏他们执行到位、态度专业的评审——包括整个过程中清晰而富有成效的沟通。

> 💡 **译注**：为什么「0 个 critical/high」仍不足以说明 Dapr 很安全？因为这类审计的覆盖面是**审计方在有限时间内选定的路径**。7 个发现有 6 个落在 components-contrib 这类「对外连接」的代码上，恰好是攻击面最宽的地方；而审计方法论（是否做 fuzzing、是否覆盖并发路径）本身决定了能挖出什么。把报告当作「一次快照 + 一份待办清单」来读，比当作「安全认证」更准确——这也是 CNCF 对毕业项目要求审计的原因：它逼项目把「没测过」的地方显式记录下来。

## 重点与经验教训

### 保护云基础设施是用户的责任

审计方提出了一个重要的点：用户应当尽其所能，保护好 Dapr 通过其组件模型（component model）所连接的核心基础设施。虽然发现的问题并不构成 Dapr 自身的攻击向量，但它揭示了一种可能：如果恶意用户获取了 Dapr 所连接底层基础设施的访问权限，并把数据修改成足以引发 OOM panic 的尺寸，就可能让 Dapr 出现内存耗尽（out-of-memory）崩溃。

### Avro 的 Golang 包中的 CVE

审计发现，由于 Dapr 一个下游依赖中的缺陷，攻击者可以通过发送精心构造的 payload 引发 OOM panic。这个问题并非由 Dapr 引起，而是由底层包的实现导致，该包已被打补丁并修复。这一发现凸显了跟踪依赖的重要性。根据审计方的说法，该漏洞的可利用性很低——它需要使用某个特定组件并且是非默认配置，此外攻击者还必须能够访问 Dapr 的 API。

### SQL 字符串净化

Dapr 的 MySQL 与 Postgres binding 在把查询参数发送给底层客户端驱动之前没有做净化处理，这可能带来 SQL 注入攻击的风险。针对这一点，相关 binding 已被打补丁并修复。

### HTTP binding 中可能的 DoS

Dapr 为用户提供了用于连接外部 HTTP 服务的 binding。审计发现，如果攻击者取得了 Dapr 所调用服务的控制权，就可以返回一个很大的响应体，该响应体会被整体读入内存，可能导致 Dapr 进程 OOM panic。该问题已被打补丁并修复。

### SLSA

[SLSA](https://slsa.dev/) 是一套安全框架，是一份标准与控制项清单，用来防止篡改、提升完整性，并保障软件包与基础设施的安全。Dapr 当前并不生成 provenance statement（来源证明）。虽然审计方审查了 Dapr 的构建过程，并认为它*「在构建平台的要求方面表现良好」*，但对项目而言，能够生成 provenance 制品仍然很重要；按照审计团队的建议，项目将着手使用 [SLSA generator](https://github.com/slsa-framework/slsa-github-generator) for GitHub Actions 来支持这一点。

---

## 总结

- **数量之外看分布**：7 个发现里没有 critical/high，且多数集中在 components-contrib 这类对外连接代码，说明风险主要来自「与外部世界打交道」的边界，而不是 runtime 内核。
- **第三方依赖是真实的攻击面**：唯一的 CVE 来自 Avro 的 Golang 包，修复方式是升级依赖。这提醒所有用 Dapr 的团队，SBOM 与依赖跟踪不是形式主义。
- **OOM 是含金量最高的一类问题**：两个 finding（底层数据被改成超大尺寸、HTTP binding 读入超大响应）本质都是「把外部输入当作可信输入」。在 Go 服务里，限制读取尺寸（`io.LimitReader`）应当成为默认习惯。
- **SQL binding 的教训很朴素**：参数在交给驱动之前就要净化，不能指望下游兜底。
- **SLSA provenance 是仍未闭合的一环**：Dapr 的构建过程得到了正面评价，但不生成来源证明意味着供应链验证链条缺一段，这也是它冲毕业时需要补的功课。
- 一句话概括：**审计的价值不在于结论好评，而在于它把「责任边界」写清楚了**——Dapr 负责自身代码与依赖，用户负责它所连接的基础设施。
