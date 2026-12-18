# Kubernetes 1.5 中的集群联邦

> 原文标题：Cluster Federation in Kubernetes 1.5
> 原文链接：https://kubernetes.io/blog/2016/12/cluster-federation-in-kubernetes-1-5/
> 发布日期：2016-12-22
> 原文作者：Lukasz Guminski（Container Solutions）、Allan Naim（Google）

---

## 核心要点

- Kubernetes 1.5 引入命令行工具 `kubefed`，把集群联邦的搭建压缩成 `kubefed init federation` 加若干条 `kubefed join`，不必再手工拼装控制面配置。
- 1.5 为 Federated DaemonSet、Federated Deployment、Federated ConfigMap 加上 alpha 支持，联邦对象覆盖面从 Service / ReplicaSet 继续向「几乎所有 Kubernetes API 对象」逼近。
- 联邦控制面把资源按成员集群均分：请求 1000 副本的 ReplicaSet，在 5 个集群的联邦里默认每个集群拿到 200 个。
- Federated Ingress 是一个全局的**应用层**负载均衡器，能按客户端地理位置就近路由；但 1.5 里它依赖 GCP HTTP(S) Load Balancing，因此只在 Google Cloud Platform 上可用，跨云负载均衡尚未支持。
- 联邦整体仍未 GA：部分 API 在 beta、部分在 alpha，功能也有缺口，是否采用要按业务对跨区/跨云的紧迫程度来判断。
- 示例用 3 个 GKE 集群（`us-east1-b`、`europe-west1-b`、`asia-east1-a`）共用一个全局 IP `130.211.40.125`，从美国 `curl` 返回 `us-east1-b` 的 Pod，从欧洲 `curl` 返回欧洲的 Pod。

## 导读

当服务要面向全球用户时，「每个区域都部署一份」只是开始，真正的麻烦在于：同一个逻辑对象要在 N 个集群里各建一次，任何变更都得重复 N 遍。这篇 1.5 的深度文章给出 Kubernetes 当时的答案——集群联邦：挑一个集群跑联邦控制面，所有对象只在联邦层创建一次，由控制面把资源下发给成员集群并均分副本。作者不只是解释概念，还给出一套可复现的 6 个脚本，从 `gcloud container clusters create` 建 3 个跨洲集群，到 `kubefed init` / `kubefed join`，再到联邦 ReplicaSet、联邦 Service、联邦 Ingress，最后用 `curl` 同一个全局 IP 验证就近路由。读完你能判断两件事：联邦省掉了哪些重复劳动，以及在 2016 年底它还有哪些硬边界（仅 GCP、API 未定版）。

---

