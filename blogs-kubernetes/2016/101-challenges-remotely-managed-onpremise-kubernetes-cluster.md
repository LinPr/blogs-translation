# 远程托管的本地裸金属 Kubernetes 集群难在哪

> 原文标题：Challenges of a Remotely Managed, On-Premises, Bare-Metal Kubernetes Cluster
> 原文链接：https://kubernetes.io/blog/2016/08/challenges-remotely-managed-onpremise-kubernetes-cluster/
> 发布日期：2016-08-02
> 原文作者：Bich Le（Platform9）

---

## 核心要点

- Platform9 Managed Kubernetes（PMK）的形态很不寻常：集群跑在客户的裸金属机器上，但开通、监控、排障与整个生命周期都由 WAN 另一侧的 SaaS 远程管理。
- 没有裸金属云 API、也没有 SSH 权限，节点管理靠「node pool + 配置管理」解决：装个 RPM/DEB 起 agent，节点自动出现在门户里，授权后进池，attach 时才划给某个集群。
- 首个 attach 触发集群初始化：agent 从 CM server 拉配置与脚本，装/升 Docker、起 bootstrap 与 main 两个 daemon、建 etcd、铺 flannel、起 kubelet 与对应角色的控制面组件。
- 把 kubelet 跑在容器里是踩过的最大的坑：往容器里挂 secret 目录这件事依赖一串脆弱的 nsenter 步骤，最终放弃，改为在宿主机上以原生进程跑 kubelet，稳定性显著提升。
- 网络问题被提前到「preflight」阶段：所有节点并行跑小测试程序，验证端口可绑定、节点间全端口全协议可达，两秒内出结果，把事后难查的故障变成事前明确的报错。
- 监控分层为硬件/OS、Kubernetes 核心、addon、应用四层，PMK 当时只做前 3 层；其中 addon 故障（DNS、ServiceLoadbalancer）是最主要的故障源，`pod restarts` 是最灵敏的信号。

## 导读

这篇文章回答的是一个很有代表性的工程问题：当你没法碰客户的机器、也不能假设有裸金属云 API 时，怎么把一套 Kubernetes 集群的安装、监控和排障都搬到远端去做。作者没有兜售架构图，而是按「节点管理 → 集群初始化 → 容器化 kubelet 的坑 → 网络 preflight → 监控分层」的顺序，把每一处失败和绕法都交代了一遍。真正值得读的是它对「控制面在 SaaS、数据面在客户机房」这种切分所付出的代价的诚实描述：每一次操作都要穿过 WAN、每一个端口都要假设被防火墙挡着、每一个决定（比如 kubelet 怎么跑）都会在版本组合上放大成难查的 bug。读完你能把这套取舍套用到自己的私有化交付或远程运维场景上。

---

**引言**

