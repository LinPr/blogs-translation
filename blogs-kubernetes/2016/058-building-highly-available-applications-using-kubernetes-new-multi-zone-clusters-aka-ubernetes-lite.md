# 用 Kubernetes 新的多 zone 集群（a.k.a.「Ubernetes Lite」）构建高可用应用

> 原文标题：Building highly available applications using Kubernetes new multi-zone clusters (a.k.a. 'Ubernetes Lite')
> 原文链接：https://kubernetes.io/blog/2016/03/building-highly-available-applications-using-kubernetes-new-multi-zone-clusters-aka-ubernetes-lite/
> 发布日期：2016-03-29
> 原文作者：Quinton Hoole（Google）、Justin Santa Barbara（Google）

---

## 核心要点

- Kubernetes 1.2 支持单个集群跨多个故障 zone 运行，这是后续「联邦多集群」（Ubernetes）目标的第一步，本版本被称为「Ubernetes Lite」。
- 使用成本极低：不需要改动 Kubernetes API，也不需要改动应用——把现有应用部署进新式多 zone 集群，就自动获得对 zone 故障的韧性。
- 机制是给节点自动加 `failure-domain.beta.kubernetes.io/zone`（以及 `region`）标签，调度器通过 `SelectorSpreadPriority` 尽力把 pod 打散到各 zone。
- 存储侧由 `PersistentVolumeLabel` admission controller 给卷打 zone 标签，`VolumeZonePredicate` 保证 pod 只被调度到卷所在的 zone——因为卷不能跨 zone 挂载。
- 关键限制：master 仍在单一 zone，该 zone 故障时控制面不可用；但各 zone 里已在运行的容器会继续运行，失败也会被 Kubelet 重启，因此应用本身能容忍这种故障。

## 导读

这篇文章回答的是「怎么让一个 Kubernetes 应用扛住单个可用区挂掉」。答案是：什么都不用改，只要在建集群时加上 `MULTIZONE=true`，再往不同 zone 里追加节点，调度器就会自动把副本摊开。文章给出了 GCE 与 EC2 上完整的 kube-up 实操步骤——包括如何复用已有 master 往集群里加 zone、如何用 `kubectl describe pod` 验证三个副本落在三个 zone、以及如何回收。读完你能清楚地知道这套机制的收益边界在哪：应用层高可用可以拿到，控制面高可用此时还拿不到。

---

***编者按：**这是[深入解读 Kubernetes 1.2 新特性系列](/blog/2016/03/five-days-of-kubernetes-12)的第三篇。*

### 引言

Kubernetes 最常被要求的功能之一，就是让应用跨多个 zone 运行。这要求完全合理——开发者需要把应用部署到多个故障域上，以便在单个 zone 发生故障时提升可用性。

