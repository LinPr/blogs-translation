# 我们在 Yahoo! JAPAN 如何为 OpenStack 上的 Kubernetes 做架构与规模化运营

> 原文标题：How We Architected and Run Kubernetes on OpenStack at Scale at Yahoo! JAPAN
> 原文链接：https://kubernetes.io/blog/2016/10/kubernetes-and-openstack-at-yahoo-japan/
> 发布日期：2016-10-24
> 原文作者：Yahoo! JAPAN 基础设施工程团队（Norifumi Matsuya、Hirotaka Ichikawa、Masaharu Miyamoto、Yuta Kinoshita）

---

## 核心要点

- 目标是「一份应用代码 → 多平台镜像 → 各平台部署」：代码推送到 GitHub Enterprise 后由 Jenkins 触发，分别产出裸金属镜像、Docker 容器镜像和 VM 镜像，统一存入 Artifactory 再分发到各平台。
- 在 30 多个 OpenStack 集群之上跑 Kubernetes，进而在 Kubernetes 上跑 OpenStack 自身——即「OpenStack on Kubernetes on OpenStack」，用这个「最小 OpenStack」为 Kubernetes 提供所需基础能力，把运维面收窄。
- 认证授权复用 OpenStack Keystone：API Server 启动时配置 Keystone 的 authURL，即可用 `OS_USERNAME`／`OS_PASSWORD` 认证；授权走 ABAC，由 Solinea 协助开发的工具把 Keystone 的 user/tenant 信息转成 Kubernetes 的 JSON policy 文件，并按 tenant 创建 namespace。
- 网络选择 Project Calico 而非 Flannel，关键理由是要能**从集群外直接访问 Pod IP**：Calico 在每个节点上用 BIRD 容器跑 BGP 广播生产 IP，默认只在集群内广播，配置外部 peering router 后即可外部直达；overlay 模型（如 Flannel）做不到这一点。
- 外部负载均衡靠「用 BGP 广播 ClusterIP」实现：既然 ClusterIP 能被广播出去，就在 L4 上从集群外部完成 External Load Balancing，绕开了当时没有完全匹配需求的 NodePort／LoadBalancer／Ingress。
- 存储走 Persistent Volume + OpenStack Cinder（以 OpenStack 作为 cloud provider）；服务发现用 SkyDNS addon，ClusterIP 被 BGP 广播后，名字解析在集群外同样可用。

## 导读

这篇文章是 Yahoo! JAPAN 基础设施团队的一手经验复盘，回答的是「在既有 OpenStack 私有云上，怎样把 Kubernetes 当作生产级部署平台用起来」。它不是功能介绍，而是一条条技术选择的**理由**：为什么认证要复用 Keystone 而不是另建一套用户体系、为什么网络选 Calico 而不是 Flannel、为什么外部负载均衡最后落到「BGP 广播 ClusterIP」这种非常规做法、持久化和服务发现分别用了什么。文章先给出覆盖 VM／裸金属／容器的三条镜像构建流水线，再逐层拆解平台架构与 Kubernetes 组件清单，最后落到租户隔离、认证授权、存储、网络、服务发现五个具体问题上。读完你能拿到一套可对照的选型清单，也能理解在每个决策点上「为什么不是另一个方案」。

---

