# Kubernetes 1.16：自定义资源、重构的指标与卷扩展

> 原文标题：Kubernetes 1.16: Custom Resources, Overhauled Metrics, and Volume Extensions
> 原文链接：https://kubernetes.io/blog/2019/09/18/kubernetes-1-16-release-announcement/
> 发布日期：2019-09-18

---

## 核心要点

- Kubernetes 1.16 是 2019 年第三个版本，共 **31 项增强**：8 项进入 stable、8 项 beta、15 项 alpha。
- **CRD 正式 GA**，落在 `apiextensions.k8s.io/v1`：structural schema、裁剪未知字段、校验、`*.k8s.io` 组保护、defaulting 从「可选护栏」变成「必需或默认开启」。
- **首次真正停止服务已废弃 API**：把 `extensions/v1beta1` 的 Deployment 提交给 api-server 会被直接拒绝，这是 Kubernetes API 成熟化的重要一步。
- **EndpointSlice（alpha）** 把一个 Service 的端点切成多片、默认每片 100 个；原文示例里 20000 个 endpoint、5000 个节点，单次更新广播量从约 10GB 降到约 50MB，**约 100 倍**。
- **Windows 补齐四块**：GMSA 升 beta 让容器可携带域身份、`RunAsUserName` 进入 alpha、kubeadm 加入 Windows 节点进入 alpha、CSI 插件开始支持 Windows 持久卷。
- 其他值得注意的更新：**Topology Manager** 新增 Kubelet 组件、**IPv4/IPv6 dual-stack**、Cloud Controller Manager 迁移扩展；1.16 的发布团队由 32 人组成，社区累计贡献者已超过 32000 人。

## 导读

版本发布公告通常只需要回答一个问题：哪些改动会让我现在就必须动手。1.16 的答案很明确——**API 层面第一次真的会拒绝你**。此前废弃只是「宣布」，1.16 起 `extensions/v1beta1` 等旧组直接返回错误，所以升级前必须检查清单文件与 controller。这篇文章除了三块主菜（CRD GA、指标重构、卷扩展），还把 EndpointSlice 的设计动机讲得相当细，那部分其实是理解「Kubernetes 为什么在万级 Service 下会卡」的最好材料。

---

我们很高兴宣布 Kubernetes 1.16 交付，这是 2019 年的第三个版本！Kubernetes 1.16 包含 31 项增强：8 项进入 stable、8 项处于 beta、15 项处于 alpha。

## 主要主题

### 自定义资源

CRD 作为 Kubernetes 的扩展机制被广泛使用，自 1.7 版本起以 beta 形式提供。1.16 版本标志着 CRD 正式进入**通用可用（GA）**。

### 重构的指标

Kubernetes 此前大量使用全局指标注册表来注册要暴露的指标。通过实现指标注册表，指标以更透明的方式注册。此前，Kubernetes 的指标不受任何稳定性要求约束。

### 卷扩展

本次发布有不少增强涉及卷与卷修改。CSI 规范中的卷扩容支持进入 beta，使得任何 CSI 卷插件都可以被扩容。

## Kubernetes API 的重大变更