两周前发布的 [Kubernetes 1.2](https://kubernetes.io/blog/2016/03/kubernetes-1-2-even-more-performance-upgrades-plus-easier-application-deployment-and-management) 增加了「单个集群跨多个故障 zone 运行」的支持（GCP 直接叫「zone」，Amazon 叫「availability zone」，本文统一称「zone」）。这是更宏大目标的第一步：把多个 Kubernetes 集群联邦起来（这个方向有时被亲切地称作 [Ubernetes](https://github.com/kubernetes/kubernetes/blob/master/docs/proposals/federation.md)）。这个初始版本（即「Ubernetes Lite」）通过在单个云厂商内把应用分散到多个 zone，来提升应用可用性。

多 zone 集群刻意做得简单，并且在设计上就是非常好用——不需要任何 Kubernetes API 变更，也不需要任何应用变更。你只需把现有的 Kubernetes 应用部署进一个新式的多 zone 集群，应用就自动对 zone 故障具备韧性。

### 下面讲一些细节……

Ubernetes Lite 的做法是利用 Kubernetes 平台通过 label 实现的可扩展性。今天，节点启动时系统会给每个节点打上标签。有了 Ubernetes Lite，系统被扩展为同时写入该节点所在 zone 的信息。由此，调度器就能对应用实例的放置做出智能决策。

具体来说，调度器本来就会打散 pod，以最小化任何单节点故障的影响。有了 Ubernetes Lite，调度器会通过 `SelectorSpreadPriority` 尽力在跨 zone 维度上也做打散。需要说明的是，如果你集群里的各个 zone 是异质的（例如节点数不同或节点类型不同），你可能无法做到 pod 在各 zone 间均匀分布。如果有此需求，可以使用同质的 zone（节点数量和类型相同）来降低分布不均的概率。

这套改进后的标签机制同样适用于存储。持久卷创建时，`PersistentVolumeLabel` admission controller 会自动给它们加上 zone 标签。随后调度器（通过 `VolumeZonePredicate` 谓词）会确保「声明了某个卷的 pod」只被放置到该卷所在的 zone，因为卷无法跨 zone 挂载。

下图示意从建集群到调度落位的链路：

{{< figure src="/images/posts/kubernetes/058-building-highly-available-applications-using-kubernetes-new-multi-zone-clusters-aka-ubernetes-lite/01-multizone-flow.svg" caption="kube-up 逐 zone 追加节点并写入 failure-domain 标签，调度器据此跨 zone 打散 pod，而带持久卷的 pod 会被 VolumeZonePredicate 钉在卷所在的那个 zone。" >}}

### 实操走查

接下来我们用 Kubernetes 自带的默认 kube-up 脚本，在 [Google Compute Engine](https://cloud.google.com/compute/)（GCE）和 Amazon EC2 上各搭一套多 zone 集群并实际使用。虽然这里重点讲 GCE 和 EC2，但这项功能在任何「能在集群搭建阶段做改动」的 Kubernetes 1.2 部署里都可用。这项功能很快也会在 [Google Container Engine](https://cloud.google.com/container-engine/)（GKE）上提供。

### 把集群拉起来

为 Kubernetes 创建多 zone 部署与单 zone 集群的流程相同，只是需要多传一个环境变量（`"MULTIZONE”`）来告诉集群去管理多个 zone。我们先在 GCE 和/或 EC2 上创建一个能感知多 zone 的集群。

GCE：

```
curl -sS https://get.k8s.io | MULTIZONE=true KUBERNETES_PROVIDER=gce
KUBE_GCE_ZONE=us-central1-a NUM_NODES=3 bash
```

EC2：

```
curl -sS https://get.k8s.io | MULTIZONE=true KUBERNETES_PROVIDER=aws
KUBE_AWS_ZONE=us-west-2a NUM_NODES=3 bash
```

这条命令执行完毕后，你就拥有了一个可以管理跨多个 zone 运行节点的集群。你同时也拉起了 `NUM_NODES` 个节点和集群的控制面（也就是 Kubernetes master），它们全部位于 `KUBE_{GCE,AWS}_ZONE` 指定的那个 zone 里。在 Ubernetes Lite 的未来迭代中，我们会支持 HA 控制面，把 master 各组件跨 zone 复制。在那之前，master 所在 zone 一旦故障，master 就会不可用。不过，已经在各个 zone 里运行的容器会继续运行，若失败也会被 Kubelet 重启，因此应用本身能够容忍这种 zone 故障。

### 节点被打了标签

要查看加到节点上的额外元数据，直接列出集群的所有标签即可（下面这个例子在 GCE 上）：

```
$ kubectl get nodes --show-labels

NAME STATUS AGE LABELS
kubernetes-master Ready,SchedulingDisabled 6m        
beta.kubernetes.io/instance-type=n1-standard-1,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-master
kubernetes-minion-87j9 Ready 6m        
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-minion-87j9
kubernetes-minion-9vlv Ready 6m        
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-minion-9vlv
kubernetes-minion-a12q Ready 6m        
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-minion-a12q
```

调度器会在调度决策中使用挂到每个节点上的这些标签（`failure-domain.beta.kubernetes.io/region` 表示 region，`failure-domain.beta.kubernetes.io/zone` 表示 zone）。

### 在第二个 zone 里加更多节点

我们给现有集群再加一组节点，但让它们跑在另一个 zone 里（GCE 用 us-central1-b，EC2 用 us-west-2b）。我们再次运行 kube-up，但通过指定 `KUBE_USE_EXISTING_MASTER=1`，kube-up 不会创建新 master，而是复用之前创建的那个。

GCE：

```
KUBE_USE_EXISTING_MASTER=true MULTIZONE=true KUBERNETES_PROVIDER=gce
KUBE_GCE_ZONE=us-central1-b NUM_NODES=3 kubernetes/cluster/kube-up.sh
```

在 EC2 上，我们还需要为这个额外子网指定网络 CIDR，以及 master 的内网 IP：

```
KUBE_USE_EXISTING_MASTER=true MULTIZONE=true KUBERNETES_PROVIDER=aws
KUBE_AWS_ZONE=us-west-2b NUM_NODES=3 KUBE_SUBNET_CIDR=172.20.1.0/24
MASTER_INTERNAL_IP=172.20.0.9 kubernetes/cluster/kube-up.sh
```

再查看一次节点；会多出 3 个已启动并打好标签的节点（下面这个例子在 GCE 上）：

```
$ kubectl get nodes --show-labels

NAME STATUS AGE LABELS
kubernetes-master Ready,SchedulingDisabled 16m       
beta.kubernetes.io/instance-type=n1-standard-1,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-master
kubernetes-minion-281d Ready 2m        
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-b,kub
ernetes.io/hostname=kubernetes-minion-281d
kubernetes-minion-87j9 Ready 16m       
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-minion-87j9
kubernetes-minion-9vlv Ready 16m       
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-minion-9vlv
kubernetes-minion-a12q Ready 17m       
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-minion-a12q
kubernetes-minion-pp2f Ready 2m        
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-b,kub
ernetes.io/hostname=kubernetes-minion-pp2f
kubernetes-minion-wf8i Ready 2m        
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-b,kub
ernetes.io/hostname=kubernetes-minion-wf8i
```

再加一个 zone：

GCE：

```
KUBE_USE_EXISTING_MASTER=true MULTIZONE=true KUBERNETES_PROVIDER=gce
KUBE_GCE_ZONE=us-central1-f NUM_NODES=3 kubernetes/cluster/kube-up.sh
```

EC2：

```
KUBE_USE_EXISTING_MASTER=true MULTIZONE=true KUBERNETES_PROVIDER=aws
KUBE_AWS_ZONE=us-west-2c NUM_NODES=3 KUBE_SUBNET_CIDR=172.20.2.0/24
MASTER_INTERNAL_IP=172.20.0.9 kubernetes/cluster/kube-up.sh
```

确认你现在在 3 个 zone 里都有节点：

```
kubectl get nodes --show-labels
```

高可用应用，我们来了。

### 部署一个多 zone 应用

创建 guestbook-go 示例，它包含一个副本数为 3 的 ReplicationController，运行一个简单的 web 应用。从[这里](https://github.com/kubernetes/examples/tree/master/guestbook-go)下载全部文件，然后执行下面的命令（命令假设你把它们下载到了一个名为 "guestbook-go" 的目录里）：

```
kubectl create -f guestbook-go/
```

完成了！你的应用现在分布在全部 3 个 zone 上。用下面这些命令自己验证一下：

```
$ kubectl describe pod -l app=guestbook | grep Node
Node: kubernetes-minion-9vlv/10.240.0.5
Node: kubernetes-minion-281d/10.240.0.8
Node: kubernetes-minion-olsh/10.240.0.11

$ kubectl get node kubernetes-minion-9vlv kubernetes-minion-281d 
kubernetes-minion-olsh --show-labels
NAME STATUS AGE LABELS
kubernetes-minion-9vlv Ready 34m       
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-a,kub
ernetes.io/hostname=kubernetes-minion-9vlv
kubernetes-minion-281d Ready 20m       
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-b,kub
ernetes.io/hostname=kubernetes-minion-281d
kubernetes-minion-olsh Ready 3m        
beta.kubernetes.io/instance-type=n1-standard-2,failure-domain.beta.kubernetes.
io/region=us-central1,failure-domain.beta.kubernetes.io/zone=us-central1-f,kub
ernetes.io/hostname=kubernetes-minion-olsh
```

更进一步，负载均衡器会自动横跨集群里的所有 zone；guestbook-go 示例里就包含一个负载均衡的 service：

```
$ kubectl describe service guestbook | grep LoadBalancer.Ingress
LoadBalancer Ingress: 130.211.126.21

ip=130.211.126.21

$ curl -s http://${ip}:3000/env | grep HOSTNAME
  "HOSTNAME": "guestbook-44sep",

$ (for i in `seq 20`; do curl -s http://${ip}:3000/env | grep HOSTNAME; done)  
```

```
| sort | uniq
  "HOSTNAME": "guestbook-44sep",
  "HOSTNAME": "guestbook-hum5n",
  "HOSTNAME": "guestbook-ppm40",
```

尽管这些 pod 分布在多个 zone，负载均衡器仍然正确地指向了所有 pod。

### 关停集群

完成后清理：

GCE：

```
KUBERNETES_PROVIDER=gce KUBE_USE_EXISTING_MASTER=true 
KUBE_GCE_ZONE=us-central1-f kubernetes/cluster/kube-down.sh
KUBERNETES_PROVIDER=gce KUBE_USE_EXISTING_MASTER=true 
KUBE_GCE_ZONE=us-central1-b kubernetes/cluster/kube-down.sh
KUBERNETES_PROVIDER=gce KUBE_GCE_ZONE=us-central1-a 
kubernetes/cluster/kube-down.sh
```

EC2：

```
KUBERNETES_PROVIDER=aws KUBE_USE_EXISTING_MASTER=true KUBE_AWS_ZONE=us-west-2c 
kubernetes/cluster/kube-down.sh
KUBERNETES_PROVIDER=aws KUBE_USE_EXISTING_MASTER=true KUBE_AWS_ZONE=us-west-2b 
kubernetes/cluster/kube-down.sh
KUBERNETES_PROVIDER=aws KUBE_AWS_ZONE=us-west-2a 
kubernetes/cluster/kube-down.sh
```

### 结论

Kubernetes 的一条核心理念，是把「运行高可用、分布式应用」的复杂性抽象掉。如你所见，除了在集群启动阶段做一点工作之外，把应用实例跨多个故障域铺开所需的全部复杂性都不需要应用开发者额外投入——本就应该如此。而我们才刚刚起步！

请加入我们的社区，一起构建 Kubernetes 的未来！参与方式有很多。如果你对可扩展性特别感兴趣，会想关注：

- 我们的联邦 [slack 频道](https://kubernetes.slack.com/messages/sig-federation/)
- 联邦「Special Interest Group」，每周四太平洋时间上午 9:30 在 [SIG-Federation hangout](https://plus.google.com/hangouts/_/google.com/ubernetes) 开会

当然，关于项目的更多信息，请访问 [www.kubernetes.io](https://www.kubernetes.io)

> 💡 **译注**：为什么「跨 zone 打散」只是尽力而为，而不是硬保证？因为 `SelectorSpreadPriority` 是一个打分插件：它给每个候选节点算一个「同样 selector 的 pod 越少分越高」的分数，调度器取最高分者，但高优先级条件（资源不足、卷的 zone 约束、污点与亲和性）会先过滤掉一批节点。如果某个 zone 的节点都满足不了资源请求，pod 还是会被塞进剩下的 zone——调度器宁可违反打散偏好，也不让 pod 一直 Pending。真正需要硬约束时用的是 pod anti-affinity（后来的 `topologySpreadConstraints`），它参与过滤而非仅参与打分。顺带一提，volume 的 zone 约束是硬性的：卷无法跨 zone 挂载，所以 `VolumeZonePredicate` 直接参与过滤。

## 总结

- 收益边界要分清：这一版给你的是「应用层跨 zone 高可用」，不是「控制面高可用」——master 所在 zone 挂掉，控制面就不可用，只是已运行的容器不受影响。
- 使用方式极简是这套设计的核心卖点：不改 API、不改应用，靠节点上的 `failure-domain.beta.kubernetes.io/zone` 标签 + 调度器打分就实现了打散。
- 打散是「尽力而为」：异质 zone（节点数或机型不同）会导致分布不均，要均匀就用同质的 zone。
- 存储是硬约束：带持久卷的 pod 会被钉在卷所在 zone，这意味着有状态应用的多 zone 高可用必须自己做跨 zone 复制，靠调度器解决不了。
- 实操上的关键开关是 `KUBE_USE_EXISTING_MASTER=1`：往已有集群追加 zone 时必须复用它，否则会建出第二个 master；EC2 上还要额外给子网 CIDR 和内网 IP。
