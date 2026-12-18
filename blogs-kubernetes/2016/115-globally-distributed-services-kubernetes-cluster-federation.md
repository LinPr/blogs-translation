# 用 Kubernetes 集群联邦构建全球分布式服务

> 原文标题：Building Globally Distributed Services using Kubernetes Cluster Federation
> 原文链接：https://kubernetes.io/blog/2016/10/globally-distributed-services-kubernetes-cluster-federation/
> 发布日期：2016-10-14
> 原文作者：Allan Naim（Google）、Quinton Hoole（Google）

---

## 核心要点

- Kubernetes 1.3 引入集群联邦（Cluster Federation）与跨集群服务发现；1.4 把联邦能力扩展到 Replica Set、Secret、Namespace 和 Ingress 四类对象，这些对象只需在联邦层创建一次，就由内置控制器自动落到各成员集群。
- Federated Replica Set 默认把副本**均匀分布**到所有成员集群，也可以用 `federation.kubernetes.io/replica-set-preferences` 注解按集群指定 `minReplicas`/`maxReplicas`/`weight`，实现不均衡分布。
- Federated Ingress（1.4 alpha）对外只暴露**一个全局静态 IP**，由全局 L7（HTTP(S)）负载均衡器把请求送到「最近且有余量」的集群，Pod、集群、可用区乃至整个区域故障时自动改道。
- 在示例里，3 大洲 × 每区 3 集群 = 9 个集群共享同一个 ingress 地址 `130.211.40.xxx`；从亚洲发起 `curl` 返回 `asia-east1-b`，从美国发起返回 `us-central1-b`。
- 1.4 的 Federated Ingress **只在 Google Cloud Platform 上受支持**，跨云（GCP/AWS/OpenStack）的混合 Ingress 部署要等后续版本。
- Federated Event 只保存在联邦控制面，不会下发到成员集群；ConfigMap 当时尚未被联邦支持，仍需逐集群手工创建。

## 导读

这篇文章回答的是：当服务要跨可用区、跨区域、跨云厂商部署时，如何避免在每一个集群里重复创建同一套 Kubernetes 对象。作者先从 1.3 的跨集群服务发现讲起，再说明 1.4 把 Replica Set、Secret、Namespace、Ingress 纳入联邦后带来的操作方式变化——「联邦层创建一次，控制器负责同步」。随后用一个可复现的 9 集群示例（每大洲 3 个 GCP zone）走完整条链路：创建联邦 Service、创建联邦 Ingress、逐集群灌 ConfigMap、创建联邦 Replica Set，最后从亚洲和美国的机器上 `curl` 同一个全局 VIP 验证就近路由。读完你能拿到一套可照着做的部署顺序，也能清楚知道 1.4 这套能力的边界在哪里（仅 GCP、ConfigMap 未覆盖、Event 不出控制面）。

---

