# KubeCon + CloudNativeCon Europe 2025：第二天主旨演讲回顾

> 原文标题：KubeCon + CloudNativeCon Europe 2025: Day Two Keynote Recap
> 原文链接：https://www.cncf.io/blog/2025/04/03/kubecon-cloudnativecon-europe-2025-day-two-keynote-recap/
> 发布日期：2025-04-03

---

## 核心要点

- 第二天到场人数超过 **12,000 人**；开场是一场四方座谈，参与者来自 HSBC、Peptone、Spotify 与 Apple。
- HSBC 给出的规模数字：每天约 **6 亿次**离散请求、**7000+ 个**生产服务、上万服务仍待从遗留平台迁移，而全部跑在**十几个集群**里。
- HSBC 的升级策略是把集群按 blue/green 成对运行，从 etcd 备份重建（rehydrate）新集群，确认稳定后才切换流量。
- Spotify 的经验是开源带来的复利：五年前 Backstage 只是一个构建 IDP 的薄框架，如今它长成了比自建更好的平台，并继续演进为「面向未来的最佳 IDP」。
- Michelin 自建 Kubernetes 后，平台成本下降 **44%**、升级前置时间下降 **85%**，同时 Kubernetes 覆盖面翻倍。
- 本届 **Top End User Award** 颁给了蚂蚁集团（Ant Group）；挪威政府公共 PaaS 已有 **81 个**成员组织。

## 导读

第二天的六场主旨演讲比第一天更偏「账本」：HSBC 讲 7000 个服务怎么塞进十几个集群、Michelin 讲 44% 成本降幅怎么来的、挪威 NAV 讲一套公共 PaaS 如何服务 81 个政府机构。共同点是把云原生当成组织变革的载体来算账，而不是当成技术选型来讨论。其中 HSBC 的蓝绿集群升级流程是全场技术含量最高的一段，也是唯一值得画图说明的机制。

---

超过 12,000 名参会者涌入 ExCel 会展中心，参加 KubeCon + CloudNativeCon Europe 2025 的第二天，享受伦敦又一个晴天，准备聆听云创新的真实世界故事。以下是当天主旨演讲的简要回顾。

一场四人座谈主旨演讲——**Mind the Gap: Bridging cloud native innovation with real world use**——深入探讨了云原生如何从根本上改变了一些超大型公司的经营方式。来自 HSBC、Peptone、Spotify 和 Apple 的座谈嘉宾梳理了他们面临的挑战，以及借助云原生取得的成功。举两个例子：

来自 HSBC：「我们目前每天处理约 6 亿次离散请求，生产环境有 7000 多个服务，还有数千个仍待从遗留平台迁移，而这一切只跑在十几个集群里。我们的集群非常稳定，但变更仍然可能是痛点。为了在升级期间缓解这些问题，我们把集群按 blue/green 成对运行，并从 etcd 备份重建集群，只有当我们确认升级后的集群里一切都稳定时，才切换流量。」

来自 Spotify：「在平衡内部优先级与外部优先级之间一直存在张力。但归根结底，这是一个良性循环。如果我们没有把 Backstage 开源，今天我们很可能还在用之前那套更复杂的后端系统。五年里，我们从基本上只是一个用于构建 IDP 的薄框架，走到了一个比我们自己能建出来的更好的 Backstage。现在，我们又把它推进了一步，为未来打造最好的 IDP。」

下图示意 HSBC 描述的升级机制：

{{< figure src="/images/posts/cncf/1175-kubecon-cloudnativecon-europe-2025-day-two-keynote-recap/01-blue-green-upgrade.svg"
    caption="HSBC 的蓝绿集群升级：green 集群从 etcd 备份重建，验证稳定后才切换流量，升级失败时流量仍留在 blue，回滚不涉及数据恢复。" >}}

