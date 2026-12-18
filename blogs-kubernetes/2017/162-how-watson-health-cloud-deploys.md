# Watson Health Cloud 如何用 Kubernetes 部署应用

> 原文标题：How Watson Health Cloud Deploys Applications with Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/07/how-watson-health-cloud-deploys/
> 发布日期：2017-07-14
> 原文作者：Sandhya Kapoor（IBM）

---

## 核心要点

- IBM Watson Platform for Health 此前用虚拟机部署医疗应用超过一年，因为 VM 太重、成本太高，转而评估 Kubernetes。
- 设计上是把应用容器与数据容器放进同一个 namespace，并用 sidecar 注入必需的 agent，以满足医疗行业的合规要求。
- 单台物理服务器上能跑的进程数比用虚拟机更多，容器化保证了系统资源的更优利用。
- 部署链路为 GitLab（制品）→ Jenkins（构建/retag/push 镜像）→ Bluemix 镜像仓库 → UrbanCode Deploy（kubectl 部署）→ IBM Cloud Kubernetes Service 集群。
- 日志由运行在容器内的 logmet agent 转发到云端日志服务，日志目录通过 PVC 挂载，Pod 销毁后日志不丢；日志与指标可进 Kibana/collectd 分析。
- 对外暴露服务用 Ingress；在 IBM Cloud Kubernetes Service 中，付费集群会自动安装好 Ingress controller。

## 导读

这是一篇企业落地案例，作者是 IBM Watson Platform for Health 的资深技术专家 Sandhya Kapoor。它回答的问题很具体：一个受合规约束的医疗云平台，如何把跑了多年的虚拟机部署迁到 Kubernetes，并把已有的 Jenkins、GitLab、UrbanCode Deploy 工具链接进这条新流水线。文中给出了容器与数据同 namespace + sidecar agent 的设计、日志持久化的做法，以及完整的 CI/CD 分工。对正在做"传统发布工具 + Kubernetes"整合的团队，这份流程拆解可以直接对照。

---

