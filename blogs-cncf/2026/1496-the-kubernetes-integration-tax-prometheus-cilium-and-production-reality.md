# Kubernetes 的「集成税」：Prometheus、Cilium 与生产环境的真相

> 原文标题：The Kubernetes integration tax: Prometheus, Cilium and production reality
> 原文链接：https://www.cncf.io/blog/2026/05/28/the-kubernetes-integration-tax-prometheus-cilium-and-production-reality/
> 发布日期：2026-05-28
> 原文作者：Rishi Mondal（Obmondo SRE、CNCF KubeStellar Maintainer）

---

## 核心要点

- 生产环境里团队 80% 的时间不是花在装项目或调单个组件上，而是花在把 20–30 个 CNCF 工具「接起来」——这就是集成税。
- 典型案例：Cilium 与 Prometheus 都装对了，但没人给 Cilium 的 agent/operator Pod 写 ServiceMonitor，于是 Hubble 有数据、Grafana 全是空面板。
- cert-manager 的 HTTP-01 与 ingress 的全局 HTTP→HTTPS 301 跳转天然冲突，证书续期会静默失败，只能改用 DNS-01 并为各云单独配 IAM。
- kubelet 的 `/metrics` 与 `/metrics/probes` 同时暴露 `process_start_time_seconds`，Prometheus 采到重复样本并触发 `PrometheusDuplicateTimestamps`，修复方式是加一条 relabel 规则丢掉整个端点。
- 落地解法是双仓库 GitOps：平台仓库放 100+ 个经过生产验证的 Helm chart（含 NetworkPolicy、ServiceMonitor），配置仓库只放环境差异；一次 PR 即可把修复推到 AWS/GCP/Azure/裸金属四套集群。
- Cluster API 让四朵云的集群生命周期收敛成同一套工作流：改一行 `MachineDeployment` 就能升级 Kubernetes 版本，`MachineHealthCheck` 自动剔除不健康节点。

## 导读

这篇文章来自一线 SRE 的复盘：当你的平台上跑了二十来个 CNCF 项目，真正让人半夜爬起来的问题，往往不在任何一个项目的 issue tracker 里。作者用两个具体到可以照着排查的案例（Cilium 的可观测性断链、kubelet 的重复时间戳告警）说明，「每个项目都完全按文档工作」和「系统能跑」是两件不同的事。文章后半段给出的答案不是再引入一个工具，而是把集成逻辑本身当成代码来管理：双仓库 GitOps、Jsonnet 生成监控、NetworkPolicy 内建进 chart、引导阶段就把灾备自动化。如果你正在为「升级一个组件要改三个系统」而头疼，这篇讲的是怎么把这类债务一次性止住。

---

我至今记得第一次为一个不是 bug 的东西失眠。

