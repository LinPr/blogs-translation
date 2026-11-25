# Harbor operator 1.0 正式发布

> 原文标题：Harbor operator 1.0 is available now!
> 原文链接：https://www.cncf.io/blog/2021/06/09/harbor-operator-1-0-is-available-now/
> 发布日期：2021-06-09
> 原文作者：Steven Zou

---

## 核心要点

- Harbor operator 1.0.0 正式 GA：用一份顶层 `HarborCluster` CR 就能描述整个 Harbor 栈——组件开关、依赖服务、后端存储、入口方式全在这一个 spec 里。
- 栈形态分三档：minimal 只装 `Portal`/`Core`/`Jobservice`/`Registry`/`Registry Controller`；standard 追加 `Notary`、`Trivy`、`ChartMuseum`、`Metrics Exporter`；full 再把 PostgreSQL、Redis、MinIO 一起拉进集群。
- 依赖服务可外用也可内置：`imageChartStorage`/`database`/`redis` 指向已有服务，`inClusterStorage`/`inClusterDatabase`/`inClusterCache` 交给 operator 部署默认实现（MinIO、zalando PostgreSQL、spotahome Redis）。
- 证书由 cert-manager 生成管理，入口走 ingress（v1beta1），已验证 NGINX、GCE、NSX NCP 三种 controller；1.0.1 计划支持 Contour、修 NCP 问题、验证 OpenShift 兼容性。
- 路线图包括补齐 azure/oss/gcs 存储驱动、支持移除可选组件、用 LoadBalancer 暴露服务、备份恢复、按组件做 HPA，以及一批 Day2 运维能力。

## 导读

Harbor 是 CNCF 的毕业项目级镜像仓库，但把它按生产标准装到 Kubernetes 上一直不算轻松——核心组件之外还要接数据库、缓存、对象存储、证书和入口。这篇公告说明 Harbor operator 1.0.0 如何把这些东西收进一份 `HarborCluster` CR：你可以只装 Harbor 本体，也可以让 operator 把依赖服务一起建进集群。作者还列清了当前能力边界和 1.0.1／后续小版本的路线图，其中包括尚未支持的存储驱动和 Day2 运维项。读完你能判断这个 operator 是否已经能接住自己的部署场景，以及哪些能力还得再等几个版本。

---

