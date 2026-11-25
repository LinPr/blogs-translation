# 用 Kubernetes 创建一个 Couchbase 集群

> 原文标题：Create a Couchbase cluster using Kubernetes
> 原文链接：https://kubernetes.io/blog/2016/08/create-couchbase-cluster-using-kubernetes/
> 发布日期：2016-08-15
> 原文作者：Arun Gupta（Couchbase）

---

## 核心要点

- Couchbase Server 是点对点（peer-to-peer）拓扑：所有节点地位平等、跑的是同一个镜像、没有 master/slave/config/name node 之分，因此天生适合用 Replica Controller 横向扩缩。
- 在 Kubernetes 上的做法是把集群创建拆成 master RC 与 worker RC 两个 RC：master RC 只有 1 个副本并发布为 `LoadBalancer` 类型的 Service，既作为集群创建的唯一起点，也让 Web Console 能从集群外访问。
- 角色完全由环境变量驱动：`TYPE` 决定加入的 Pod 是 master 还是 worker，`COUCHBASE_MASTER` 用 Kubernetes 的 Service 发现机制找到 master，`AUTO_REBALANCE` 控制是否在加入节点后立即重平衡。
- 加入 worker 时把 `AUTO_REBALANCE` 设为 `false` 是刻意设计：先批量加节点、再由人触发一次重平衡，比每加一个节点就重平衡一次高效得多。
- 扩容只需要一条 `kubectl scale rc couchbase-worker-rc --replicas=3`；但加完节点后数据并不会自动分布，必须在 Web Console 里按 Rebalance 才算完成。
- 这套配置已在 Kubernetes 1.3.3 + AWS + Couchbase 4.5 企业版上验证过，镜像与 YAML 都开源在 `couchbase-kubernetes` 仓库。

## 导读

这篇文章是一份很典型的「把有状态中间件搬上 Kubernetes」的实操记录，回答的是：在 StatefulSet 还不存在的年代（2016 年 8 月），怎么用当时仅有的 Replication Controller + Service 把 Couchbase 这种对等拓扑的数据库组起来。它的核心思路不是给每个节点分配角色，而是靠一个「引导节点」把集群创建这一步收敛成单点，其余节点只要拿环境变量去加入即可——这也是后来所有「bootstrap 节点 + 成员加入」模式的原型。读完你能照着 YAML 走完创建、验证、扩容、重平衡的完整路径，也能理解为什么在 Kubernetes 里做有状态集群，难点从来不是起容器，而是「谁先起、怎么找到彼此、数据什么时候搬」。

---

