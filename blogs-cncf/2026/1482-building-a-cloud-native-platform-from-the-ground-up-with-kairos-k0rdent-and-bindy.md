# 用 Kairos、k0rdent 和 bindy 从零搭建一个云原生平台

> 原文标题：Building a cloud native platform from the ground up with Kairos, k0rdent, and bindy
> 原文链接：https://www.cncf.io/blog/2026/05/13/building-a-cloud-native-platform-from-the-ground-up-with-kairos-k0rdent-and-bindy/
> 发布日期：2026-05-13
> 原文作者：Erick Bourgeois（RBC Capital Markets Kubernetes 平台工程总监兼负责人）

---

## 核心要点

- RBC Capital Markets 在受监管的金融环境里运营 **50+ 个** Kubernetes 集群，横跨本地 VMware 与多个云，FluxCD 提供 GitOps 基线。
- 三个缺口撑起了整个工程：**节点配置漂移**、**集群交付是数天手工活**、**DNS 变更要走工单**。
- 节点用 **Kairos**（CNCF Sandbox）：每台机器从 OCI 镜像启动，节点行为由 cloud-config 声明，没有 apt/yum，改动只能通过构建新镜像并滚节点完成。
- 集群用 **k0rdent + k0smotron + k0s**：集群拓扑是 CRD，控制平面可作为工作负载跑在管理集群里，升级就是一个 PR。
- DNS 用 **bindy**（Rust + kube-rs 写的 operator）：`DNSZone`/`ARecord` 是 CRD，通过 **RFC 2136** 动态更新推送记录，配合 `bindcar` 边车的 RNDC 接口做 zone 生命周期，交付时间从小时级降到秒级。
- 三条硬约束：镜像 tag 不可变（回滚=指回旧 tag）、多控制器严格写边界（防 split-brain）、VM 用 **VirtRigaud** 以 CRD 声明式管理（凭据隔离在各自 pod，走 gRPC/TLS）。

## 导读

这是一篇少见的「受监管行业怎么做平台工程」的实操复盘。作者要同时满足 SOX、PCI-DSS、Basel III 对可审计性、配置漂移防护和网络分段的要求，又不能用一堆只有原作者看得懂的脚本——于是他们把三个层次都做成了「代码 + 持续对账」：节点是 OCI 镜像，集群是 CRD，DNS 记录是 CRD，FluxCD 是唯一的对账平面。文章最值得读的不是选型理由，而是每一步带来的结构性后果：为什么不可变节点让审计变得「平凡」，为什么 k0s 的单二进制特性在不可变 OS 上几乎是必需品，以及为什么在一个 DDI 平台已经存在二十年的企业里，DNS 反而成了最难补的一块。

---