[Harbor](https://github.com/goharbor/harbor/) 是一个 CNCF 毕业项目，做的是开源的、可信的云原生镜像仓库，负责存储、签名和扫描内容。而 [Kubernetes operator](https://www.redhat.com/en/resources/oreilly-kubernetes-operators-automation-ebook?intcmp=701f2000001OMH6AAO) 是一种打包、部署和管理 Kubernetes 应用的方法：应用本身跑在 [Kubernetes](https://www.redhat.com/en/topics/containers/what-is-kubernetes) 上，管理方式则走 Kubernetes API 与 kubectl 工具链。借助 operator，用户可以更好地管理跑在 Kubernetes 里的应用的整个生命周期。

我们很高兴地宣布 Harbor operator [1.0.0](https://github.com/goharbor/harbor-operator/releases/tag/v1.0.0) 正式可用！非常感谢本次发布的贡献者，包括但不限于：[@holyhope](https://github.com/holyhope)、[@steven-zou](https://github.com/steven-zou)、[@sguyennet](https://github.com/sguyennet)、[@jMonsinjon](https://github.com/jMonsinjon)、[@mhurtrel](https://github.com/mhurtrel)、[@heww](https://github.com/heww)、[@bitsf](https://github.com/bitsf)、[@wangcanfengxs](https://github.com/wangcanfengxs)、[@Ghostbaby](https://github.com/Ghostbaby)、[@soulseen](https://github.com/soulseen)、[@chlins](https://github.com/chlins)、[@XavierDuthil](https://github.com/XavierDuthil)。我们相信这个 operator 能帮用户以更好的运维能力部署和管理 Harbor。

Harbor operator 提供了很高的可定制性：你只需配置顶层 CRD [`HarborCluster`](https://github.com/goharbor/harbor-operator/blob/v1.0.0/docs/CRD/custom-resource-definition.md)，就能按实际需要定义和配置属于自己的 Harbor 栈。下图是 Harbor operator 的整体架构。

{{< figure src="/images/posts/cncf/128-harbor-operator-1-0-is-available-now/01-cr-layers.svg"
    caption="Harbor operator 的 CR 层次：HarborCluster 拥有 Harbor CR，Harbor CR 再拥有各组件 CR；依赖服务既可以指向已有实例，也可以由 operator 通过 inCluster* spec 交给下游 operator 创建。" >}}

`HarborCluster` CR 通过拥有 `Harbor` CR 来定义整个 Harbor 仓库栈，而 `Harbor` CR 既代表核心组件，也代表 PostgreSQL 数据库、Redis 缓存、后端存储这类相关服务。要适配自己的环境，配置这个栈有几种方式。如果你已经装好了某些服务，可以直接复用，只需为后端存储服务设置 [imageChartStorage](https://github.com/goharbor/harbor-operator/blob/master/docs/CRD/custom-resource-definition.md#standard-imagechartstorage) spec、为数据库服务设置 [database](https://github.com/goharbor/harbor-operator/blob/master/docs/CRD/custom-resource-definition.md#standard-database) spec、为缓存服务设置 [redis](https://github.com/goharbor/harbor-operator/blob/master/docs/CRD/custom-resource-definition.md#standardredis) spec。如果你想让 Harbor operator 把相关依赖服务与 Harbor 组件一起部署进你的 Kubernetes 集群，只需声明相应需求：为后端服务设置 [inClusterStorage](https://github.com/goharbor/harbor-operator/blob/master/docs/CRD/custom-resource-definition.md#in-cluster-storage-configuration-inclusterstorage) spec、为数据库服务设置 [inClusterDatabase](https://github.com/goharbor/harbor-operator/blob/master/docs/CRD/custom-resource-definition.md#in-cluster-database-configurationinclusterdatabase) spec、为缓存服务设置 [inClusterCache](https://github.com/goharbor/harbor-operator/blob/master/docs/CRD/custom-resource-definition.md#in-cluster-cache-configurationinclustercache) spec。目前默认的集群内存储服务是 [Minio](https://github.com/minio/minio-operator)，默认的集群内数据库是 [zalando postgreSQL](https://github.com/zalando/postgres-operator)，默认的集群内缓存是 [spotahome redis](https://github.com/spotahome/redis-operator)。我们计划在不久的将来验证并接入更多第三方 operator。要通过 operator 成功部署 Harbor，必须先确保对应的底层 operator 已经部署，再在 `HarborCluster` CR 的 spec 中配置并启用集群内服务。[Harbor operator 仓库](https://github.com/goharbor/harbor-operator)提供了一个[一体化部署清单](https://github.com/goharbor/harbor-operator/blob/master/docs/installation/kustomization-all-in-one.md)，用一条命令即可部署所有底层 operator 以及 Harbor operator 本身。其他部署选项请参考详细的[安装指南](https://github.com/goharbor/harbor-operator/blob/master/docs/installation/kustomization-custom.md)。

> 💡 **译注**：这里的顺序不能反过来。Harbor operator 只负责创建 `MinIO`、`PostgreSQL`、`Redis` 这些第三方 operator 的自定义资源，自己并不包含它们的控制器逻辑——所以底层 operator 没装，`HarborCluster` 会一直卡在依赖资源无法就绪的状态。一体化清单之所以把所有底层 operator 打包在一起，就是为了避免这个先有鸡还是先有蛋的问题。

Harbor 仓库由多个服务组件构成。在 Harbor operator 中，每个服务组件都由一个独立的 CR 表示，并配有各自的 reconciling controller。各组件 controller 共享同一套 [reconcile 流程](https://github.com/goharbor/harbor-operator/blob/master/docs/LCM/controllers.md)。组件 CR 由上层的 `Harbor` CR 拥有和控制。组件分为两组：必装组件与可选组件。必装组件包括 `Portal`、`Core`、`Jobservice`、`Registry` 和 `Registry Controller`，默认必须安装。`Notary`（server 与 signer）、`Trivy`、`Chartmuseum` 和 `Metrics Exporter` 属于可选组件，需要在 spec 中显式配置才能加入 Harbor 部署栈。

Harbor operator 借助 [cert-manager](https://cert-manager.io/docs/) 项目生成和管理 Harbor 所需的各类证书。对外暴露相关访问服务则采用 ingress（v1beta1）。目前已验证的 ingress controller 有默认（NGINX）、GCE 和 NCP 三种，详见[此处](https://github.com/goharbor/harbor-operator#ingress-controller-types)。

## 当前特性：

- 部署栈具备高可定制性（以 `HarborCluster` CR 标识）
  - 最小栈：只提供核心组件，包括 Harbor Core、Registry、Registry Controller、Job Service 和 Web Portal
  - 标准栈：额外提供 Notary、Trivy、ChartMuseum、Metrics Exporter 等可选组件
  - 完整栈：额外提供数据库（PostgreSQL）、缓存（Redis）和存储（MinIO）等相关依赖服务
- 支持依赖服务外用部署或集群内部署两种方式
- 支持多种后端存储配置
  - filesystem：使用 Kubernetes volume 中的目录树作为存储驱动。
  - s3：把对象存放在 Amazon S3 bucket 中的驱动。
  - swift：把对象存放在 Openstack Swift 中的驱动。
- 支持更新已部署的 Harbor 集群
- 允许为各个组件单独配置副本数
- 支持原地升级
- 删除 Harbor 集群时一并删除所有关联资源
- 通过 ConfigMap 以声明式方式配置 Harbor 系统设置
- 支持通过 ingress 暴露服务（已验证 NGINX、GCE、NSX NCP）

## 接下来做什么？

我们正在规划补丁版本 1.0.1，它将聚焦于：

- 让 Harbor operator 支持 [Contour](https://github.com/projectcontour/contour) ingress controller
- 修复使用 NSX NCP ingress controller 时的问题
- 验证在 OpenShift 平台上的兼容性
- 修复若干功能缺陷

## 路线图：

未来版本中我们打算研究更多特性：

1. 更多后端存储驱动配置：
   - [azure](https://azure.microsoft.com/services/storage/)：把对象存放在 Microsoft Azure Blob Storage 中的驱动。
   - [oss](https://www.alibabacloud.com/product/oss)：把对象存放在阿里云 OSS 中的驱动。
   - [gcs](https://cloud.google.com/storage)：把对象存放在 Google Cloud Storage bucket 中的驱动。
2. 通过更新已部署 Harbor 集群的 spec 来移除可选组件。
3. 用 LoadBalancer 暴露服务。
4. 以便捷的方式备份与恢复数据（例如 registry layer、chartmuseum 数据、数据库内容等）。
5. 为每个组件提供[自动扩缩容](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)。

此外，我们还希望提供更多 Day2 运维能力，简化 Harbor 的使用方式、改善 Harbor 在 Kubernetes 上的用户体验。Day2 运维能力可能包含以下条目：

- 基于 CRD 的系统配置（目前已经支持基于 ConfigMap 的方式）
- 自动映射 Kubernetes namespace 与 Harbor project
- 自动注入 pull secret
- 容器镜像路径改写
- 透明的 proxy cache 设置

这些 Day2 运维功能已经在一个 [PoC 项目](https://github.com/szlabs/harbor-automation-4k8s)里做出原型，我们计划在不久的将来把它们移植进 Harbor operator 仓库。

另外，我们会继续重构顶层 CR `HarorCluster` 的 spec，让它更一致、更高效、更明确。

后续小版本也已排期。想了解其中会包含哪些新特性，请查看 1.1 release plan 与 1.2 release plan。

最后，我们非常重视来自社区的声音。期待与社区一起确定并认可对全球用户重要的特性。

## 快速上手：

[读这篇教程，动手试起来！](https://github.com/goharbor/harbor-operator/blob/v1.0.0/docs/tutorial.md)

## 参与贡献：

我们很期待你的反馈！如果你有兴趣为 Harbor operator 做贡献、想加入 operator 维护者小组，或者只是想给我们反馈，欢迎加入 [CNCF workspace](https://slack.cncf.io/) 上的 Slack 频道 [#harbor-operator-dev](https://cloud-native.slack.com/archives/CUB97PNBF)。

## 关于 Harbor

[Harbor](http://github.com/goharbor/harbor) 是一个开源、可信的云原生仓库项目，用于存储、签名和扫描容器镜像、Helm chart 以及其他任何符合 OCI 规范的制品。Harbor 在开源 Docker Distribution 的基础上扩展出了关键的企业级能力：认证与访问控制（支持 LDAP、AD，以及基于 OIDC 的 RBAC）、与第三方仓库的双向复制、高级垃圾回收，以及通过第三方镜像扫描与签名方案获得的真实性与来源能力。Harbor 支持 Docker Compose 与 Kubernetes，部署时间不到 30 分钟。Harbor 可以通过单一 Web 控制台完整管理，并附带一整套用 Swagger 管理的丰富 API。

## 与 Harbor 社区协作！

在 Twitter 上获取动态（[@project\_harbor](https://twitter.com/project_harbor)）

在 Slack 上与我们交流（[CNCF Slack](https://slack.cncf.io/) 上的 [#harbor](https://cloud-native.slack.com/messages/harbor) 与 [#harbor-dev](https://cloud-native.slack.com/messages/harbor-dev)）

在 GitHub 上与我们协作：[github.com/goharbor/harbor](https://github.com/goharbor/harbor)

参加社区会议：<https://github.com/goharbor/community/wiki/Harbor-Community-Meetings>

## 参考资料：

更多文档见[此处](https://github.com/goharbor/harbor-operator/tree/v1.0.0#documentation)。

---

## 总结

- **1.0.0 的核心交付物是一份 CR**：`HarborCluster` 用一个 spec 覆盖组件选择、依赖服务来源、存储驱动和入口方式，比手工维护一组 Helm values 更接近 Kubernetes 的声明式习惯。
- **依赖服务的外用／内置是二选一**：已有 PostgreSQL、Redis、对象存储就写 `database`/`redis`/`imageChartStorage` 指向它；想让 operator 包办则写 `inCluster*`，但前提是 MinIO、zalando postgres、spotahome redis 这几个底层 operator 已就绪。
- **存储驱动只覆盖三种**：filesystem、s3、swift。用 Azure Blob、阿里云 OSS 或 GCS 的场景，1.0 还没法直接声明，得等后续版本。
- **入口方式绑在 ingress v1beta1 上**：NGINX、GCE、NCP 已验证，Contour 要等 1.0.1。集群若已弃用 `v1beta1` ingress，需要提前确认兼容性。
- **容易踩的坑**：可选组件当前只能加、不能减（`删除可选组件` 仍在路线图上）；备份恢复、按组件 HPA、LoadBalancer 暴露都还没有，生产上要自己做。
- 一句话：这是把 Harbor 变成一个「可声明的 CR」的起点，而不是一套开箱即用的运维方案——1.0 解决的是「装得上、改得动」，Day2 的事还在路上。
