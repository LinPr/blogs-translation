# 让 Kubernetes 零停机的跨集群联邦

> 原文标题：Federating clusters for zero-downtime Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/07/27/federating-clusters-for-zero-downtime-kubernetes/
> 发布日期：2026-07-27
> 原文作者：Dominik Táskai（CNCF Ambassador、Linkerd Contributor）

---

## 核心要点

- Linkerd multicluster 的三种模式**可以在同一批链路上共存**：模式由服务上的 label 逐个选择，`mirror.linkerd.io/federated=member` 触发联邦，`exported=remote-discovery` 是 flat 镜像，`exported=true` 是 gateway 镜像。
- 关键区别是网络要求：**gateway 模式只需要 gateway IP 可达**，flat 与 federated 模式需要 pod IP 之间真正可路由（GCP 上 peered VPC 的 VPC-native GKE 集群天然满足）。
- 全套验证用三个 GKE 集群、六条方向链路搭成：`frontend` 联邦（9 个 pod 跨三集群均摊）、`api` flat 镜像、`analytics` gateway 镜像。
- 混沌测试把 `east` 副本全部缩到 0：**federated 服务零错误地自动重平衡到 50/50**，而 flat 镜像返回 503、gateway 镜像返回 502——这是镜像模式的正确行为，因为客户端点名要哪个远端。
- 五个最容易踩的坑：VPC peering 双向必须带 `--export-custom-routes` / `--import-custom-routes`；regional 集群的 `--num-nodes 1` 实际是 3 个节点；GKE 默认 CIDR 会重叠；消费方每个链路需要一个 service-mirror controller；联邦服务的后缀 `<svc>-federated` 不能改。
- 成本参考：三个 `e2-medium` 单节点 Standard 集群约 **10–15 美元/天**，跑完记得执行 teardown。

## 导读

多区域部署总会遇到同一个尴尬时刻：某个集群整体消失，而两个区域外那份一模一样的服务副本形同虚设，因为没有任何东西把它们当作一个整体来对待。Linkerd 的 multicluster 扩展把多个集群里的同名服务呈现为一个负载均衡的端点，但官方文档只分别讲了每一种模式——真实平台从来不会只选一种。这篇文章用三个 GKE 集群、六条方向链路和一次真实的集群级故障演练，把联邦、flat 镜像、gateway 镜像三种模式装进同一套链路里，并给出可复制的脚本、决策表和踩坑清单。读完你会有能力按服务而不是按平台来选择多集群模式。

---

每一个多区域部署最终都会遇到同一个尴尬时刻：一整个集群消失了，而两个区域之外跑着的那份一模一样的服务副本，此刻等于不存在——因为没有任何东西把它们当作同一个东西来对待。故障切换变成一本操作手册：恢复、改写 DNS、然后等待一次你在纸面上已经付过钱去承受的故障。

Linkerd 的 multicluster 扩展补上了这个缺口：它让多个集群把一个服务呈现为单一的、负载均衡的端点。而官方任务文档一笔带过的地方在于：真实平台几乎从来不会只选*一种* multicluster 模式。有些服务想要联邦（同样的服务到处都在、一个端点、自动故障切换），另一些服务想要镜像（按名字访问某个特定的远端服务），而你常常希望两种模式活在**同一批链路**上。文档把每种模式单独走了一遍，而本文把三种模式串在一起，横跨三个 GKE 集群、一套全网状（full-mesh）链路拓扑、一次干掉整个集群的混沌测试，以及你可以克隆下来直接在新 GCP 项目上跑的脚本。

