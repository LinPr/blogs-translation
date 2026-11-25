# 谢谢你，Equinix Metal：CNCF 社区与裸金属集群道别

> 原文标题：Thank You, Equinix Metal: The CNCF Community Bids Farewell to the Bare Metal Cluster
> 原文链接：https://www.cncf.io/blog/2025/06/04/thank-you-equinix-metal-the-cncf-community-bids-farewell-to-the-bare-metal-cluster/
> 发布日期：2025-06-04

---

## 核心要点

- CNCF Community Cluster 将于 **2025 年底**正式退役，原因是 Equinix Metal 关停业务，支撑社区计划的能力同步退出。
- 该集群 2016 年由 Packet（后被 Equinix 收购并更名为 Equinix Metal）提供，近十年间以 x86 与 ARMv8 裸金属服务器免费服务 CNCF 项目。
- 服务对象是 CNCF Community Infrastructure Lab（CIL）：覆盖软件构建、CI/CD 流水线、规模测试与演示，节点分布在纽约、硅谷、阿姆斯特丹与东京。
- 退出时间表分三步：**2025-09-30** 前项目自行迁移资源，**2025-11-21** 当周 CNCF 清空剩余资源，**2025-12-31** 完全退役。
- 维护者仍可通过 CNCF ServiceDesk 申请云基础设施，替代来源包括合作伙伴 Oracle 等。

## 导读

这是一封告别信，也是一份运维通知——作者是 CNCF 的 Daniel Krook 与 Ihor Dvoretskyi，宣布 Community Cluster 将在 2025 年底关停。文章中段有一句容易被忽略的信息：这块免费裸金属资源近十年来支撑的不只是云原生项目，还有大量云原生之外的开源工作。对仍然把负载放在这个集群上的维护者来说，真正需要执行的是文末那张三步时间表；对其他人来说，这篇记录的是一段「厂商免费提供基础设施给开源」的模式如何随供应商业务收缩而终结。

---

致我们了不起的开源社区：

今天，我们宣布 [CNCF Community Cluster](https://github.com/cncf/cluster) 将于 2025 年底**退役**。随着 Equinix Metal 关停其服务，对我们这类社区计划的支持也在逐步退出。因此，我们将开始对集群服务执行**优雅关停**。这虽然标志着集群的终点，但我们满怀感激地回望过去，也乐观地展望云原生开源基础设施的未来——通过我们合作伙伴 [Oracle](https://www.cncf.io/blog/2024/02/02/oracle-oci-credits-are-now-available-to-cncf-projects-here-is-what-you-need-to-know/) 等提供的替代方案继续前行。

**支持开源的一段遗产**

CNCF Community Cluster 于 2016 年启动，是一项开创性的计划，由我们在 Packet（后被 Equinix 收购并更名为 Equinix Metal）的伙伴与朋友促成。你可以在[最初的公告](https://www.cncf.io/announcements/2016/08/23/cncf-offers-open-source-developers-free-access-to-its-1000-node-server-community-cluster/)以及那个时期的 [Equinix Metal 案例研究](https://deploy.equinix.com/customers/cncf/)中回顾它的历史。

近十年来，**CNCF Community Infrastructure Lab（CIL）**为开源开发者提供了免费使用前沿计算资源的机会，加速了云原生技术的进展。通过提供 x86 与 ARMv8 裸金属服务器，它支撑了从软件构建、CI/CD 流水线到规模测试与演示的一系列关键工作流。Equinix Metal 的全球基础设施——包括纽约市、硅谷、阿姆斯特丹和东京——让维护者能够按需运行工作负载，享受大型云厂商级别的自动化与一致性，同时不受虚拟化约束。

> 💡 **译注**：裸金属在这里不是「更快的云主机」这么简单。CI 里大量场景——嵌套虚拟化、DPDK/SR-IOV 网络、eBPF 与内核模块测试、本地 NVMe 的 IOPS 基准——在虚拟机上要么跑不了，要么数据不可信。这也是为什么这批资源一旦消失，受影响的不是「有没有机器可用」，而是「某些类别的测试还能不能做」。

**向 Equinix Metal 致以最深的谢意**

我们向 Packet 与 Equinix Metal 团队多年来的慷慨支持表示诚挚的感谢。这些免费可用的基础设施赋能了远超云原生范畴的无数开源项目，推动了创新，让维护者得以突破边界。没有他们的贡献，这一切都不可能实现。同时，特别感谢 Zachary Smith 与 Ed Vielmetti 在 CNCF 中给予的支持。

**展望未来：维护者的替代基础设施**

虽然 CNCF Community Cluster 正在关停，CNCF 项目维护者仍然可以使用云基础设施资源。如果你的项目需要算力，可以通过 CNCF ServiceDesk 申请服务：

🔗 [CNCF Project Services & Hosted Tools](http://contribute.cncf.io/resources/project-services/hosted-tools/#cloud-infrastructure)

**CNCF Community Cluster 将按以下时间表分阶段退出：**

- 项目应在 **2025 年 9 月 30 日**前关停并将资源迁移至替代云平台（替代方案见上文）。
- CNCF 工作人员将在 KubeCon North America 之后的一周内清空所有剩余资源，该周截止于 **2025 年 11 月 21 日**。
- CNCF Community Cluster 将于 **2025 年 12 月 31 日**完全退役。

开源生态的繁荣依靠韧性、协作与互助。虽然这一章已经合上，我们仍然致力于帮助维护者找到继续创新所需的资源。

衷心感谢 Equinix Metal，以及所有推动云原生版图向前发展的维护者。

💙 CNCF 团队

---

## 总结

- **关停原因是上游消失，不是项目失败**：Community Cluster 的寿命与 Equinix Metal 这项业务绑定，供应商退出即计划终止，这也是单一赞助模式的结构性风险。
- **要执行的是时间表**：9 月 30 日前自行迁移、11 月 21 日当周剩余资源被清空、12 月 31 日彻底退役。错过第一步意味着资源会被直接删除，没有缓冲。
- **替代路径已给出**：CNCF ServiceDesk 与 Oracle 等合作伙伴的云资源，但需要项目主动申请，不是自动续期。
- **损失的具体能力**：x86/ARMv8 裸金属带来的嵌套虚拟化、内核与 eBPF 测试、真实 IOPS 基准，在虚拟化环境里难以等价替代。
- **值得记住的模式**：2016 年至今近十年的免费基础设施，是云原生生态早期能快速扩张的隐性条件之一。