在 Kubernetes 1.3 中，我们发布了 Kubernetes 集群联邦（Kubernetes Cluster Federation），并引入了跨集群服务发现（Cross Cluster Service Discovery）的概念，使开发者能够把一个服务分片部署到横跨不同 zone、region 或云厂商的集群联邦之上。正如[上一篇](https://kubernetes.io/blog/2016/07/cross-cluster-services)博客文章所详述的，这让开发者可以在不牺牲服务质量的前提下，为应用获得更高的可用性。

在最新的 [Kubernetes 1.4](https://kubernetes.io/blog/2016/09/kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere/) 版本中，我们扩展了集群联邦，使其支持 Replica Set、Secret、Namespace 和 Ingress 对象。这意味着你不再需要在每个联邦集群里单独部署和管理这些对象。只需在联邦中创建一次，其内置控制器就会自动为你处理。

[**Federated Replica Set**](https://kubernetes.io/docs/user-guide/federation/replicasets/) 复用与非联邦 Kubernetes Replica Set 相同的配置，并自动把 Pod 分发到一个或多个联邦集群上。默认情况下副本会在所有集群间均匀分布；对于不期望这种行为的场景，我们引入了 Replica Set preferences，允许副本只分布到部分集群，或按不等的比例分布（[定义注解](https://github.com/kubernetes/kubernetes/blob/master/federation/apis/federation/types.go#L114)）。

从 Google Cloud Platform（GCP）开始，我们引入了 [**Federated Ingress**](https://kubernetes.io/docs/user-guide/federation/federated-ingress/)，作为 Kubernetes 1.4 的一个 alpha 特性：它让外部客户端只需指向一个 IP 地址，请求就会被送到联邦中任意 region、任意 zone 里最近且仍有可用容量的集群。

[**Federated Secret**](https://kubernetes.io/docs/user-guide/federation/secrets/) 自动在整个联邦的所有集群中创建和管理 secret，自动保证这些内容全局一致且保持最新——即使原始更新被应用时某些集群处于离线状态。

[**Federated Namespace**](https://kubernetes.io/docs/user-guide/federation/namespaces/) 与传统 [Kubernetes Namespace](https://kubernetes.io/docs/user-guide/namespaces/) 类似，提供相同的功能。在联邦控制面中创建它们，可确保它们在联邦的所有集群之间同步。

[**Federated Event**](https://kubernetes.io/docs/user-guide/federation/events/) 与传统 Kubernetes Event 类似，提供相同的功能。联邦 Event 只存储在联邦控制面中，不会传递到底层的 Kubernetes 集群。

下面我们来走一遍这套东西是怎么工作的。我们将按 region 各建 3 个集群，覆盖 3 个大洲（欧洲、北美和亚洲）。

![联邦集群分布示意图](https://2.bp.blogspot.com/-Gj83DdcKqTI/WAE8pwAEZYI/AAAAAAAAAwI/9dbyBFipvDIGkPQWRB1dRxNwkrvzlcYMwCLcB/s1600/k8s%2Bfed%2Bmap.png)

紧接着的一步是把这些集群联邦起来。Kelsey Hightower 写了一份[教程](https://github.com/kelseyhightower/kubernetes-cluster-federation)，用于搭建 Kubernetes 集群联邦。按教程配置一个联邦，在其中 3 个 GCP region（`us-central1`、`europe-west1`、`asia-east1`）各含 3 个 zone 的集群。就本篇博客而言，我们会把联邦控制面（Federation Control Plane）建在 `us-central1-b` 这个 zone。注意，也支持更高可用、多集群的控制面部署，但为了简单起见这里不使用。

本文余下部分假定你已经有一个在运行的 Kubernetes 集群联邦。

我们先确认一下，3 个 region 里共有 9 个集群在运行。

```
$ kubectl --context=federation-cluster get clusters

NAME              STATUS    AGE  
gce-asia-east1-a     Ready     17m  
gce-asia-east1-b     Ready     15m  
gce-asia-east1-c     Ready     10m  
gce-europe-west1-b   Ready     7m  
gce-europe-west1-c   Ready     7m  
gce-europe-west1-d   Ready     4m  
gce-us-central1-a    Ready     1m  
gce-us-central1-b    Ready     53s  
gce-us-central1-c    Ready     39s
```

| 你可以在[这里](https://github.com/allannaim/federated-ingress-sample)下载本文用到的源码。源码包含以下文件： |  |
| --- | --- |
| configmaps/zonefetch.yaml | 从实例元数据服务器获取 zone，并拼接进 volume 挂载路径 |
| replicasets/nginx-rs.yaml | 部署一个由 nginx 与 busybox 容器组成的 Pod |
| ingress/ingress.yaml | 创建一个带全局 VIP 的负载均衡器，把请求分发到最近的 nginx 后端 |
| services/nginx.yaml | 把 nginx 后端暴露为外部服务 |

在我们的示例中，将使用联邦控制面来部署 service 和 ingress 对象。[ConfigMap](https://kubernetes.io/docs/user-guide/configmap/) 对象目前尚未被联邦支持，所以我们会手动在每个底层联邦集群中部署它。我们的集群部署结构如下：

我们将部署一个分片到 9 个集群上的 Service。后端部署由一个含 2 个容器的 Pod 组成：

- busybox 容器：获取 zone，并输出一个内嵌该 zone 的 HTML 到 Pod 的 volume 挂载路径
- nginx 容器：从该 Pod 的 volume 挂载路径读取，对外提供一个包含自己所处 zone 的 HTML 页面

首先在 `federation-cluster` context 中创建一个联邦 service 对象。

```
$ kubectl --context=federation-cluster create -f services/nginx.yaml
```

service 传播到 9 个集群需要几分钟。

```
$ kubectl --context=federation-cluster describe services nginx

Name:                   nginx  
Namespace:              default  
Labels:                 app=nginx  
Selector:               app=nginx  
Type:                   LoadBalancer  
IP:  
LoadBalancer Ingress:   108.59.xx.xxx, 104.199.xxx.xxx, ...  
Port:                   http    80/TCP

NodePort:               http    30061/TCP  
Endpoints:              <none>  
Session Affinity:       None
```

现在创建 Federated Ingress。Federated Ingress 的创建方式与传统 [Kubernetes Ingress](https://kubernetes.io/docs/user-guide/ingress/) 大体相同：发起一次 API 调用，指定你期望的逻辑 ingress 入口属性。对 Federated Ingress 而言，这次 API 调用打到的是联邦 API 端点，而不是某个 Kubernetes 集群的 API 端点。Federated Ingress 的 API 与传统 Kubernetes Service 的 API 100% 兼容。

```
$ cat ingress/ingress.yaml   

apiVersion: extensions/v1beta1  
kind: Ingress  
metadata:  
  name: nginx  
spec:  
  backend:  
    serviceName: nginx  
    servicePort: 80
```

```
$ kubectl --context=federation-cluster create -f ingress/ingress.yaml   
ingress "nginx" created
```

创建之后，Federated Ingress 控制器会自动：

1. 在你联邦下的每个集群里创建对应的 Kubernetes Ingress 对象
2. 确保这些集群内的 ingress 对象共享同一个逻辑上的全局 L7（即 HTTP(S)）负载均衡器和 IP 地址
3. 在每个集群中监控该 ingress 背后的服务「分片」（即你的 Pod）的健康与容量
4. 确保所有客户端连接在任何时刻都被路由到合适的健康后端服务端点，即使发生 Pod、集群、可用区或整个区域的故障

我们可以验证底层集群中的 ingress 对象是一致的。注意 9 个集群的 ingress IP 地址完全相同。

```
$ for c in $(kubectl config view -o jsonpath='{.contexts[*].name}'); do kubectl --context=$c get ingress; done  

NAME      HOSTS     ADDRESS   PORTS     AGE  
nginx     \*                   80        1h  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        40m  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        1h  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        26m  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        1h  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        25m  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        38m  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        3m  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        57m  
NAME      HOSTS     ADDRESS          PORTS     AGE  
nginx     \*         130.211.40.xxx   80        56m
```

注意，在 Google Cloud Platform 的情况下，这个逻辑 L7 负载均衡器并不是单台物理设备（那会同时成为单点故障和全球网络路由的瓶颈），而是一个[真正的全局、高可用托管负载均衡服务](https://cloud.google.com/load-balancing/)，通过一个固定的静态 IP 在全球可达。

下图是这个联邦的请求路径：

![客户端只认一个全局静态 VIP，全局 L7 负载均衡器按网络距离和集群剩余容量，把请求改道到对应 region 里的健康分片。](/images/posts/kubernetes/115-globally-distributed-services-kubernetes-cluster-federation/01-fanout.svg)

联邦集群内部的客户端（即 Pod）会被自动路由到自己所在集群中承载该 Ingress 的联邦 Service 的本地分片——前提是该分片存在且健康；如果不存在，则路由到其他集群中最近的健康分片。注意这会产生一次到 HTTP(S) 负载均衡器的网络往返，该负载均衡器位于你本地 Kubernetes 集群之外，但在同一个 GCP region 之内。

下一步是调度服务后端。我们先在联邦的每个集群里创建 ConfigMap。

做法是把 ConfigMap 提交给联邦中的每个集群。

```
$ for c in $(kubectl config view -o jsonpath='{.contexts[\*].name}'); do kubectl --context=$c create -f configmaps/zonefetch.yaml; done
```

先快速看一眼我们的 Replica Set：

```
$ cat replicasets/nginx-rs.yaml

apiVersion: extensions/v1beta1  
kind: ReplicaSet  
metadata:  
  name: nginx  
  labels:  
    app: nginx  
    type: demo  
spec:  
  replicas: 9  
  template:  
    metadata:  
      labels:  
        app: nginx  
    spec:  
      containers:  
      - image: nginx  
        name: frontend  
        ports:  
          - containerPort: 80  
        volumeMounts:  
        - name: html-dir  
          mountPath: /usr/share/nginx/html  
      - image: busybox  
        name: zone-fetcher  
        command:  
          - "/bin/sh"  
          - "-c"  
          - "/zonefetch/zonefetch.sh"  
        volumeMounts:  
        - name: zone-fetch  
          mountPath: /zonefetch  
        - name: html-dir  
          mountPath: /usr/share/nginx/html  
      volumes:  
        - name: zone-fetch  
          configMap:  
            defaultMode: 0777  
            name: zone-fetch  
        - name: html-dir  
          emptyDir:  
            medium: ""
```

这个 Replica Set 含 9 个副本，在集群联邦内的 9 个集群间均匀分布。也可以用注解来控制 Pod 被调度到哪些集群，办法是在 Replica Set 的 spec 上加注解，如下所示：

```
apiVersion: extensions/v1beta1  
kind: ReplicaSet  
metadata:  
  name: nginx-us  
  annotations:  
    federation.kubernetes.io/replica-set-preferences: ```  
        {  
            "rebalance": true,  
            "clusters": {  
                "gce-us-central1-a": {  
                    "minReplicas": 2,  
                    "maxReplicas": 4,  
                    "weight": 1  
                },  
                "gce-us-central10b": {  
                    "minReplicas": 2,  
                    "maxReplicas": 4,  
                    "weight": 1  
                }  
            }  
        }
```

> 💡 **译注**：为什么分布策略要写成注解，而不是让联邦控制器自己算？因为联邦控制面只持有各成员集群的「注册信息」，并不知道每个集群的真实剩余容量与网络时延（那是 1.4 时代 Ingress 负载均衡器才掌握的信息），所以副本权重必须由人来显式声明。注解里的 `minReplicas`／`maxReplicas` 是硬边界，`weight` 只在 `rebalance` 为 `true` 时参与「剩余副本怎么分」的计算。另外注意上面这段示例把 `gce-us-central1-b` 写成了 `gce-us-central10b`：这类按集群名书写的偏好配置不会报配置错误，只会让那条规则匹配不到任何集群、静默失效——实际使用时要拿 `kubectl get clusters` 的输出逐字核对集群名。

就本 demo 而言，我们保持简单，把 Pod 均匀铺在整个集群联邦上。

创建联邦 Replica Set：

```
$ kubectl --context=federation-cluster create -f replicasets/nginx-rs.yaml
```

验证每个集群里都创建了 Replica Set 和 Pod：

```
$ for c in $(kubectl config view -o jsonpath='{.contexts[\*].name}'); do kubectl --context=$c get rs; done  

NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         42s  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         14m  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         45s  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         46s  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         47s  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         48s  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         49s  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         49s  
NAME      DESIRED   CURRENT   READY     AGE  
nginx     1         1         1         49s

$ for c in $(kubectl config view -o jsonpath='{.contexts[\*].name}'); do kubectl --context=$c get po; done  

NAME          READY     STATUS    RESTARTS   AGE  
nginx-ph8zx   2/2       Running   0          25s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-sbi5b   2/2       Running   0          27s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-pf2dr   2/2       Running   0          28s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-imymt   2/2       Running   0          30s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-9cd5m   2/2       Running   0          31s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-vxlx4   2/2       Running   0          33s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-itagl   2/2       Running   0          33s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-u7uyn   2/2       Running   0          33s  
NAME          READY     STATUS    RESTARTS   AGE  
nginx-i0jh6   2/2       Running   0          34s
```

下图示意了 nginx service 与相关 ingress 的部署形态。概括来说，我们有一个全局 VIP（`130.211.23.176`），通过全局 L7 负载均衡器暴露，由它把请求转发到最近且有余量的集群。

![联邦 Ingress 与全局负载均衡示意图](https://1.bp.blogspot.com/-vDz5dEG_-yI/WAE81YPVlYI/AAAAAAAAAwM/jvt46qwIViQbsbftCqFenUocGfssuLbjwCLcB/s1600/Copy%2Bof%2BFederation%2BBlog%2BDrawing%2B%25281%2529.png)

为了验证，我们会起 2 台 Google Compute Engine（GCE）实例，一台在 `us-west1-b`，另一台在 `asia-east1-a`。所有客户端请求都会沿最短网络路径，被自动路由到离请求发起地最近的集群中的健康 Pod。例如，来自亚洲的 HTTP(S) 请求会被直接路由到亚洲最近且有可用容量的集群。如果亚洲没有这样的集群，请求会被路由到次近的集群（在这个例子中是美国）。无论请求来自 GCE 实例还是互联网上任何其他地方，这一行为都成立。为了简单起见，demo 里我们只用 GCE 实例。

我们可以通过 Cloud Console 或执行 gcloud 的 SSH 命令直接登录到这些 VM。

```
$ gcloud compute ssh test-instance-asia --zone asia-east1-a

-----

user@test-instance-asia:~$ curl 130.211.40.186  
<!DOCTYPE html>  
<html>  
<head>  
<title>Welcome to the global site!</title>  
</head>  
<body>  
<h1>Welcome to the global site! You are being served from asia-east1-b</h1>  
<p>Congratulations!</p>

user@test-instance-asia:~$ exit

----

$ gcloud compute ssh test-instance-us --zone us-west1-b

----

user@test-instance-us:~$ curl 130.211.40.186  
<!DOCTYPE html>  
<html>  
<head>  
<title>Welcome to the global site!</title>  
</head>  
<body>  
<h1>Welcome to the global site! You are being served from us-central1-b</h1>  
<p>Congratulations!</p>

----
```

Kubernetes 集群联邦可以包含运行在不同云厂商（如 GCP、AWS）上以及本地环境（如 OpenStack）中的集群。不过在 Kubernetes 1.4 中，Federated Ingress 只在 Google Cloud Platform 集群上受支持。在后续版本中，我们计划支持混合云的、基于 Ingress 的部署。

总结一下：我们借助 Kubernetes 1.4 的 Federated Ingress alpha 特性，走了一遍在全局负载均衡器后面部署 multi-homed 服务的流程。外部客户端指向单个 IP 地址，就会被送到联邦中任意 region、任意 zone 里最近且可用容量的集群，从而在不牺牲延迟与运维便利性的前提下获得更高可用性。

我们非常希望听到关于 Kubernetes 跨集群服务的反馈。加入社区的方式：

- 在 [GitHub](https://github.com/kubernetes/kubernetes/tree/master/federation) 上提交 issue 或功能请求
- 加入 [Slack](https://kubernetes.slack.com/messages/sig-federation) 上的 #federation 频道
- 参与 [Cluster Federation SIG](https://groups.google.com/forum/#!forum/kubernetes-sig-federation)
- [下载](http://get.k8s.io/) Kubernetes
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- 联邦的核心价值是**消掉重复操作**：Replica Set、Secret、Namespace、Ingress 在联邦层声明一次，控制器负责把它们落到每个成员集群并保持同步，而不是让人对着 9 个 context 循环 `create`。
- Federated Ingress 的「就近路由」是把可用性做进网络路径：客户端只认一个静态 VIP，Pod／集群／可用区／region 任意层级出问题都由负载均衡层改道，应用侧无需感知。
- 分布策略是显式可配的：默认均匀分布适合无状态、对延迟不敏感的副本；一旦某个 region 需要更多副本，就得用 `replica-set-preferences` 注解，且集群名必须与 `get clusters` 的输出逐字一致。
- 边界必须提前确认：1.4 的 Federated Ingress 只支持 GCP 集群；ConfigMap 不在联邦覆盖范围（示例里就是逐集群手工创建）；Federated Event 只留在控制面，不会出现在成员集群。
- 联邦控制面本身也是单点：示例为了简单只放在 `us-central1-b`，生产环境应部署成多集群高可用控制面，否则控制面故障会让「自动改道」这件事失去调度者。
- Secret 的跨集群同步带「离线容忍」：更新时离线的集群在恢复后仍会被补齐，这一点对跨云、弱网的多集群场景尤其重要。