本文作者 [Sandhya Kapoor](https://www.linkedin.com/in/sandhyakapoor/)，IBM Watson Platform for Health 资深技术专家。

一年多以来，IBM 的 Watson Platform for Health 一直在我们的云平台上用虚拟机部署医疗应用。由于虚拟机对我们来说是成本高昂、笨重的方案，我们有意评估用 Kubernetes 来做部署。

我们的设计是把应用容器与数据容器放在同一个 namespace 中，并通过 sidecar 引入所需的 agent，以满足医疗行业的安全与合规要求。

相比使用虚拟机，我能在单台物理服务器上运行更多进程。同时，把应用跑在容器里也确保了系统资源的最优利用。

为了编排容器部署，我们使用 [IBM Cloud Kubernetes Service](https://cloud.ibm.com/containers-kubernetes/landing)——这是 IBM 的 Kubernetes 实现，用于跨主机集群自动化应用容器的部署、扩缩与运维，提供以容器为中心的基础设施。

借助 Kubernetes，我们的开发者可以利用容器的能力与灵活性快速开发高可用应用；借助集成且安全的卷服务，我们可以存储持久数据、在 Kubernetes Pod 之间共享数据，并在需要时恢复数据。

下面是运行在 Kubernetes 集群内的 Watson Care Manager 的快照。

在部署应用之前，用户必须先创建一个 worker node 集群。我可以用 kubectl 命令行创建集群，也可以从 [IBM Cloud](https://cloud.ibm.com/) 控制台创建。

我们的集群由一台或多台物理机或虚拟机组成，也就是 worker node，它们之间松耦合、可扩展，并由 Kubernetes master 集中监控与管理。当我们部署容器化应用时，Kubernetes master 会综合部署需求和集群可用容量，决定把应用部署到哪里。

用户向 Kubernetes 发起部署容器的请求，并指定高可用所需的副本数。Kubernetes 调度器决定 [Pod](https://kubernetes.io/docs/concepts/workloads/pods/pod/)（一个或多个容器的组）被调度到哪里、部署到哪些 worker node 上，并把这一信息内部存储在 Kubernetes 与 [etcd](https://github.com/coreos/etcd#etcd) 中。Pod 在 worker node 上的部署会依据运行时负载更新，从而优化 Pod 在集群中的放置。

每个 worker node 上运行的 kubelet 会定期轮询 kube API server。如果有新工作要做，kubelet 就拉取配置信息并采取行动，例如启动一个新的 Pod。

## 流程

下图是整条部署流水线：制品放在 GitLab，Jenkins 负责构建镜像，UrbanCode Deploy 负责把 Pod 落到集群里。

![Watson Health Cloud 的 CI/CD 部署链路：GitLab 存制品，Jenkins 构建并推送镜像，UCD 通过 kubectl 在 IBM Cloud Kubernetes Service 上创建或滚动更新 Pod。](/images/posts/kubernetes/162-how-watson-health-cloud-deploys/01-cicd-pipeline.svg)

*UCD —— IBM UrbanCode Deploy，是一个在你的各环境间自动化应用部署的工具。WH Cluster —— Kubernetes worker node。*

### 流程中 GitLab 的作用

我们把所有制品都存放在 GitLab，包括创建镜像所需的 Dockerfile、创建 Pod 所需的 YAML 文件，以及让医疗应用跑起来的配置文件。

### 流程中 GitLab 与 Jenkins 的交互

我们用 Jenkins 做持续集成与构建自动化，负责创建/拉取/重新打 tag 镜像，并把镜像推送到云上的 Docker 仓库。

具体来说，我们配置了一个 Jenkins job 与 GitLab 项目交互，获取最新的制品；然后按需求从 Docker/Bluemix 仓库拉取所需的中间镜像、从零创建新的 Docker 镜像，或者更新已有的 Docker 镜像。

镜像创建或更新完成后，Jenkins job 会把镜像推送到 Bluemix 仓库，保存最新镜像供 UrbanCode Deploy（UCD）组件拉取。

### 流程中 Jenkins 与 UCD 的交互

Jenkins job 被配置为使用 UCD 组件及其对应的应用、应用流程和 UCD 环境来部署应用。UCD 组件要使用的 Docker 镜像版本文件也由 Jenkins job 传给 UCD 组件。

### 流程中 UCD 的作用

UCD 用于部署，端到端的部署流程在这里自动化。UCD 组件流程包含以下步骤：

- 从 GitLab 下载部署所需的制品。
- 登录 Bluemix，并根据用于创建 Pod 的 Kubernetes 集群设置 KUBECONFIG。
- 用 `kubectl create` 命令在集群中创建应用 Pod。
- 如有需要，执行滚动更新来更新已有的 Pod。

### 在 IBM Cloud Kubernetes Service 中部署应用

在 IBM Cloud Kubernetes Service 中开通一个含 `<x>` 个 worker node 的集群。创建 Kubernetes 控制器以在 worker node 上部署容器；IBM Cloud Kubernetes Service 基础设施会从 IBM Cloud Container Registry 拉取 Docker 镜像来创建容器。我们尝试部署了一个应用容器，并在容器内运行 logmet agent（参见下文"用 logmet 容器读取和展示日志"），把应用日志转发到 IBM Cloud 的日志服务。在此过程中，用 YAML 文件创建 UrbanCode Deploy（UCD）所需的控制器资源。UCD agent 以 [DaemonSet](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/) 控制器的形式部署，用于连接 UCD server。应用部署的完整过程都发生在 UCD 中。为了让应用可被公网访问，我们创建了 service 资源，用于在 Pod 之间交互并访问容器服务。为支持存储，我们创建了 persistent volume claim 并为容器挂载该卷。

*UCD：IBM UrbanCode Deploy 是一个在你的各环境间自动化应用部署的工具。IBM Cloud Kubernetes Service：IBM 的 Kubernetes 实现。WH Docker Registry：Docker 私有镜像仓库。Common agent containers：我们期望把服务配置为使用 WHC 的必备 agent。我们部署了所有 ion 容器。*

### 用 logmet 容器读取和展示日志

Logmet 是一项云日志服务，帮助收集、存储和分析应用的日志数据。它还会聚合应用与环境的日志，形成统一的应用或环境洞察并转发出去。指标通过 collectd 传输。我们选择在容器内运行 logmet agent 进程的模式，由 agent 负责把日志转发到容器中配置的云日志服务。

应用 Pod 把应用的日志目录挂载到由 persistent volume claim 创建的存储空间上并写入日志，这样即使 Pod 消亡，日志也不会丢失。Kibana 是 Elasticsearch 的开源数据可视化插件，它在 Elasticsearch 集群已索引的内容之上提供可视化能力。

### 用 Ingress 暴露服务

[Ingress controller](https://kubernetes.io/docs/concepts/services-networking/ingress/#ingress-controllers) 是反向代理，通过 URL 把服务暴露到集群之外。它们充当外部 HTTP 负载均衡器，使用唯一的公网入口把请求路由到应用。

为了把服务暴露到集群外，我们使用了 Ingress。在 IBM Cloud Kubernetes Service 中，如果创建的是付费集群，系统会自动为我们安装 Ingress controller 供使用。通过创建一个指定服务路径的 YAML 资源文件，我们就能通过 Ingress 访问服务。

> 💡 **译注**：这篇文章里"数据容器与应用容器同 namespace + sidecar agent"的组合，本质上是把合规要求（审计、日志留存、密钥与数据的访问边界）从应用代码里挪到了部署拓扑里。namespace 提供的是 API 对象与网络策略的作用域，sidecar 提供的是"不改镜像也能注入能力"的手段；两者叠加，才让"同一份应用镜像在受监管环境里也能合规上线"成立。要注意 namespace 本身不是安全边界，真正的隔离要靠 Network Policy、RBAC 与 PSA 一起收紧。

---

## 总结

- **迁移动机是成本与密度，不是时髦。** 作者给出的第一条理由是虚拟机太贵太重、单机进程密度不够；容器化带来的是同一台物理机上更高的部署密度。
- **合规靠拓扑解决。** 应用容器、数据容器、必需 agent 同处一个 namespace，agent 用 sidecar 注入，使日志转发、卷挂载这些横切要求不必写进业务镜像。
- **旧工具链可以整体保留。** GitLab 存制品、Jenkins 做构建与 retag、UCD 做部署编排，Kubernetes 只替换了"最后一公里"的执行方式——UCD 内部仍是用 `kubectl create` 与滚动更新。
- **镜像版本是流水线的契约。** Jenkins 把镜像版本文件传给 UCD，UCD 按版本拉取并部署；这一条把"构建了什么"与"部署了什么"显式绑定，是回滚能力的前提。
- **有状态部分靠 PVC 兜底。** 日志目录挂到 PVC 上，Pod 重建不会带走日志；这也意味着存储类的选择直接影响日志可靠性，需要与保留策略一起设计。
- **对外入口交给 Ingress。** 付费集群自带 Ingress controller，用一份声明服务路径的 YAML 就能暴露服务，无需自己搭外部负载均衡。