*编者注：今天的文章来自 Yahoo! JAPAN 的基础设施工程团队，讲述他们如何在 Kubernetes 上运行 OpenStack。本文经授权翻译并做了语境上的编辑——原文发表于 [Yahoo! JAPAN 工程博客](http://techblog.yahoo.co.jp/infrastructure/os_n_k8s/)。*

**引言**

本文概述 Yahoo! JAPAN 如何在 Google 和 Solinea 的协助下，构建了一条把代码「一键」部署到运行在 OpenStack 上的 Kubernetes 的自动化工具链。

我们还会覆盖确保生产可用所需的基本安全、网络、存储与性能要求。

最后，我们会讨论用于构建 CI/CD 流水线的生态工具、Kubernetes 作为 VM／裸金属上部署平台的用法，以及 Kubernetes 架构概览，帮助你规划并部署自己的集群。

**前言**

自 2012 年公司开始使用 OpenStack 以来，我们的内部环境变化很快。我们最初「把硬件虚拟化」的目标已经通过 OpenStack 实现。然而随着云与容器技术的进展，我们需要能在多种平台上发布服务的能力。本文将给出我们的实例：把运行在 OpenStack 上的应用迁移到 Kubernetes。

**编码生命周期（Coding Lifecycle）**

这个项目的目标是：从一份应用代码出发，为所有需要的平台生成镜像，再把这些镜像部署到各平台。例如，当代码在代码仓库中发生变化时，CI（持续集成）工具会产出裸金属镜像、Docker 容器和 VM 镜像，推送到我们的镜像仓库，然后部署到各基础设施平台。

我们的 CI/CD 流水线使用以下产品：

| 功能 | 产品 |
| --- | --- |
| 代码仓库 | GitHub Enterprise |
| CI 工具 | Jenkins |
| 镜像仓库 | Artifactory |
| 缺陷跟踪系统 | JIRA |
| 部署裸金属平台 | OpenStack Ironic |
| 部署 VM 平台 | OpenStack |
| 部署容器平台 | Kubernetes |

镜像创建。每种镜像的创建流程如下图所示。

下图是三条并行的镜像构建流水线，它们共享同一个触发入口：

{{< figure src="/images/posts/kubernetes/117-kubernetes-and-openstack-at-yahoo-japan/01-fanout.svg" caption="代码推送是唯一触发点：Jenkins 按目标平台选择不同的构建器（Packer + Glance、diskimage-builder、docker build），产物统一进 Artifactory，再由各平台拉取部署。" >}}

**VM 镜像创建**：

1. 把代码推送到 GitHub
2. hook 触发 Jenkins master
3. 在 Jenkins slave 上启动 job
4. checkout Packer 仓库
5. 运行 Service Job
6. 由构建脚本执行 Packer
7. Packer 为 OpenStack Glance 启动 VM
8. 配置 VM 并安装所需应用
9. 创建快照并注册到 glance
10. 从 Glance 下载新建的镜像
11. 把镜像上传到 Artifactory

**裸金属镜像创建：**

1. 把代码推送到 GitHub
2. hook 触发 Jenkins master
3. 在 Jenkins slave 上启动 job
4. checkout Packer 仓库
5. 运行 Service Job
6. 由构建脚本下载基础裸金属镜像
7. 构建脚本配合 Packer 执行 diskimage-builder，生成裸金属镜像
8. 把新建的镜像上传到 Glance
9. 把镜像上传到 Artifactory

**容器镜像创建：**

1. 把代码推送到 GitHub
2. hook 触发 Jenkins master
3. 在 Jenkins slave 上启动 job
4. checkout Dockerfile 仓库
5. 运行 Service Job
6. 从 Artifactory 下载基础 docker 镜像
7. 若 Artifactory 中没有该 docker 镜像，则从 Docker Hub 下载
8. 执行 `docker build` 创建镜像
9. 把镜像上传到 Artifactory

**平台架构**

我们把焦点放在容器工作流上，走一遍我们如何把 Kubernetes 用作部署平台。该平台架构如下。

| 功能 | 产品 |
| --- | --- |
| 基础设施服务 | OpenStack |
| 容器宿主机 | CentOS |
| 容器集群管理器 | Kubernetes |
| 容器网络 | Project Calico |
| 容器引擎 | Docker |
| 容器镜像仓库 | Artifactory |
| 服务注册 | etcd |
| 源码管理 | GitHub Enterprise |
| CI 工具 | Jenkins |
| 基础设施编排（Provisioning） | Terraform |
| 日志 | Fluentd、Elasticsearch、Kibana |
| 指标 | Heapster、Influxdb、Grafana |
| 服务监控 | Prometheus |

我们用 CentOS 作为容器宿主机（OpenStack 实例），在上面安装 Docker、Kubernetes、Calico、etcd 等。当然，可以在 Kubernetes 上运行各种容器化应用。事实上，我们就把 OpenStack 作为这类应用之一来运行。没错，就是「OpenStack on Kubernetes on OpenStack」。我们目前有 30 多个 OpenStack 集群，很快变得难以管理和运维。因此，我们希望创建一个简单的「基础 OpenStack 集群」，提供 Kubernetes 所需的基础功能，让我们的 OpenStack 环境更易管理。

**Kubernetes 架构**

我稍微详细解释一下 Kubernetes 架构。架构图如下。

下图是控制面的写入路径，以及调度器与控制器如何基于同一份状态工作：

{{< figure src="/images/posts/kubernetes/117-kubernetes-and-openstack-at-yahoo-japan/03-flow.svg" caption="所有状态变更都经由 kube-apiserver 落到 etcd：apiserver 用 Keystone 完成认证、按 ABAC policy 判断能否操作；kube-scheduler 与 kube-controller-manager 通过 watch 感知变化并回写调度结果，各节点上的 etcd-proxy 则把本地请求转发到 etcd 集群。" >}}

| 产品 | 说明 |
| --- | --- |
| OpenStack Keystone | Kubernetes 的认证与授权 |
| OpenStack Cinder | 供 Pod（多个容器的分组）使用的外部卷 |
| kube-apiserver | 通过 REST API 配置并校验 Pod、Service 等对象（容器中服务的访问定义） |
| kube-scheduler | 把 Pod 分配到各节点 |
| kube-controller-manager | 执行状态管理，管理 replication controller |
| kubelet | 作为 agent 运行在每个节点上，管理 Pod |
| calico | 使用 BGP 实现 Pod 之间的互通 |
| kube-proxy | 配置 iptable NAT 表以配置 IP 与负载均衡（ClusterIP） |
| etcd | 分布式 KVS，存储 Kubernetes 与 Calico 的信息 |
| etcd-proxy | 运行在每个节点上，把客户端请求转发到 etcd 集群 |

**租户隔离** 为了支持像 OpenStack 那样的多租户使用，我们利用 OpenStack Keystone 做认证与授权。

**认证** 借助一个 Kubernetes 插件，OpenStack Keystone 可用于认证。在启动 Kubernetes API server 时加入 Keystone 的 authURL，我们就可以用 OpenStack 的 `OS_USERNAME` 和 `OS_PASSWORD` 做认证。**授权** 我们目前使用 Kubernetes 授权的 ABAC（Attribute-Based Access Control）模式。我们与咨询公司 Solinea 合作，他们帮助开发了一个工具，把 OpenStack Keystone 的用户与租户信息转换成 Kubernetes 的 JSON policy 文件，从而把 Kubernetes ABAC 的用户与 namespace 信息映射到 OpenStack 租户。随后我们在启动 Kubernetes API Server 时指定该 policy 文件。这个工具还会根据租户信息创建 namespace。这些配置使 Kubernetes 能够用 OpenStack Keystone 认证，并在被授权的 namespace 内操作。**卷与数据持久化** Kubernetes 提供了「Persistent Volume」子系统，作为 Pod 的持久存储。「Persistent Volume」能够支持云厂商存储，因此把 OpenStack 作为 cloud provider 使用时，就可以利用 OpenStack 的 cinder-volume 能力。**网络** Flannel 和其他多种网络方案都可以作为 Kubernetes 的网络模型，本项目我们使用了 Project Calico。Yahoo! JAPAN 推荐用纯 L3 网络构建数据中心，例如 redistribute ARP validation 或 IP CLOS 组网，而 Project Calico 与这个方向契合。当我们采用 Flannel 这类 overlay 模型时，无法从 Kubernetes 集群外部访问 Pod IP。但 Project Calico 使这成为可能。我们后面会讲到的负载均衡也使用了 Project Calico。

在 Project Calico 中，通过运行在 Kubernetes 各节点上的 BIRD 容器（开源路由软件）以 BGP 广播生产 IP。默认情况下只在集群内广播。通过在集群外设置 peering router，就可以从集群外部访问 Pod。

**外部服务负载均衡**

Kubernetes 的外部服务负载均衡器（从集群外访问服务）有多种选择，例如 NodePort、LoadBalancer 和 Ingress。我们没能找到完全匹配需求的方案。不过我们找到了一个几乎匹配的方案：用 Project Calico 的 BGP 广播用于内部服务负载均衡（从集群内部访问服务）的 Cluster IP，从而在集群外部实现 L4 的 External Load Balancing。

> 💡 **译注**：「用 BGP 广播 ClusterIP 来做外部负载均衡」值得单独说清楚：ClusterIP 本是一个只存在于集群内部的虚拟 IP，正常情况下外部不可路由。Calico 走的是纯 L3 方案，Pod IP 与 ClusterIP 在节点上都有真实的路由条目，由 BIRD 通过 BGP 通告给上游 router。因此只要在集群外配置 peering，上游网络就能学到「这个 ClusterIP 该往哪个节点送」，ClusterIP 于是变成一个可从外部访问的 VIP，L4 负载均衡由 ECMP 自然完成。代价也很明确：它要求外部网络支持 BGP，且 VIP 的可达性与路由通告强绑定——这也解释了为什么这套方案只在纯 L3 数据中心里成立，而不适用于 overlay 组网的集群。原文把「广播 ClusterIP」列为「几乎匹配需求」而非完美方案，原因也在此：它借用了内部服务的地址空间来做外部入口，入口与 Service 的生命周期被绑在一起。

**服务发现**

在 Kubernetes 中可以通过 SkyDNS addon 实现服务发现。它作为集群内部服务提供，在集群内可以像 ClusterIP 一样访问。由于 ClusterIP 被 BGP 广播出去，名字解析在集群外也能工作。把镜像创建工作流与 Kubernetes 结合起来，我们构建了下面这条工具链，使「从代码推送到部署」变得容易。

**小结**

总结一下：通过把镜像创建工作流与 [Kubernetes](http://www.kubernetes.io/) 结合，Yahoo! JAPAN 在 [Google](https://cloud.google.com/) 和 [Solinea](http://www.solinea.com/) 的协助下，成功构建了一条自动化工具链，使从代码推送到部署变得容易，同时兼顾了多租户、认证/授权、存储、网络、服务发现以及其他生产部署所必需的因素。我们希望上述关于构建 CI/CD 流水线所用生态工具、Kubernetes 作为 VM／裸金属部署平台、以及 Kubernetes 架构概览的讨论，能帮助你规划并部署自己的集群。感谢所有为这个项目提供帮助的人。

*——Norifumi Matsuya、Hirotaka Ichikawa、Masaharu Miyamoto、Yuta Kinoshita。*

*本文经授权翻译并做语境编辑——原文发表于 [Yahoo! JAPAN 工程师博客](http://techblog.yahoo.co.jp/infrastructure/os_n_k8s/)，属于聚焦 Kubernetes 的系列文章之一。*

## 总结

- 这套架构的核心取舍是「复用既有控制面」：认证授权不新造用户体系，直接对接 OpenStack Keystone，用 ABAC policy 把 Kubernetes 的 user/namespace 映射到 OpenStack 租户，省掉了双份账号与权限维护。
- 网络选型决定了后面所有能力：因为选了纯 L3 的 Calico 而不是 overlay 的 Flannel，才有「集群外可直达 Pod IP」和「BGP 广播 ClusterIP 做 L4 外部负载均衡」这两件事；若换成 overlay，这两条能力都不成立。
- 「OpenStack on Kubernetes on OpenStack」不是炫技，而是运维收敛手段：30 多个 OpenStack 集群难以管理，于是先造一个最小 OpenStack 集群，只提供 Kubernetes 需要的基础功能。
- 镜像流水线的价值在于「一份代码、三种产物」：VM、裸金属、容器三条链路共享 GitHub → Jenkins 的触发入口，产物统一进 Artifactory，平台侧只负责拉取，避免为每个平台维护独立的构建逻辑。
- 需要留意的边界：这套方案对基础设施有强假设（纯 L3 数据中心、外部网络支持 BGP、OpenStack 作为 cloud provider），搬到不具备这些前提的环境时，Calico 的外部可达性与 ClusterIP 广播都会失效。
- 当时的组件选型已明显带有时代痕迹：Heapster 做指标、SkyDNS 做服务发现、ABAC 做授权，这些在后续 Kubernetes 版本中分别被 metrics-server、CoreDNS 与 RBAC 取代，阅读时应把注意力放在「为什么这样选」而非「用了哪个组件」。
