# 用 Helm 在 Kubernetes 上部署 Harbor

> 原文标题：Deploying Harbor on Kubernetes using Helm
> 原文链接：https://www.cncf.io/blog/2026/01/05/deploying-harbor-on-kubernetes-using-helm/
> 发布日期：2026-01-05
> 原文作者：Dhruv Tyagi、Daniel Jiang（Broadcom）

---

## 核心要点

- Harbor 是七个组件的微服务集合：Core（REST API 与鉴权）、Portal、Registry（基于 Docker Distribution）、Job Service、PostgreSQL、Redis、可选 Trivy；默认自带 PostgreSQL 与 Redis，生产环境可换成外部实例。
- 上 Kubernetes 的六个理由里最硬的两条是**高可用**（组件挂掉由 kubelet 自动拉起）和**声明式管理**（Helm chart 让部署可复现、可版本控制）。
- 部署只需三步：`helm repo add harbor https://helm.goharbor.io` 加仓、改 `values.yaml`、`helm install harbor harbor/harbor --namespace harbor --create-namespace -f values.yaml`。
- `values.yaml` 里必须显式决定五件事：`expose.type`、`expose.tls.auto.commonName`、`expose.ingress.hosts.core`、`externalURL`，以及 `persistence` 下每个组件的 `storageClass`（集群没有默认 StorageClass 时必须逐项指定）。
- Helm 装完只算「跑起来了」，**不等于生产可用**：TLS 证书要自己签自己管，负载均衡器要手工建，备份、多副本、监控告警、RBAC 都还得补。
- 存储是 HA 的分水岭——单实例可以用 PVC，多副本 Harbor 通常要把 blob 放到对象存储（S3 等），否则多个 Registry 副本没法共享镜像层。

## 导读

这是 Harbor 部署系列的第二篇：上一篇讲怎么把 Harbor 装在虚拟机上，这一篇换成在符合上游一致性要求的 Kubernetes 平台上用 Helm 部署。文章先解释「为什么值得上 K8s」，再逐个过一遍 Harbor 的微服务组件以及一次 `docker push` 如何穿过它们，最后给出可以直接照抄的 Helm 命令与 `values.yaml` 改动清单。它诚实地承认了边界：这份指南把你带到「能 push 能 pull」，而证书、负载均衡、备份、监控这些生产化步骤全部留给你自己。

---

## 为什么要部署在 Kubernetes 上

Harbor 是不可或缺的开源容器镜像仓库，提供策略驱动的安全、基于角色的访问控制、漏洞扫描、镜像签名、镜像复制与分发等一系列能力。对于希望把容器化工作流理顺的组织来说，部署 Harbor 是常见且关键的一步。Harbor 的功能足够全面，本身也可以直接跑在虚拟机上。

这篇文章接着上一篇往下讲：如何在符合上游一致性要求的 Kubernetes 平台上，用 Helm 完成 Harbor 的部署。

