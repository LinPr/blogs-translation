# 轻量级 Dragonfly 部署：不要数据库栈的 P2P 分发

> 原文标题：Lightweight Dragonfly Deployment: P2P Distribution Without the Database Stack
> 原文链接：https://www.cncf.io/blog/2026/08/13/lightweight-dragonfly-deployment-p2p-distribution-without-the-database-stack/
> 发布日期：2026-08-13
> 原文作者：Wenbo Qi (Gaius)，Dragonfly Maintainer

---

## 核心要点

- Dragonfly 轻量模式干掉 Manager、MySQL、Redis 三个组件，Scheduler 成为唯一协调者，一条 `helm install` 就能装完。
- 动态配置的替代品是一个 ConfigMap：`manager.addr` 未设置时，Scheduler 与 Client 读本地 `/etc/dragonfly/dynconfig.yaml`，`refreshInterval` 默认 1 分钟热加载，改配置不用重启 Pod。
- Scheduler 发现靠 headless Service：Client 用 DNS 解析出全部 Scheduler Pod IP，逐个做健康检查并剔除不健康的实例，扩缩容自动生效；`scheduler.addrs` 非空时覆盖 DNS。
- 集群里只跑三种工作负载：Scheduler（StatefulSet）、Seed Client（StatefulSet）、Client（DaemonSet，每个节点一个，`dfinit` 把 containerd 的镜像拉取改指到本地 dfdaemon）。
- 轻量模式没有持久任务和持久缓存元数据（要开 Redis），也没有 OpenAPI / Web 控制台 / PAT——这些能力仍必须上 Manager。
- 本地 `kind` 三节点集群实测：起 4 个 Pod（2 个 Client + 1 个 Scheduler + 1 个 Seed Client），`dfctl` 预热和 injector 注入都不需要 Manager。

## 导读

标准版 Dragonfly 为了「舰队级」运维，带了 Manager + MySQL + Redis 一整套控制面；但如果你只是想让单个集群的镜像拉取别把 registry 打爆，这套东西就是纯粹的运维负担。这篇文章讲的是另一条路：把 Manager 换成两个 Kubernetes 原生对象——一个 ConfigMap 承载动态配置，一个 headless Service 承担 Scheduler 发现——然后所有组件在「无 manager 地址」时自治运行。文章给出了完整的 `kind` 集群实操步骤、三种部署形态的能力对照表，以及什么时候该把 Manager 加回来。

---

Dragonfly 用 peer-to-peer（P2P）技术加速文件与容器镜像分发，但标准安装会部署多个组件和依赖。除了搬运数据的 Scheduler、Seed Client 和 Client 之外，传统部署还需要一个负责动态配置的 Manager，其背后是 MySQL 和 Redis。这套架构适合在大型多集群舰队上运行 Dragonfly 的平台团队，但对一个只想解决镜像拉取时 registry 过载的单集群来说，它可能过于沉重。

Dragonfly 支持一种轻量部署模式，可以去掉 Manager、MySQL 和 Redis。Scheduler 成为唯一的协调组件，整个部署用一条 Helm 命令即可完成。本文解释轻量架构如何运作，并演示如何在一个本地 `kind` 集群中把它跑起来。

## Manager 在舰队部署里做什么

Manager 是 Dragonfly 的控制面。它托管 Web 控制台，暴露供外部集成的开放 API（比如由 registry 触发的预热），管理多个 P2P 集群之间的关系，并向 Scheduler 和 Client 分发动态配置。它把状态持久化在 MySQL 里，用 Redis 做缓存和异步任务分发。

这些资源在舰队规模下是必需的。然而，对于一个专注于 P2P 分发的单集群来说，真正需要的功能只有动态配置一项。实践上，单集群的动态配置就是一组 YAML 设置，用来定义调度限额、黑名单，以及供 Client 发现 Scheduler 的端点信息。

把 Scheduler 和 Client 与 Manager 解耦之后，只要没有配置 Manager 地址，它们就能在没有数据库后端的情况下自主运行。

## 轻量模式如何运作

轻量部署用两个 Kubernetes 原生原语替代了 Manager 控制面：一个 ConfigMap 和一个 headless Service。

### 通过 ConfigMap 实现动态配置

当 `manager.addr` 未设置时，Scheduler 和 Client 从本地的 `/etc/dragonfly/dynconfig.yaml` 文件加载动态配置，而 Helm chart 是通过 `ConfigMap` 把这个文件挂载进去的。如果该文件不存在，启动时会生成默认值。

Scheduler 的 `dynconfig.yaml` 定义集群级调度参数：

