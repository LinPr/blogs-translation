# CNCF 将 Harbor 纳入 Sandbox

> 原文标题：CNCF to host Harbor in the Sandbox
> 原文链接：https://www.cncf.io/blog/2018/07/31/cncf-to-host-harbor-in-the-sandbox/
> 发布日期：2018-07-31
> 原文作者：Kristen Evans

---

## 核心要点

- 2018 年 7 月 31 日，CNCF 接纳 Harbor 进入 [Sandbox](https://www.cncf.io/sandbox-projects/)——面向早期与演进中云原生项目的层级。
- Harbor 是一个开源云原生 registry，能力是「存储、签名、扫描」三件事：它在开源 Docker Distribution 之上补齐了用户通常必需的功能——安全、身份与管理，并支持镜像在多个 registry 之间复制。
- 当时 GitHub 上已有 4,600+ star；相比 Distribution，Harbor 额外提供漏洞分析、基于角色的访问控制（RBAC）、活动审计等企业侧能力。
- 项目由 VMware 创建，创始人张海宁（Haining Henry Zhang）强调进 CNCF 的意义是「中立家园」——新关键特性需要开放协作，而不是由单一厂商主导。
- 用户名单里既有 CNCF 会员（Caicloud、中国移动、JD.com、Pivotal、Rancher、腾讯云、Tenxcloud、Wise2c），也有非会员（OnStar Shanghai、Talking Data、TrendMicro 等）——这是当时中国区采用度的一个横切面。
- 项目的 TOC 赞助人为 Quinton Hoole 与 Ken Owens。

## 导读

这是一篇 Sandbox 层级的接纳公告，回答的问题是「Harbor 到底补了容器生态的哪一环」。答案是交付链路的最后一公里：Kubernetes 解决了「怎么跑容器」，但镜像从哪来、谁签过名、里面有没有已知漏洞、谁能推谁能拉，这些问题原先只能靠厂商私有 registry 或裸的 Docker Distribution 硬凑。Harbor 的定位就是在开源 Distribution 之上补齐这些企业必需项，再把自己交给一个中立基金会。读完你能理解 Harbor 与 Distribution 的分层关系、它为什么在 2018 年只能进 Sandbox，以及「中立家园」这句话对一个由单一厂商创建的基础设施项目意味着什么。

---

今天，[云原生计算基金会](http://www.cncf.io/)（CNCF）接纳[Harbor](https://goharbor.io/)——一个云原生 registry——进入 CNCF [Sandbox](https://www.cncf.io/sandbox-projects/)，这是面向早期阶段与演进中云原生项目的家园。

下图示意 Harbor 相对开源 Distribution 多出来的那几层：

{{< figure src="/images/posts/cncf/027-cncf-to-host-harbor-in-the-sandbox/01-layers.svg" caption="Distribution 只负责按协议存取 manifests 与 blobs；Harbor 在它之上叠了治理能力（签名、扫描、复制）与控制面（多租户、RBAC、审计），最终把内容落到本地文件系统或对象存储上。" >}}

Harbor 项目是一个开源云原生 registry，用于存储、签名与扫描内容。它由 [VMware](https://www.vmware.com/) 创建，通过补充用户通常需要的功能——例如安全、身份与管理——来扩展开源的 Docker Distribution，并支持镜像在 registry 之间复制。该项目在 GitHub 上有 4,600 多颗星，还提供漏洞分析、基于角色的访问控制、活动审计等高级安全特性。

> 💡 **译注**：这里必须把 Distribution 与 Harbor 的分层关系讲清楚，否则容易误以为两者是竞品。Docker Distribution（即 `registry` 那个开源实现）只做一件事：按 OCI Distribution 规范接收与分发 blobs 和 manifests，它本质上是一个「带鉴权的对象存储前端」，没有 UI、没有项目管理、没有漏洞扫描、也没有跨站复制。Harbor 不改协议，而是在它之上加了一层控制面：项目（project）作为多租户边界，RBAC 决定谁能推拉，镜像签名（Notary）与漏洞扫描（早期集成 Clair）决定「这个镜像能不能被信任」，replication 决定多集群、多云之间怎么同步。所以正确的理解是 Harbor = Distribution + 企业治理层，升级 Harbor 时底层 registry 的存储布局仍然兼容，这也解释了为什么它能以相对小的代价被大量企业采用。

「容器 registry 对健康的云原生环境至关重要，企业需要一个受信任的 registry 所提供的安全性、功能、灵活性与可移植性，」VMware 创新与推广技术总监、Harbor 项目创始人张海宁（Haining Henry Zhang）说。「我们非常高兴 Harbor 能进入一个中立的家园，它能促进开放协作——这对于创造新的关键特性极为重要。这个项目将极大受益于 CNCF 蓬勃发展的社区所做的贡献。」

Harbor 的用户包括 CNCF 会员 Caicloud、中国移动、JD.com、Pivotal、Rancher、腾讯云、Tenxcloud 与 Wise2c，以及 OnStar Shanghai、Talking Data、TrendMicro 等。

该项目的 TOC 赞助人包括 [Quinton Hoole](https://twitter.com/quintonhoole) 与 [Ken Owens](https://twitter.com/kenowens12)。

CNCF Sandbox 是早期项目的家园。关于 CNCF 项目成熟度层级的进一步说明，请参阅我们列出的[毕业标准](https://github.com/cncf/toc/blob/master/process/graduation_criteria.adoc)。

## 总结

- 分层关系比功能列表更重要：Distribution 是协议实现（存与取），Harbor 是在其上补治理层（多租户、RBAC、签名、扫描、复制）。评估 registry 方案时先问「谁在做认证与漏洞判定」，答案决定它能否进生产。
- 进 Sandbox 而非孵化/毕业，说明 2018 年 TOC 认定它「有用但生态与管理模式尚未定型」。实际落地时要有心理准备：高可用部署、后端存储选型（对象存储 vs 文件系统）、扫描器的漏洞库更新策略都得自己设计。
- 「中立家园」不是公关辞令：由单一厂商创建的基础设施项目，采用方最大的顾虑是路线图被厂商利益绑架。交给基金会换来的是治理权分散，代价是决策变慢——这是这类项目常见的第一道坎。
- 用户名单值得单独看：八家 CNCF 会员里中国公司占多数，说明 2018 年 Harbor 的采用重心在中国区的私有云与 Kubernetes 平台团队，而不是北美公有云用户。这解释了它后续功能演进为何偏重多租户与镜像同步。
