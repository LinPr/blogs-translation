# ClickHouse 的 HIPAA 与 PCI 合规：自助部署正式可用

> 原文标题：HIPAA and PCI Compliance at ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-self-service-hipaa-pci-compliance
> 发布日期：2025-08-05
> 原文作者：Leticia Webb

---

## 核心要点

- ClickHouse Cloud 的 **HIPAA 与 PCI 自助部署现已正式 GA**（2025-08-05），Enterprise 组织可在控制台自行开通，无需再走人工工单。
- ClickHouse 按 HIPAA **Security Rule** 建立了合规计划，覆盖管理性与技术性防护措施，并把合规要求一路下推到云厂商的硬件层。
- PCI 侧遵循 **PCI DSS Level 1 Service Provider** 这一最高等级要求，保护支付卡数据在存储、处理、传输各环节的安全。
- 合规环境在既有安全框架之上额外提供：与其他类型负载的**更强隔离**、加固的访问控制、细粒度审计。
- 独立第三方审计已完成，**SOC 2 Type II + HIPAA 与 PCI Level 1 Service Provider AOC** 可在 [Trust Center](https://trust.clickhouse.com) 下载。

## 导读

这篇公告回答的是「在 ClickHouse Cloud 上处理医疗与支付数据，合规上要做什么、现在能自己做什么」。结论分两层：资质层面，ClickHouse 已拿到 HIPAA 与 PCI DSS Level 1 的适用资质，并通过独立审计把证据公开在 Trust Center；操作层面，Enterprise 组织不必再等销售走流程——HIPAA 用户在组织页面申请 BAA，PCI 用户打开 PCI 合规开关，之后把服务部署到已认证的云厂商与区域即可。文中还说明了「性能与保护不冲突」这一产品定位，以及这些专用环境在隔离、访问控制、审计上的额外强化。

---

我们 ClickHouse 团队很高兴分享一个好消息：**HIPAA 与 PCI 的自助部署现已在 ClickHouse Cloud 正式可用（generally available）**！这是一项关键变化，让客户能够从容、有信心地管理其至关重要的数据安全需求。

### 保护健康信息

《健康保险流通与责任法案》（Health Insurance Portability and Accountability Act，HIPAA）是美国法律的一块基石，专门用于保护最敏感的医疗信息。这里说的是**电子受保护健康信息（electronic protected health information，ePHI 或 PHI）**，涵盖与患者过去、现在或未来的健康状况、医疗服务的提供或相关付费有关，且可与个人身份关联的任何信息。HIPAA 既对**受覆盖实体（covered entities）**（如医生、医院和健康计划）提出要求，也对它们的**业务伙伴（business associates）**（像 ClickHouse 这样帮助受覆盖实体及其他业务伙伴处理这些关键数据的组织）提出要求。ClickHouse 围绕 HIPAA 的 [Security Rule](https://www.hhs.gov/hipaa/for-professionals/security/index.html) 建立了一套合规计划，确保我们提供有力的管理与技术保障，并与云服务商协作，把合规性一直落实到硬件层。

> 💡 **译注**：为什么这里要强调「业务伙伴」？HIPAA 的责任并不随数据交给第三方而消失——受覆盖实体把 PHI 交给云厂商处理时，必须与之签署业务伙伴协议（BAA），并由对方承担同等的安全义务。所以 ClickHouse 说自己「围绕 Security Rule 建立合规计划」，实际含义是它愿意以业务伙伴身份承担法律责任，这也是后文「在组织页面申请 BAA」这一步存在的原因：没有 BAA，再强的技术隔离也不构成 HIPAA 合规。

### 保护支付卡数据

支付卡行业数据安全标准（Payment Card Industry Data Security Standards，[PCI DSS](https://www.pcisecuritystandards.org/standards/pci-dss/)）由 PCI 安全标准委员会制定，是一套用于在**支付卡数据**存储、处理和传输过程中加以保护的强健标准。在 ClickHouse，我们严格遵循 PCI DSS 中要求最严的 Level 1 服务提供商（Service Provider）要求，确保客户敏感的持卡人数据始终安全。

## 性能与保护并存

ClickHouse 让客户能够以极快的性能大规模存储和处理 ePHI 与支付卡数据。目前正在享受我们 HIPAA 服务之速度、效率与安全的客户，包括制药领域的先行者、突破性的医学研究机构、创新的用户互动服务、细致的客户管理业务、前沿的人工智能以及稳健的安全服务，它们共同支撑着医疗健康行业。我们的 PCI 客户则是反欺诈服务中时刻警觉的英雄——在那里每一毫秒都至关重要！我们花力气去理解客户最需要的安全特性，确保他们托付给我们的数据持续得到隐私与安全保护。在原本已相当扎实的安全框架之外，这些专用环境还提供与其他工作负载类型更强的隔离、加固的访问控制以及细粒度的审计，带来完全的透明度和掌控力。

我们并没有止步于此！我们与一家可信赖的安全与合规顾问合作，对我们的环境做了独立审计，结果令我们引以为傲。我们的 SOC 2 Type II + HIPAA 以及 PCI Level 1 Service Provider AOC（审计证明书）是我们对卓越与合规之承诺的明证，可在我们的 [Trust Center](https://trust.clickhouse.com) 直接下载。我们鼓励客户查阅我们的[安全共担责任模型](https://clickhouse.com/docs/cloud/security/shared-responsibility-model)，从中挑选契合自身独特需求的安全控制项，从而构建完整的安全态势。

能在最严苛、最不可妥协的隐私与安全要求上成为您首选的服务提供商，是我们的荣幸。我们在此支持您的成功。

## 掌控权就在指尖

对于拥有 **Enterprise** 组织的 ClickHouse 客户，通往安全数据的路径如今变得异常简单直接！

HIPAA 客户可以直接在控制台的 Organization 页面上申请业务伙伴协议（Business Associate Agreement，BAA）。完成之后，即可放心地把 HIPAA 服务部署到已认证的云厂商与区域，明确知道自己的医疗数据处于合规环境中。

PCI 客户只需在控制台的 Organization 页面上启用 PCI 合规功能，就能顺畅开通 PCI 服务。PCI 服务可部署到我们已认证的云厂商与区域，随时保护您的支付数据并维持合规。

想进一步了解我们目前支持的 HIPAA 与 PCI 云厂商和区域，请务必访问这份完整的[受支持云区域](https://clickhouse.com/docs/en/cloud/reference/supported-regions)页面。数据安全的未来已经到来！

---

## 总结

- **合规能力从「找销售」变成「点开关」**：HIPAA 走 BAA 申请，PCI 走合规功能开关，两者都在控制台的 Organization 页面完成，面向 Enterprise 组织。
- **资质是分层的**：HIPAA 对应 Security Rule 下的业务伙伴义务，PCI 对应 PCI DSS Level 1 Service Provider——后者是 PCI 体系里要求最高的一档，不是「做了加密就算合规」。
- **凭证可自证**：SOC 2 Type II 与两份 AOC 都在 Trust Center 公开，采购与安全评审可以直接取用，不必单独走问卷。
- **合规环境不是普通环境的别名**：它额外做了负载隔离、访问控制加固与细粒度审计，代价通常是可选区域更少，部署前要对照受支持区域页确认。
- **责任仍在共担**：平台侧提供合规底座，账号内的访问策略、密钥管理与查询审计仍由客户自己配置，参考 shared responsibility model 才不会漏项。