```
# seedPeerClusterConfig is the seed peer cluster configuration.
seedPeerClusterConfig:
  # loadLimit is the seed peer concurrent upload limit.
  loadLimit: 2000

# schedulerClusterConfig is the scheduler cluster configuration.
schedulerClusterConfig:
  # candidateParentLimit is the candidate parent limit for scheduling.
  candidateParentLimit: 3
  # filterParentLimit is the filter parent limit for scheduling.
  filterParentLimit: 15

# schedulerClusterClientConfig is the client configuration.
schedulerClusterClientConfig:
  # loadLimit is the peer concurrent upload limit.
  loadLimit: 200
```

Scheduler 和 Client 会周期性地重新加载这份配置（由 `refreshInterval` 控制，默认一分钟）。ConfigMap 的更新会在这个刷新周期内到达运行中的 Pod，不需要重启 Pod。这些参数同样以 Helm values 的形式暴露（`scheduler.dynconfig`、`seedClient.dynconfig` 和 `client.dynconfig`），从而保持声明式、与 GitOps 对齐的配置方式。

### 通过 headless Service 实现 Scheduler 发现

在基于 Manager 的部署里，Client 向 Manager 查询可用的 Scheduler。在轻量部署里，Client 的 `dynconfig.yaml` 直接指向 Scheduler 的 headless Service：

```
scheduler:
  # addr is the address of the scheduler headless service with port,
  # resolved via DNS to discover all scheduler addresses.
  addr: dragonfly-scheduler.dragonfly-system.svc.cluster.local:8002
```

Client 进程（`dfdaemon`）通过 DNS 解析这个主机名，发现全部 Scheduler Pod IP，逐个做健康检查并过滤掉不健康的实例。如果你扩缩容 Scheduler StatefulSet，Client 会自动通过 DNS 发现更新后的端点。

如果 Scheduler 运行在静态 IP 地址上（例如在 Kubernetes 集群之外），你可以用 `scheduler.addrs` 显式定义它们。非空列表会覆盖 DNS 解析结果：

```
scheduler:
  # addrs is a static list of scheduler addresses with port. When non-empty,
  # it takes precedence over addr.
  addrs:
    - 192.168.1.10:8002
    - 192.168.1.11:8002
```

### 集群内的资源占用

集群里会部署三个主要工作负载组件：

1. **Scheduler（StatefulSet）：** 协调任务调度以及 peer 之间的分片分发。
2. **Seed Client（StatefulSet）：** 充当 P2P 网络中的根节点，直接从源仓库下载内容。
3. **Client（DaemonSet）：** 运行在每个节点上，`dfinit` 在其中配置 `containerd`，把镜像拉取路由到本地的 peer 客户端。

这套资源占用不需要数据库备份，升级时也不涉及迁移脚本。系统把状态维护在本地磁盘缓存中，而这些缓存可以随时从源站重建。

下图对比两种形态的控制面构成：

{{< figure src="/images/posts/cncf/1573-lightweight-dragonfly-deployment-p2p-distribution-without-the-database-stack/01-two-models.svg"
    caption="左侧为含 Manager 的标准部署（Client 向 Manager 询问 Scheduler 地址，状态落在 MySQL + Redis）；右侧为轻量部署，ConfigMap 承担动态配置、headless Service 承担 Scheduler 发现，且两者共用同一张 chart。" >}}

## 部署形态对比

Dragonfly 按运维需要提供三种部署选项。由于 Helm chart 默认禁用 Manager、MySQL 和 Redis，轻量部署就是主基线：

- **轻量部署：** 只部署 Scheduler、Seed Client 和 Client。适合单集群、边缘站点，或聚焦于 P2P 分发、任务执行与 `dfctl` CLI 预热的 CI/CD 流水线。
- **轻量部署 + Redis：** 在轻量架构上增加 Redis（`scheduler.database.redis.addrs`）。启用持久任务与持久缓存元数据保留。
- **含 Manager 的部署：** 同时部署 Manager 以及 MySQL 和 Redis。提供完整控制面能力，包括 Web 控制台、OpenAPI 端点、多集群管理和 API 触发的预热任务。

| **功能 / 能力** | **轻量** | **轻量 + Redis** | **含 Manager** |
| --- | --- | --- | --- |
| 黑名单支持 | 是 | 是 | 是 |
| 任务分发 | 是 | 是 | 是 |
| 持久任务 | 否 | 是 | 是 |
| 持久缓存任务 | 否 | 是 | 是 |
| 通过 `dfctl` 预热 | 是 | 是 | 是 |
| 通过 OpenAPI 预热 | 否 | 否 | 是 |
| 通过 Web 控制台预热 | 否 | 否 | 是 |
| Web 控制台 | 否 | 否 | 是 |
| OpenAPI 集成 | 否 | 否 | 是 |
| 个人访问令牌（PAT） | 否 | 否 | 是 |