如果你想先了解 Harbor 是什么、以及怎么把它装到虚拟机上，可以看[我们之前那篇博客](https://www.cncf.io/blog/2025/12/08/harbor-enterprise-grade-container-registry-for-modern-private-cloud/)。

把 Harbor 部署到 Kubernetes 上，有几个明显的好处：

- **可扩展性：** Kubernetes 能按需对 Harbor 组件做水平扩展。各个微服务可以独立扩缩容，以应对负载上升。
- **高可用：** Kubernetes 内置了 Pod 恢复、健康检查和自愈机制。某个 Harbor 组件挂掉，Kubernetes 会自动把它重启，把停机时间压到最小。
- **资源效率：** Kubernetes 通过高效的调度与资源分配来提升资源利用率。
- **声明式管理：** 配合 Helm chart 的基础设施即代码（IaC）实践，让 Harbor 的部署可复现、可版本控制、易于在多个环境之间维护。
- **原生集成：** 在 Kubernetes 上运行 Harbor，等于让仓库和消费镜像的工作负载处在同一个生态里，体验更连贯。
- **升级简单：** Helm 让 Harbor 的版本升级变成滚动更新，把服务中断降到最低。

## 理解 Harbor 的架构与组件

Harbor 采用微服务架构，每个组件在整个容器仓库生态里承担一项具体职责。理解这些组件，对顺利部署、排障和优化都至关重要。

图片来源：[Harbor 官方 GitHub 仓库](https://github.com/goharbor/website/blob/release-2.9.0/docs/img/architecture/architecture.png)

Harbor 的核心组件：

- **Harbor Core：** 提供主 REST API 的中心组件。它负责用户认证、授权、项目管理，并协调其他 Harbor 服务之间的通信。用户和自动化工具与 Harbor 打交道的主要接口就是它。
- **Harbor Portal：** 用 Angular 和 Clarity 构建的 Web 界面，提供管理仓库、项目、用户和配置的图形界面。它的所有操作都通过 Harbor Core 的 API 完成。
- **Harbor Registry：** 基于开源的 Docker Distribution 项目，负责容器镜像真正的存取。它实现 Docker Registry HTTP API v2 协议，管理镜像层（layer）与 manifest。
- **Harbor Job Service：** 管理异步任务和后台作业，例如 Harbor 实例之间的镜像复制、回收存储空间的垃圾回收（garbage collection）、以及漏洞扫描操作。它用基于队列的机制来高效处理作业。
- **Harbor Database（PostgreSQL）：** 存储全部 Harbor 元数据，包括用户账号、项目、访问控制策略、审计日志和镜像元数据。默认情况下 Harbor 会部署自己的 PostgreSQL 实例，但你也可以配置成使用外部数据库，这在生产环境很常见。
- **Harbor Redis：** 内存数据存储，用于缓存，同时充当 Harbor 各组件之间的消息代理。它通过缓存热点数据提升性能，并为实时操作提供通信通道。Harbor 会部署自己的 Redis 实例，但生产环境可以配置成使用外部 Redis。
- **Trivy（漏洞扫描器，可选）：** Harbor 通过 Trivy 集成漏洞扫描能力。Trivy 把镜像内容与 CVE 数据库比对，找出已知安全漏洞，并给出详细的安全问题报告。

下图是这些组件的相对位置——Core 是唯一的路由中心，其余组件各自只负责一类数据或一类异步任务：

{{< figure src="/images/posts/cncf/1380-deploying-harbor-on-kubernetes-using-helm/01-components.svg"
    caption="Harbor 的微服务组成：Core 对外提供 REST API 并协调其余组件，Portal 是纯前端，Registry 存 blob 与 manifest，Job Service 跑异步任务，PostgreSQL 存元数据，Redis 做缓存与消息，Trivy 负责扫描。" >}}

想深入理解 Harbor 的架构，可以看 Harbor 官方 GitHub 仓库上的 [Architecture Overview of Harbor](https://github.com/goharbor/harbor/wiki/Architecture-Overview-of-Harbor) Wiki 页面。

## 这些组件如何协作

当用户把镜像 push 到 Harbor，请求先流经 Harbor Core，由它完成认证和授权。随后镜像数据由 Registry 组件存储，元数据写入 PostgreSQL。Job Service 可以接着触发漏洞扫描，扫描结果再写回数据库。Redis 缓存频繁访问的数据以改善响应时间。如果配置了复制，就由 Job Service 异步把镜像拷贝到其他 Harbor 实例。

下图是一次 push 的完整路径，注意「扫描」是旁路而非阻塞链路：

{{< figure src="/images/posts/cncf/1380-deploying-harbor-on-kubernetes-using-helm/02-push-path.svg"
    caption="镜像推送路径：Core 先鉴权，Registry 落 blob 与 manifest，PostgreSQL 落元数据，扫描由 Job Service 异步触发，因此 push 的耗时不被扫描拖慢。" >}}

这种分布式架构带来了可扩展性、韧性和关注点分离，使 Harbor 适合企业级部署。

## 用 Helm 在 Kubernetes 上部署 Harbor

1. **前置条件**：
   - 一个运行中的 Kubernetes 集群
   - `kubectl` 已配置好，能访问该集群
   - Helm（推荐）以简化部署
   - 持久化存储的 provisioner（例如 NFS、iSCSI 等）。你也可以配置对象存储来存放 artifact 的 blob，这在部署 HA 版 Harbor 的用户中用得很广
   - 一个负载均衡器／Ingress controller／Gateway API，用来暴露 Harbor 服务

2. **下载 Harbor 部署清单**：获取官方的 Harbor Helm chart 或原始 Kubernetes YAML。通常更推荐 Helm，因为配置和管理更省事。

```
> helm repo add harbor https://helm.goharbor.io
> helm fetch harbor/harbor --untar
```

3. **配置 `values.yaml`**：定制 `values.yaml`（Helm 场景），明确以下内容：
   - 外部访问 URL
   - 持久卷使用的 StorageClass
   - 数据库配置（内部或外部 PostgreSQL）
   - Redis 配置
   - 安全设置（TLS/SSL 证书）
   - 管理员凭据

在我们这个具体场景里，改动的是：

- 把 `expose.type` 设为 `loadBalancer`
- 设置 `expose.tls.auto.commonName`（当 `expose.type` 不是 `ingress` 时必须设置）
- 把 `expose.ingress.hosts.core` 设为外部访问的 FQDN
- 如果你的集群没有默认 StorageClass，就要在 `persistence` 段里为所有 Pod 指定 `storageClass`
- 设置 `externalURL` 的 FQDN

> 💡 **译注**：为什么这三处必须一起改、少一处就报错？`expose.type` 决定了流量怎么进来，`expose.tls.auto.commonName` 是 Harbor 用内置 cert 生成器自签证书时的 CN——只有当流量由 Ingress controller 终结 TLS 时才会替你签好域名，走 `loadBalancer` 就必须自己给出域名，否则自签证书的 CN 是空的，客户端一律校验证书失败。`externalURL` 则是 Harbor 生成 token、重定向和示例 `docker login` 命令时用的对外地址，它不是跟 `expose` 联动的：如果它还是默认的 `https://core.harbor.domain`，即使 Ingress 配对了，`docker push` 也会被 token 里的 service 字段对不上而拒绝。三者本质上是「证书域名 == 对外域名 == token 签发域名」这一条一致性要求的不同侧面。

4. **部署 Harbor**：用 Helm 把 Harbor 装进集群。

```
> helm install harbor harbor/harbor --namespace harbor --create-namespace -f values.yaml
```

这条命令会创建 Harbor 所需的 Deployment、Service、StatefulSet 和 PersistentVolumeClaim。

5. 可选的，还有一个手工步骤是配置用于 Harbor 外部 IP 的负载均衡器。我们这边已经提前配好了。

6. **验证部署**：检查 Harbor 各 Pod 的状态，访问 UI，并做一次测试性的镜像 push/pull。

至此，用 Helm 在 Kubernetes 集群上部署 Harbor 的流程就结束了。Harbor 能跑起来，但还不算生产可用：SSL 证书需要手工配置和管理，Harbor 服务前面还需要一个负载均衡器。

生产部署还要额外考虑：为 Harbor 数据库和 Registry 存储制定备份与灾难恢复策略；用核心组件的多个副本实现高可用；用 Prometheus、Grafana 之类的工具配置监控与告警；以及实现恰当的访问控制策略与 RBAC 配置。

## 小结

在 Kubernetes 上部署 Harbor，为容器镜像管理提供了一套稳健、可扩展、云原生的方案。借助 Helm chart 和 Kubernetes 的编排能力，组织可以用最少的手工配置快速把 Harbor 跑起来，同时享受 Kubernetes 内置的可靠性与扩缩容特性。

这份部署指南的关键点包括：理解 Harbor 的微服务架构、正确配置持久化存储与网络、通过 UI 验证功能是否正常。这套基础部署能让 Harbor 进入可用状态，但要用于企业环境，还需要额外的加固与生产化步骤。

---

## 总结

- **组件认知是排障前提**：Harbor 的七个组件里，只有 Core 是全局路由点；镜像「数据」在 Registry，镜像「元数据」在 PostgreSQL，异步逻辑在 Job Service，缓存与消息在 Redis。出问题时先判断是哪一类数据不对，基本能立刻定位到组件。
- **`values.yaml` 的三个域名必须一致**：`expose.tls.auto.commonName`、`expose.ingress.hosts.core`（或 LoadBalancer 的外部域名）、`externalURL` 指向同一个 FQDN，否则会出现「UI 能打开但 `docker push` 401」这类典型错配。
- **存储决定 HA 上限**：单副本用 PVC 足够；要多个 Registry 副本，就得把 blob 移到对象存储，让副本之间共享同一份镜像层，PVC 只能解决「一个 Pod 独占一块盘」。
- **Helm 装完只是起点**：证书管理、负载均衡器、备份与容灾、监控告警、RBAC 这五项在原文里被明确列为「生产化还需要做的事」，别把「Pod Running」当成上线标准。
- 一句话概括：Harbor 上 K8s 的收益来自 Kubernetes 的自愈与 Helm 的可复现性，代价是要自己补齐证书、网络和存储这三块与平台强耦合的配置。