***编者按**：本文是[「Kubernetes 1.5 五日谈」系列](https://kubernetes.io/blog/2016/12/five-days-of-kubernetes-1-5/)中深入解读 1.5 新特性的一篇。*

在最新的 [Kubernetes 1.5 版本](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/)中，你会注意到集群联邦（Cluster Federation）的支持正在走向成熟。这项能力在 Kubernetes 1.3 中引入，1.5 又带来了若干新特性，包括更容易上手的搭建体验，以及向「支持所有 Kubernetes API 对象」又靠近了一步。

1.5 引入了一个名为 **[kubefed](https://kubernetes.io/docs/admin/federation/kubefed/)** 的新命令行工具，让集群联邦的上手过程简单了许多。同时，Federated DaemonSet、Federated Deployment 和 Federated ConfigMap 获得了 alpha 级别的支持。概括如下：

- **DaemonSet** 是一种 Kubernetes 部署规则，保证当新节点加入集群时，指定的 Pod 始终存在于每个节点上（更多[信息](https://kubernetes.io/docs/admin/daemons/)）。
- **Deployment** 描述 Replica Set 的期望状态（更多[信息](https://kubernetes.io/docs/user-guide/deployments/)）。
- **ConfigMap** 是施加到 Replica Set 上的变量（它让镜像的可复用性大幅提升，因为参数可以被外置——更多[信息](https://kubernetes.io/docs/user-guide/configmap/)）。
- **Federated DaemonSet**、**Federated Deployment**、**Federated ConfigMap** 把基础概念的特性又推高了一层。例如，Federated DaemonSet 保证 Pod 会被部署到「新加入的那个集群」的每个节点上。

但「联邦」到底是什么？我们用它满足的需求来解释。设想一个全球运营的服务：用户自然期望无论身处亚洲、欧洲还是美国，都能得到同样质量的服务。这意味着服务在每个位置都必须以同样快的速度响应请求。听起来简单，背后却有大量逻辑。这正是 Kubernetes 集群联邦要解决的问题。

它是怎么工作的？必须有一个 Kubernetes 集群运行**联邦控制面（Federation Control Plane）**，从而成为主集群。实践上，这就是一个监控其他集群健康状况、并提供统一管理入口的控制器。这个入口的行为像一个典型的 Kubernetes 集群：它允许创建 [ReplicaSet](https://kubernetes.io/docs/user-guide/replicasets/)、[Deployment](https://kubernetes.io/docs/user-guide/deployments/)、[Service](https://kubernetes.io/docs/user-guide/services/)，但联邦控制面会把资源下发到底层集群。这意味着，如果我们要求联邦控制面创建一个 1000 副本的 ReplicaSet，它会把请求分散到所有底层集群。如果联邦里有 5 个集群，默认每个集群会分到 200 个副本。

这本身已经是强大的机制。但还有更多：你还可以创建一个 Federated Ingress。实际上，这是一个全局的应用层负载均衡器。由于它理解应用层，负载均衡可以做得「更聪明」——例如把客户端和服务器的地理位置纳入考量，在两者之间以最优方式路由流量。

总结一下：借助 Kubernetes 集群联邦，我们既能简化所有集群的管理（单一访问点），也能优化全球范围的内容分发。下面几节展示它是怎么做到的。

下图是这里「单一访问点」的实际形态：

![联邦控制面是唯一入口：kubectl 指向 federation 上下文时只看到一个「集群」，实际资源被均分下发到每个成员集群，承载控制面的那个集群同时也是工作集群。](/images/posts/kubernetes/127-cluster-federation-in-kubernetes-1-5/01-fanout.svg)

**创建联邦控制面**

在这个练习中，我们将联邦若干集群。为了方便，所有命令被整理成 6 个脚本，可在[这里](https://github.com/ContainerSolutions/k8shserver/tree/master/scripts)获取：

- 0-settings.sh
- 1-create.sh
- 2-getcredentials.sh
- 3-initfed.sh
- 4-joinfed.sh
- 5-destroy.sh

首先我们需要定义若干变量（0-settings.sh）：

```
$ cat 0-settings.sh && . 0-settings.sh

# this project create 3 clusters in 3 zones. FED\_HOST\_CLUSTER points to the one, which will be used to deploy federation control plane

export FED\_HOST\_CLUSTER=us-east1-b

# Google Cloud project name

export FED\_PROJECT=\<YOUR PROJECT e.g. company-project\>

# DNS suffix for this federation. Federated Service DNS names are published with this suffix. This must be a real domain name that you control and is programmable by one of the DNS providers (Google Cloud DNS or AWS Route53)

export FED\_DNS\_ZONE=\<YOUR DNS SUFFIX e.g. example.com\>
```

然后获取 kubectl 和 kubefed 两个二进制文件（安装说明见[这里](https://kubernetes.io/docs/user-guide/prereqs/)和[这里](https://kubernetes.io/docs/admin/federation/kubefed/#getting-kubefed)）。

现在环境就绪，可以用 `gcloud container clusters create` 创建几个 Google Container Engine（GKE）集群了（1-create.sh）。本例中一个在美国、一个在欧洲、一个在亚洲。

```
$ cat 1-create.sh && . 1-create.sh

gcloud container clusters create gce-us-east1-b --project=${FED\_PROJECT} --zone=us-east1-b --scopes cloud-platform,storage-ro,logging-write,monitoring-write,service-control,service-management,https://www.googleapis.com/auth/ndev.clouddns.readwrite

gcloud container clusters create gce-europe-west1-b --project=${FED\_PROJECT} --zone=europe-west1-b --scopes cloud-platform,storage-ro,logging-write,monitoring-write,service-control,service-management,https://www.googleapis.com/auth/ndev.clouddns.readwrite

gcloud container clusters create gce-asia-east1-a --project=${FED\_PROJECT} --zone=asia-east1-a --scopes cloud-platform,storage-ro,logging-write,monitoring-write,service-control,service-management,https://www.googleapis.com/auth/ndev.clouddns.readwrite
```

下一步是用 `gcloud -q container clusters get-credentials` 拉取 kubectl 配置（2-getcredentials.sh）。这些配置用于给 kubectl 命令指明当前上下文。

```
$ cat 2-getcredentials.sh && . 2-getcredentials.sh

gcloud -q container clusters get-credentials gce-us-east1-b --zone=us-east1-b --project=${FED\_PROJECT}

gcloud -q container clusters get-credentials gce-europe-west1-b --zone=europe-west1-b --project=${FED\_PROJECT}

gcloud -q container clusters get-credentials gce-asia-east1-a --zone=asia-east1-a --project=${FED\_PROJECT}
```

验证一下环境：

```
$ kubectl config get-contexts

CURRENT   NAME  CLUSTER  AUTHINFO NAMESPACE

\*

          gke\_container-solutions\_europe-west1-b\_gce-europe-west1-b

          gke\_container-solutions\_us-east1-b\_gce-us-east1-b

          gke\_container-solutions\_asia-east1-a\_gce-asia-east1-a
```

（译注：原文这段输出因排版问题把每个 context 的三列错位重复了三行，这里按 `kubectl config get-contexts` 的实际输出整理为一行一个 context。）

我们有 3 个集群。由 FED\_HOST\_CLUSTER 环境变量指定的那一个将用来运行联邦控制面。为此我们使用 `kubefed init federation` 命令（3-initfed.sh）。

```
$ cat 3-initfed.sh && . 3-initfed.sh

kubefed init federation --host-cluster-context=gke\_${FED\_PROJECT}\_${FED\_HOST\_CLUSTER}\_gce-${FED\_HOST\_CLUSTER} --dns-zone-name=${FED\_DNS\_ZONE}
```

你会注意到，执行完上面的命令后，出现了一个新的 kubectl 上下文：

```
$ kubectl config get-contexts

CURRENT   NAME  CLUSTER  AUTHINFO NAMESPACE

...         

federation

federation
```

这个 federation 上下文将成为我们的管理入口。现在是时候加入集群了（4-joinfed.sh）：

```
$ cat 4-joinfed.sh && . 4-joinfed.sh

kubefed --context=federation join cluster-europe-west1-b --cluster-context=gke\_${FED\_PROJECT}\_europe-west1-b\_gce-europe-west1-b --host-cluster-context=gke\_${FED\_PROJECT}\_${FED\_HOST\_CLUSTER}\_gce-${FED\_HOST\_CLUSTER}

kubefed --context=federation join cluster-asia-east1-a --cluster-context=gke\_${FED\_PROJECT}\_asia-east1-a\_gce-asia-east1-a --host-cluster-context=gke\_${FED\_PROJECT}\_${FED\_HOST\_CLUSTER}\_gce-${FED\_HOST\_CLUSTER}

kubefed --context=federation join cluster-us-east1-b --cluster-context=gke\_${FED\_PROJECT}\_us-east1-b\_gce-us-east1-b --host-cluster-context=gke\_${FED\_PROJECT}\_${FED\_HOST\_CLUSTER}\_gce-${FED\_HOST\_CLUSTER}
```

注意这里 `gce-us-east1-b` 这个集群既用来运行联邦控制面，也同时充当工作集群。这种循环依赖有助于更高效地利用资源，可以用 `kubectl --context=federation get clusters` 命令验证：

```
$ kubectl --context=federation get clusters

NAME                        STATUS    AGE

cluster-asia-east1-a        Ready     7s

cluster-europe-west1-b      Ready     10s

cluster-us-east1-b          Ready     10s
```

准备就绪，可以开工了。

> 💡 **译注**：这里有个容易误读的点——联邦控制面本身也是「一堆跑在 Kubernetes 上的 Pod」，它默认被调度到 `FED_HOST_CLUSTER` 指定的那个成员集群里，而不是独立机器。所以该集群挂了，管理入口就跟着挂；它既算控制面宿主、又算工作集群，这就是原文说的 circular dependency。生产上需要多副本、甚至把控制面单独放到一个专用集群，才能避免这个单点。

**用联邦运行一个应用**

在我们的[仓库](https://github.com/ContainerSolutions/k8shserver)里，你可以找到如何构建一个 docker 镜像的说明——这个镜像里的 Web 服务会显示容器的 hostname 和 Google Cloud Platform（GCP）zone。

一个示例输出大致如下：

```
{"hostname":"k8shserver-6we2u","zone":"europe-west1-b"}
```

现在我们来部署 ReplicaSet（[k8shserver.yaml](https://github.com/ContainerSolutions/k8shserver/blob/master/rs/k8shserver.yaml)）：

```
$ kubectl --context=federation create -f rs/k8shserver
```

以及一个 Federated Service（[k8shserver.yaml](https://github.com/ContainerSolutions/k8shserver/blob/master/services/k8shserver.yaml)）：

```
$ kubectl --context=federation create -f service/k8shserver
```

可以看到，这两条命令都指向 `federation` 上下文，也就是指向联邦控制面。几分钟后你会发现，底层各集群已经跑起了这个 ReplicaSet 和 Service。

**创建 Ingress**

Service 就绪之后，我们就可以创建 [Ingress](https://kubernetes.io/docs/user-guide/ingress/)——也就是全局负载均衡器。命令如下：

```
kubectl --context=federation create -f ingress/k8shserver.yaml
```

文件内容指向我们在上一步创建的 Service：

```
apiVersion: extensions/v1beta1

kind: Ingress

metadata:

  name: k8shserver

spec:

  backend:

    serviceName: k8shserver

    servicePort: 80
```

几分钟后，我们应该能拿到一个全局 IP 地址：

```
$ kubectl --context=federation get ingress

NAME         HOSTS     ADDRESS          PORTS     AGE

k8shserver   \*         130.211.40.125   80        20m
```

实际上，下面这条请求的响应取决于客户端的位置：

```
$ curl 130.211.40.125
```

在美国，预期会得到类似这样的结果：

```
{"hostname":"k8shserver-w56n4","zone":"us-east1-b"}
```

而在欧洲，我们可能得到：

```
{"hostname":"k8shserver-z31p1","zone":"eu-west1-b"}
```

关于我们描述的这一切具体如何运作，更多细节请参考这个 [issue](https://github.com/kubernetes/kubernetes/issues/39087)。

**演示**

（原文此处只有一个「Demo」小标题，原本嵌入的演示内容在当前页面结构中已不复存在，故此处留空。）

**总结**

集群联邦仍在积极开发中，尚未完全 GA（General Availability）。有些 API 处于 beta，另一些处于 alpha。也还有些功能缺失，例如不支持跨云负载均衡（联邦 Ingress 目前只在 Google Cloud Platform 上可用，因为它依赖 GCP 的 [HTTP(S) Load Balancing](https://cloud.google.com/compute/docs/load-balancing/http/)）。

尽管如此，随着功能逐渐成熟，它将成为那些面向全球市场、却又负担不起 Netflix 或 Amazon 那种复杂管理技术的公司的使能器。这也是我们密切关注这项技术、希望它早日兑现承诺的原因。

PS：做完之后，记得销毁你的集群：

```
$ . 5-destroy.sh
```

---

## 总结

- 联邦的价值在「一处创建、多处生效」：ReplicaSet、Service、Ingress 在联邦层写一次，成员集群各自落地，省掉的是重复劳动，不是运维复杂度本身。
- 默认均分副本是个简单规则，不是调度策略：5 个集群各 200 副本，意味着它不感知各集群容量、延迟和成本，生产上要靠后续的 Federation 副本偏好（replica preferences）来纠正。
- 全局 Ingress 的智能来自「应用层」：只有理解 HTTP 才能按地理位置就近选集群；这也解释了它为什么绑死在 GCP 的 HTTP(S) Load Balancing 上。
- 控制面与成员集群的循环依赖是这套方案最脆弱的假设：控制面宿主集群故障时，联邦入口一起失效，且资源下发的可靠性取决于各成员集群的连通性。
- 判断是否采用时，重点不是「能不能跨云」，而是「API 是否已定版」：1.5 里三类对象还在 alpha，升级时不要指望字段兼容。
