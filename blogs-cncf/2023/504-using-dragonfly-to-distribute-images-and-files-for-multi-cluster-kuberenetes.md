# 用 Dragonfly 为多集群 Kubernetes 分发镜像与文件

> 原文标题：Using dragonfly to distribute images and files for multi-cluster kuberenetes
> 原文链接：https://www.cncf.io/blog/2023/09/01/using-dragonfly-to-distribute-images-and-files-for-multi-cluster-kuberenetes/
> 发布日期：2023-09-01

---

## 核心要点

- Dragonfly 是基于 p2p 的镜像与文件分发加速系统，现为 CNCF 孵化级项目，用 `scheduler` + `seed peer` + `dfdaemon` 组成一个集群内的 p2p 网络。
- 多集群部署的推荐形态是「一个 Kubernetes 集群配一个 Dragonfly 集群，再用一个集中式 manager 统管多个 Dragonfly 集群」，因为 peer 只能在所属 Dragonfly 集群内调度与传输数据。
- 集群归属靠 scope 匹配决定，优先级从高到低为 CIDRs > IDC > Location；匹配不上时回落到默认 Dragonfly 集群。
- 实测同一镜像层（`82cb…`）：cluster A 首次回源 1.47s、命中远端 peer 缓存 37.48ms（约 39 倍）；cluster B 首次回源 4.97s、命中缓存 14.53ms（约 342 倍）。
- 跨集群不需要共享存储，cluster B 只需把 scheduler、seed peer、dfdaemon 指向 cluster A 里的 manager gRPC 地址与 Redis，复用同一套控制面。

## 导读

多集群 Kubernetes 的镜像分发有个隐藏难点：p2p 加速依赖节点之间能互连，而生产上的多个集群往往处在互不相通的网络里。Dragonfly 的答案是「数据面按集群切分、控制面集中统一」——每个 Kubernetes 集群跑一个 Dragonfly 集群，所有集群的元数据注册到同一个 manager。这篇文章给出了完整可复现的实操路径：用 kind 造出带 `cluster=a` / `cluster=b` 标签的节点，用 Helm 分别拉起两个 Dragonfly 集群，再通过 Jaeger 追踪逐条验证「首次回源」与「命中缓存」两种路径的真实耗时。读完你能拿走一套可以直接照抄的 charts 配置，以及 scope（CIDRs/IDC/Location）这套归属规则的用法。

---

Dragonfly 基于 p2p 技术提供高效、稳定、安全的文件分发与镜像加速能力，是云原生架构下的最佳实践与标准方案。它由云原生计算基金会（CNCF）托管，属于孵化级项目。

本文介绍如何为多集群 Kubernetes 部署 Dragonfly。一个 Dragonfly 集群管理一个网络内的集群。如果你有两个网络互不相通的集群，可以用两个 Dragonfly 集群分别管理各自的集群。

多集群 Kubernetes 的推荐部署方式是：用一个 Dragonfly 集群管理一个 Kubernetes 集群，再用一个集中式的 manager 服务管理多个 Dragonfly 集群。因为 peer 只能在自己的 Dragonfly 集群内传输数据，所以如果一个 Kubernetes 集群部署了一个 Dragonfly 集群，这个 Kubernetes 集群就形成了一个 p2p 网络，内部的 peer 只能在这个 Kubernetes 集群内调度与传输数据。

下图是这个推荐形态的控制面与数据面分工：

{{< figure src="/images/posts/cncf/504-using-dragonfly-to-distribute-images-and-files-for-multi-cluster-kuberenetes/01-manager-topology.svg"
    caption="manager 统一存集群与调度元数据，但 peer 之间的实际数据搬运被限制在各自 Dragonfly 集群内部，跨集群不共享缓存。" >}}

> 💡 **译注**：这里的关键设计是「控制面可以集中、数据面必须本地」。manager 只是一张注册表（哪个 Kubernetes 集群对应哪个 Dragonfly 集群、各自的 scope 是什么），真正传输 piece 的 peer 从不出集群。所以即便两个 Kubernetes 集群网络隔离，也能靠一个 manager 统一运维，而不用担心跨集群流量。

## 搭建 Kubernetes 集群

