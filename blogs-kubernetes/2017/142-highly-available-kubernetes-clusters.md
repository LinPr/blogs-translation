# 高可用的 Kubernetes 集群

> 原文标题：Highly Available Kubernetes Clusters
> 原文链接：https://kubernetes.io/blog/2017/02/highly-available-kubernetes-clusters/
> 发布日期：2017-02-02
> 原文作者：Jerzy Szczepkowski（Google）

---

## 核心要点

- GCE 上运行高可用集群的能力随 [Kubernetes 1.5](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/) 以 **alpha** 形式引入；到 1.5.2，`kube-up.sh` / `kube-down.sh` 已支持这条路径。
- 目标形态是一个 region 内三个 zone：3 个 master 副本（状态为 `Ready,SchedulingDisabled`，不跑业务负载）+ 9 个 worker（三个 zone 各 3 个）。
- 起手只需四个环境变量：`KUBERNETES_PROVIDER=gce`、`NUM_NODES=3`、`MULTIZONE=true`、`ENABLE_ETCD_QUORUM_READ=true`；后面每一步都用 `kube-up.sh` 的变量切换角色，而不是另写脚本。
- 加第一个 master 副本约需 **15 分钟**：要把 master 的 IP 重新分配给前置的负载均衡器并等它传播；删最后一个副本同理。
- 演练结果：`halt` 掉一个副本后它变为 `NotReady`，但已有 nginx 仍可访问，还能新建服务；用 `gcloud compute instances start` 拉回来后自动重新加入。
- AWS 上可用 kops 做同样的 HA 布局。

## 导读

这篇是 Kubernetes 1.5 周期里关于「多 zone 高可用集群」的一份实操说明，用 GCE 做例子。它解决的问题很具体：默认的 kube-up 起的是单 zone、单 master 的集群，一旦那个 zone 出事整个控制面就没了。文章给出的路径是渐进的——先在一个 zone 起 HA 兼容的集群，再向另外两个 zone 加 worker 池，最后复制 master 副本到三个 zone，让它们躲在同一个负载均衡器之后。中间穿插了每一步要用的环境变量、`kubectl get nodes` 的预期输出，以及一次真实的故障演练：halt 掉一个副本，验证集群是否还能服务。最后按相反顺序拆掉集群。读完你能照着在 GCE 上搭出一套跨 zone 的 HA 集群，也知道哪一步会慢、为什么慢。

---