**配套仓库**：本文引用的每个脚本都在[这个仓库](https://github.com/dtaskai/linkerd-multicluster-demo)里。欢迎克隆、填上你的 project ID 然后直接跑。

## Linkerd multicluster 的三种模式：gateway、flat 与 federated

Linkerd 的 multicluster 扩展支持三种模式。好处在于它们并不互斥：在同一批已链路的集群上，模式是通过 label **按服务**选择的。

| 模式 | Label | 会发生什么 | 网络要求 |
| --- | --- | --- | --- |
| **Hierarchical（gateway）** | `mirror.linkerd.io/exported=true` | 服务被镜像为 `<svc>-<cluster>`，流量经过 gateway 路由 | gateway IP 可达 |
| **Flat（pod-to-pod）** | `mirror.linkerd.io/exported=remote-discovery` | 服务被镜像为 `<svc>-<cluster>`，流量直达远端 pod | 扁平网络（pod IP 可路由） |
| **Federated** | `mirror.linkerd.io/federated=member` | 所有同名服务合并为 `<svc>-federated`，在所有集群间负载均衡 | 扁平网络（pod IP 可路由） |

从运维角度看，真正重要的区别是：hierarchical 镜像在*任何*网络上都能工作，只要 gateway IP 可达；而 flat 和 federated 模式需要真正的 pod 到 pod 连通性。在 GCP 上，跑在 peered VPC 上的 VPC-native GKE 集群免费提供这种扁平网络。因此你可以让核心工作负载的联邦服务跑在扁平网络上，同时把某个特殊服务从不在该网络上的集群里通过 gateway 镜像过去。我见过的大多数平台团队最终都落在这种混合形态上。

## 多区域架构：GKE 集群搭建

我们在三个区域有三个 GKE 集群，彼此完全互联（共六条方向链路）。三个演示服务，各用一种不同的 multicluster 模式：

下图是这套拓扑：三对集群之间每条链路都双向（实线），另有一条独立的 `east-gw` 链路（橙色虚线）专门用于 `analytics` 的 gateway 导出。

{{< figure src="/images/posts/cncf/1554-federating-clusters-for-zero-downtime-kubernetes/01-topology.svg"
    caption="三集群全网状拓扑：六条 flat 链路承载 federated 与 flat 镜像服务，east 额外用一条独立的 east-gw 链路把 analytics 通过 gateway 导出给 west 与 north。一个集群缺 gateway 不影响它消费别人的服务。" >}}

**frontend** 是联邦的，运行在全部三个集群里。每个集群里那一个联邦 frontend 服务，在全部九个 pod 之间做负载均衡（3 副本 × 3 集群）。当一个集群挂掉时，剩下的六个 pod 会吸收流量，应用层面无需任何改动。

**api** 是 flat 镜像的，运行在 `west` 和 `east`。`north` 集群以 `api-west` 和 `api-east` 的名字消费它——这是两个明确的远端服务名，流量直接送到远端 pod。当你需要客户端自己决定跟哪个 backend 说话时就会用到它，比如为了让请求留在本区域以满足数据本地性。

**analytics** 是 gateway 镜像的，只运行在 `east`。它通过 Linkerd gateway 导出，因此 `west` 和 `north` 能以 `analytics-east-gw` 的名字访问它，不需要与 `east` 的 pod 之间具备扁平网络连通性。把它放进来主要是为了证明 gateway 模式能与 flat、federated 模式共存于同一批链路。

## 部署前提：GKE、Linkerd 与 CLI 工具

- 一个 GCP 账号（免费额度够用。用三个 Standard 集群配小规模节点池）
- `gcloud` CLI，已完成认证（`gcloud auth login`）
- `kubectl` v1.28+
- `step` CLI，`brew install step`（用于生成证书）
- `helm` v3
- 完整搭建约需 30 分钟

基础设施脚本会替你启用 `compute` 和 `container` API，所以一个全新的项目也能开箱即用。

## 第 0 步：配置

克隆仓库，从示例文件创建本地 .env，并按你的 GCP 项目做定制。默认值足以支撑后续整个演示，所以多数情况下你只需要改 project ID。

```bash
git clone <your-repo-url>
cd blog-linkerd-federation
cp env.example .env
```

打开 `.env`，至少设置你的 project ID。该文件对其他所有变量都带有一套合理默认值：

```bash
export GCP_PROJECT="your-project-id"

export REGION_WEST="us-central1"
export REGION_EAST="us-east1"
export REGION_NORTH="europe-west1"

# One zone per region. We pin node-locations to a single zone so num-nodes is
# the TOTAL node count — see the cost note below for why this matters.
export ZONE_WEST="us-central1-a"
export ZONE_EAST="us-east1-b"
export ZONE_NORTH="europe-west1-b"

export CLUSTER_MACHINE_TYPE="e2-medium"
export CLUSTER_NODE_COUNT="1"
export FRONTEND_REPLICAS="3"
```

至少设置 `GCP_PROJECT`。其他一切都带合理默认值：三个区域、每区域一个 zone、小规模节点池以压低成本。如果你执行 `cat .env`，应该能看到完整的变量集。

把变量加载进当前 shell，脚本才能读到：

```bash
source .env
```

下面每个脚本都从这个文件读取，且都以 `set -euo pipefail` 运行，因此缺失变量会立刻报错而不是静默失败。这也是 `env.example` 携带完整变量集（包括 VPC 与集群名称）而不是只有 project ID 的原因。

## 第 1 步：开通三个 GKE 集群并做 VPC peering

运行基础设施脚本创建网络与集群。这大约需要 10–15 分钟，是去拿杯咖啡的好时机。

```bash
./scripts/01-infra.sh
```

这个脚本做了下面这些事：

1. 启用 `compute` 和 `container` API（已开启则无操作）。
2. 创建**三个 VPC**，pod 与 service CIDR 互不重叠——这是 VPC peering 的硬性要求。
3. 建立**全网状 VPC peering**（west↔east、east↔north、north↔west），带 `--export-custom-routes` 和 `--import-custom-routes`，这样 pod CIDR 才会被真正通告出去。这就是我们得到扁平网络的方式。
4. 创建**三个 GKE Standard 集群**，每个 VPC/区域一个，各自固定到单个 zone。
5. 把 **kubectl context** 重命名为 `west`、`east`、`north`。

下面是脚本使用的地址规划。这些网段是刻意不重叠的，这样 VPC peering 才能正确路由 pod 流量：

| 集群 | VPC 子网 | Pod CIDR | Service CIDR |
| --- | --- | --- | --- |
| west | 10.10.0.0/20 | 10.100.0.0/14 | 10.104.0.0/20 |
| east | 10.20.0.0/20 | 10.108.0.0/14 | 10.112.0.0/20 |
| north | 10.30.0.0/20 | 10.116.0.0/14 | 10.120.0.0/20 |

不重叠的网段没有商量余地。如果 peered VPC 之间的 pod CIDR 重叠，路由会**静默**出错：pod 收到来自错误集群的响应，或者连接超时且日志里什么都没有。别问我怎么知道的。

> 💡 **译注**：为什么 pod CIDR 重叠会导致「静默」故障，而不是一个明确的报错？因为 VPC peering 是**基于目的地址的纯路由**，不携带任何租户或集群身份。当两个集群的 pod 网段都是 `10.100.0.0/14` 时，对端路由表里就出现了两条等价前缀，于是发往「本集群 pod」的包可能被送进对端集群——而那个 IP 在对端恰好也有一个真实存在的 pod 在监听，于是 TCP 握手成功、请求被一个不认识的进程接收。整个链路没有一步会报错，这也是它比直接连不通更难排查的原因。所以选择显式、互不重叠的网段是部署前的第一道闸门。

**一个 zone，不是三个**。GKE *regional* 集群默认把 `--num-nodes` 个节点放进**三个** zone 的**每一个**里。用 `--num-nodes 1` 那就是每集群 3 个节点、共 9 个，账单翻三倍。脚本把 `--node-locations` 固定到单个 zone，这样 `CLUSTER_NODE_COUNT=1` 才真的意味着每集群一个节点。

**成本提示**：三个 Standard 集群、每个一个 `e2-medium` 节点，这个演示总共大约 **10–15 美元/天**（管理费 + 节点 + `east` 上一个小型 gateway 负载均衡器）。teardown 脚本会把一切删干净。

## 第 2 步：用共享 trust anchor 安装 Linkerd

用共享的 trust anchor 把 Linkerd 装进全部三个集群。脚本会生成证书、安装控制面，并让每个集群信任其他集群，以支持跨集群 mTLS。

```bash
./scripts/02-linkerd-install.sh
```

它生成一个根 CA 和各集群的 issuer 证书，然后在三个集群上安装 Linkerd：

```
root.crt (shared trust anchor)
├── issuer-west.crt + issuer-west.key
├── issuer-east.crt + issuer-east.key
└── issuer-north.crt + issuer-north.key
```

每集群独立的 issuer 证书是一个值得保留的生产习惯：如果某个集群的 issuer 被攻破，你可以单独轮换它，而不必动其他集群。共享的根则是跨集群 mTLS 能成立的前提——每个 proxy 都能把其他 proxy 的身份验证回同一个锚点。

为压低资源占用（和成本），这里只安装控制面，不带 Viz 附加组件。

## 第 3 步：安装 multicluster 并创建全网状链路拓扑

装好 multicluster 组件，并在集群之间建立全网状拓扑。这一步之后，每个集群都能消费其他任何集群的服务。

```bash
./scripts/03-multicluster-setup.sh
```

这是内容最多的一步。我们创建**六条方向链路**——每个集群都与其他每个集群相连——于是每个集群都会为联邦工作负载拿到一个 `<svc>-federated` 服务，并且每个集群都能消费来自任何其他集群的镜像服务。

麻烦之处在 gateway。只有 `east` 需要一个（它是唯一以 hierarchical 方式导出 `analytics` 的集群），所以我们在 *east 的安装里*启用 gateway，其他集群都保持无 gateway。每个集群一次安装、所有 flag 一次给全，而不是先装完再跑第二次安装把 gateway 补上去：

```bash
# west: gatewayless, with one controller per cluster it consumes from
linkerd --context west multicluster install --gateway=false \
  --set controllers[0].link.ref.name=east \
  --set controllers[1].link.ref.name=north \
  --set controllers[2].link.ref.name=east-gw \
  | kubectl --context west apply -f -

# east: gateway enabled here, controllers for the clusters it consumes
linkerd --context east multicluster install --gateway=true \
  --set controllers[0].link.ref.name=west \
  --set controllers[1].link.ref.name=north \
  | kubectl --context east apply -f -

# north: gatewayless, controllers for west, east, and east's gateway link
linkerd --context north multicluster install --gateway=false \
  --set controllers[0].link.ref.name=west \
  --set controllers[1].link.ref.name=east \
  --set controllers[2].link.ref.name=east-gw \
  | kubectl --context north apply -f -
```

注意 controller 的数量。service-mirror controller 跑在**消费侧**，每条链路一个。`west` 和 `north` 都通过 gateway 消费 `analytics`，因此它们各多一个用于 `east-gw` 链路的 controller；`east` 不消费自己的 analytics，所以只需要两个。

然后生成链路。flat/federated 链路用 `--gateway=false`；指向 `east` 的 gateway 感知链路（用于 analytics 导出）是一条名为 `east-gw` 的**独立**链路：

```bash
# Flat links (no gateway) — for federated + flat-mirrored services
linkerd --context east multicluster link-gen --cluster-name=east --gateway=false \
  | kubectl --context west apply -f -
linkerd --context west multicluster link-gen --cluster-name=west --gateway=false \
  | kubectl --context east apply -f -
# ... (all six directions)

# Gateway-aware link from east (for the analytics hierarchical export)
linkerd --context east multicluster link-gen --cluster-name=east-gw \
  | kubectl --context west apply -f -
linkerd --context east multicluster link-gen --cluster-name=east-gw \
  | kubectl --context north apply -f -
```

完成之后，在任何集群上执行 `linkerd multicluster check` 都应报告所有已链路集群健康。

## 第 4 步：部署演示服务

部署演示工作负载。接下来的几节会分别给它们打上联邦、flat 镜像和 gateway 镜像的 label，并展示每种模式创建了什么。

```bash
./scripts/04-deploy-app.sh
```

三个服务、三种模式，并且刻意对全部三者使用同一个 `buoyantio/bb` 镜像——一个小 HTTP 服务器，回显一段固定字符串。应用本身不是重点。重点是：**一条 `kubectl label` 就改变了 Linkerd 在多集群视角下如何看待这个服务**，其余一切保持不变。

### frontend（联邦）

部署到全部三个集群，每个集群一段不同的响应字符串，然后打上联邦 label：

```bash
for ctx in west east north; do
  kubectl --context $ctx -n mc-demo label svc/frontend mirror.linkerd.io/federated=member
done
```

几秒之内，`frontend-federated` 就出现在全部三个集群里：

```bash
$ kubectl --context west -n mc-demo get svc
NAME                 TYPE        CLUSTER-IP     PORT(S)    AGE
frontend             ClusterIP   10.104.1.50    8080/TCP   45s
frontend-federated   ClusterIP   10.104.2.100   8080/TCP   10s
```

### api（flat 镜像）

在 `west` 和 `east` 里给 api 服务打上 flat 导出 label：

```bash
kubectl --context west -n mc-demo label svc/api mirror.linkerd.io/exported=remote-discovery
kubectl --context east -n mc-demo label svc/api mirror.linkerd.io/exported=remote-discovery
```

现在 `north` 就能把 `api-west` 和 `api-east` 看作两个独立服务：

```bash
$ kubectl --context north -n mc-demo get svc
NAME                 TYPE        CLUSTER-IP      PORT(S)    AGE
frontend             ClusterIP   10.120.1.50     8080/TCP   45s
frontend-federated   ClusterIP   10.120.2.100    8080/TCP   10s
api-west             ClusterIP   10.120.3.20     8080/TCP   5s
api-east             ClusterIP   10.120.3.21     8080/TCP   5s
```

`north` 里的客户端显式选择 `api-west` 或 `api-east`。流量会直达远端 pod，路径上没有 gateway。

### analytics（gateway 镜像）

接下来只部署到 `east`，打上 hierarchical（gateway）导出 label：

```bash
kubectl --context east -n mc-demo label svc/analytics mirror.linkerd.io/exported=true
```

这会在 `west` 和 `north` 里创建 `analytics-east-gw`，经由 east 的 Linkerd gateway 路由：

```bash
$ kubectl --context west -n mc-demo get svc analytics-east-gw
NAME               TYPE        CLUSTER-IP     PORT(S)    AGE
analytics-east-gw  ClusterIP   10.104.5.10    8080/TCP   5s
```

这个服务的 endpoint 指向 east 的 gateway IP，而不是 analytics 的 pod。当你无法保证扁平网络连通性，或者你明确想要 gateway 承担负载均衡与 mTLS 终止时，这就是正确的取舍。

## 第 5 步：验证三种模式

针对三种服务形态生成流量，验证每一种都按你的预期解析。

```bash
./scripts/05-verify.sh
```

它在 `north` 里部署一个流量生成器，循环打三种服务形态并跟踪日志。响应字符串直接来自各 deployment，因此你能看到每个请求由哪个集群响应：

```
[federated]  frontend from east
[federated]  frontend from west
[federated]  frontend from north
[flat-west]  api from west
[flat-east]  api from east
[gateway]    analytics from east
```

你也可以查看 endpoint，看每种模式的解析差异有多大：

```bash
# Federated: endpoints span all three clusters
$ linkerd --context west diagnostics endpoints frontend-federated.mc-demo.svc.cluster.local:8080
NAMESPACE   IP            PORT   POD                        SERVICE
mc-demo     10.100.1.15   8080   frontend-xxx-west          frontend.mc-demo
mc-demo     10.108.0.42   8080   frontend-xxx-east          frontend.mc-demo
mc-demo     10.116.0.33   8080   frontend-xxx-north         frontend.mc-demo

# Flat mirror: endpoints are the remote pod IPs
$ linkerd --context north diagnostics endpoints api-west.mc-demo.svc.cluster.local:8080
NAMESPACE   IP            PORT   POD                        SERVICE
mc-demo     10.100.2.10   8080   api-xxx-west               api.mc-demo

# Gateway mirror: the endpoint is east's gateway IP on port 4143
$ kubectl --context west -n mc-demo get endpoints analytics-east-gw
NAME               ENDPOINTS             AGE
analytics-east-gw  35.186.xxx.xxx:4143   30s
```

三种模式、一套 mesh、同一批集群，它们之间唯一的差别就是一个 label。

## 第 6 步：混沌测试，干掉一个集群

联邦的价值在这里体现。我们模拟一次完整集群故障，观察每种服务类型如何反应。

```bash
./scripts/06-chaos-test.sh
```

脚本把 `east` 里所有 deployment 缩到零副本（代替一次集群故障），然后从 `north` 采样三种形态的流量。

下图是这次测试的预期结局：

{{< figure src="/images/posts/cncf/1554-federating-clusters-for-zero-downtime-kubernetes/02-chaos-outcome.svg"
    caption="同一次集群故障下：联邦服务把流量重平衡到剩下两个集群且零错误；镜像服务则如实返回 5xx，因为客户端点名要的那个远端确实不在了。" >}}

**联邦服务（`frontend-federated`）：**

```
Before:  west=33% east=33% north=33%
After:   west=50% north=50%              ← automatic rebalance, zero errors
```

流量立即重新分布。没有错误，没有配置改动。随着 east 的 pod 从 endpoint 列表中消失，Linkerd 的负载均衡器只是把请求铺到剩下的部分。

**flat 镜像服务（`api-east`）：**

```
Before:  api-east responds normally
After:   api-east returns 503s           ← expected: the remote pods are gone
```

这是*正确*的行为。客户端明确要了 `api-east`，而 east 挂了。处理它是客户端的事：切到 `api-west`、重试，或者用 TrafficSplit 把两者放在前面。**镜像给你控制权，联邦给你自动化。**

**gateway 镜像服务（`analytics-east-gw`）：**

```
Before:  analytics-east-gw responds normally
After:   analytics-east-gw returns 502s  ← the gateway is down too
```

同样的情况：客户端要了一个特定的远端，而那个远端不在了。

把 east 拉回来：

```bash
kubectl --context east -n mc-demo scale deploy --all --replicas=1
kubectl --context east -n mc-demo scale deploy/frontend --replicas=3
```

（脚本会把 `frontend` 恢复到完整的 `FRONTEND_REPLICAS` 数量，而不是留在 1，否则 east 会以偏低的权重重新加入联邦，落在 14% 左右而不是均匀的三分之一。）15–30 秒内三种形态全部恢复：联邦服务重新平衡回 33/33/33，镜像服务重新开始应答。

值得带走的一课是：**联邦是「这个服务本该到处都能用」时的正确默认**。当客户端确实需要知道自己正在跟哪个集群说话时，镜像（flat 或 gateway）才是正确选择。

## 第 7 步：拆除

演示结束后，运行 teardown 脚本删掉全部基础设施，避免 GCP 持续计费。

```bash
./scripts/99-teardown.sh
```

它删除前面步骤创建的所有三个集群、VPC peering、子网、防火墙规则和 VPC。用完就跑，让计价器停下来。

## 选择你的 Linkerd multicluster 架构策略

把三种模式并排跑完之后，下面是我会交给同事的决策框架：

| 问题 | → 模式 |
| --- | --- |
| 客户端应该对集群无感吗？ | **Federated** |
| 客户端需要挑一个特定集群吗？ | **Flat mirror** |
| 集群之间没有扁平网络吗？ | **Gateway mirror** |
| 你需要无需改动应用的自动故障切换吗？ | **Federated** |
| 你需要带明确权重的流量切分吗？ | **Flat mirror** + TrafficSplit |
| 这个服务是单例（只在一个集群）吗？ | **Mirror**（flat 或 gateway） |

而且你可以在同一套 mesh 里自由混用。每个服务上的 label 独立决定它自己的行为，与其他服务无关。

## Linkerd multicluster 的坑与配置经验

这些是花了我们时间、而且不会从文档里跳出来的坑：

**VPC peering 的路由交换。** 只创建 peering 是不够的。你必须在**两侧**都传 `--export-custom-routes` 和 `--import-custom-routes`，否则 pod CIDR 永远不会被通告。症状极难诊断：DNS 解析正常，然后连接就挂住了。调试起来令人抓狂。

**regional 集群会让你的节点数翻倍。** 一个 regional 集群配 `--num-nodes 1` 会悄悄给你三个节点（每 zone 一个）。我们把 `--node-locations` 固定到单个 zone 来保持一个。在账单到来之前很容易忽略。

**重叠的 CIDR。** GKE 默认会从 `10.0.0.0/8` 空间里自动分配大网段，而三个用默认值建的集群必然重叠，此时 peering 会静默失败。务必显式设置互不重叠的 `--cluster-ipv4-cidr` 和 `--services-ipv4-cidr`。

**controller 数量很重要。** 每个集群需要为它消费的每条链路配一个 service-mirror controller。漏掉一个，Link CR 会被创建，但什么都不会镜像，而 `linkerd multicluster check` 看起来还是绿的——于是你会盯着它看很久才恍然大悟。

**联邦服务的命名是固定的。** 联邦服务永远是 `<svc>-federated`，后缀不能改。客户端必须指向 `frontend-federated` 而不是 `frontend`。围绕这个事实规划命名，或者用 TrafficSplit 把 `frontend` 指向 `frontend-federated`。

**gateway 与 flat 不能共用一条链路。** 一个 Link CR 要么是 gateway，要么是 flat，不能既是又都是。要让同一个集群同时具备两种行为，你得创建两条名字不同的链路。这也是我们的方案里 `east`（flat）与 `east-gw`（gateway）是两条独立链路、并在消费侧为各自配一个 controller 的原因。

## 生产环境检查清单

- **双向链路**覆盖所有集群（全网状），这样每个集群都有联邦服务
- **cert-manager** 配合共享 CA，而不是手工用 `step` 生成的证书
- **每集群独立的 issuer 证书**（不要跳过！）
- **NetworkPolicies** 把跨集群流量限制在真正需要的服务上
- **Linkerd authorization policies** 做细粒度访问控制
- **监控**：把 Linkerd-Viz 指标接入你的 Prometheus/Grafana 栈，并对联邦服务 endpoint 数量下降告警
- **GitOps**：把 Link CR 与 multicluster 配置纳入版本控制
- **定期测试故障切换**：在 staging 里把一个集群缩到零，确认流量会重新分布

## 关键收获：掌握多区域 Linkerd 部署

官方文档把每种 multicluster 模式单独展示；真实平台需要三种同时存在。联邦覆盖了常见情况：同样的服务到处都有、自动故障切换、应用什么都不用改。flat 镜像在数据本地性重要时给你显式的、集群感知的路由。gateway 镜像在扁平网络不可用时给你跨集群可达性。

构建这套东西让我最意外的是它真正复杂的地方有多少——答案是很少。它主要是「接线」。一旦共享了 trust anchor、链路起来了，往联邦里加一个服务只是 `kubectl label`，把一个集群摘掉只需要让它自己挂掉。mesh 会自行调整。

对跨区域运营的团队来说，这省下的是实打实的一大块运维苦工：服务在所有地方运行，流量自己找到健康副本，而你按每个服务真正的需要来选择多集群模式。

**参考资料：**

– [Linkerd Federated Services Task Guide](https://linkerd.io/2-edge/tasks/federated-services/)：联邦的官方走查

– [Linkerd Multicluster Reference](https://linkerd.io/2-edge/reference/multicluster/)：架构与模式细节

– [Linkerd Multicluster Communication Guide](https://linkerd.io/2-edge/tasks/multicluster/)：hierarchical 镜像走查

– [Installing Multicluster Components](https://linkerd.io/2-edge/tasks/installing-multicluster/)：安装参考

– [Linkerd 2.17 Announcement](https://linkerd.io/2024/12/05/announcing-linkerd-2.17/)：联邦服务首次引入

– [GKE VPC-native Clusters](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/alias-ips)：GCP 上的扁平网络

---

## 总结

- **模式是服务级属性，不是平台级选择**：同一个 mesh 里可以让 frontend 联邦、api flat 镜像、analytics gateway 镜像，唯一的差别是服务上的 label。所以「我们该用哪种多集群模式」这个问题本身就是错的。
- **网络要求决定模式边界**：gateway 只要一个 IP 可达，flat/federated 要 pod 到 pod 可路由。GCP 上用 peered VPC 的 VPC-native 集群天然拿到扁平网络，但这需要 CIDR 不重叠 + 双向自定义路由交换。
- **联邦换自动化，镜像换控制权**：故障演练里联邦零错误地重平衡，镜像如实返回 5xx。判断标准是「客户端需不需要知道对端是谁」——不需要就联邦，需要就镜像。
- **最容易翻车的不是 Linkerd，是云网络**：CIDR 重叠、漏掉 custom route 交换、regional 集群节点数翻三倍，这三件事都会以「没有任何报错」的方式出问题。
- **改名和建链路这两件事有硬约束**：`<svc>-federated` 后缀不可改，一条 Link CR 不能同时是 gateway 和 flat，所以 `east` 与 `east-gw` 必须拆成两条链路、消费侧各配一个 controller。
- **上线前把故障演练变成常规动作**：脚本化地在 staging 里缩零一个集群，比任何文档都更能验证 endpoint 列表、controller 数量和告警规则是否真的对。