最近发布的 [Platform9 Managed Kubernetes](https://platform9.com/press/platform9-makes-easy-deploy-docker-containers-production-scale/)（PMK）是一个本地部署的企业级 Kubernetes 方案，但有个不太常见的转折：集群跑在用户的内部硬件上，而它们的开通、监控、排障与整体生命周期却由 Platform9 的 SaaS 应用远程管理。用户喜欢这种部署方式带来的直观体验与易用性，但这种做法也带来了很有意思的技术挑战。本文先介绍 PMK 的动机与部署架构，再概述我们遇到的技术挑战以及工程团队是怎么应对的。

**多操作系统引导模型**

与其前身 [Managed OpenStack](https://platform9.com/products/kvm/) 一样，PMK 的目标是让企业客户尽可能容易地部署与运维一个「私有云」——在当前语境下，就是一个或多个 Kubernetes 集群。为了照顾那些在某个特定 Linux 发行版上做了标准化的客户，我们的安装流程采用「bare OS」或「自带操作系统」模型：管理员在自己喜欢的 OS（Ubuntu-14、CentOS-7 或 RHEL-7）上装一个简单的 RPM 或 Deb 包，就把 PMK 部署到已有的 Linux 节点上。这个包由管理员从 Platform9 SaaS 门户下载，安装后会启动一个 agent；agent 里预置了安全连接并注册到运行在 WAN 侧客户 Platform9 SaaS 控制器所需的全部信息与凭据。

**节点管理**

第一个挑战是：既没有裸金属云 API，也没有 SSH 进入节点的通道，怎么配置 Kubernetes 节点。我们用 *node pool*（节点池）概念加配置管理技术解决了它。每个跑着 agent 的节点都会自动出现在 SaaS 门户里，用户由此可以*授权*该节点供 Kubernetes 使用。新授权的节点会自动进入一个*节点池*，表示它可用但尚未属于任何集群。管理员可以独立地创建一个或多个 Kubernetes 集群，它们初始是空的。此后任意时刻，他/她都可以请求把一个或多个节点挂到某个集群上。PMK 通过把指定数量的节点从池里转移到集群来满足该请求。节点被授权时，它的 agent 就变成一个配置管理 agent，向运行在 SaaS 应用里的 CM server 轮询指令，并具备下载与安装配置软件的能力。

集群创建与节点 attach/detach 操作通过 REST API、名为 *qb* 的 CLI 工具以及基于 SaaS 的 Web UI 暴露给管理员。下面的截图展示了 Web UI：一个名为 clus100 的三节点集群、一个空的 clus101 集群，以及那三个节点。

**集群初始化**

第一次把一个或多个节点挂到集群时，PMK 会把这些节点配置成一个完整的 Kubernetes 集群。目前，PMK 自动决定 Master 与 Worker 节点的数量与摆放。未来 PMK 会给管理员一个「advanced mode」选项，允许覆盖并自定义这些决定。随后 PMK 通过 CM server 给每个节点下发一份配置和一组脚本，按配置初始化该节点。这包括：安装或升级 Docker 到所需版本；启动两个 docker daemon（bootstrap 与 main）；创建 etcd K/V 存储；建立 flannel 网络层；启动 kubelet；以及运行与该节点角色（master 还是 worker）相匹配的 Kubernetes 组件。下图展示一个完全成型集群的组件布局。

**kubelet 也要容器化？**

我们遇到的另一个坎，源自最初决定按 [Multi-node Docker Deployment Guide](https://kubernetes.io/docs/getting-started-guides/docker-multinode/) 的建议把 kubelet 跑在容器里。我们发现这种做法的复杂度会引出许多难以排查的 bug，而且这些 bug 对 Kubernetes、Docker 与节点 OS 三者的版本组合很敏感。举个例子：为了支持 [Service Account](https://kubernetes.io/docs/user-guide/service-accounts/) 机制，kubelet 需要把包含 secret 的目录挂进容器。事实证明[在容器内部做这件事很棘手](https://github.com/kubernetes/kubernetes/issues/6848)，需要一串[复杂的步骤](https://github.com/kubernetes/kubernetes/blob/release-1.0/pkg/util/mount/nsenter_mount.go#L37)，而这串步骤相当脆弱。在连续修掉一连串问题之后，我们最终决定把 kubelet 作为宿主机 OS 上的原生程序运行，稳定性随之显著改善。

> 💡 **译注**：为什么「在容器里挂载宿主机目录」当年会这么难？因为 kubelet 本身跑在容器里时，它看到的挂载命名空间不是宿主机的；它要往业务容器里挂 secret，就必须先切进宿主机的 mount namespace 再执行 mount，这正是那串 `nsenter` 调用的由来。而 `nsenter` 依赖宿主机的 `nsenter` 二进制、依赖 PID 1 的可见性、还依赖容器以 `privileged` 或 `hostPID` 方式启动，环境稍有差异（发行版、Docker 版本、SELinux）就会失败。把 kubelet 放回宿主机后，它天然就在正确的命名空间里，这条脆弱链路直接消失——这也解释了后来 kubeadm 为什么坚持把 kubelet 作为 systemd 服务跑，而不是容器。

**跨过网络的坎**

PMK 的 Beta 版本目前在网络层使用[带 UDP 后端的 flannel](https://github.com/coreos/flannel)。在一个 Kubernetes 集群里，许多基础设施服务需要跨节点通信，用到各种端口（443、4001 等）与协议（TCP 与 UDP）。客户节点经常会（有意或无意地）阻断部分或全部流量，或者跑着与所需端口冲突的既有服务，从而造成不明显的故障。为应对这一点，我们尽量早发现配置问题并立即告知管理员。PMK 在安装 Kubernetes 软件之前，会对参与集群的所有节点跑一次「preflight」检查。这意味着在每个节点上运行小测试程序，验证：（1）所需端口可以绑定并监听；（2）节点之间能用全部所需端口与协议互相连通。这些检查并行执行，在集群初始化前两秒内就能完成。

**监控**

SaaS 托管的私有云，其价值之一就是 SaaS 团队的持续监控与问题早期发现。无需客户介入即可解决的问题会自动处理，其余问题则通过 UI 告警、邮件或实时通道主动联系客户。Kubernetes 监控是个巨大的话题，值得单独写一篇博文，这里只简单谈几点。我们把问题按层划分：（1）硬件与 OS；（2）Kubernetes 核心（例如 API server、controllers、kubelet）；（3）addon（例如 [SkyDNS](https://github.com/skynetservices/skydns) 与 [ServiceLoadbalancer](https://github.com/kubernetes/contrib/tree/master/service-loadbalancer)）；（4）应用。目前我们聚焦于第 1–3 层。我们见过的主要故障源之一是 addon 失败。如果 DNS 或 ServiceLoadbalancer 的反向 http 代理（很快会升级为 [Ingress Controller](https://github.com/kubernetes/contrib/tree/master/ingress/controllers)）挂了，应用服务就会开始失败。我们检测这类故障的一种方式，是用 Kubernetes API 本身来监控这些组件——该 API 被代理进 SaaS 控制器，使 PMK 支持团队能监控任意集群资源。要发现服务故障，我们关注的一个指标是 *pod restarts*（Pod 重启次数）。重启次数高，说明某个服务在持续失败。

下图示意这套「SaaS 侧控制、客户侧执行」的通路——注意节点是先被授权进池、再被划给某个集群的：

![节点装上 RPM/DEB 后 agent 主动向 SaaS 注册，先进入 node pool 待命，真正 attach 到集群时才由 CM server 下发配置脚本完成初始化——这条链路替代了「登录机器手工装」的传统做法。](/images/posts/kubernetes/101-challenges-remotely-managed-onpremise-kubernetes-cluster/01-flow.svg)

**后续话题**

我们在其他领域也遇到了复杂挑战，值得各自成文：（1）*用 [Keystone](http://docs.openstack.org/developer/keystone/) 做认证与授权*——Platform9 各产品使用的身份管理器；（2）*软件升级*，即如何让升级过程短暂且不中断应用；（3）*与客户外部负载均衡器的集成*（在缺乏良好自动化 API 的情况下）。

**结论**

[Platform9 Managed Kubernetes](https://platform9.com/products/docker/) 采用 SaaS 托管模型，试图把在客户数据中心里部署、运维与维护裸金属 Kubernetes 集群的复杂度隐藏起来。这些需求引出了一套独特的集群部署与管理架构，而它又引出了独特的技术挑战。本文概述了其中一些挑战以及我们的解法。想了解 PMK 背后的动机，可以看 Madhura Maskasky 的[博文](https://platform9.com/blog/containers-as-a-service-kubernetes-docker/)。

## 总结

- 这套架构的本质是把「控制面」搬到 WAN 侧：节点只需要能主动向外注册并拉取指令，因此不需要入向 SSH，也不需要裸金属云 API——这是它在客户严格网络策略下仍能工作的原因。
- node pool 与集群解耦是关键的抽象：授权、归属、初始化被拆成三个独立动作，才可能在没有 SSH 的前提下完成「把三台机器变成一个集群」。
- 容器化 kubelet 的教训值得记住：不是所有系统组件都适合装进容器，一旦它需要操作宿主机命名空间，就会与环境版本组合强耦合，稳定性代价远大于部署上的那点便利。
- preflight 检查是远程托管的必备件：在不能登录机器、故障只能靠间接信号观测的场景里，把「端口能不能绑、节点能不能通」提前成两秒钟的明确判定，比事后排查便宜一个数量级。
- 监控分层里 addon 层最容易被忽视却最容易出事：DNS 与 ServiceLoadbalancer 一挂，应用全挂，而 `pod restarts` 这类粗指标往往比细致的组件指标更早暴露问题。