随着 Kubernetes API 的演进，我们把一些 API 资源提升为 *stable*，另一些则被重新组织到不同的组。我们按 [API 版本策略](https://kubernetes.io/docs/concepts/overview/kubernetes-api/#api-versioning)废弃资源的旧版本、提供新版本。

一个例子是 [`Deployment`](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 资源。它在 1.6 中随 `extensions/v1beta1` 组引入，随着项目变化先后被提升到 `extensions/v1beta2`、`apps/v1beta2`，最终在 1.9 中提升为 `stable` 并移到 `apps/v1`。

需要强调的是：在这次发布之前，项目**从未停止服务**任何已废弃资源的旧版本。

这意味着与 Kubernetes API 打交道的用户从来**没有**被*要求*迁移到任何已废弃 API 对象的新版本。

在 1.16 中，如果你把一个 `Deployment` 提交给 api-server 并指定 `extensions/v1beta1` 作为 API 组，它会被拒绝：

```
error: unable to recognize "deployment": no matches for kind "Deployment" in version "extensions/v1beta1"
```

通过这次发布，我们在 Kubernetes API 的成熟化上迈出了非常重要的一步：不再服务已废弃的 API。我们早前的文章[《1.16 中移除的废弃 API：你需要知道什么》](https://kubernetes.io/blog/2019/07/18/api-deprecations-in-1-16/)有更多说明，包括受影响的资源清单。

## 其他增强

### 自定义资源正式可用

CRD 已成为 Kubernetes 生态中扩展的基础。它最初是对 ThirdPartyResources 原型的彻底重设计，如今终于在 1.16 中以 `apiextensions.k8s.io/v1` 达到 GA —— Kubernetes 在 API 演进上付出惨痛代价换来的经验，都已整合进去。随着我们转向 GA，关注点是 **API 客户端的数据一致性**。

当你升级到 GA API 时，会注意到若干原本可选的护栏变成了必需项和/或默认行为。structural schema、裁剪未知字段、校验、保护 `*.k8s.io` 组这些东西对保证 API 的长久可用至关重要，现在要意外漏掉它们难得多。Defaulting 是 API 演进的另一块重要拼图，CRD v1 会默认开启该支持。这些能力加上 CRD 的版本转换机制，已足以构建随时间演进、却不会破坏向后兼容性的稳定 API —— 就像原生 Kubernetes 资源一直以来的演进方式。

CRD API 的更新不会到此为止。我们对任意子资源、API 组迁移，乃至更高效的序列化协议等功能都有想法，但此后的改动预计都是**可选的、对 GA API 现有能力起补充作用**的。祝写 operator 愉快！

关于如何使用自定义资源，详见 [Kubernetes 文档](https://kubernetes.io/docs/concepts/extend-kubernetes/api-extension/custom-resources/)。

### 用 Windows 增强打开新大门

#### Beta：增强 Windows 容器的工作负载身份选项

Active Directory Group Managed Service Account（GMSA）支持进入 beta，随 alpha 支持引入的某些 annotation 正在被废弃。GMSA 是一种特殊的 Active Directory 账号，它让 Windows 容器能够在网络上携带身份并与其他资源通信。Windows 容器现在可以获得对**外部资源**的已认证访问。此外，GMSA 提供自动密码管理、简化的服务主体名称（SPN）管理，以及把管理权委托给多台服务器上的其他管理员的能力。

新增对 `RunAsUserName` 的支持，处于 alpha 阶段。`RunAsUserName` 是一个字符串，用于指定 Windows 中运行容器入口（entrypoint）的 Windows 身份（或用户名），它是新引入的 `securityContext` 的 `windowsOptions` 组件（`WindowsSecurityContextOptions`）的一部分。

#### Alpha：用 kubeadm 改进安装与节点加入体验

为 kubeadm 引入 alpha 支持，让 Kubernetes 用户能像处理 Linux 节点那样，轻松地把 Windows worker 节点加入（以及重置出）已有集群。用户可以用 kubeadm 准备 Windows 节点并将其加入集群；操作完成后，节点将处于 `Ready` 状态并能运行 Windows 容器。此外，我们还会提供一组 Windows 专用脚本，用于在节点加入集群之前安装前置依赖与 CNI。

#### Alpha：引入容器存储接口（CSI）支持

为 out-of-tree 供应商引入 CSI 插件支持，让 Kubernetes 集群中的 Windows 节点可以为基于 Windows 的工作负载使用持久化存储能力。这显著扩展了 Windows 工作负载的存储选项 —— 此前只有 FlexVolume 与 in-tree 存储插件。该能力通过一个**宿主 OS 代理**实现：它代表容器在 Windows 节点上执行特权操作。

### 引入 Endpoint Slices

Kubernetes 1.16 包含一个令人兴奋的新 alpha 特性：**EndpointSlice API**。它为 [Endpoints](https://v1-16.docs.kubernetes.io/docs/reference/generated/kubernetes-api/v1.16/#endpoints-v1-core) 资源提供了一个可扩展、可伸缩的替代方案 —— Endpoints 可以追溯到 Kubernetes 最早的版本。在幕后，Endpoints 在 Kubernetes 内部的网络路由中扮演重要角色：每个 Service 端点都被跟踪在这些资源中，kube-proxy 用它们生成代理规则，让 Pod 之间能在 Kubernetes 里如此轻松地互相通信；许多 ingress controller 也用它们把 HTTP 流量直接路由到 Pod。

#### 提供更好的可伸缩性

EndpointSlice 的一个关键目标是让 Kubernetes Service 具备更好的可伸缩性。使用现有的 Endpoints API 时，单个实例必须包含代表匹配某个 Service 的所有 Pod 的网络端点。当 Service 扩展到数千个 Pod 时，对应的 Endpoints 资源会变得相当大。在这种规模下，仅从 Service 中增删一个端点就可能代价高昂。当 Endpoints 实例被更新时，**每一个**监听 Endpoints 的代码都需要收到该资源的完整副本。由于 kube-proxy 在集群每个节点上运行，一份副本就需要发给每一个节点。规模小时这不成问题，但随着集群变大，它会变得越来越明显。

使用 EndpointSlice，一个 Service 的网络端点被切成多个实例，显著减少大规模更新所需传输的数据量。默认情况下，每个 EndpointSlice 被限制在 100 个端点以内。

举个例子：假设一个集群有 10000 个 Service 端点、分布在 5000 个节点上。单个 Pod 的更新，用 Endpoints API 大约会造成 **5GB** 的传输量（足够填满一张 DVD）。考虑到 Deployment 滚动更新这类事件中 Endpoints 变化之频繁，这个数字会变得愈发要紧。同样的更新在 EndpointSlice 下高效得多：因为每个 slice 只包含全部 Service 端点中很小的一部分，不必把一个大大的 Endpoints 对象发给每个节点，只需传输那个被改动的小 EndpointSlice。在这个例子里，EndpointSlice 把传输的数据量减少了约 **100 倍**。

|  |  |  |
| --- | --- | --- |
|  | **Endpoints** | **Endpoint Slices** |
| 资源数量 | *1* | *20k / 100 = 200* |
| 存储的网络端点数 | *1 \* 20k = 20k* | *200 \* 100 = 20k* |
| 每个资源的大小 | *20k \* const = ~2.0 MB* | *100 \* const = ~10 kB* |
| 传输的 watch 事件数据量 | *~2.0MB \* 5k = 10GB* | *~10kB \* 5k = 50MB* |

{{< figure src="/images/posts/kubernetes/297-kubernetes-1-16-release-announcement/01-endpoints-comparison.svg"
    caption="同一 Service 规模下的广播量对比：Endpoints 每次变化都要把整份大对象推给每个节点，EndpointSlice 只推被改动的那一片（默认 100 个端点），量级差约 100 倍。" >}}

#### 提供更好的可扩展性

EndpointSlice 的第二个目标是提供一个高度可扩展、能服务于各种用例的资源。EndpointSlice 的关键新增之一是新的 **topology 属性**：默认情况下，它会被填入 Kubernetes 中通用的既有拓扑 label，表明区域、可用区之类的属性。当然，这个字段也可以填入自定义 label，以支持更专门的用例。

EndpointSlice 在地址类型上也更灵活。每个 EndpointSlice 包含一个地址列表。多地址的初始用例是支持同时具备 IPv4 与 IPv6 地址的 dual-stack 端点。下面是一个简单的 EndpointSlice 示例，展示它可以如何表示：

```
apiVersion: discovery.k8s.io/v1alpha
kind: EndpointSlice
metadata:
  name: example-abc
  labels:
    kubernetes.io/service-name: example
addressType: IP
ports:
  - name: http
    protocol: TCP
    port: 80
endpoints:
  - addresses:
    - "10.1.2.3"
    - "2001:db8::1234:5678"
    topology:
      kubernetes.io/hostname: node-1
      topology.kubernetes.io/zone: us-west2-a
```

#### 关于 Endpoint Slices 的更多信息

EndpointSlice 在 Kubernetes 1.16 中是 alpha 特性，默认不启用。Endpoints API 会继续默认启用，但我们正努力把最大的 Endpoints 消费方迁到新的 EndpointSlice API。值得一提的是，Kubernetes 1.16 中的 kube-proxy 已包含对 EndpointSlice 的 alpha 支持。

官方 Kubernetes 文档中有更多关于 EndpointSlice 的信息，以及如何在集群中启用它们。还有一个[很棒的 KubeCon 演讲](https://www.youtube.com/watch?v=Y5JOCCbJ_Fg)，讲了这个 API 最初的设计动机。

##### 值得注意的特性更新

- [Topology Manager](https://github.com/kubernetes/enhancements/issues/693) 是新增的 Kubelet 组件，旨在协调资源分配决策，以提供更优的资源分配。
- [IPv4/IPv6 dual-stack](https://kubernetes.io/docs//concepts/services-networking/dual-stack/) 支持为 Pod 与 Service 同时分配 IPv4 与 IPv6 地址。
- 为 Cloud Controller Manager 迁移提供[扩展](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cloud-provider/20190422-cloud-controller-manager-migration.md)。

> 💡 **译注**：Endpoints 的问题不只是「对象大」，而是**模型错了**——它把一个 Service 的全部端点塞进单一对象，于是「改一个端点」在 API 层面就等于「改整个对象」，watch 的语义被迫退化成全量广播。EndpointSlice 的切分不是在优化存储，而是在把「更新粒度」与「数据规模」解耦：变的是其中一片，广播的就只有那一片。这也是为什么原文给出的收益是 100 倍而不是几倍——它随规模增长，规模越大差距越大。

## 可用性

Kubernetes 1.16 可以在 [GitHub 下载](https://github.com/kubernetes/kubernetes/releases/tag/v1.16.0)。要开始使用 Kubernetes，请看这些[交互式教程](https://kubernetes.io/docs/tutorials/)。你也可以用 [kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 轻松安装 1.16。

## 发布团队

本次发布得益于数百位贡献者的努力，他们贡献了技术与非技术内容。特别感谢由 Microsoft 首席项目经理 Lachlan Evenson 带领的[发布团队](http://bit.ly/k8s116-team)。发布团队的 32 位成员协调了发布的方方面面，从文档到测试、验证与特性完整性。

随着 Kubernetes 社区成长，我们的发布流程成为开源软件开发中协作精神的绝佳展示。Kubernetes 继续快速获得新用户，这种增长形成了正向反馈循环：更多贡献者提交代码，创造更有活力的生态。迄今为止，Kubernetes 已有超过 [32000 位个人贡献者](https://k8s.devstats.cncf.io/d/24/overall-project-statistics?orgId=1)，活跃社区规模超过 66000 人。

## 发布吉祥物

Kubernetes 1.16 的发布徽章大致受到阿波罗 16 号任务徽章的启发。它既代表发布团队与社区的辛勤工作，也是对我们整个发布周期中共同经历的挑战与欢乐的致意。非常感谢 Microsoft 的 Ronan Flynn-Curran 创作了这件精美的作品。

## Kubernetes 动态

### 项目速度

CNCF 持续打磨 DevStats —— 一个雄心勃勃的项目，用于可视化投入到项目中的海量贡献。[K8s DevStats](https://k8s.devstats.cncf.io) 展示了主要企业贡献者的贡献构成，以及一套令人印象深刻的预置报告，涵盖从个人贡献者到 PR 生命周期时间等方方面面。过去一年里，每月有 [1147 家不同的公司和超过 3149 位个人](https://k8s.devstats.cncf.io/d/9/companies-table?orgId=1&var-period_name=Last%20year&var-metric=contributions)为 Kubernetes 做出贡献。想了解 Kubernetes 项目与社区的整体速度，[去看 DevStats](https://k8s.devstats.cncf.io/d/11/companies-contributing-in-repository-groups?orgId=1&var-period=m&var-repogroup_name=All)。

### 生态

- Kubernetes 项目领导层成立了安全审计工作组，监督首次第三方 [Kubernetes 安全审计](https://www.cncf.io/blog/2019/08/06/open-sourcing-the-kubernetes-security-audit/)，以提升生态的整体安全性。
- [Kubernetes 认证服务提供商](https://www.cncf.io/announcement/2019/07/09/the-cloud-native-computing-foundation-announces-the-kubernetes-certified-service-providers-program-has-reached-100-participants/)（KCSP）计划达到 100 家成员公司，从最大的跨国云厂商、企业软件与咨询公司到小型初创企业都有。
- 首份 [Kubernetes 项目旅程报告](https://www.cncf.io/blog/2019/08/29/announcing-the-cncf-kubernetes-project-journey-report/)发布，展示了项目的巨大增长。

### KubeCon + CloudNativeCon

Cloud Native Computing Foundation 的旗舰会议将于 2019 年 11 月 18–21 日在加利福尼亚州圣迭戈汇聚来自领先开源与云原生社区的采用者与技术专家。Kubernetes、Prometheus、Envoy、CoreDNS、containerd、Fluentd、OpenTracing、gRPC、CNI、Jaeger、Notary、TUF、Vitess、NATS、Linkerd、Helm、Rook、Harbor、etcd、Open Policy Agent、CRI-O 与 TiKV 将与社区一同度过四天，推动云原生计算的普及与进步。[立即注册](https://www.cncf.io/community/kubecon-cloudnativecon-events/)！

### 网络研讨会

2019 年 10 月 22 日，与 Kubernetes 1.16 发布团队成员一起了解本次发布的主要特性。在[这里](https://zoom.us/webinar/register/9015681469655/WN_JTLYA0DMRD6Mnm2f64KYMg)注册。

### 参与进来

参与 Kubernetes 最简单的方式，是加入与你兴趣相符的众多[特别兴趣小组](https://github.com/kubernetes/community/blob/master/sig-list.md)（SIG）。有想向 Kubernetes 社区广播的内容？在我们的每周[社区会议](https://github.com/kubernetes/community/tree/master/communication)上发声，或通过下面的渠道。感谢你持续的反馈与支持。

- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Discuss](https://discuss.kubernetes.io/) 上参与社区讨论
- 在 [Slack](http://slack.k8s.io/) 上加入社区
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 分享你的 Kubernetes [故事](https://docs.google.com/a/linuxfoundation.org/forms/d/e/1FAIpQLScuI7Ye3VQHQTwBASrgkjQDSS5TP0g3AXfFhwSM9YpHgxRKFA/viewform)

---

## 总结

- **升级前先查清单**：1.16 是第一个真的会对旧 API 组返回 `no matches for kind` 的版本。`extensions/v1beta1`、`apps/v1beta1` 之类的 Deployment / DaemonSet / ReplicaSet / StatefulSet 必须先迁到 `apps/v1`，Helm chart 与 operator 里内嵌的清单同样要查。
- **CRD 的 GA 是「约束变严」而不是「功能变多」**：structural schema、pruning、validation、defaulting 从可选项变成默认/必需，升级后原本能存进去的「任意 JSON」字段可能被裁掉——这是数据一致性换来的，需要提前验证。
- **指标重构意味着暴露方式变了**：指标注册更透明、且开始受稳定性要求约束，自定义监控与 dashboard 若依赖内部指标名，需要复核。
- **EndpointSlice 的收益随规模放大**：小集群里它只是「多了一堆对象」，万级端点时才显出 100 倍的量级差；1.16 里它默认关闭，kube-proxy 的支持也还是 alpha，可以先用它评估、暂不投产。
- **Windows 支持在补三块短板**：身份（GMSA beta）、运行身份（`RunAsUserName` alpha）、生命周期（kubeadm 加入 alpha）与存储（CSI alpha），但没有一块在 1.16 达到 stable。
- 一句话：1.16 的关键词是「成熟」——扩展点（CRD）定型、API 开始真的退休旧版本、网络数据面为万级规模换了模型。
