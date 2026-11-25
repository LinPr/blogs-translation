# Kubernetes 中的自动扩缩容

> 原文标题：Autoscaling in Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/07/autoscaling-in-kubernetes/
> 发布日期：2016-07-12
> 原文作者：Jerzy Szczepkowski（Google）、Marcin Wielgus（Google）

---

## 核心要点

- Kubernetes 1.3 把扩缩容拆成两层：Horizontal Pod Autoscaler（HPA）调节 Deployment 的副本数，Cluster Autoscaler 调节集群的节点数。
- 两者组合的效果是端到端的：HPA 先把 Pod 数拉起来，Pod 因 CPU 不足进入 Pending，Cluster Autoscaler 观察到 Pending 再扩节点。
- 实操演示里，负载上来后 HPA 把 php-apache 从 1 个副本扩到 7 个，其中 3 个 Pending，触发 MIG 从 2 个节点扩到 3 个。
- 缩容比扩容慢得多：文中记录节点回收大约需要 10–12 分钟，因为要确认节点确实长期不需要，避免因 Pod 升级这类短暂空窗误删节点。
- 1.3 时 Cluster Autoscaler 在 GCE / GKE 上可用，AWS 支持「即将到来」；单独使用它对开发集群、CI 集群、批处理集群同样省钱。

## 导读

这篇文章是 Kubernetes 1.3 发布系列中的一篇，主题是当时刚出现的「集群级自动扩缩容」。它要回答的问题是：当业务流量涨到超出集群容量时，能不能不靠人工加机器？答案是 HPA 与 Cluster Autoscaler 分工协作——前者看指标调副本，后者看 Pending Pod 调节点。全文以一次可复现的 GCE 实操为主线，把扩容、Pending、节点加入、负载停止、节点回收整个过程跑了一遍，因此读完你不仅能理解两个 autoscaler 各自的触发条件，也能对「扩容快、缩容慢」这个非对称行为有直观预期。

---

***编者注：**本文是 Kubernetes 1.3 新特性[深度文章系列](/blog/2016/07/five-days-of-kubernetes-1-3)中的一篇。*