那是个周二。Grafana 看板上 Cilium 网络指标全是空白面板。Hubble 本身工作正常——DNS 可见性、TCP 流、HTTP 延迟，Hubble UI 里全都有。但凌晨两点盯着 Grafana 的值班工程师什么都看不到。原因？Prometheus 没有为 Cilium 的 agent 和 operator Pod 配任何 ServiceMonitor。两个 [Cloud Native Computing Foundation](https://www.cncf.io/)（CNCF）项目，各自都装对了，彼此却完全不可见。

这就是所谓的**集成税**。它是把多个 CNCF 项目一起跑在生产里的[隐性成本](https://thenewstack.io/the-hidden-costs-of-multiple-service-catalogs-in-development/)，也是大多数平台团队花掉 80% 时间的地方——不是装项目，不是单独调优某个项目，而是把它们接起来，让它们真的能互相说话。

> "这就是所谓的集成税。它是把多个 CNCF 项目一起跑在生产里的隐性成本。"

## 每个团队都搭同一套栈，每个团队都坏在不同的地方

CNCF 的 [landscape](https://landscape.cncf.io/?group=projects-and-products&view-mode=grid) 上有大约 250 个项目。实践中，大多数生产级 [Kubernetes](https://kubernetes.io/) 平台最终都会收敛到同一套 20–30 个云原生工具的核心栈：[Prometheus](https://prometheus.io/) 做监控，[ArgoCD](https://argoproj.github.io/cd/) 做 GitOps，[Cilium](https://cilium.io/) 做网络，[cert-manager](https://cert-manager.io/) 管 TLS，[Velero](https://velero.io/) 做备份，[Sealed Secrets](https://fluxcd.io/flux/guides/sealed-secrets/) 管凭据，[Kyverno](https://kyverno.io/) 做策略。你装上它们，写好 values 文件。

接线发生了。然后故障开始出现，而它们从不在任何一个项目的 issue tracker 里。

## CNCF 项目在哪里相撞

**cert-manager 与 ingress controller。** 我们在三家云厂商上都踩到了这个问题。cert-manager 的 HTTP-01 ACME 挑战期望通过明文 HTTP 提供一个 token。但如果你的 ingress controller 强制全局 HTTP 到 HTTPS 跳转——出于安全它就应该这么做——每一个 ACME 验证请求都会在到达 cert-manager 的 solver Pod 之前被 301 掉。证书续期静默失败。等你发现的时候，客户已经在浏览器里看到过期的 TLS 警告了。修复办法？改用 Route53、Cloud DNS 或 Azure DNS 上的 DNS-01 挑战。但那是各家云特定的 IAM 权限范围，没有任何 Helm chart 会默认帮你配好。这类限制你只有在事故之后才会发现。

**Prometheus 与 kubelet。** 这个问题我们花了几周才定位。kubelet 在四个抓取路径上暴露指标。其中两个——`/metrics` 和 `/metrics/probes`——都会输出 `process_start_time_seconds`，且时间戳完全相同，因为它们本来就是同一个进程。Prometheus 忠实地把两边都抓了，看到重复样本，然后触发 `PrometheusDuplicateTimestamps`。告警很吵，根因在不读 kubelet 源码的情况下完全不可见。但修复方式只是一条 Jsonnet relabel 规则，把整个抓取端点丢掉。这些都不是 bug。每个项目都完全按照文档工作。故障住在缝隙里。

> "这些都不是 bug。每个项目都完全按照文档工作。故障住在缝隙里。"

## Cluster API 给了我们一套跨越四朵云的工作流

在 [Cluster API](https://github.com/kubernetes-sigs/cluster-api)（CAPI）之前，供应集群意味着选一个云厂商的 CLI。AWS 用 `eksctl`，GCP 用 `gcloud container clusters create`，Azure 用 `az aks create`。各自有自己的生命周期模型、升级路径和灾备方案。你不只是被锁在一朵云上，你还被锁在它对「如何管理 Kubernetes」的主张上。

CAPI 改变了游戏规则。你的集群现在是一组 Kubernetes 原生资源——Cluster、MachineDeployment、MachinePool——由云厂商特定的 provider 把它们翻译成基础设施。我们在 AWS 上跑 CAPA，GCP 上跑 CAPG，Azure 上跑 CAPZ，Hetzner 裸金属上跑 CAPH。引导流程在任何地方都一模一样：K3D 管理集群 → 部署 provider → 创建工作负载集群 → 用 `clusterctl move` 让它自管理。

但真正的价值出现在 Day-2 运维上。一次 Kubernetes 版本升级变成对 `MachineDeployment` 的一行改动，CAPI 负责 cordon、drain 和滚动替换。`MachineHealthCheck` 会自动移除不健康的节点。灾备意味着重建一个管理集群、从云存储[恢复 Velero 备份](https://thenewstack.io/a-practical-guide-to-kubernetes-stateful-backup-and-recovery/)，然后让 CAPI 资源自行 reconcile。整个集群从 Git 状态重建自己。也正是在这里，Cluster API——和 CNCF 栈的其他部分一样——会暴露你的集成工作到底能不能在压力下站住。

下图是这套引导流程，四朵云共用同一条路径：

{{< figure src="/images/posts/cncf/1496-the-kubernetes-integration-tax-prometheus-cilium-and-production-reality/02-capi-bootstrap.svg"
    caption="Cluster API 引导顺序：K3D 管理集群只承担引导职责，最后一步 clusterctl move 把 Cluster/Machine 资源迁到工作负载集群自身，此后升级、扩缩与节点自愈都不再依赖最初那台引导机。" >}}

## 终于止住出血的架构

在跨多云扑救了多年集成故障之后，我们落到了一个让事情可持续的模式上：**双仓库 GitOps 拆分**。这个做法无论你用的是商业平台，还是自己用开源项目拼一套栈，都适用。

**平台仓库（platform repo）：** 100+ 个经过生产验证的 Helm chart，默认值就是生产值。Cilium NetworkPolicy 烤进每个 chart。Prometheus ServiceMonitor 预先接好。cert-manager 注解按正确的挑战类型配好。这份配置在所有云的所有集群之间共享。

**配置仓库（config repo）：** 每个客户或环境一个。只放真正因集群而异的值：域名、节点数、GCP project ID、AWS account role、Hetzner 服务器机型。

ArgoCD 同时 watch 两个仓库。当我们在平台仓库里修好 Prometheus 重复时间戳的问题，这个修复通过一次版本号 bump 传播到每一个集群（AWS、GCP、Azure、裸金属）。一个 pull request。没有按集群开的工单。不需要有人记得「哦，我们得在三个不同系统上更新那条 relabel 规则」——集成逻辑住在代码里。

下图是双仓库与多集群之间的关系：

{{< figure src="/images/posts/cncf/1496-the-kubernetes-integration-tax-prometheus-cilium-and-production-reality/01-two-repo-gitops.svg"
    caption="双仓库 GitOps：平台仓库承载「怎么接」，配置仓库只承载环境差异，Argo CD 把两者合成后下发到四朵云上的工作负载集群；没有 Argo CD 在手改集群，是因为集成规则必须在所有集群上保持同一份。" >}}

## 生产环境换来的硬教训

**监控要生成，不要拼装。** 我们用 Jsonnet 从单个 per-cluster 的 vars 文件生成整个 kube-prometheus 栈。自定义告警 mixin——Velero 备份年龄、[CloudNativePG](https://cloudnative-pg.io/) 复制延迟、kubelet 证书过期——作为 Jsonnet 库和上游规则放在一起。一个 `build.sh` 产出全部。可复现、可 diff、可版本控制。当 Prometheus 升级破坏你的自定义规则，diff 是即时的，修复可以在进入生产之前测出来。

**把 NetworkPolicy 嵌进 chart，而不是写进部署后的 runbook。** 我们在 20+ 个 Helm chart 里发了 Cilium NetworkPolicy 模板。每个 chart 自己声明它的出网需求：调哪些外部 API、需要哪些内部服务。部署之后从 Hubble 流日志反推网络规则，就像发布之后才写测试。你的策略会漂移，安全变成猜谜。嵌进 chart 意味着策略住在它被维护的地方。

**把灾备自动化放进引导阶段。** 我们的供应流程在集群初始化时就为 Velero 备份创建云存储桶（S3、GCS、Azure Blob）——而不是作为后续任务在 Jira 工单里躺六个月。如果你能跑通引导，你就能从整个集群丢失中恢复。灾备不再是愿望，而是可测试的现实。

**加密 secret，然后提交它。** 每一个凭据——部署密钥、云 IAM、TLS 证书——在碰到 Git 之前都用 Sealed Secrets 加密。解密密钥备份到云存储。你的 Git 仓库成为每个集群状态的完整、可审计记录，包括 secret 在内。漂移检测能工作，恢复只差一个 pull request 和一次 `clusterctl move`。

**让机器来执行策略。** Kyverno 拒绝缺少 resource limits 的部署。Kubescape 持续扫描 CIS benchmark，并把违规喂进 Prometheus 告警。再叠加 Cilium 的网络分段，你的安全态势变成审计师可以从 Git 历史和集群实时状态验证的东西——而不是从两个季度前更新的表格里验证。

> 💡 **译注**：上面这些做法看起来彼此无关，其实共享同一个动机：**把「只能靠人的记忆维持」的知识搬到能被机器验证的地方**。Jsonnet 生成监控、NetworkPolicy 内建进 chart、备份桶在引导时就建好，本质上都是把「上一次事故里学到的那件事」固化成 diff 和 CI 能检查的产物。集成税之所以复利，是因为每一次人工修复只留在某个人的记忆里；一旦留成代码，它的成本就从「每次改都要想起来」变成「改一次，全局生效」。

## 复利式的成本

[集成税](https://thenewstack.io/virtual-clusters-kubernetes-cost-isolation/)不是一次性费用。每一次 Kubernetes 版本 bump、每一次 Helm chart 升级、每一个新引入的 CNCF 项目，都会引入新的集成面。如果你的监控是手写的 YAML，把 kube-prometheus 从 v0.13 升到 v0.17 意味着手工 diff 数百个生成文件。如果是 Jsonnet，那只是一行——债务在复利。

CNCF 生态异常强大。但没有集成的力量，只是一串 Helm install。真正重要的工作——漂移检测、协调一致的升级、灾备自动化——都发生在接线处。你的平台是活过第二年、还是退化成一堆你不再信任的工具，分界线就在这里。

---

## 总结

- **集成税是结构性的，不是团队能力问题。** 20–30 个工具意味着数百条两两之间的接缝，且没有任何一个项目为接缝负责；这笔成本只能在架构层面摊销，不能靠更努力地排障消除。
- **「项目按文档工作」和「系统能工作」是两个命题。** cert-manager 的 HTTP-01 与 ingress 的 301 跳转、kubelet 两个端点暴露同一时间戳，都是各自正确、组合出错；这类问题的根因不在任何一个 issue tracker 里。
- **可观测性断链最典型的形态是「装了但没接」。** Cilium 装好不等于 Prometheus 能看见它，缺的只是一个 ServiceMonitor；把 ServiceMonitor 内建进 chart，从机制上消灭这一类问题。
- **双仓库拆分是这条公式的核心。** 平台仓库放集成逻辑（变化慢、需全局一致），配置仓库放环境差异（变化快、天然分片）；一次 PR 覆盖四朵云，比按集群开工单可扩展得多。
- **Cluster API 把多云成本从「N 套流程」压到「一套流程」。** 集群成为 Kubernetes 资源后，升级、扩缩、节点自愈、灾备都能用同一套声明式操作描述。
- **债务是否复利，取决于集成逻辑是否可 diff。** 生成式监控（Jsonnet）与手写 YAML 的差别，在第一次大版本升级时就会以数量级显现。
