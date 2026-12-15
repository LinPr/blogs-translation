# ClickHouse Workload for Microsoft Fabric：OneLake 上的亚秒级分析，现已进入公开预览

> 原文标题：ClickHouse Workload for Microsoft Fabric: sub-second analytics on OneLake, now in public preview
> 原文链接：https://clickhouse.com/blog/clickhouse-for-microsoft-fabric
> 发布日期：2026-09-29
> 原文作者：Alex Francoeur and Aditya Chidurala

---

## 核心要点

- ClickHouse Workload for Microsoft Fabric 进入**公开预览**，可从 [Fabric workload hub](https://app.fabric.microsoft.com/workloadhub) 安装，本质是给 OneLake 加的一层加速层，OneLake 始终是唯一事实来源。
- 在工作区里创建一个 ClickHouse item，就会用你的 Microsoft Entra 账号在 Microsoft Azure 上开通一个**专用的 ClickHouse Cloud 服务**，自带试用额度。
- 查询走**独立计费**的 ClickHouse Cloud 算力，因此 agent 与应用负载永远不会与你的 Power BI capacity 抢资源。
- 同步通过 [ClickPipes](https://clickhouse.com/docs/integrations/clickpipes) 完成——与 S3、Azure Blob Storage 的对象存储管道同一套受管摄取机制；数据在 Azure 内部流转，**没有出口流量费用**。
- 公开预览阶段同步是**时点快照**，不收摄取费用；保存的查询是**个人级**的（不共享）。
- 下一步路线图包括：写回 OneLake、持续复制、权限同步、Private Link 私有网络，以及全文检索 / 向量检索 / 物化视图的原生体验。

## 导读

对已经落在 Microsoft Fabric 上的数据团队来说，「数据放哪儿」已经不是问题——它就在 OneLake 里，被治理、被统一。真正的问题是：当 AI agent 开始以人类分析师团队根本产生不了的并发量去查这些数据、并且期望毫秒级返回时，该怎么办？现成的答案是各种绕路方案——在既有引擎里预制聚合管道、自建缓存层、或者在 Fabric 旁边再跑一个外部数据库然后手写 ETL 喂它。这些都能用，但每一项都是在平台之外多出来要建设、要加固、要维护的基础设施。ClickHouse Workload for Microsoft Fabric 就是针对这个缺口做的：把 ClickHouse 作为原生 workload 直接放进你的 Fabric 工作区，而本文讲清了它能做什么、底层怎么实现、以及接下来还会补什么。

---

<iframe width="768" height="432" src="https://www.youtube.com/embed/xFJkRs0og1c" frameborder="0" allowfullscreen></iframe>

对大多数用 Microsoft Fabric 的数据团队来说，「数据住在哪儿」这个问题已经有答案了：它在 OneLake 里，被治理、被统一。更难的问题是：当一个 AI agent 开始查询这些数据、并且期望毫秒级拿到答案、还要以任何分析师团队都不可能产生的并发量来查时，该怎么办。实时交互式仪表盘和面向客户的应用带来同样的压力；而 agent 只是更快地撞上这个压力。

如果你去问今天跑 Fabric 的团队怎么处理这类负载，你会听到各种绕路方案：在既有引擎里做预聚合管道、自建缓存层，或者在 Fabric 旁边再跑一个外部数据库、用手写 ETL 喂它。每一种都能用，而每一种都是在平台之外多出来要建设、要加固、要维护的基础设施。

ClickHouse workload for Microsoft Fabric 就是为了解决这个问题，现在它已进入公开预览，可从 [Fabric workload hub](https://app.fabric.microsoft.com/workloadhub) 获取。它把 ClickHouse——最快的开源分析数据库——作为原生 workload 直接带进你的 Fabric 工作区：一个针对 OneLake 的加速层。

![](https://clickhouse.com/uploads/fabric_sep2026_image1_722fd73fb0.png)

## ClickHouse workload 一览 {#the_clickhouse_workload_at_a_glance}

几次点击就能把 OneLake 的表同步进一个专用的 ClickHouse Cloud 服务，在 Fabric 内部以亚秒级响应查询数十亿行，而 OneLake 全程保持为事实来源。

在你的工作区里创建一个 ClickHouse item，就会用你的 Microsoft Entra 账号在 Microsoft Azure 上开通一个专用的 ClickHouse Cloud 服务，并附带试用额度。

有了这个 workload，你可以：

- **服务 AI agent、仪表盘和应用**：在专用、高性价比的 ClickHouse Cloud 算力上支撑高并发，而不消耗你的 Fabric capacity
- **同步 OneLake 表**：作为加速副本同步进 ClickHouse，不需要构建或维护任何管道
- **查询与探索**：使用 Fabric 内置的 SQL 控制台，并可以保存自己的查询以便随时回来查看
- **连接一切**：为 Microsoft Copilot Studio 与 GitHub Copilot 里的 agent 提供受治理的只读访问。除 agent 之外，你还可以通过认证过的 ClickHouse connector 在 Power BI 里消费数据、在 Fabric notebook 里分析、或用官方 ClickHouse 客户端构建应用

## 快速导览 {#a_quick_tour}

<iframe width="768" height="432" src="https://www.youtube.com/embed/kq9i0z0g7EU" frameborder="0" allowfullscreen></iframe>

**创建一个 ClickHouse item。** 在你的工作区里选择 `+ New item`，然后选 ClickHouse Cloud。你的工作区会映射到一个 ClickHouse organization，你的 item 会映射到一个专用服务。工作区里的每一位成员在第一次打开这个 item 时会被添加为 ClickHouse 用户。

**从 OneLake 同步。** 选一个 Lakehouse，选出你想加速的表，然后开始同步。你可以接受一张由推断类型生成的目标表，也可以先自己定义表。在公开预览阶段，同步是时点快照，且不收取摄取费用。

![](https://clickhouse.com/uploads/fabric_sep2026_image2_733352a4f0.png)

**查询它。** 内置的 SQL 控制台是标准 SQL，背后是 ClickHouse 完整的分析工具箱，所以现有查询与技能可以直接沿用。对数十亿行的全表聚合能在毫秒级稳定返回结果，即使有许多客户端同时查询也一样。把值得留存的查询存下来，随时回来查看。在公开预览阶段，保存的查询是每个用户私有的。

![](https://clickhouse.com/uploads/fabric_sep2026_image3_2beb93c8f9.png)

**连接你的工具。** Connect 页面提供了可复制粘贴的快速上手说明，覆盖所有能连到这个服务的工具。打开 agent 访问后，该服务就成为一个受治理的只读端点，可供 Copilot Studio、Microsoft Foundry、GitHub Copilot 以及任何兼容 MCP 的工具使用。快速上手也覆盖 Power BI Desktop 与 Power BI 服务、Fabric notebook、HTTPS、JDBC/ODBC、MySQL 协议，以及 Python、Node.js、Java、Go、C#、Rust 等官方客户端。

![](https://clickhouse.com/uploads/fabric_sep2026_image4_msft_approved_efb28ac229.png)

**在 ClickHouse Cloud 中打开。** 一次点击就能进入 Cloud 控制台，用 Microsoft SSO 登录，去做扩缩容、空闲挂起、监控、备份以及其他管理员需要的事情。日常使用中你可以一直待在 Fabric 里，需要时再一键跳到 Cloud 控制台。

## 底层是怎么做的 {#under_the_hood}

再深入一点，看看一个第三方数据库是如何变成原生 Fabric 体验的。

**开通（Provisioning）。** 这个 workload 构建在 [Fabric Extensibility Toolkit](https://learn.microsoft.com/en-us/fabric/extensibility-toolkit/) 之上。当你创建一个 ClickHouse item 时，Fabric 通过 item 生命周期 API 调用我们的后端，我们自动开通 organization、service 与试用额度。用户通过 token 交换即时创建。Fabric Workload Client SDK 把你的 Entra token 交给我们，我们校验它，并建立对应的 ClickHouse Cloud 身份——该身份由你的租户与对象 ID 确定性地推导出来。你的 ClickHouse organization 角色由 Fabric 工作区角色映射而来，所以管理员进来就是管理员，只读用户进来就是只读。

**同步（Syncing）。** 每一次从 OneLake 的同步都走 [ClickPipes](https://clickhouse.com/docs/integrations/clickpipes)，也就是支撑我们 S3 与 Azure Blob Storage 对象存储管道的那套受管摄取机制。ClickPipe 用你已授权的凭据直接从 OneLake 读取表、映射类型，并把数据流入你的服务。数据在 OneLake 与你的专用服务之间直接流转，而且因为一切都在 Azure 内运行，所以没有出口流量费用。

**引擎（The engine）。** item 背后的服务是运行在 Azure 上的 ClickHouse Cloud，部署在离你的 Fabric capacity 最近的区域。这些是我们的[受支持区域](https://clickhouse.com/docs/products/cloud/reference/supported-regions#azure-regions)，其中包含满足数据驻留要求的欧盟区域。这是可以纵向与横向扩展的专用算力，默认启用空闲挂起。而且因为它是通过 [Microsoft Marketplace](https://marketplace.microsoft.com/en-us/product/clickhouse.clickhouse_cloud) 作为专用基础设施计费的，agent 与应用的负载永远不会和你的 Power BI capacity 抢资源。

关于安全、隐私与合规的细节，请查看我们的[供应商证明](https://clickhouse.com/legal/clickhouse-microsoft-fabric-workload-attestation)。

{{< figure src="/images/posts/clickhouse/blog-0265-clickhouse-for-microsoft-fabric/01-flow.svg" caption="三层职责划分：Fabric 只负责 item 生命周期与身份传递，ClickPipes 负责把 OneLake 表作为加速副本灌进专用服务，查询实际发生在独立计费的 ClickHouse Cloud 算力上——这就是 agent 负载不会挤占 Power BI capacity 的原因。" >}}

## 接下来 {#whats_next}

我们从交流过的团队那里收到最多的诉求是写回 OneLake、权限同步，以及与 Microsoft Power BI 更深度的集成，这也是我们前进的方向。下面是计划接下来构建的内容：

- **写回 OneLake**：把写入 OneLake 的能力带进这个 workload，让加速后的结果（比如物化视图输出）落回你的 Lakehouse，供 Power BI、语义模型以及 Fabric 的其余部分消费
- **更丰富的复制**：从 OneLake 持续同步，超越今天的时点快照
- **权限同步**：更细粒度的访问控制，把 OneLake 的权限带入 ClickHouse
- **更深的 workload 体验**：更多访问控制与共享的已保存查询以支持协作、基于 Private Link 的私有网络，以及把该服务更多的管理与运维能力直接呈现到 Fabric 里
- **围绕 ClickHouse 强项打造的专用体验**：全文检索、向量检索与物化视图，作为一等体验呈现在 Fabric workload 内部

## 开始使用 {#get_started}

这个 workload 今天已在 [Fabric workload hub](https://app.fabric.microsoft.com/workloadhub) 上线，ClickHouse Scale 档位附带试用额度。[文档](https://clickhouse.com/docs/integrations/microsoft-fabric)里有一个基于 Fabric 公共假日示例数据的上手教程。用它你可以完整走一遍流程——同步、查询、Power BI，甚至向 agent 提问——而不必带上你自己的数据集。

用你自己的 OneLake 表试试，并告诉我们你的想法。这是一个公开预览，我们现在收到的反馈会塑造接下来交付什么。

> 💡 **译注**：为什么「不消耗 Fabric capacity」是这条公告里最实在的一句话？Fabric 的 capacity 是所有 workload（Power BI、Data Factory、notebook、Spark 等）共享的一池 CU，一个重型负载把池子占满时，受害的往往是别人的报表刷新。ClickHouse workload 把查询算力放在通过 Microsoft Marketplace 单独计费的专用 ClickHouse Cloud 服务上，Fabric 侧只保留 item 生命周期与身份映射。这意味着 agent 的突发查询在账单上可见、可预测，而不会变成一次谁也没预料到的全租户性能事故——这也是它被设计成「加速层」而非「Fabric 内嵌引擎」的根本原因。

---

## 总结

- **定位是加速层，不是替代品**：OneLake 全程保持为事实来源，ClickHouse 里放的是加速副本。这与「把数据搬进另一个系统」的方案有本质差别——治理、权限、血缘仍然锚在 OneLake 上。
- **算力隔离是核心卖点**：查询跑在独立的 ClickHouse Cloud 服务上，通过 Microsoft Marketplace 单独计费，因此高并发的 agent 与面向客户的应用不会与 Power BI capacity 抢 CU。对多工作负载共享 capacity 的团队来说，这比性能数字更重要。
- **同步机制复用 ClickPipes**：与 S3 / Azure Blob Storage 的对象存储管道是同一套受管摄取机制，没有需要自己搭的管道；因为 OneLake 与专用服务都在 Azure 内，所以不产生出口流量费用。
- **公开预览有三个明确的限制**：同步是时点快照（不是持续复制）、不收摄取费用、保存的查询是个人私有的。生产使用前要按这三点评估——尤其是快照语义意味着数据新鲜度有明确边界。
- **身份映射是确定性的**：ClickHouse Cloud 身份由租户与对象 ID 推导，organization 角色由 Fabric 工作区角色映射（管理员→管理员，查看者→只读），用户首次打开 item 时通过 token 交换即时创建。这让「Fabric 里谁能看到什么」这个问题不需要第二套权限体系来回答。
- 一句话概括：这条公告卖的不是「ClickHouse 能查 Fabric 数据」，而是「高并发查询有了一个不和别人抢资源的落点，而且不用自己搭管道」。