使用 Kubernetes 的客户能够快速响应终端用户请求，并以比以往更快的速度交付软件。但如果你构建的服务比预期更受欢迎、把算力用光了，会发生什么？在 [Kubernetes 1.3](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/) 中，我们很高兴地宣布有了解决方案：自动扩缩容。在 [Google Compute Engine](https://cloud.google.com/compute/)（GCE）和 [Google Container Engine](https://cloud.google.com/container-engine/)（GKE）上（以及[ AWS](https://aws.amazon.com/) 上即将支持），Kubernetes 会在你需要时自动扩容集群，在你不需要时自动缩回去帮你省钱。

### 自动扩缩容的好处

为了更好地理解自动扩缩容在哪些场景价值最大，我们先从一个例子说起。设想你有一个 7×24 的生产服务，负载随时间波动：美国白天非常繁忙，夜间相对较低。理想情况下，我们希望集群中的节点数与 Deployment 中的 Pod 数都能随负载动态调整，以满足终端用户需求。新的 Cluster Autoscaling 特性配合 Horizontal Pod Autoscaler 就能自动处理这件事。

### 在 GCE 上配置自动扩缩容

以下步骤适用于 GCE。GKE 用户请查阅集群运维手册里的 autoscaling 一节，见[这里](https://cloud.google.com/container-engine/docs/clusters/operations#create_a_cluster_with_autoscaling)。

开始之前，我们需要一个启用了 Google Cloud Monitoring、Google Cloud Logging 与 Stackdriver 的 GCE 项目。关于项目创建的更多信息，请阅读我们的[入门指南](https://github.com/kubernetes/kubernetes/blob/master/docs/getting-started-guides/gce.md#prerequisites)。我们还需要下载一个较新版本的 Kubernetes 项目（[v1.3.0](http://v1.3.0/) 或更高）。

首先，我们创建一个开启了 Cluster Autoscaler 的集群。集群节点数从 2 开始，自动扩到最多 5 个。为此，我们导出以下环境变量：

```
export NUM_NODES=2

export KUBE_AUTOSCALER_MIN_NODES=2

export KUBE_AUTOSCALER_MAX_NODES=5

export KUBE_ENABLE_CLUSTER_AUTOSCALER=true
```

然后运行以下命令启动集群：

```
./cluster/kube-up.sh
```

kube-up.sh 脚本会创建一个集群，并同时装上 Cluster Autoscaler 附加组件。如果存在无法调度、但可以在新节点上调度成功的 Pending Pod，autoscaler 就会尝试给集群添加新节点。

我们来看一下集群，它应该有两个节点：

```
$ kubectl get nodes

NAME                           STATUS                     AGE

kubernetes-master              Ready,SchedulingDisabled   2m

kubernetes-minion-group-de5q   Ready                      2m

kubernetes-minion-group-yhdx   Ready                      1m
```

#### 运行并暴露 PHP-Apache 服务器

为了演示自动扩缩容，我们使用一个基于 php-apache 服务器的自定义 Docker 镜像。镜像可以在[这里](https://github.com/kubernetes/kubernetes/blob/8caeec429ee1d2a9df7b7a41b21c626346b456fb/docs/user-guide/horizontal-pod-autoscaling/image)找到。它定义了一个 [index.php](https://github.com/kubernetes/kubernetes/blob/8caeec429ee1d2a9df7b7a41b21c626346b456fb/docs/user-guide/horizontal-pod-autoscaling/image/index.php) 页面，会执行一些 CPU 密集型计算。

首先，我们启动一个运行该镜像的 Deployment，并把它暴露为 Service：

```
$ kubectl run php-apache \   

  --image=gcr.io/google_containers/hpa-example \

  --requests=cpu=500m,memory=500M --expose --port=80  

service "php-apache" createddeployment "php-apache" created
```

现在等一会儿，确认 Deployment 与 Service 都已正确创建并正在运行：

```
$ kubectl get deployment

NAME         DESIRED   CURRENT   UP-TO-DATE   AVAILABLE   AGE

php-apache   1         1         1            1           49s

$ kubectl get pods  
NAME                          READY     STATUS    RESTARTS   AGE

php-apache-2046965998-z65jn   1/1       Running   0          30s
```

现在我们可以用 wget 访问 Service 地址，检查 php-apache 服务器是否正常工作：

```
$ kubectl run -i --tty service-test --image=busybox /bin/sh  
Hit enter for command prompt  
$ wget -q -O- http://php-apache.default.svc.cluster.local

OK!
```

#### 启动 Horizontal Pod Autoscaler

Deployment 跑起来了，接下来为它创建一个 Horizontal Pod Autoscaler。我们用 kubectl autoscale 命令创建，形式如下：

```
$ kubectl autoscale deployment php-apache --cpu-percent=50 --min=1 --max=10
```

这会定义一个 Horizontal Pod Autoscaler，它把第一步中创建的 php-apache Deployment 所控制的 Pod 副本数维持在 1 到 10 之间。粗略地说，horizontal autoscaler 会通过 Deployment 增加或减少副本数，使所有 Pod 的平均 CPU 利用率维持在 50%（由于 [kubectl run](https://github.com/kubernetes/kubernetes/blob/8caeec429ee1d2a9df7b7a41b21c626346b456fb/docs/user-guide/horizontal-pod-autoscaling/README.md#kubectl-run) 给每个 Pod 请求了 500 milli-core，这意味着平均 CPU 使用量为 250 milli-core）。算法细节见[这里](https://github.com/kubernetes/kubernetes/blob/8caeec429ee1d2a9df7b7a41b21c626346b456fb/docs/design/horizontal-pod-autoscaler.md#autoscaling-algorithm)。

我们可以运行以下命令查看 autoscaler 的当前状态：

```
$ kubectl get hpa

NAME         REFERENCE                     TARGET    CURRENT   MINPODS   MAXPODS   AGE

php-apache   Deployment/php-apache/scale   50%       0%        1         20        14s
```

请注意当前 CPU 消耗是 0%，因为我们还没有向服务器发送任何请求（CURRENT 列显示的是对应 replication controller 所控制的所有 Pod 的平均值）。

#### 提高负载

现在来看我们的 autoscaler（Cluster Autoscaler 与 Horizontal Pod Autoscaler）如何响应服务器负载的增加。我们启动两个向服务器发查询的无限循环（请在不同终端里运行）：

```
$ kubectl run -i --tty load-generator --image=busybox /bin/sh  
Hit enter for command prompt  
$ while true; do wget -q -O- http://php-apache.default.svc.cluster.local; done
```

我们需要等一会儿（约一分钟）让统计信息传播出去。之后检查 Horizontal Pod Autoscaler 的状态：

```
$ kubectl get hpa

NAME         REFERENCE                     TARGET    CURRENT   MINPODS   MAXPODS   AGE

php-apache   Deployment/php-apache/scale   50%       310%      1         20        2m

$ kubectl get deployment php-apache

NAME              DESIRED   CURRENT   UP-TO-DATE   AVAILABLE   AGE

php-apache        7         7         7            3           4m
```

Horizontal Pod Autoscaler 把 Deployment 的 Pod 数增加到了 7。现在我们检查是否所有 Pod 都在运行：

```
jsz@jsz-desk2:~/k8s-src$ kubectl get pods

php-apache-2046965998-3ewo6        0/1       Pending   0          1m

php-apache-2046965998-8m03k        1/1       Running   0          1m

php-apache-2046965998-ddpgp        1/1       Running   0          5m

php-apache-2046965998-lrik6        1/1       Running   0          1m

php-apache-2046965998-nj465        0/1       Pending   0          1m

php-apache-2046965998-tmwg1        1/1       Running   0          1m

php-apache-2046965998-xkbw1        0/1       Pending   0          1m
```

可以看到有些 Pod 处于 Pending。我们 describe 其中一个 Pending Pod 来查明原因：

```
$ kubectl describe pod php-apache-2046965998-3ewo6

Name: php-apache-2046965998-3ewo6

Namespace: default

...

Events:

  FirstSeen From SubobjectPath Type Reason Message

  1m {default-scheduler } Warning FailedScheduling pod (php-apache-2046965998-3ewo6) failed to fit in any node

fit failure on node (kubernetes-minion-group-yhdx): Insufficient CPU

fit failure on node (kubernetes-minion-group-de5q): Insufficient CPU

  1m {cluster-autoscaler } Normal TriggeredScaleUp pod triggered scale-up, mig: kubernetes-minion-group, sizes (current/new): 2/3
```

这个 Pod 处于 Pending，是因为系统里没有可供它使用的 CPU。我们看到有一条与该 Pod 关联的 TriggeredScaleUp 事件，这意味着该 Pod 触发了 Cluster Autoscaler 的反应，将会给集群添加一个新节点。现在等反应发生（约 3 分钟），然后列出所有节点：

```
$ kubectl get nodes

NAME                           STATUS                     AGE

kubernetes-master              Ready,SchedulingDisabled   9m

kubernetes-minion-group-6z5i   Ready                      43s

kubernetes-minion-group-de5q   Ready                      9m

kubernetes-minion-group-yhdx   Ready                      9m
```

如我们所见，Cluster Autoscaler 添加了一个新节点 kubernetes-minion-group-6z5i。确认所有 Pod 现在都在运行：

```
$ kubectl get pods

NAME                               READY     STATUS    RESTARTS   AGE

php-apache-2046965998-3ewo6        1/1       Running   0          3m

php-apache-2046965998-8m03k        1/1       Running   0          3m

php-apache-2046965998-ddpgp        1/1       Running   0          7m

php-apache-2046965998-lrik6        1/1       Running   0          3m

php-apache-2046965998-nj465        1/1       Running   0          3m

php-apache-2046965998-tmwg1        1/1       Running   0          3m

php-apache-2046965998-xkbw1        1/1       Running   0          3m
```

节点加进来之后，所有 php-apache Pod 都在运行了！

#### 停止负载

我们通过停止用户负载来结束这个例子。终止两个向服务器发请求的无限 while 循环，然后检查结果状态：

```
$ kubectl get hpa

NAME         REFERENCE                     TARGET    CURRENT   MINPODS   MAXPODS   AGE

php-apache   Deployment/php-apache/scale   50%       0%        1         10        16m

$ kubectl get deployment php-apache

NAME              DESIRED   CURRENT   UP-TO-DATE   AVAILABLE   AGE

php-apache        1         1         1            1           14m
```

如我们所见，在这个例子里 CPU 利用率降到了 0，副本数降回了 1。

删除 Pod 之后，集群的大部分资源都没被使用。缩容可能比扩容耗时更长，因为 Cluster Autoscaler 需要确认这个节点确实不被需要，这样短暂的空闲期（例如因为 Pod 升级）才不会触发节点删除（见 [cluster autoscaler 文档](https://github.com/kubernetes/kubernetes.github.io/blob/release-1.3/docs/admin/cluster-management.md#cluster-autoscaling)）。大约 10–12 分钟后，你可以确认集群中的节点数下降了：

```
$ kubectl get nodes

NAME                           STATUS                     AGE

kubernetes-master              Ready,SchedulingDisabled   37m

kubernetes-minion-group-de5q   Ready                      36m

kubernetes-minion-group-yhdx   Ready                      36m
```

现在集群的节点数又回到 2，因为 Cluster Autoscaler 移除了节点 kubernetes-minion-group-6z5i。

> 💡 **译注**：为什么两个 autoscaler 之间要用 Pending Pod 当信号？因为 Pod 的「期望副本数」是 HPA 决定的，而「能不能装下」是调度器决定的，两者之间的唯一共同语言就是调度结果。HPA 扩出的副本如果无处可去，会以 `Pending` 加 `FailedScheduling` 事件的形式暴露出来，Cluster Autoscaler 只需 watch 这类 Pod 就知道该不该加节点，完全不用关心 CPU 百分比。这种「用调度失败作为扩容触发条件」的设计，让两个组件可以独立演进、各自只看自己那侧的输入。缩容慢的根因也在这里：扩容可以赌一把（加错节点最多少花点钱），缩容却要证明「未来一段时间都不需要」，只能靠等待和观察来换取确定性。

{{< figure src="/images/posts/kubernetes/084-autoscaling-in-kubernetes/01-loop.svg" caption="两个 autoscaler 构成一条级联的控制回路：HPA 依据 CPU 指标改副本数，副本变多后出现 Pending Pod，Cluster Autoscaler 再依据 Pending 改节点数；负载下降时同一个回路反向运行，只是缩节点需要等待更长的冷却窗口。" >}}

### 其他使用场景

如我们所示，结合 Horizontal Pod Autoscaler 与 Cluster Autoscaler，让 Pod 数随负载动态变化非常容易。

不过，只要集群负载存在不规律性，单独使用 Cluster Autoscaler 也很有帮助。例如，开发或持续集成测试相关的集群在周末或夜间可能需求较低；批处理集群可能有这样的时期——所有作业都跑完了，而新的作业要几小时后才开始。让机器空转就是浪费钱。

在所有这些情况下，Cluster Autoscaler 都能减少未使用的节点，带来相当可观的节省，因为你只需为真正用来跑 Pod 的节点付费。它也确保你始终有足够的算力来运行任务。

## 总结

- 理解这两个 autoscaler 的关键是分清作用对象：HPA 改的是 Deployment 的 `replicas`，Cluster Autoscaler 改的是节点池（当时是 MIG）的 size，两者通过「Pending Pod」这个信号耦合。
- 扩容是「指标驱动 + 事件驱动」的串联：CPU 超阈值先由 HPA 扩副本，副本无处可调度变成 Pending，再由 Cluster Autoscaler 扩节点，所以端到端生效时间是多段延迟之和。
- 缩容的非对称性是刻意设计：节点删除前要确认长期不需要，短暂空闲不触发回收，否则一次滚动升级就会造成节点反复上下，既慢又浪费。
- 单用 Cluster Autoscaler 也有价值：开发、CI、批处理这类负载有天然的周期性空窗，按需持有节点能省下真金白银。
- 注意文中环境细节的年代属性——`kube-up.sh`、MIG、`kubectl run --expose` 都是 1.3 时期的做法，与今天的 Cluster API、Deployment 声明式写法并不对应。