## 在 `kind` 集群上分步搭建

### 1. 创建多节点集群

把下面的配置保存为 `kind-config.yaml`：

```
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
  - role: worker
  - role: worker
```

创建集群：

```
kind create cluster --config kind-config.yaml
```

### 2. 预加载 Dragonfly 容器镜像

拉取所需容器镜像并把它们加载进 `kind` 节点：

```
docker pull dragonflyoss/scheduler:latest
docker pull dragonflyoss/client:latest
docker pull dragonflyoss/dfinit:latest

kind load docker-image dragonflyoss/scheduler:latest
kind load docker-image dragonflyoss/client:latest
kind load docker-image dragonflyoss/dfinit:latest
```

### 3. 配置 Helm values

创建 `charts-config.yaml`。由于 `manager`、`mysql` 和 `redis` 默认禁用，这几个配置块直接省略：

```
scheduler:
  image:
    repository: dragonflyoss/scheduler
    tag: latest
  metrics:
    enable: true

seedClient:
  image:
    repository: dragonflyoss/client
    tag: latest
  metrics:
    enable: true

client:
  image:
    repository: dragonflyoss/client
    tag: latest
  metrics:
    enable: true
  dfinit:
    enable: true
    image:
      repository: dragonflyoss/dfinit
      tag: latest
    config:
      containerRuntime:
        containerd:
          configPath: /etc/containerd/config.toml
          proxyAllRegistries: true
```

### 4. 通过 Helm 部署 Dragonfly

用 Helm 安装 chart：

```
helm repo add dragonfly https://dragonflyoss.github.io/helm-charts/
helm install --wait --create-namespace --namespace dragonfly-system dragonfly dragonfly/dragonfly -f charts-config.yaml
```

确认 4 个 Pod 成功启动（每个 worker 节点一个 Client，外加一个 Scheduler 和一个 Seed Client）：

```
kubectl get po -n dragonfly-system
```

```
NAME                        READY   STATUS    RESTARTS   AGE
dragonfly-client-dhqfc      1/1     Running   0          3m
dragonfly-client-h58x6      1/1     Running   0          3m
dragonfly-scheduler-0       1/1     Running   0          3m
dragonfly-seed-client-0     1/1     Running   0          3m
```

### 5. 验证 P2P 路由

在某个 worker 节点内用 `crictl` 拉取一个镜像：

```
docker exec -i kind-worker /usr/local/bin/crictl pull alpine:3.19
```

检查本地 Client 的日志，确认传输走了 Dragonfly：

```
# Locate the client pod running on kind-worker
export POD_NAME=$(kubectl get pods --namespace dragonfly-system -l "app=dragonfly,release=dragonfly,component=client" -o=jsonpath='{.items[?(@.spec.nodeName=="kind-worker")].metadata.name}' | head -n 1)

# Retrieve the task ID for the alpine image
export TASK_ID=$(kubectl -n dragonfly-system exec ${POD_NAME} -- sh -c "grep -hoP 'library/alpine.*task_id=\"\K[^\"]+' /var/log/dragonfly/dfdaemon/* | head -n 1")

# Verify successful download execution
kubectl -n dragonfly-system exec -it ${POD_NAME} -- sh -c "grep ${TASK_ID} /var/log/dragonfly/dfdaemon/* | grep 'download task succeeded'"
```

下图是一次 `crictl pull` 在轻量模式下的完整走向：

{{< figure src="/images/posts/cncf/1573-lightweight-dragonfly-deployment-p2p-distribution-without-the-database-stack/02-p2p-flow.svg"
    caption="dfinit 改写 containerd 的镜像拉取指向本地 dfdaemon，dfdaemon 向 Scheduler 询问候选父节点，随后在 peer 之间做块级传输；只有当没有可用 peer 时才回源到 Seed Client。" >}}

**镜像与文件预热**

预热会在镜像铺开之前先把 P2P 缓存焐热。这个运维动作在没有 Manager 的情况下也能用。`dfctl` CLI 直接与 Scheduler 的 gRPC 端点交互，在 Seed Client 或节点 Client 上触发下载：

```
dfctl task preheat oci://docker.io/library/alpine:3.19 \
  --scheduler-endpoint http://dragonfly-scheduler.dragonfly-system.svc.cluster.local:8002 \
  --scope all_seed_peers
```