正如我们在[早前那篇关于 FluxCD 的文章](https://www.cncf.io/blog/2025/05/22/streamlining-application-deployment-on-kubernetes-at-rbc-capital-markets-a-journey-with-fluxcd/)里分享的，RBC Capital Markets 一直在有意识地推进 Kubernetes 平台的现代化。用 FluxCD 做 GitOps 给了我们扎实的部署基础。但随着平台成长——今天我们运营着 50 多个集群，横跨本地 VMware 环境和多个云——我们撞上了一组没有任何单一现成工具被设计来同时解决的问题：**集群本身的生命周期怎么管？怎么保证每台节点在启动时就是可复现、防篡改的？以及，怎么把 Kubernetes 的服务发现接进企业 DNS 基础设施，而不必让每一次记录变更都走一遍工单队列？**

这篇文章讲的是为我们回答了这些问题的几个项目，以及我们在一家受监管金融机构内部使用它们时的所得。

## 挑战：受监管环境下的大规模平台工程

在混合基础设施上管理 50+ 个 Kubernetes 集群不只是运维挑战，在资本市场它还是合规挑战。SOX、PCI-DSS 和 Basel III 对可审计性、配置漂移防护、网络分段提出了实打实的要求。我们的平台团队承受不起雪花节点（snowflake node）、无文档的集群状态，或者逐年累积起来的手工 DNS 记录。

当我们退后一步，看工程精力到底花在哪，有三个缺口特别突出：

1. **节点配置漂移**：基于 VM 的节点被反复打补丁、反复改动，时间一长就变得无法推理。
2. **集群交付**：为交易台或风险团队开新集群，是一次耗时数天的手工操作，且没有单一事实来源。
3. **DNS 集成**：每新增一个服务或 ingress 端点，都要向网络团队手工提工单，既形成瓶颈，也让审计线索落在 GitOps 工作流之外。

我们决定逐个从底层解决这些问题：有云原生项目可用的地方就用，没有的就自己造。

## Kairos：可信任节点的不可变操作系统

拼图的第一块是节点不可变性。我们评估了几种方案，但 [Kairos](https://kairos.io/)——一个 CNCF Sandbox 项目——最直接地对上了我们的需求：一个从第一性原理出发、被设计成不可变、声明式可配置、可复现的 Linux 发行版。

用 Kairos，机队里的每台节点都从一个 OCI 镜像启动。该镜像基于已知的基底构建（我们的情况是 RHEL 派生版），烘焙进我们核准的安全配置，然后发布到内部镜像仓库。cloud-config 模型让我们可以定义节点行为、SSH 密钥、网络配置、针对 Active Directory 的 SSSD 认证、Kubernetes agent 注册——全部是版本化 YAML，像其它平台组件一样流经 FluxCD。

### 为操作系统镜像做一条 CI/CD 流水线

不可变基础设施较少被讨论的一个挑战，是它对镜像构建与验证所要求的纪律。我们把 Kairos 镜像完全当作应用容器镜像来对待：每次变更都触发一条 GitHub Actions 流水线，构建镜像、对一台活 VM 跑集成测试，只有全部通过才发布新的 OCI tag。夜间构建会在基础软件包或 Kairos 框架本身的上游回归到达生产之前抓住它们。

这意味着我们的节点镜像流水线具备和应用 CI 一样的属性：

- **每次提交都做端到端测试**，而不只是 lint 或静态分析。
- **夜间运行**验证当前锁定的基础镜像与软件包集合仍能产出一台可启动、配置正确的节点。
- **OCI tag 是不可变产物**。通过集成测试的 tag 永远不会被修改；回滚只是指向一个更早的 tag。

### 用 VirtRigaud 做 Kubernetes 原生的 VM 交付

VMware 这条线的另一半，是我们如何真正从 Kairos 镜像交付 VM。我们没有去碰命令式的 vSphere 工具，而是用 [VirtRigaud](https://github.com/projectbeskar/virtrigaud)——一个 Kubernetes operator，通过统一的 CRD API 在多种 hypervisor（vSphere、Libvirt/KVM、Proxmox）上提供声明式 VM 管理。

模型很直白：我们构建的 Kairos OCI 镜像被注册为一个 `VMImage` CRD，VM 则表达为引用该镜像的 `VirtualMachine` CRD。FluxCD 像对其它任何平台资源一样对账这些清单。结果是：在 vSphere 上交付一台新的 Kairos 节点，与部署一个工作负载在语义上完全一致——它是一个 pull request，被评审、被合并、被自动对账。

VirtRigaud 的远程 provider 架构也很契合我们的安全要求：provider 凭据被隔离在各自的 pod 里，控制器通过 gRPC/TLS 与它们通信，而不是把 hypervisor 凭据集中嵌在控制器里。

由此产生的运维转变是显著的：

- **漂移在设计上被消除**。生产节点上没有 apt 也没有 yum 在跑。如果需要改配置，就构建新镜像、跑集成测试、滚动节点。
- **审计线索变得平凡**。因为每台节点的配置都是镜像仓库里的一个 OCI digest，每台 VM 都是 Git 里一个版本化的 CRD，我们可以精确回答「那天那台节点上跑的是什么？」
- **VMware 集成完全是 GitOps 原生的**。节点的交付、更新、下线，都走和平台上其它一切相同的 GitOps 工作流。

学习曲线是真实的：在一张不可变镜像里把内核模块、NetworkManager 和企业认证（SSSD/AD）弄对，需要反复迭代。但一旦解决，结果就是一个我们真正可以信任的节点基座——当监管方来提问时，这一点很重要。

## k0rdent：把集群生命周期管理做成平台

不可变节点解决了「跑的是什么」的问题。但我们仍然需要在整个机队范围内一致地回答「集群怎么被创建、更新、下线」。

[k0rdent](https://k0rdent.io/) 构建在 Cluster API（CAPI）之上，给了我们一个 Kubernetes 原生的控制平面来管理 Kubernetes 集群。它不把集群交付当作一次定制的脚本练习，而是把集群建模为 CRD。再配合 k0smotron 做集群内控制平面，我们现在可以声明式地表达整个集群拓扑，并由 FluxCD 持续对账该状态。

我们为工作负载集群选择的 Kubernetes 发行版是 [k0s](https://k0sproject.io/)，一个 CNCF Sandbox 项目。k0s 是一个完全自包含的单二进制 Kubernetes 发行版，除内核外不依赖宿主机操作系统。当你的节点跑着不可变 OS 时，这个特性极其重要：k0s 可以干净地装进 Kairos 镜像，不需要包管理器、不需要在运行时操纵 systemd unit 文件，也不需要 kubeadm 这类发行版所做的任何宿主机级假设。Kairos 与 k0s 的组合给了我们一套从节点到集群的完整栈，其中每个组件都是声明式表达的、OCI 打包的、可从一次干净启动复现的。

k0smotron 进一步延伸了这一点：它允许 Kubernetes 控制平面作为工作负载跑在管理集群内部，意味着连控制平面本身都是被表达为 CRD、被 FluxCD 对账、没有带外状态的。

我们最终确定的架构把集群组织成 hub-and-spoke 模型：

- 一个**管理集群**运行 k0rdent、k0smotron 和 CAPI 控制器。
- **工作负载集群**运行 k0s，通过存放在 Git 里的 CRD 清单交付与下线。
- MetalLB 在裸金属网段上做负载均衡；Traefik 在所有 spoke 集群上提供配置一致的 ingress。

下图是这个 hub-and-spoke 拓扑：

{{< figure src="/images/posts/cncf/1482-building-a-cloud-native-platform-from-the-ground-up-with-kairos-k0rdent-and-bindy/02-hub-spoke.svg"
    caption="Hub-and-spoke 模型：管理集群承载 k0rdent/k0smotron 与 CAPI 控制器，每个 spoke 的期望状态都是一个 CRD，由 FluxCD 从 Git 对账。" >}}

除了第一天的交付，这个做法还改变了我们处理第二天运维的方式：

- **集群升级就是一个 pull request**。在清单里改掉期望的 Kubernetes 版本，评审，FluxCD 应用它。没有「谁在哪个集群上跑了什么命令」的模糊地带。
- **集群模板**让我们为常见场景（交易台集群、风险计算集群、工具集群）标准化配置，并在几分钟而不是几天内开出新实例。
- **合规态势**默认一致。因为每个集群都被表达为代码，我们基于 CEL 的准入 webhook 和 RBAC 策略在集群创建时就被统一施加，而不是事后补挂。

我们还在把 k0rdent 作为一套 spot 计算调度器的基础，让捐赠的物理服务器容量可以被动态吸收进平台——这项能力我们计划在未来一篇文章里展开。

## bindy：Kubernetes 原生的 DNS 运维

最后一个缺口，也是没有任何现成项目完全覆盖我们需求的那一块，是 DNS。在资本市场，DNS 不是一个「商品化」的关注点。我们的交易应用、行情数据流和风险系统大量使用 DNS，而为它们服务的企业基础设施已经被建设和维护了几十年。

在 RBC Capital Markets，这套基础设施是 Infoblox——一个与我们网络运营深度集成的企业级 DDI 平台。然而它的集成模型是为 Kubernetes 之前的世界打造的：每一次 DNS 记录申请都走工单流程，被路由到网络团队，以小时或天为尺度处理。当我们的平台扩张到 50+ 集群、每个集群又拉起几十个服务和 ingress 端点时，这种交付延迟成了真正的运维瓶颈，而 DNS 变更的纸面记录完全落在我们的 GitOps 审计线索之外。

[bindy](https://github.com/firestoned/bindy) 由 Erick Bourgeois 构建以填补这个缺口：一个用 Rust 和 kube-rs 写的 Kubernetes operator，把 DNS zone 和记录作为一等 Kubernetes 资源来管理。核心设计哲学是让 DNS 成为一个 GitOps 公民，享有我们施加于平台上其它一切的同等对账保证：

- **Zone 和记录都是 CRD**。Git 里的 `DNSZone` 或 `ARecord` 清单就是事实来源，由 bindy 的控制器持续对账。
- **RFC 2136 动态更新**让 bindy 无需人工介入或工单队列即可把记录变更推送到 DNS 后端。
- **bindcar**，一个边车式 REST API，提供 RNDC 接口，bindy 的控制器用它做 zone 生命周期操作（创建、删除、重载）以及动态更新。
- **多控制器架构 + 严格写边界**防止 split-brain。选择控制器与同步控制器相互分离；同步状态存放在被同步的资源上，以支持强制对账（force-reconciliation）模式。

效果是立竿见影的。新服务的 DNS 记录作为部署该服务的同一条 GitOps 工作流的一部分被自动创建，交付时间从小时降到秒，而审计线索是 Git 历史而不是工单系统。此前每一次 DNS 变更都需要人工协调的那道僵硬集成边界，被一个对账循环取代了。

bindy 目前正在扩展以支持合规评分（一个基于 CRD 的 zone 健康模型），以及未来为对接 AI 驱动的平台工具而设计的 MCP server 接口。

## 三者如何咬合

这套栈之所以自洽，是因为每一层都构建在同一个基础原则之上：**一切都是代码，持续对账，没有手工状态。**

```
Git (source of truth)
  └── FluxCD (reconciliation engine)
        ├── k0rdent / CAPI manifests → cluster lifecycle
        ├── Kairos cloud-config → node configuration
        └── bindy CRDs → DNS records
```

Kairos 确保每台节点从一个已知、可审计的镜像启动。k0rdent 确保每个集群都被声明式地表达和管理。bindy 确保每条 DNS 记录都是版本化产物。FluxCD 把它们系在一起，作为唯一的对账平面。结果是：一个在节点、集群、网络三个层面都把漂移**结构化地防止**、而不是靠运维手段去管理的平台。

下图展示从 Git 到三类资源的完整收敛链路：

{{< figure src="/images/posts/cncf/1482-building-a-cloud-native-platform-from-the-ground-up-with-kairos-k0rdent-and-bindy/01-gitops-stack.svg"
    caption="四层收敛：Git 是唯一事实来源，FluxCD 是唯一对账平面，三类 operator 各管一层，最底层是不可变镜像 + k0s 构成的节点基座。" >}}

> 💡 **译注**：为什么「不可变节点」和「声明式集群」必须成对出现？如果节点是可变的（还能 ssh 上去改配置），那集群 CRD 描述的「期望状态」就只是起点，真实状态会随着每次手工修补而漂移，对账循环要么永远无法收敛，要么把运维刚做的修复覆盖掉。反过来，如果节点不可变但集群靠脚本创建，那么每次重建集群都在重复一次无法审计的手工过程。作者把 Kairos 与 k0rdent 放在一起，本质上是让「节点的期望状态」和「集群的期望状态」都降级为 Git 里的文本，于是漂移不再是「需要监控的异常」，而变成「需要重新对账的差异」。

## 挑战与教训

搭建这个平台教会我们几件希望早点知道的事：

- **采用不可变 OS 需要对企业集成的耐心**。SSSD、NetworkManager、企业 CA 信任链，在烘焙不可变镜像时都需要显式处理。把一切写进文档；凌晨两点排查启动失败的第二天运维人员，往往不是构建镜像的那个人。
- **基于 CRD 的集群管理把责任左移**。当集群交付变成一个 pull request，平台团队必须事前三投资于评审流程和模板治理，否则「只是一个 YAML 文件」的简单性本身就会成为漂移来源。
- **用 Rust 写 operator 是长期正确的选择，但生态仍在成熟中**。kube-rs 很优秀，但多控制器架构搭配 reflector/store 缓存的模式，需要有意为之的设计决策，而社区仍在收敛过程中。

## 展望

我们的平台仍在演进。正在积极开发的几个方向：

- **SPIRE/SPIFFE 集成**，为全部 50+ 集群提供工作负载身份，用一个 hub-and-spoke 的 SPIRE 架构取代「每个服务一张证书」的做法，以满足我们的零信任要求。
- **Foundry**，一个用 Rust 构建的内部自助 API 层，将通过受治理的、事件驱动的接口，把集群与 DNS 的交付能力暴露给开发团队。
- **基于 Kairos 的 spot 计算**，使用 k0smotron 和 Kata Containers，动态吸收捐赠的物理服务器容量。

我们为能在 CNCF 生态之上构建并向其回馈而自豪，也期待继续分享所学。如果你正在受监管环境里处理类似挑战，我们很乐意交流——来 Kairos、k0rdent 和 FluxCD 的 Slack 社区找我们，或者直接在 [LinkedIn](https://www.linkedin.com/in/erick-bourgeois) 上联系。

*Erick Bourgeois 是 RBC Capital Markets 的 Kubernetes 平台工程总监兼负责人，管理横跨多云与本地环境的 50+ 个 Kubernetes 集群。他是 KubeCon 与 FluxCon 演讲者、FINOS Common Cloud Control 成员，也是开源开发者，主页在*[*github.com/firestoned*](https://github.com/firestoned)*。*

## 总结

1. **三个缺口对应三个项目**：节点漂移 → Kairos（OCI 镜像启动 + cloud-config）；集群交付 → k0rdent/CAPI；DNS 工单 → bindy（CRD + RFC 2136）。三者共享「代码 + 持续对账」的同一个原则。
2. **不可变 OS 的代价在集成，回报在审计**：SSSD、NetworkManager、CA 信任链要显式烘焙，学习曲线真实；但换来的是「那天的节点跑的是什么」可以精确回答，且回滚等于指回旧 tag。
3. **k0s 的单二进制特性是架构上的必要条件**，不是偏好：没有包管理器、没有运行时 systemd 操纵，才能干净地装进 Kairos 镜像。
4. **多控制器 + 严格写边界**是 bindy 防止 split-brain 的关键设计；同步状态写在被同步资源上，从而支持强制对账。
5. **责任左移是双刃剑**：「集群升级是一个 PR」很好，但前提是评审流程与模板治理到位，否则 YAML 的简单性会变成新的漂移源。
6. **配套件同样重要**：VirtRigaud 解决声明式 VM，MetalLB/Traefik 保证 spoke 间一致，SPIRE/SPIFFE 是下一步的身份补完。
