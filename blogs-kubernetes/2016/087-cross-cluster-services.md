# 跨集群服务：让 Kubernetes 应用获得更高可用性

> 原文标题：Cross Cluster Services - Achieving Higher Availability for your Kubernetes Applications
> 原文链接：https://kubernetes.io/blog/2016/07/cross-cluster-services/
> 发布日期：2016-07-14
> 原文作者：Quinton Hoole（Google）、Allan Naim（Google）

---

## 核心要点

- Kubernetes 1.3 引入 Federated Service：一个联邦对象会在联邦下**每个**集群自动创建同名 Service，并同步在公共 DNS（Cloud DNS / Route 53）里维护记录。
- Pod 内用 `nginx.mynamespace.myfederation` 解析联邦服务，本集群有健康 shard 就直接返回 cluster-local IP，没有才展开到跨区/跨云的外部 IP。
- 每个 shard 必须暴露外部可见 IP（通常 `Service Type: LoadBalancer`），否则跨集群、跨云流量根本走不通。
- 只有「有健康后端 Pod」的 shard 才会被写进 DNS；故障切换靠 DNS TTL 兜底，默认 TTL 为 3 分钟。
- 联邦可以横跨 GCP、AWS 与本地 OpenStack，只要把各集群的 API endpoint 与凭证注册到 Federation API Server。

## 导读

这篇文章回答的是「一个服务怎么同时跑在多个集群、多个云上，并且让调用方能一直找到健康的那个副本」。作者用 nginx 做例子，从建 4 个 GCP 集群开始，一路走到公共 DNS 记录生效，完整演示了 Kubernetes 1.3 的 Federated Service 工作流。它最有价值的不是命令，而是 DNS 命名的分层设计：`svc.<zone>.<region>.<domain>` 这样的层级让「就近」成为默认行为，又允许用全限定名显式指向别的区域。读完你能理解跨集群服务发现的解析路径，以及为什么 TTL 决定了故障切换的最坏时延。

---

***编者按：**本文是[深入解读 Kubernetes 1.3 新特性系列](/blog/2016/07/five-days-of-kubernetes-1-3)中的一篇。*

随着 Kubernetes 用户把生产部署越铺越大，我们清楚地听到一个诉求：希望服务能够跨 zone、跨 region、跨集群乃至跨云边界部署。跨集群的服务带来地理分布、支撑混合云与多云场景，并把高可用水平提升到单集群多 zone 部署之上。希望服务横跨一个或多个（可能是远程的）集群的用户，需要这些服务在集群内部和外部都能以一致的方式被访问到。

在 Kubernetes 1.3 里，我们的目标是尽量消除这些摩擦点，降低把一个服务地理分布到多个集群所带来的管理/运维开销。本文解释具体怎么做。