[Couchbase Server](http://www.couchbase.com/nosql-databases/couchbase-server) 是一个开源的分布式 NoSQL 文档型数据库。它对外提供带托管缓存的快速键值存储（亚毫秒级数据操作）、为快速查询专门构建的索引器，以及一个用于执行 SQL 查询的查询引擎。面向移动与物联网（IoT）环境，[Couchbase Lite](http://developer.couchbase.com/mobile) 直接原生运行在设备上，并负责与 Couchbase Server 同步。

Couchbase Server 4.5 [最近发布](http://blog.couchbase.com/2016/june/announcing-couchbase-server-4.5)，带来[许多新特性](http://developer.couchbase.com/documentation/server/4.5/introduction/whats-new.html)，其中包括[对 Docker 的生产级认证支持](http://www.couchbase.com/press-releases/couchbase-announces-support-for-docker-containers)。Couchbase 被多种 Docker 容器编排框架支持，例如 Kubernetes、Docker Swarm 和 Mesos，完整列表见[这个页面](http://couchbase.com/containers)。

这篇博文会说明如何用 Kubernetes 创建一个 Couchbase 集群。该配置在 Kubernetes 1.3.3、Amazon Web Services 与 Couchbase 4.5 企业版上做过测试。

和所有好事一样，这篇文章也站在巨人的肩膀上。文中使用的设计模式，来自我和 [@saturnism](https://twitter.com/saturnism) 一次[周五下午的随手试验](https://twitter.com/arungupta/status/703378246432231424)。可用的配置文件版本由 [@r\_schmiddy](http://twitter.com/r_schmiddy) [贡献](https://twitter.com/arungupta/status/759059647680552962)。

**Couchbase 集群**

一个 Couchbase Server 集群通常部署在商用服务器上。Couchbase Server 采用点对点拓扑：所有节点地位平等，按需互相通信。这里没有 master 节点、slave 节点、config 节点、name 节点、head 节点之类的概念，加载到每个节点上的软件完全相同。这使得节点可以在不考虑其「类型」的情况下被添加或移除。这种模型与云基础设施配合得尤其好。对 Kubernetes 而言，这意味着所有 Couchbase 节点可以共用完全相同的容器镜像。

一个典型的 Couchbase 集群创建过程是这样的：

- 启动 Couchbase：启动 n 个 Couchbase 服务器
- 创建集群：任选一个服务器，把其余服务器都加入它，形成集群
- 重平衡集群：重平衡，使数据分布到整个集群

为了用 Kubernetes 自动化这套流程，集群创建被拆成一个「master」Replication Controller（RC）和一个「worker」RC。

master RC 只有一个副本，并且同时发布为一个 Service。这为「开始创建集群」提供了一个单一的参考点。默认情况下 Service 只在集群内部可见。这个 Service 同时也以负载均衡器的方式暴露出去，从而让 [Couchbase Web Console](http://developer.couchbase.com/documentation/server/current/admin/ui-intro.html) 可以从集群外部访问。

worker RC 使用与 master RC 完全相同的镜像。这让集群保持同质，从而容易扩缩。

本文用到的配置文件在[这里](http://github.com/arun-gupta/couchbase-kubernetes/tree/master/cluster)。下面开始创建用于搭建 Couchbase 集群的 Kubernetes 资源。

**创建 Couchbase「master」Replication Controller**

Couchbase master RC 可以用下面的配置文件创建：

```yaml
apiVersion: v1
kind: ReplicationController
metadata:
  name: couchbase-master-rc
spec:
  replicas: 1
  selector:
    app: couchbase-master-pod
  template:
    metadata:
      labels:
        app: couchbase-master-pod
    spec:
      containers:
      - name: couchbase-master
        image: arungupta/couchbase:k8s
        env:
          - name: TYPE
            value: MASTER
        ports:
        - containerPort: 8091
---
apiVersion: v1
kind: Service
metadata:
  name: couchbase-master-service
  labels:
    app: couchbase-master-service
spec:
  ports:
    - port: 8091
  selector:
    app: couchbase-master-pod
  type: LoadBalancer
```

这份配置文件创建了一个 `couchbase-master-rc` Replication Controller。该 RC 有一个副本，Pod 由 `arungupta/couchbase:k8s` 镜像创建。这个镜像是用[这里](http://github.com/arun-gupta/couchbase-kubernetes/blob/master/cluster/Dockerfile)的 Dockerfile 构建的。该 Dockerfile 使用一个[配置脚本](https://github.com/arun-gupta/couchbase-kubernetes/blob/master/cluster/configure-node.sh)来配置基础 Couchbase Docker 镜像。首先，它用 [Couchbase REST API](http://developer.couchbase.com/documentation/server/current/rest-api/rest-endpoints-all.html) 设置内存配额、设置 index/data/query 三类服务、设置安全凭据，并加载一个示例数据 bucket。随后，它按情况调用相应的 [Couchbase CLI](http://developer.couchbase.com/documentation/server/current/cli/cbcli-intro.html) 命令，把该 Couchbase 节点加入集群，或者「加入节点并重平衡集群」。这一切取决于三个环境变量：

- `TYPE`：定义加入的 Pod 是 worker 还是 master
- `AUTO_REBALANCE`：定义集群是否需要重平衡
- `COUCHBASE_MASTER`：master service 的名字

在这第一个配置文件里，`TYPE` 被设为 `MASTER`，因此不会对 Couchbase 镜像做额外的配置。

下面创建并验证这些对象。

创建 Couchbase master RC：

```bash
kubectl create -f cluster-master.yml
replicationcontroller "couchbase-master-rc" created
service "couchbase-master-service" created
```

列出所有 Service：

```bash
kubectl get svc
NAME                       CLUSTER-IP    EXTERNAL-IP   PORT(S)    AGE
couchbase-master-service   10.0.57.201                 8091/TCP   30s
kubernetes                 10.0.0.1      <none>        443/TCP    5h
```

输出显示 `couchbase-master-service` 已创建。

查看所有 Pod：

```bash
kubectl get po
NAME                        READY     STATUS    RESTARTS   AGE
couchbase-master-rc-97mu5   1/1       Running   0          1m
```

一个 Pod 已经用配置文件里指定的 Docker 镜像创建出来了。

检查 RC：

```bash
kubectl get rc
NAME                  DESIRED   CURRENT   AGE
couchbase-master-rc   1         1         1m
```

可以看到 RC 期望的 Pod 数与当前 Pod 数一致。

查看 Service 详情：

```bash
kubectl describe svc couchbase-master-service
Name:			couchbase-master-service
Namespace:		default
Labels:			app=couchbase-master-service
Selector:		app=couchbase-master-pod
Type:			LoadBalancer
IP:			10.0.57.201
LoadBalancer Ingress:	a94f1f286590c11e68e100283628cd6c-1110696566.us-west-2.elb.amazonaws.com
Port:			<unset>	8091/TCP
NodePort:		<unset>	30019/TCP
Endpoints:		10.244.2.3:8091
Session Affinity:	None
Events:
  FirstSeen	LastSeen	Count	From			SubobjectPath	Type		Reason			Message
  ---------	--------	-----	----			-------------	--------	------			-------
  2m		2m		1	{service-controller }			Normal		CreatingLoadBalancer	Creating load balancer
  2m		2m		1	{service-controller }			Normal		CreatedLoadBalancer	Created load balancer
```

在这些细节里，`LoadBalancer Ingress` 后面的地址对我们有意义。这个地址用来访问 Couchbase Web Console。

等大约 3 分钟，让负载均衡器准备好接收请求。Couchbase Web Console 可通过 `<ip>:8091` 访问，界面大致如下。

配置文件里用的镜像已经配置了管理员用户名 `Administrator` 和密码 `password`。输入这组凭据就能看到控制台。

点击 Server Nodes 可以看到集群里有多少个 Couchbase 节点。如预期，它只显示一个节点。

点击 Data Buckets 可以看到镜像内置创建的一个示例 bucket。

可以看到 `travel-sample` bucket 已经创建，里面有 31591 个 JSON 文档。

**创建 Couchbase「worker」Replication Controller**  
现在来创建 worker replication controller。它可以用下面的配置文件创建：

```yaml
apiVersion: v1
kind: ReplicationController
metadata:
  name: couchbase-worker-rc
spec:
  replicas: 1
  selector:
    app: couchbase-worker-pod
  template:
    metadata:
      labels:
        app: couchbase-worker-pod
    spec:
      containers:
      - name: couchbase-worker
        image: arungupta/couchbase:k8s
        env:
          - name: TYPE
            value: "WORKER"
          - name: COUCHBASE_MASTER
            value: "couchbase-master-service"
          - name: AUTO_REBALANCE
            value: "false"
        ports:
        - containerPort: 8091
```

这个 RC 同样使用 `arungupta/couchbase:k8s` 镜像创建单个 Couchbase 副本。这里的关键差异是：

- `TYPE` 环境变量被设为 `WORKER`，表示这个 Couchbase 节点要以 worker 身份加入集群。
- `COUCHBASE_MASTER` 环境变量传入 `couchbase-master-service`。这用的是 Kubernetes 内置的服务发现机制，让 worker 与 master 的 Pod 得以通信。

> 💡 **译注**：为什么 worker 只要写一个 Service 名字就能找到 master？因为 Kubernetes 为每个 Service 在集群 DNS 里注册了一条 A 记录，并在每个 Pod 的 `/etc/resolv.conf` 里把 `search` 域指向 `<namespace>.svc.cluster.local`，所以 `couchbase-master-service` 这个短名会被自动补全成 `couchbase-master-service.default.svc.cluster.local`，解析到该 Service 的 ClusterIP。这也解释了为什么 master RC 的标签必须与 Service 的 `selector` 一致（都是 `app: couchbase-master-pod`）——Service 本身不认 Pod 名字，它只按标签挑后端；一旦标签写错，worker 能解析到 IP 却连不上任何进程，故障现象就会从「找不到 master」变成「连接超时」，难查得多。
- `AUTO_REBALANCE` 环境变量被设为 `false`。这确保该节点只是被加入集群，集群本身并不重平衡。重平衡是把数据重新分布到多个节点所必需的。推荐的做法是：先加入多个节点，然后用 Web Console 手工重平衡集群。

下面创建一个 worker：

```bash
kubectl create -f cluster-worker.yml
replicationcontroller "couchbase-worker-rc" created
```

检查 RC：

```bash
kubectl get rc
NAME                  DESIRED   CURRENT   AGE
couchbase-master-rc   1         1         6m
couchbase-worker-rc   1         1         22s
```

新的 `couchbase-worker-rc` 已创建，期望实例数与当前实例数一致。

查看所有 Pod：

```bash
kubectl get po
NAME                        READY     STATUS    RESTARTS   AGE
couchbase-master-rc-97mu5   1/1       Running   0          6m
couchbase-worker-rc-4ik02   1/1       Running   0          46s
```

现在多了一个 Pod。每个 Pod 的名字都以其对应 RC 的名字为前缀，例如 worker Pod 的前缀是 `couchbase-worker-rc`。

Couchbase Web Console 会更新，显示已加入一个新的 Couchbase 节点。Pending Rebalance 标签上带数字 1 的红色圆圈就是明证。

点击该标签会显示需要重平衡的节点 IP 地址。

下图是这套「master 引导 + worker 加入」的完整流程：

{{< figure src="/images/posts/kubernetes/102-create-couchbase-cluster-using-kubernetes/01-flow.svg" caption="master RC 先以 TYPE=MASTER 起一个节点并把 8091 暴露成 LoadBalancer，worker 再用 COUCHBASE_MASTER 指向那个 Service 加入；AUTO_REBALANCE=false 使「加入」与「搬数据」两步解耦，可以先把节点加齐再统一重平衡。" >}}

**扩缩 Couchbase 集群**

现在通过调整 worker RC 的副本数来扩缩 Couchbase 集群：

```bash
kubectl scale rc couchbase-worker-rc --replicas=3
replicationcontroller "couchbase-worker-rc" scaled
```

RC 的更新后状态显示已经创建了 3 个 worker Pod：

```bash
kubectl get rc
NAME                  DESIRED   CURRENT   AGE
couchbase-master-rc   1         1         8m
couchbase-worker-rc   3         3         2m
```

再列一次 Pod 可以确认：

```bash
kubectl get po
NAME                        READY     STATUS    RESTARTS   AGE
couchbase-master-rc-97mu5   1/1       Running   0          8m
couchbase-worker-rc-4ik02   1/1       Running   0          2m
couchbase-worker-rc-jfykx   1/1       Running   0          53s
couchbase-worker-rc-v8vdw   1/1       Running   0          53s
```

Couchbase Web Console 的 Pending Rebalance 标签显示现在有 3 个服务器加入了集群，需要重平衡。

重平衡 Couchbase 集群

最后，点击 Rebalance 按钮重平衡集群。会弹出一个窗口显示当前重平衡状态。

等所有节点重平衡完成，Couchbase 集群就可以对外提供服务了。

除了创建集群，Couchbase Server 还支持一系列[高可用与灾难恢复](http://developer.couchbase.com/documentation/server/current/ha-dr/ha-dr-intro.html)（HA/DR）策略。多数 HA/DR 策略依赖多管齐下的方式：最大化可用性、增加数据中心内部与跨数据中心的冗余、以及执行定期备份。

现在 Couchbase 集群已就绪，可以跑你的第一个[示例应用](http://developer.couchbase.com/documentation/server/current/travel-app/index.html)了。

更多信息见 Couchbase [开发者门户](http://developer.couchbase.com/server)与[论坛](https://forums.couchbase.com/)，或在 [Stack Overflow](http://stackoverflow.com/questions/tagged/couchbase) 上提问。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 对等拓扑的数据库在 Kubernetes 上不需要「每节点一个角色」，只需要一个能收敛成单点的引导者：master RC 的唯一职责是让集群有个起点，并把它发布成 Service 供其余节点发现。
- 把「加入节点」和「重平衡」拆成两个动作（`AUTO_REBALANCE=false`）是这套方案里最实用的设计：扩容时先加齐机器，最后统一搬一次数据，比逐台加入逐台搬数据省得多。
- 同镜像、同配置、只靠环境变量区分角色，是让扩缩变得简单的关键；反过来说，一旦 master 与 worker 的镜像分叉，扩容就会退化成「装环境」而不是「加副本」。
- 2016 年的这套做法有明显时代痕迹：用的是 Replication Controller 而不是 StatefulSet，节点身份靠服务名而非稳定的 Pod 名，所以它没有解决「每个节点各自的持久卷」问题——这一点在 StatefulSet 出现后才算真正补上。
- 容易踩的坑是忘记最后一步：`kubectl scale` 之后 Pod 确实起来了，但数据尚未重新分布，此时读到的数据分布是不均衡的，必须显式 Rebalance 才算完成扩容。