这篇文章演示如何搭建一个可靠、高可用的分布式 Kubernetes 集群。在 Google Compute Engine（GCE）上运行这类集群的支持，是在 [Kubernetes 1.5 版本](https://kubernetes.io/blog/2016/12/kubernetes-1-5-supporting-production-workloads/)中以 alpha 特性加入的。

**动机**

我们会创建一个高可用的 Kubernetes 集群，把 master 副本和 worker 节点分布在一个 region 的三个 zone 里。这样的布局能保证集群在一个 zone 失效期间继续运行。

**搭建 HA 集群**

以下步骤适用于 GCE。首先，我们会搭一个跨越单个 zone（europe-west1-b）、包含一个 master 和三个 worker 节点、并且**与 HA 兼容**的集群（也就是将来可以继续添加更多 master 副本、在多个 zone 里添加更多 worker 节点）。为此，我们导出下面这些环境变量：

```
$ export KUBERNETES_PROVIDER=gce

$ export NUM_NODES=3

$ export MULTIZONE=true

$ export ENABLE_ETCD_QUORUM_READ=true
```

然后运行 kube-up 脚本（注意整个集群最初会被放在 zone europe-west1-b）：

```
$ KUBE_GCE_ZONE=europe-west1-b ./cluster/kube-up.sh
```

接下来，我们会在 zone europe-west1-c 和 europe-west1-d 中各添加一个额外的 worker 节点池，每个池三个节点（关于添加 worker 节点池的更多细节可以在[这里](/docs/setup/multiple-zones/)找到）：

```
$ KUBE_USE_EXISTING_MASTER=true KUBE_GCE_ZONE=europe-west1-c ./cluster/kube-up.sh

$ KUBE_USE_EXISTING_MASTER=true KUBE_GCE_ZONE=europe-west1-d ./cluster/kube-up.sh
```

为了完成 HA 集群的搭建，我们会再加两个 master 副本，一个在 zone europe-west1-c，另一个在 europe-west1-d：

```
$ KUBE_GCE_ZONE=europe-west1-c KUBE_REPLICATE_EXISTING_MASTER=true ./cluster/kube-up.sh

$ KUBE_GCE_ZONE=europe-west1-d KUBE_REPLICATE_EXISTING_MASTER=true ./cluster/kube-up.sh
```

注意，添加第一个副本会花更久（约 15 分钟），因为我们需要把 master 的 IP 重新分配给副本前置的负载均衡器，并等待它传播（详见[设计文档](https://github.com/kubernetes/kubernetes/blob/master/docs/design/ha_master.md)）。

下图是搭完之后的样子——三个 master 副本在同一个负载均衡器后面，worker 池按 zone 分布：

{{< figure src="/images/posts/kubernetes/142-highly-available-kubernetes-clusters/01-ha-topology.svg" caption="HA 布局的关键在于 master 副本共享同一个 kube-apiserver endpoint：客户端只认负载均衡器的 IP，副本增删对客户端透明，代价是切换 IP 时需要等待传播。" >}}

**验证 HA 集群是否按预期工作**

现在我们可以列出集群里所有的节点：

```
$ kubectl get nodes

NAME                      STATUS                AGE

kubernetes-master         Ready,SchedulingDisabled 48m

kubernetes-master-2d4     Ready,SchedulingDisabled 5m

kubernetes-master-85f     Ready,SchedulingDisabled 32s

kubernetes-minion-group-6s52 Ready                 39m

kubernetes-minion-group-cw8e Ready                 48m

kubernetes-minion-group-fw91 Ready                 48m

kubernetes-minion-group-h2kn Ready                 31m

kubernetes-minion-group-ietm Ready                 39m

kubernetes-minion-group-j6lf Ready                 31m

kubernetes-minion-group-soj7 Ready                 31m

kubernetes-minion-group-tj82 Ready                 39m

kubernetes-minion-group-vd96 Ready                 48m
```

可以看到，我们有 3 个 master 副本（调度被禁用）和 9 个 worker 节点。

我们会部署一个示例应用（nginx 服务器），验证集群工作正常：

```
$ kubectl run nginx --image=nginx --expose --port=80
```

等一会儿之后，我们可以验证 Deployment 和 Service 都已正确创建并在运行：

```
$ kubectl get pods

NAME                READY STATUS RESTARTS AGE

...

nginx-3449338310-m7fjm 1/1 Running 0     4s

...

$ kubectl run -i --tty test-a --image=busybox /bin/sh

If you don't see a command prompt, try pressing enter.

# wget -q -O- http://nginx.default.svc.cluster.local

...

\<title\>Welcome to nginx!\</title\>

...
```

现在，我们通过在一个 master 副本上执行 halt 命令来模拟它的故障（kubernetes-master-137，zone europe-west1-c）：

```
$ gcloud compute ssh kubernetes-master-2d4 --zone=europe-west1-c

...

$ sudo halt
```

过一会儿，这个 master 副本会被标记为 NotReady：

```
$ kubectl get nodes

NAME                      STATUS                   AGE

kubernetes-master         Ready,SchedulingDisabled 51m

kubernetes-master-2d4     NotReady,SchedulingDisabled 8m

kubernetes-master-85f     Ready,SchedulingDisabled 4m

...
```

不过集群仍在正常工作。我们可以通过检查 nginx 服务器是否正常来验证：

```
$ kubectl run -i --tty test-b --image=busybox /bin/sh

If you don't see a command prompt, try pressing enter.

# wget -q -O- http://nginx.default.svc.cluster.local

...

\<title\>Welcome to nginx!\</title\>

...
```

我们还可以再跑一个 nginx 服务器：

```
$ kubectl run nginx-next --image=nginx --expose --port=80
```

新服务器也应该正常工作：

```
$ kubectl run -i --tty test-c --image=busybox /bin/sh

If you don't see a command prompt, try pressing enter.

# wget -q -O- http://nginx-next.default.svc.cluster.local

...

\<title\>Welcome to nginx!\</title\>

...
```

现在我们把坏掉的副本恢复回来：

```
$ gcloud compute instances start kubernetes-master-2d4 --zone=europe-west1-c
```

过一会儿，这个副本应该会重新加入集群：

```
$ kubectl get nodes

NAME                      STATUS                AGE

kubernetes-master         Ready,SchedulingDisabled 57m

kubernetes-master-2d4     Ready,SchedulingDisabled 13m

kubernetes-master-85f     Ready,SchedulingDisabled 9m

...
```

**关闭 HA 集群**

要关闭集群，我们首先关掉 zone D 和 E 里的 master 副本（译注：原文如此，但下文命令实际操作的是 europe-west1-c 和 europe-west1-d）：

```
$ KUBE_DELETE_NODES=false KUBE_GCE_ZONE=europe-west1-c ./cluster/kube-down.sh

$ KUBE_DELETE_NODES=false KUBE_GCE_ZONE=europe-west1-d ./cluster/kube-down.sh
```

注意，第二次删除副本会花更久（约 15 分钟），因为我们需要把副本前置负载均衡器的 IP 重新分配给剩下的 master 并等待它传播（详见[设计文档](https://github.com/kubernetes/kubernetes/blob/master/docs/design/ha_master.md)）。

然后，我们会从 zone europe-west1-c 和 europe-west1-d 移除额外的 worker 节点：

```
$ KUBE_USE_EXISTING_MASTER=true KUBE_GCE_ZONE=europe-west1-c ./cluster/kube-down.sh

$ KUBE_USE_EXISTING_MASTER=true KUBE_GCE_ZONE=europe-west1-d ./cluster/kube-down.sh
```

最后，我们关掉剩下的 master 和最后一组节点（zone europe-west1-b）：

```
$ KUBE_GCE_ZONE=europe-west1-b ./cluster/kube-down.sh
```

> 💡 **译注**：为什么「加第一个副本」和「删最后一个副本」都要等 15 分钟？关键在于 apiserver 的地址是集群对外的单一入口，副本只是它背后的 endpoint。当副本数从 1 变 3（或从 3 变 1）时，负载均衡器前面的那个 IP 必须重新绑定并等待 DNS / 路由传播，这段等待无法用并发绕开。也正因为如此，日常的副本增删（3 → 4）反而很快，慢的只是「跨过 1 这个边界」的那两次操作。

**结论**

我们展示了如何通过添加 worker 节点池和 master 副本，创建一个高可用的 Kubernetes 集群。截至 Kubernetes 1.5.2，GCE 的 kube-up/kube-down 脚本已支持这一能力（alpha 阶段）。此外，kops 脚本在 AWS 上也支持 HA 集群（更多细节见[这篇文章](http://kubecloud.io/setup-ha-k8s-kops/)）。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- **HA 的第一步不是加副本，是让集群「HA 兼容」。** `MULTIZONE=true` 让后续可以按 zone 追加 worker 池与 master 副本；如果一开始没开，后面就得重建。
- **master 副本不参与调度。** 三个副本都是 `Ready,SchedulingDisabled`，它们只为控制面提供冗余，业务 Pod 落在 worker 上——这也是为什么演练时 nginx 一直可访问。
- **15 分钟的等待是 IP 切换，不是 bug。** 副本数跨过 1 这个边界时，前置负载均衡器的 IP 要重新绑定并传播；理解这一点才能正确规划维护窗口。
- **etcd 法定票数是三 zone 布局的真正理由。** 三个 zone 各一个副本，任一个 zone 整区失效后仍有两个副本，仲裁仍能满足。
- **拆除顺序要和搭建顺序相反。** 先删后加的副本、再删额外 worker 池、最后删剩下那组；`KUBE_DELETE_NODES=false` 用来保住共享的 worker 节点。
- 一句话：这份实操的价值在于把「HA」拆成了几个可以用环境变量逐步验证的状态，而不是一次性给你一个黑盒集群。