注意：本文示例借助 Google Container Engine（[GKE](https://cloud.google.com/container-engine/)）来创建 Kubernetes 集群，但同样的做法适用于任何你想部署 Kubernetes 的地方。

开始吧。第一步是用 GKE 在 4 个 Google Cloud Platform（GCP）region 里创建 Kubernetes 集群：

- asia-east1-b
- europe-west1-b
- us-east1-b
- us-central1-b

执行下面的命令来创建集群：

```
gcloud container clusters create gce-asia-east1 \

  --scopes cloud-platform \

  --zone asia-east1-b

gcloud container clusters create gce-europe-west1 \

  --scopes cloud-platform \

  --zone=europe-west1-b

gcloud container clusters create gce-us-east1 \

  --scopes cloud-platform \

  --zone=us-east1-b

gcloud container clusters create gce-us-central1 \

  --scopes cloud-platform \

  --zone=us-central1-b
```

确认集群已经建好：

```
gcloud container clusters list

NAME              ZONE            MASTER_VERSION  MASTER_IP       NUM_NODES  STATUS  
gce-asia-east1    asia-east1-b    1.2.4           104.XXX.XXX.XXX 3          RUNNING  
gce-europe-west1  europe-west1-b  1.2.4           130.XXX.XX.XX   3          RUNNING  
gce-us-central1   us-central1-b   1.2.4           104.XXX.XXX.XX  3          RUNNING  
gce-us-east1      us-east1-b      1.2.4           104.XXX.XX.XXX  3          RUNNING
```

下一步是引导各集群，并把 federation 控制平面部署到其中一台已就绪的集群上。如果你想跟着做一遍，可以参考 Kelsey Hightower 的[教程](https://github.com/kelseyhightower/kubernetes-cluster-federation)，里面逐步走完了整个过程。

**Federated Services**

[Federated Service](https://github.com/kubernetes/kubernetes/blob/release-1.3/docs/design/federated-services.md) 指向的是 Federation API 端点，用来声明你期望的服务属性。

创建之后，Federated Service 会自动：

- 在集群联邦底下的每个集群里创建匹配的 Kubernetes Service；
- 监控这些服务「分片」（shard）以及它们所在集群的健康状态；
- 在公共 DNS 提供方（例如 Google Cloud DNS 或 AWS Route 53）里维护一组 DNS 记录，从而保证联邦服务的客户端在任何时候——即便发生集群、可用区或 region 级故障——都能无缝定位到一个合适的健康服务端点。

联邦 Kubernetes 集群内部的客户端（也就是 Pod）会自动找到本集群内的联邦服务分片（如果存在且健康），否则找到其他集群里最近的那个健康分片。

集群联邦可以包含运行在不同云提供商（如 GCP、AWS）上的集群，也可以包含本地环境（如 OpenStack 上）的集群。你要做的只是在对应的云提供商和/或位置上创建集群，然后把每个集群的 API endpoint 与凭证注册到 Federation API Server。

在我们的例子里，4 个 region 各有一个集群，联邦控制平面 API 部署在其中某个集群上，我们将用它来创建服务。见下图示意。

{{< figure src="/images/posts/kubernetes/087-cross-cluster-services/01-fanout.svg" caption="一个 Federated Service 声明会被复制成每个底层集群里的同名 Service 分片；各分片的 LoadBalancer 外部 IP 再汇总进公共 DNS，供全局解析。" >}}

**创建 Federated Service**

先列出联邦里的所有集群：

```
kubectl --context=federation-cluster get clusters

NAME               STATUS    VERSION   AGE  
gce-asia-east1     Ready               1m  
gce-europe-west1   Ready               57s  
gce-us-central1    Ready               47s  
gce-us-east1       Ready               34s
```

创建一个联邦服务对象：

```
kubectl --context=federation-cluster create -f services/nginx.yaml
```

`--context=federation-cluster` 这个参数告诉 kubectl 把请求发到 Federation API 端点，并带上相应的凭证。联邦服务会自动在联邦下所有集群里创建并维护匹配的 Kubernetes Service。

你可以在每个底层集群里验证这一点，例如：

```
kubectl --context=gce-asia-east1a get svc nginx  
NAME      CLUSTER-IP     EXTERNAL-IP      PORT(S)   AGE  
nginx     10.63.250.98   104.199.136.89   80/TCP    9m
```

上面的输出假设你的客户端里已经为该 zone 的集群配置了名为 `gce-asia-east1a` 的 context。这些底层服务的名称与 namespace 会自动与你创建的联邦服务保持一致。

联邦服务的状态会自动反映底层 Kubernetes Service 的实时状态，例如：

```
kubectl --context=federation-cluster describe services nginx  

Name:                   nginx  
Namespace:              default  
Labels:                 run=nginx  
Selector:               run=nginx  
Type:                   LoadBalancer  
IP:           
LoadBalancer Ingress:   104.XXX.XX.XXX, 104.XXX.XX.XXX, 104.XXX.XX.XXX, 104.XXX.XXX.XX  
Port:                   http    80/TCP  
Endpoints:              <none>  
Session Affinity:       None  
No events.
```

联邦服务的 `LoadBalancer Ingress` 地址对应着所有底层 Kubernetes Service 的 `LoadBalancer Ingress` 地址。要让服务分片之间的跨集群、跨云网络正常工作，你的服务必须有一个外部可见的 IP 地址，这里通常使用 `Service Type: Loadbalancer`。

同时注意，此时我们还没有创建任何后端 Pod 来接收发往这些地址的流量（也就是还没有 Service Endpoints），所以联邦服务还不认为这些是健康的分片，自然不会把它们的地址加进该联邦服务的 DNS 记录里。

> 💡 **译注**：DNS 记录只在「分片健康」时才写入，是这套机制的核心取舍。Kubernetes 判断健康的标准不是集群活着，而是**该集群里的 Service 真的有 Ready 的后端 Pod**——没有 Pod 的 LoadBalancer 依然会拿到 IP，但那个 IP 后面没有服务。把「有没有后端」作为写 DNS 的门槛，等于让故障切换发生在流量到达之前，而不是让客户端先撞上 502 再重试。

**添加后端 Pod**

要让底层的服务分片变成健康状态，得在它们后面加后端 Pod。目前这一步需要直接对着底层集群的 API 端点做（未来 Federation server 会支持一条命令搞定，省去这些麻烦）。例如，要在各个底层集群里创建后端 Pod：

```
for CLUSTER in asia-east1-a europe-west1-a us-east1-a us-central1-a  
do  
kubectl --context=$CLUSTER run nginx --image=nginx:1.11.1-alpine --port=80  
done
```

**验证公共 DNS 记录**

一旦 Pod 成功启动并开始监听连接，每个集群里的 Kubernetes 都会（通过自动健康检查）把它们报告为该集群内服务的健康端点。集群联邦随之把每个服务分片视为健康，并通过自动配置相应的公共 DNS 记录让它们开始服务。你可以用自己 DNS 提供方的任意界面来验证。例如，如果联邦配置使用 Google Cloud DNS，托管域名是 `example.com`：

```
$ gcloud dns managed-zones describe example-dot-com   

creationTime: '2016-06-26T18:18:39.229Z'  
description: Example domain for Kubernetes Cluster Federation  
dnsName: example.com.  
id: '3229332181334243121'  
kind: dns#managedZone  
name: example-dot-com  
nameServers:  
- ns-cloud-a1.googledomains.com.  
- ns-cloud-a2.googledomains.com.  
- ns-cloud-a3.googledomains.com.  
- ns-cloud-a4.googledomains.com.  

$ gcloud dns record-sets list --zone example-dot-com  

NAME                                                                                                 TYPE      TTL     DATA  
example.com.                                                                                       NS     21600  ns-cloud-e1.googledomains.com., ns-cloud-e2.googledomains.com.  
example.com.                                                                                      SOA     21600 ns-cloud-e1.googledomains.com. cloud-dns-hostmaster.google.com. 1 21600 3600 1209600 300  
nginx.mynamespace.myfederation.svc.example.com.                            A     180     104.XXX.XXX.XXX, 130.XXX.XX.XXX, 104.XXX.XX.XXX, 104.XXX.XXX.XX  
nginx.mynamespace.myfederation.svc.us-central1-a.example.com.     A     180     104.XXX.XXX.XXX  
nginx.mynamespace.myfederation.svc.us-central1.example.com.  
nginx.mynamespace.myfederation.svc.us-central1.example.com.         A    180     104.XXX.XXX.XXX, 104.XXX.XXX.XXX, 104.XXX.XXX.XXX  
nginx.mynamespace.myfederation.svc.asia-east1-a.example.com.       A    180     130.XXX.XX.XXX  
nginx.mynamespace.myfederation.svc.asia-east1.example.com.  
nginx.mynamespace.myfederation.svc.asia-east1.example.com.           A    180     130.XXX.XX.XXX, 130.XXX.XX.XXX  
nginx.mynamespace.myfederation.svc.europe-west1.example.com.  CNAME    180   nginx.mynamespace.myfederation.svc.example.com.  
... etc.
```

注意：如果联邦配置使用 AWS Route53，可以用对应的 AWS 工具，例如：

```
$aws route53 list-hosted-zones

and

$aws route53 list-resource-record-sets --hosted-zone-id Z3ECL0L9QLOVBX
```

不管用哪个 DNS 提供方，任何 DNS 查询工具（例如 `dig` 或 `nslookup`）自然也都能让你看到联邦为你创建的记录。

**从联邦集群内部的 Pod 发现 Federated Service**

默认情况下，Kubernetes 集群预置了一个集群本地 DNS 服务器（`KubeDNS`），以及一条精心构造的 DNS 搜索路径，二者配合可以保证 Pod 内软件发出的 `myservice`、`myservice.mynamespace`、`bobsservice.othernamespace` 这类查询会被自动展开，并正确解析到本地集群内服务的对应 Service IP。

引入 Federated Service 和跨集群服务发现之后，这个概念被扩展到全局：覆盖集群联邦中任意其他集群里运行的 Kubernetes 服务。要享受这个扩展范围，你需要用一个略有不同的 DNS 名（例如 `myservice.mynamespace.myfederation`）来解析联邦服务。使用不同的 DNS 名还有一个好处：避免你现有的应用在你没有明确选择加入的情况下，意外穿越跨 zone 或跨 region 的网络，从而产生你可能并不想要的网络费用或延迟。

那么，拿上面那个 NGINX 示例服务和刚才描述的联邦服务 DNS 名形式来说，考虑这样一个例子：位于 `us-central1-a` 可用区的某集群里有个 Pod，需要访问我们的 NGINX 服务。它不必使用该服务传统的集群本地 DNS 名（`nginx.mynamespace`，会被自动展开为 `nginx.mynamespace.svc.cluster.local`），现在可以使用该服务的联邦 DNS 名，也就是 `nginx.mynamespace.myfederation`。这个名字会被自动展开并解析到我的 NGINX 服务最近的那个健康分片——不管它在世界上的哪个地方。如果本地集群里存在健康分片，那么就（由集群本地 KubeDNS）返回该服务的集群本地 IP（通常是 `10.x.y.z`）。这与非联邦服务的解析完全等价。

如果本地集群里没有这个服务（或者服务存在但没有健康的后端 Pod），DNS 查询就会被自动展开为 `nginx.mynamespace.myfederation.svc.us-central1-a.example.com`。在背后，这一步是在找我这个可用区最近的分片的外部 IP。这个展开由 KubeDNS 自动完成，它返回关联的 CNAME 记录。于是在上面的例子里，就形成了沿 DNS 记录层级的一次遍历，最终落到本地 us-central1 region 里该 Federated Service 的某个外部 IP 上。

你也可以显式指定相应的 DNS 名、不依赖自动展开，从而把目标指向某个 Pod 所在 zone 和 region 之外的服务分片。例如，`nginx.mynamespace.myfederation.svc.europe-west1.example.com` 会解析到欧洲当前所有健康分片，即使发起查询的 Pod 位于美国，也不管美国境内是否有该服务的健康分片。这对远程监控之类的应用很有用。

**从联邦集群外部的其他客户端发现 Federated Service**

对于外部客户端，前面描述的自动 DNS 展开不再可行。外部客户端必须指定联邦服务的某个全限定 DNS 名——无论是 zonal、regional 还是 global 级别。为了方便，通常是个好主意在你的服务里手动配置额外的静态 CNAME 记录，例如：

```
eu.nginx.acme.com        CNAME nginx.mynamespace.myfederation.svc.europe-west1.example.com.  
us.nginx.acme.com        CNAME nginx.mynamespace.myfederation.svc.us-central1.example.com.  
nginx.acme.com             CNAME nginx.mynamespace.myfederation.svc.example.com.
```

这样你的客户端总能用左边那个短名，并且总会被自动路由到它所在大洲上最近的健康分片。所有必需的故障切换都由 Kubernetes Cluster Federation 自动处理。

**处理后端 Pod 与整个集群的故障**

标准的 Kubernetes Service cluster-IP 已经能保证：无响应的单个 Pod 端点会被低延迟地自动摘除。Kubernetes 集群联邦系统会自动监控集群以及联邦服务所有分片背后端点的健康状态，按需让分片进出服务。由于 DNS 缓存本身固有的延迟（联邦服务 DNS 记录的缓存超时，也就是 TTL，默认配置为 3 分钟，但可以调整），在发生灾难性故障时，全部客户端完成到替代集群的切换最多可能需要这么久。不过，考虑到每个 regional 服务端点能返回的离散 IP 地址数量（参见上面 `us-central1` 的三个备选地址），在配置得当时，很多客户端会在更短的时间内自动切换到备选 IP 之一。

> 💡 **译注**：这解释了为什么 DNS 是多集群高可用的「最后一道」而不是「唯一一道」。单个 Pod 挂掉由 Service 的 endpoint 摘除秒级处理，单集群挂掉则由联邦把它从 DNS 里剔除，但后者受 TTL 约束。真实系统通常会在客户端侧叠加连接重试、多 IP 轮询（返回多个 A 记录就是为此），把 3 分钟的窗口压缩到秒级。

**社区**

我们很想听听大家对 Kubernetes Cross Cluster Services 的反馈。加入社区的方式：

- 在 [GitHub](https://github.com/kubernetes/kubernetes/tree/release-1.8/federation) 上提 issue 或功能请求
- 到 [Slack](https://kubernetes.slack.com/messages/sig-federation) 的 `#federation` 频道找我们
- 参与 [Cluster Federation SIG](https://groups.google.com/forum/#!forum/kubernetes-sig-federation)

请试用一下 Cross Cluster Services，并告诉我们效果如何！

## 总结

- Federated Service 抽象的价值在于「一处声明、多处兑现」：Service 分片的创建、健康监控、DNS 记录维护都由联邦控制平面代劳。
- 跨集群流量的硬前提是每个分片都有外部可见 IP；没有 `LoadBalancer` 类型，DNS 记再对也没用。
- 默认就近、显式可远：`*.<zone>.<region>.<domain>` 的层级让常规调用留在本地，全限定名又保留了指向特定区域的逃生门。
- 用 `myfederation` 这个额外后缀而不是复用 `svc.cluster.local`，是为了让跨区流量成为一次显式选择，避免悄悄产生跨区延迟与流量费用。
- 故障切换有两个层级：Pod 级秒级摘除，集群级受 DNS TTL（默认 3 分钟）限制；不要在客户端侧假设切换是瞬时的。