> 💡 **译注**：这套流程的关键不在「blue/green」这个熟悉的名字，而在「rehydrate from etcd backups」这一步。常规蓝绿部署假设新版本可以在原集群上滚动替换、状态由外部存储承担；但 Kubernetes 的控制面状态（Service、EndpointSlice、CRD 对象、各类 controller 的期望状态）本身就在 etcd 里。从备份重建一个新集群，等于把「控制面也一起升级」这件高风险操作变成了「先造一份副本、验证通过再切」的可回退操作。代价是需要足够的冗余容量同时容纳两套集群——这也是为什么 HSBC 的 7000 个服务只放在十几个集群里：集群数量越少，单次升级的影响面越大，才越值得为它准备一整套 blue/green 容量。

Katie Gamanji，Apple 的高级现场工程师，讲了 **Apple 私有云计算中的开源**。在 Apple，私有云计算（private cloud compute）帮助扩展 AI 运算。在兼顾隐私的前提下，Apple 确保端到端加密。Swift 库与社区协作推进开源。而 gRPC 与 Swift 结合私有云计算，正是让这一切成立的基础。

**Top End User Award** 颁给了蚂蚁集团（Ant Group）。

Michelin 的容器即服务技术负责人 Gabriel Quennesson 与容器即服务产品架构师 Arnaud Pons，讲了 **在 Michelin 推动创新：我们如何在削减成本的同时扩展云与本地基础设施**。公司此前与供应商的策略并不一致，而与此同时整个 Michelin 都在拥抱开源。当然，团队也希望保持对顶尖技术人才的吸引力。转向 Kubernetes——并且自己动手做——让平台成本下降了 44%、升级前置时间下降了 85%，同时 Kubernetes 的覆盖面翻了一倍。

讨论 **CNCF at 10：应对挑战，拥抱机遇** 的是 Adobe 首席产品经理 Joseph Sandoval、Cisco 旗下 Isovalent 的首席开源官 Liz Rice，以及 Apple 的高级现场工程师 Katie Gamanji。他们带观众回顾了过去十年的历史。

最后，NAV 的平台工程负责人 Hans Kristian Flaatten 与 NAV 的首席软件工程师 Audun Fauchald Strand 分享了他们的 **为政府构建平台即服务的冒险**——这是挪威的一个公共 PaaS，拥有 81 个成员组织，为开发者提供速度与敏捷性。

想了解更多 KubeCon + CloudNativeCon Europe 2025 的内容？[看视频！](https://www.linkedin.com/posts/cloud-native-computing-foundation_kubecon-activity-7313607861245280258-lfNe?)

---

## 总结

- **六个数字构成了这一天的骨架**：12,000 人到场、HSBC 6 亿请求/天与 7000 服务/十几个集群、Michelin 成本 -44% / 升级前置时间 -85% / 覆盖面 ×2、挪威 PaaS 81 个成员组织。这些数字比任何架构图都更能说明云原生在企业里的真实位置。
- **HSBC 的做法回答了一个常见疑问**：集群很少、服务很多时，升级风险怎么控？答案是承认「变更」本身是最大风险源，于是用容量冗余（成对集群）+ 可重建（etcd 备份）把变更变成可回退的切换，而不是靠更谨慎的操作流程。
- **Spotify 的 Backstage 是开源复利的教科书案例**。注意它的路径是反的：不是「内部做好了再开源」，而是「开源出去之后，外部贡献让它变得比自己关起门来做更好」。这条路径的前提是内部版本本身足够通用。
- **Michelin 的 44% 与 85% 要分开读**。成本下降主要来自摆脱原供应商的授权与托管模式（自建替代采购），升级前置时间下降则来自 Kubernetes 的声明式发布模型。把两者都归因于「用了 Kubernetes」会误导判断。
- **Top End User Award 给蚂蚁集团，与挪威 NAV 的公共 PaaS 同台**，这个组合本身在传递信号：CNCF 对「最终用户」的定义既包含超大规模互联网公司，也包含政府部门的平台团队，评判标准是「是否把云原生用于自身核心业务并回馈社区」。