`dfctl` 同时支持带 registry 认证的 OCI 容器镜像 `(oci://)` 和标准 HTTP/HTTPS 文件下载 `(https://)`。`--scope` 参数指定预热作用于单个 Seed Client、全部 Seed Client，还是集群中的每一个 Client。由于 `dfctl` 打包在 Client 镜像内，预热任务可以直接用 `kubectl exec` 在 Kubernetes 里跑。

**给应用 Pod 注入分发工具**

容器运行时镜像代理处理的是镜像拉取，但应用经常还要下载机器学习模型、数据集文件或构建产物这类次要资源。

Dragonfly 提供 `dragonfly-injector`，一个 Kubernetes 的 mutating admission webhook，它把 Dragonfly 的 CLI 工具（`dfget`、`dfcache`、`dfstore`、`dfdaemon`）以及本地 `dfdaemon` 的 Unix socket 挂载注入到应用 Pod 中。这让工作负载无需修改基础镜像就能直接跑 P2P 下载。

injector 使用 cert-manager 为 webhook server 签发 TLS 证书。要启用 injector，更新你的 values 文件：

```
injector:
  enable: true
  replicas: 2
  image:
    registry: docker.io
    repository: dragonflyoss/injector
    tag: latest
  initContainerImage:
    registry: docker.io
    repository: dragonflyoss/client
    tag: latest
  certManager:
    enable: true
```

给应用 Pod 打上注解以启用工具注入：

```
apiVersion: v1
kind: Pod
metadata:
  name: test-pod
  annotations:
    dragonfly.io/inject: 'true'
    dragonfly.io/init-container-image: 'dragonflyoss/client:latest'
spec:
  containers:
    - name: app
      image: debian:stable-slim
      command: ['/bin/sh', '-c', 'sleep 3600']
```

Pod 创建时，准入 webhook 会追加一个 init container，把二进制复制到共享卷，并挂载节点的 dfdaemon socket，从而让应用可以直接执行 dfget 命令。

> 💡 **译注**：为什么这里用 admission webhook 而不是让用户改镜像？因为 P2P 工具链的注入面是「Pod 的 spec」，而 webhook 恰好能看到并改写每一个创建 Pod 的请求。这样一来，业务镜像保持原样、构建流水线不需要感知 Dragonfly，安全团队也能在一处（injector 的配置）统一控制哪些命名空间的 Pod 可以拿到分发工具。

## 什么时候该用 Manager 架构

当你把 Dragonfly 当作跨多集群环境的集中式平台服务来运营，或者团队需要 Web UI 与通过 OpenAPI 集成实现的自动化预热时，Manager 架构仍然是最优选择。

要启用完整控制面，在 Helm 配置里把 `manager.enable`、`mysql.enable` 和 `redis.enable` 设为 `true`。团队可以先从轻量部署起步，随着运维需求演进再扩到包含 Manager 的形态。

---

## 参考资源

**社区：** CNCF Slack 的 #dragonfly 频道

**文档与网站：** [Dragonfly 官网](https://d7y.io/) | [轻量部署指南](https://d7y.io/docs/next/getting-started/quick-start/kubernetes/lightweight-deployment/)

**GitHub 仓库：** [Dragonfly Core](https://github.com/dragonflyoss/dragonfly) | [Client](https://github.com/dragonflyoss/client) | [Injector](https://github.com/dragonflyoss/dragonfly-injector) | [Helm Charts](https://github.com/dragonflyoss/helm-charts)

---

## 总结

- **轻量模式的本质是把控制面「降级」成 K8s 原生对象。** Manager 的两个核心职责——下发动态配置、让 Client 找到 Scheduler——分别由 ConfigMap 和 headless Service 接管，剩下的调度逻辑本来就在 Scheduler 里。
- **配置热加载靠刷新周期，不靠重启。** `refreshInterval` 默认一分钟，意味着改完 ConfigMap 后最长要等一个周期才在 Pod 里生效；做排障时别急着 `kubectl rollout restart`。
- **该上 Manager 的判据是「要不要持久化和 API」。** 需要持久任务、持久缓存任务、Web 控制台、OpenAPI 预热或 PAT，就必须把 Manager + MySQL + Redis 加回来；只做 P2P 分发、`dfctl` 预热和 CLI 场景，轻量模式足够。
- **injector 解决的是镜像之外的那一半。** 模型权重、数据集、构建产物通常走 HTTP 下载，`dragonfly-injector` 通过 admission webhook 注入 `dfget` 等工具和 dfdaemon socket，让这部分流量也进入 P2P 网络。
- 一句话概括：Dragonfly 的「重」不在数据面，而在控制面——把控制面换成 K8s 原生原语，单集群就只剩三个工作负载和一份 YAML。