如果手头没有可用的 Kubernetes 集群，推荐使用 [Kind](https://kind.sigs.k8s.io/) 测试。

创建 kind 集群配置文件 `kind-config.yaml`，配置内容如下：

```
kind: Cluster  
apiVersion: kind.x-k8s.io/v1alpha4  
nodes:  
  - role: control-plane  
  - role: worker  
    extraPortMappings:  
      - containerPort: 30950  
        hostPort: 8080  
    labels:  
      cluster: a  
  - role: worker  
    labels:  
      cluster: a  
  - role: worker  
    labels:  
      cluster: b  
  - role: worker  
    labels:  
      cluster: b
```

用该配置文件创建集群：

```
kind create cluster --config kind-config.yaml
```

把 kubectl 的 context 切换到 kind 集群 A：

```
kubectl config use-context kind-kind
```

## Kind 加载 Dragonfly 镜像

拉取 Dragonfly 最新镜像：

```
docker pull dragonflyoss/scheduler:latest
docker pull dragonflyoss/manager:latest
docker pull dragonflyoss/dfdaemon:latest
```

Kind 集群加载 Dragonfly 最新镜像：

```
kind load docker-image dragonflyoss/scheduler:latest
kind load docker-image dragonflyoss/manager:latest
kind load docker-image dragonflyoss/dfdaemon:latest
```

## 创建 Dragonfly 集群 A

创建 Dragonfly 集群 A。集群内的 scheduler、seed peer、peer 以及集中式 manager 都应通过 helm 安装。

### 基于 helm charts 创建 Dragonfly 集群 A

创建 Dragonfly 集群 A 的 charts 配置文件 `charts-config-cluster-a.yaml`，配置内容如下：

```
containerRuntime:  
  containerd:  
    enable: true  
    injectConfigPath: true  
    registries:  
      - 'https://ghcr.io'  
  
scheduler:  
  image: dragonflyoss/scheduler  
  tag: latest  
  nodeSelector:  
    cluster: a  
  replicas: 1  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
  
seedPeer:  
  image: dragonflyoss/dfdaemon  
  tag: latest  
  nodeSelector:  
    cluster: a  
  replicas: 1  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
  
dfdaemon:  
  image: dragonflyoss/dfdaemon  
  tag: latest  
  nodeSelector:  
    cluster: a  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
  
manager:  
  image: dragonflyoss/manager  
  tag: latest  
  nodeSelector:  
    cluster: a  
  replicas: 1  
  metrics:  
    enable: true  
  config:  
    verbose: true  
    pprofPort: 18066  
  
jaeger:  
  enable: true
```

用该配置文件创建 Dragonfly 集群 A：

```
$ helm repo add dragonfly https://dragonflyoss.github.io/helm-charts/  
$ helm install --wait --create-namespace --namespace cluster-a dragonfly dragonfly/dragonfly -f charts-config-cluster-a.yaml  
NAME: dragonfly  
LAST DEPLOYED: Mon Aug  7 22:07:02 2023  
NAMESPACE: cluster-a  
STATUS: deployed  
REVISION: 1  
TEST SUITE: None  
NOTES:  
1. Get the scheduler address by running these commands:  
  export SCHEDULER_POD_NAME=$(kubectl get pods --namespace cluster-a -l "app=dragonfly,release=dragonfly,component=scheduler" -o jsonpath={.items[0].metadata.name})  
  export SCHEDULER_CONTAINER_PORT=$(kubectl get pod --namespace cluster-a $SCHEDULER_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")  
  kubectl --namespace cluster-a port-forward $SCHEDULER_POD_NAME 8002:$SCHEDULER_CONTAINER_PORT  
  echo "Visit http://127.0.0.1:8002 to use your scheduler"  
  
2. Get the dfdaemon port by running these commands:  
  export DFDAEMON_POD_NAME=$(kubectl get pods --namespace cluster-a -l "app=dragonfly,release=dragonfly,component=dfdaemon" -o jsonpath={.items[0].metadata.name})  
  export DFDAEMON_CONTAINER_PORT=$(kubectl get pod --namespace cluster-a $DFDAEMON_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")  
  You can use $DFDAEMON_CONTAINER_PORT as a proxy port in Node.  
  
3. Configure runtime to use dragonfly:  
  https://d7y.io/docs/getting-started/quick-start/kubernetes/  
  
  
4. Get Jaeger query URL by running these commands:  
  export JAEGER_QUERY_PORT=$(kubectl --namespace cluster-a get services dragonfly-jaeger-query -o jsonpath="{.spec.ports[0].port}")  
  kubectl --namespace cluster-a port-forward service/dragonfly-jaeger-query 16686:$JAEGER_QUERY_PORT  
  echo "Visit http://127.0.0.1:16686/search?limit=20&lookback=1h&maxDuration&minDuration&service=dragonfly to query download events"  
```

检查 Dragonfly 集群 A 是否部署成功：

```
$ kubectl get po -n cluster-a  
NAME                                 READY   STATUS    RESTARTS      AGE  
dragonfly-dfdaemon-7t6wc             1/1     Running   0             3m18s  
dragonfly-dfdaemon-r45bk             1/1     Running   0             3m18s  
dragonfly-jaeger-84dbfd5b56-fmhh6    1/1     Running   0             3m18s  
dragonfly-manager-75f4c54d6d-tr88v   1/1     Running   0             3m18s  
dragonfly-mysql-0                    1/1     Running   0             3m18s  
dragonfly-redis-master-0             1/1     Running   0             3m18s  
dragonfly-redis-replicas-0           1/1     Running   1 (2m ago)    3m18s  
dragonfly-redis-replicas-1           1/1     Running   0             96s  
dragonfly-redis-replicas-2           1/1     Running   0             45s  
dragonfly-scheduler-0                1/1     Running   0             3m18s  
dragonfly-seed-peer-0                1/1     Running   1 (37s ago)   3m18s
```

### 为 manager 的 REST 服务创建 NodePort service

创建 manager REST 服务的配置文件 `manager-rest-svc.yaml`，配置内容如下：

```
apiVersion: v1  
kind: Service  
metadata:  
  name: manager-rest  
  namespace: cluster-a  
spec:  
  type: NodePort  
  ports:  
    - name: http  
      nodePort: 30950  
      port: 8080  
  selector:  
    app: dragonfly  
    component: manager  
    release: dragonfly
```

用该配置文件创建 manager REST 服务：

```
kubectl apply -f manager-rest-svc.yaml -n cluster-a
```

### 访问 manager 控制台

访问 `localhost:8080` 即可看到 manager 控制台。用默认的 root 用户登录，用户名是 `root`，密码是 `dragonfly`。

默认情况下，Dragonfly 首次安装时会自动在 manager 中创建 Dragonfly 集群 A 的记录。你可以点击 Dragonfly 集群 A 查看详情。

## 创建 Dragonfly 集群 B

创建 Dragonfly 集群 B 时，需要先在 manager 控制台创建一条 Dragonfly 集群记录，再用 helm 安装该 Dragonfly 集群包含的 scheduler、seed peer 与 peer。

### 在 manager 控制台创建 Dragonfly 集群 B

访问 manager 控制台，点击 `ADD CLUSTER` 按钮添加 Dragonfly 集群 B 的记录。注意把 IDC 设为 `cluster-2`，以便与 IDC 为 `cluster-2` 的 peer 匹配。

Dragonfly 集群 B 记录创建成功。

### 用 scope 区分不同的 Dragonfly 集群

Dragonfly 集群需要声明自己服务的 scope。它只对 scope 内的 peer 提供 scheduler 服务与 seed peer 服务。Dragonfly 集群的 scope 在创建和更新控制台记录时配置。peer 的 scope 则在 peer 的 YAML 配置里配置，字段为 `host.idc`、`host.location` 与 `host.advertiseIP`，参见 [dfdaemon config](https://d7y.io/docs/next/reference/configuration/dfdaemon)。

如果 peer 的 scope 与某个 Dragonfly 集群的 scope 匹配，peer 会优先使用该 Dragonfly 集群的 scheduler 与 seed peer；如果没有匹配的 Dragonfly 集群，则使用默认的 Dragonfly 集群。

**Location**：Dragonfly 集群需要服务该 location 内所有 peer。当 peer 配置里的 location 与 Dragonfly 集群里的 location 匹配时，peer 会优先使用该 Dragonfly 集群的 scheduler 与 seed peer。多级用「|」分隔，例如「area|country|province|city」。

**IDC**：Dragonfly 集群需要服务该 IDC 内所有 peer。当 peer 配置里的 IDC 与 Dragonfly 集群里的 IDC 匹配时，peer 会优先使用该 Dragonfly 集群的 scheduler 与 seed peer。在 scope 中，IDC 的优先级高于 location。

**CIDRs**：Dragonfly 集群需要服务这些 CIDR 内所有 peer。peer 启动时会上报 advertise IP；如果 peer 配置中的 advertise IP 为空，peer 会自动获取暴露 IP 作为 advertise IP。当 peer 的 advertise IP 匹配 Dragonfly 集群的 CIDRs 时，peer 会优先使用该 Dragonfly 集群的 scheduler 与 seed peer。在 scope 中，CIDRs 的优先级高于 IDC。

> 💡 **译注**：scope 匹配的优先级顺序（CIDRs > IDC > Location）决定了「一个 peer 归哪个 Dragonfly 集群管」。之所以让 CIDRs 最高，是因为它最贴近物理网络事实——同一网段内的 peer 传输 piece 的带宽与延迟最有保障；Location 只是人写的层级标签，粒度最粗，所以优先级最低。配置时若两类 scope 同时命中不同集群，务必按这个顺序确认最终归属。

### 基于 helm charts 创建 Dragonfly 集群 B

在 manager 控制台里根据集群信息创建 charts 配置。

- `scheduler.config.manager.schedulerClusterID` 使用 manager 控制台中 cluster-2 信息里的 Scheduler cluster ID。
- `scheduler.config.manager.addr` 是 manager gRPC 服务器的地址。
- `seedPeer.config.scheduler.manager.seedPeer.clusterID` 使用 manager 控制台中 cluster-2 信息里的 Seed peer cluster ID。
- `seedPeer.config.scheduler.manager.netAddrs[0].addr` 是 manager gRPC 服务器的地址。
- `dfdaemon.config.host.idc` 使用 manager 控制台中 cluster-2 信息里的 IDC。
- `dfdaemon.config.scheduler.manager.netAddrs[0].addr` 是 manager gRPC 服务器的地址。
- `externalManager.host` 是 manager gRPC 服务器的主机名。
- `externalRedis.addrs[0]` 是 redis 的地址。

创建 Dragonfly 集群 B 的 charts 配置文件 `charts-config-cluster-b.yaml`，配置内容如下：

```
containerRuntime:  
  containerd:  
    enable: true  
    injectConfigPath: true  
    registries:  
      - 'https://ghcr.io'  
  
scheduler:  
  image: dragonflyoss/scheduler  
  tag: latest  
  nodeSelector:  
    cluster: b  
  replicas: 1  
  config:  
    manager:  
      addr: dragonfly-manager.cluster-a.svc.cluster.local:65003  
      schedulerClusterID: 2  
  
seedPeer:  
  image: dragonflyoss/dfdaemon  
  tag: latest  
  nodeSelector:  
    cluster: b  
  replicas: 1  
  config:  
    scheduler:  
      manager:  
        netAddrs:  
          - type: tcp  
            addr: dragonfly-manager.cluster-a.svc.cluster.local:65003  
        seedPeer:  
          enable: true  
          clusterID: 2  
  
dfdaemon:  
  image: dragonflyoss/dfdaemon  
  tag: latest  
  nodeSelector:  
    cluster: b  
  config:  
    host:  
      idc: cluster-2  
    scheduler:  
      manager:  
        netAddrs:  
          - type: tcp  
            addr: dragonfly-manager.cluster-a.svc.cluster.local:65003  
  
manager:  
  enable: false  
  
externalManager:  
  enable: true  
  host: dragonfly-manager.cluster-a.svc.cluster.local  
  restPort: 8080  
  grpcPort: 65003  
  
redis:  
  enable: false  
  
externalRedis:  
  addrs:  
    - dragonfly-redis-master.cluster-a.svc.cluster.local:6379  
  password: dragonfly  
  
mysql:  
  enable: false  
  
jaeger:  
  enable: true
```

用该配置文件创建 Dragonfly 集群 B：

```
$ helm install --wait --create-namespace --namespace cluster-b dragonfly dragonfly/dragonfly -f charts-config-cluster-b.yaml  
NAME: dragonfly  
LAST DEPLOYED: Mon Aug  7 22:13:51 2023  
NAMESPACE: cluster-b  
STATUS: deployed  
REVISION: 1  
TEST SUITE: None  
NOTES:  
1. Get the scheduler address by running these commands:  
  export SCHEDULER_POD_NAME=$(kubectl get pods --namespace cluster-b -l "app=dragonfly,release=dragonfly,component=scheduler" -o jsonpath={.items[0].metadata.name})  
  export SCHEDULER_CONTAINER_PORT=$(kubectl get pod --namespace cluster-b $SCHEDULER_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")  
  kubectl --namespace cluster-b port-forward $SCHEDULER_POD_NAME 8002:$SCHEDULER_CONTAINER_PORT  
  echo "Visit http://127.0.0.1:8002 to use your scheduler"  
  
2. Get the dfdaemon port by running these commands:  
  export DFDAEMON_POD_NAME=$(kubectl get pods --namespace cluster-b -l "app=dragonfly,release=dragonfly,component=dfdaemon" -o jsonpath={.items[0].metadata.name})  
  export DFDAEMON_CONTAINER_PORT=$(kubectl get pod --namespace cluster-b $DFDAEMON_POD_NAME -o jsonpath="{.spec.containers[0].ports[0].containerPort}")  
  You can use $DFDAEMON_CONTAINER_PORT as a proxy port in Node.  
  
3. Configure runtime to use dragonfly:  
  https://d7y.io/docs/getting-started/quick-start/kubernetes/  
  
  
4. Get Jaeger query URL by running these commands:  
  export JAEGER_QUERY_PORT=$(kubectl --namespace cluster-b get services dragonfly-jaeger-query -o jsonpath="{.spec.ports[0].port}")  
  kubectl --namespace cluster-b port-forward service/dragonfly-jaeger-query 16686:$JAEGER_QUERY_PORT  
  echo "Visit http://127.0.0.1:16686/search?limit=20&lookback=1h&maxDuration&minDuration&service=dragonfly to query download events"  
```

检查 Dragonfly 集群 B 是否部署成功：

```
$ kubectl get po -n dragonfly-system  
NAME                                READY   STATUS    RESTARTS   AGE  
dragonfly-dfdaemon-q8bsg            1/1     Running   0          67s  
dragonfly-dfdaemon-tsqls            1/1     Running   0          67s  
dragonfly-jaeger-84dbfd5b56-rg5dv   1/1     Running   0          67s  
dragonfly-scheduler-0               1/1     Running   0          67s  
dragonfly-seed-peer-0               1/1     Running   0          67s
```

Dragonfly 集群 B 创建成功。

## 用 Dragonfly 为多集群 Kubernetes 分发镜像

### Containerd 在集群 A 中经 Dragonfly 首次回源拉取镜像

在 kind-worker 节点上拉取 `ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5` 镜像：

```
docker exec -i kind-worker /usr/local/bin/crictl pull ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5
```

暴露 Jaeger 的 16686 端口：

```
kubectl --namespace cluster-a port-forward service/dragonfly-jaeger-query 16686:16686
```

在 <http://127.0.0.1:16686/search> 打开 Jaeger 页面，按 Tags ``http.url="/v2/dragonflyoss/dragonfly2/scheduler/blobs/sha256:82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399?ns=ghcr.io"`` 搜索追踪：

追踪详情：

首次通过 Dragonfly 回源拉取镜像时，peer 使用 cluster-a 的 scheduler 与 seed peer。下载 `82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399` 层耗时 1.47s。

### Containerd 在集群 A 中命中远端 peer 缓存拉取镜像

在 kind-worker2 节点上拉取 `ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5` 镜像：

```
docker exec -i kind-worker2 /usr/local/bin/crictl pull ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5
```

暴露 Jaeger 的 16686 端口：

```
kubectl --namespace cluster-a port-forward service/dragonfly-jaeger-query 16686:16686
```

在 <http://127.0.0.1:16686/search> 打开 Jaeger 页面，按 Tags ``http.url="/v2/dragonflyoss/dragonfly2/scheduler/blobs/sha256:82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399?ns=ghcr.io"`` 搜索追踪：

追踪详情：

命中远端 peer 缓存拉取镜像时，peer 使用 cluster-a 的 scheduler 与 seed peer。下载 `82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399` 层耗时 37.48ms。

### Containerd 在集群 B 中经 Dragonfly 首次回源拉取镜像

在 kind-worker3 节点上拉取 `ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5` 镜像：

```
docker exec -i kind-worker3 /usr/local/bin/crictl pull ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5
```

暴露 Jaeger 的 16686 端口：

```
kubectl --namespace cluster-b port-forward service/dragonfly-jaeger-query 16686:16686
```

在 <http://127.0.0.1:16686/search> 打开 Jaeger 页面，按 Tags ``http.url="/v2/dragonflyoss/dragonfly2/scheduler/blobs/sha256:82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399?ns=ghcr.io"`` 搜索追踪：

追踪详情：

首次通过 Dragonfly 回源拉取镜像时，peer 使用 cluster-b 的 scheduler 与 seed peer。下载 `82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399` 层耗时 4.97s。

### Containerd 在集群 B 中命中远端 peer 缓存拉取镜像

在 kind-worker4 节点上拉取 `ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5` 镜像：

```
docker exec -i kind-worker4 /usr/local/bin/crictl pull ghcr.io/dragonflyoss/dragonfly2/scheduler:v2.0.5
```

暴露 Jaeger 的 16686 端口：

```
kubectl --namespace cluster-b port-forward service/dragonfly-jaeger-query 16686:16686
```

在 <http://127.0.0.1:16686/search> 打开 Jaeger 页面，按 Tags ``http.url="/v2/dragonflyoss/dragonfly2/scheduler/blobs/sha256:82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399?ns=ghcr.io"`` 搜索追踪：

追踪详情：

命中远端 peer 缓存拉取镜像时，peer 使用 cluster-b 的 scheduler 与 seed peer。下载 `82cbeb56bf8065dfb9ff5a0c6ea212ab3a32f413a137675df59d496e68eaf399` 层耗时 14.53ms。

四组实测结果放在一起看，冷热路径的差距非常直观：

{{< figure src="/images/posts/cncf/504-using-dragonfly-to-distribute-images-and-files-for-multi-cluster-kuberenetes/02-back-to-source-vs-cache.svg"
    caption="同一次拉取，第一次必须有人去 ghcr.io 回源，之后集群内已有 peer 持有该层，scheduler 把请求直接指向缓存持有者。" >}}

## 参考链接

Dragonfly 官网：<https://d7y.io/>

Dragonfly GitHub 仓库：<https://github.com/dragonflyoss/Dragonfly2>

Dragonfly Slack 频道：[#dragonfly](https://cloud-native.slack.com/messages/dragonfly/)，位于 [CNCF Slack](https://slack.cncf.io/)

Dragonfly 讨论组：[dragonfly-discuss@googlegroups.com](mailto:dragonfly-discuss@googlegroups.com)

Dragonfly Twitter：[@dragonfly\_oss](https://twitter.com/dragonfly_oss)

Nydus 官网：<https://nydus.dev/>

Nydus GitHub 仓库：<https://github.com/dragonflyoss/image-service>

---

## 总结

- **一对一的网络边界是硬约束**：peer 的 p2p 传输不出 Dragonfly 集群，所以 Kubernetes 集群与 Dragonfly 集群的对应关系必须是 1:1，多集群只能靠 manager 在控制面上汇总。
- **scope 决定归属，优先级别记错**：CIDRs > IDC > Location，匹配失败才回落到默认集群。本文用 `host.idc: cluster-2` 把集群 B 的 peer 精确绑到 cluster B 的记录上。
- **冷启动与热命中是两个数量级的问题**：cache miss 要付回源代价（1.47s / 4.97s），cache hit 只剩集群内传输（37.48ms / 14.53ms），所以预热与 seed peer 的分布比单纯扩容更影响体验。
- **集群 B 复用集群 A 的控制面是低成本做法**：`manager.enable: false` + `externalManager` + `externalRedis`，只保留本地 scheduler / seed peer / dfdaemon，不需要第二套 MySQL/Redis。
- **验证手段建议固定为 Jaeger 追踪**：charts 里 `jaeger.enable: true` 后可按 `http.url` 精确过滤到某个 blob 层，逐层对比耗时，比看日志可靠。
