# Kubernetes 日志实战指南

> 原文标题：A Practical Guide to Kubernetes Logging
> 原文链接：https://www.cncf.io/blog/2020/10/05/a-practical-guide-to-kubernetes-logging/
> 发布日期：2020-10-05
> 原文作者：Dotan Horovitz（Logz.io）

---

## 核心要点

- 应用日志只写 stdout / stderr 就够：kubelet 会把这两个流落到节点本地文件，`kubectl logs` 本质是向节点上的 kubelet 发请求取回这些文件。
- 默认情况下 Docker 容器日志落在宿主机的 `/var/log/containers`，但 Kubernetes API 不暴露 driver 配置，日志轮转得自己在节点上做（Docker log-opt、file shipper 或 cron）。
- Kubernetes 自身有四类可采集数据：容器应用日志、节点服务日志（kubelet/kube-proxy/容器引擎/内核）、控制面组件日志、以及 events 与 audit log。
- v1.19 给 klog 加了结构化日志选项（`--logging-format=json`），但该特性仍是 alpha，系统日志格式会不一致，解析前必须考虑兼容。
- 集群级日志必须靠 DaemonSet 形式的采集器（Fluentd、Filebeat）汇聚到外部后端，且强烈建议补上 pod name、cluster id、region 等元数据。
- 生产环境要把日志存储与业务集群分开部署，否则集群本身出故障时，恰恰是最需要日志的时候拿不到日志。

## 导读

这篇是 Logz.io 出品的 Kubernetes 日志体系梳理，回答三个问题：日志从哪几层产生、每层落到什么地方、要用什么工具把它们攒起来。它的价值在于把「`kubectl logs` 能用」和「有一套可用于生产的日志管道」之间的差距讲清楚了——中间隔着节点日志轮转、控制面与审计日志、元数据补齐、以及与业务集群的故障隔离。文中给出的事件输出、审计日志 JSON、Pod manifest 和常用 `kubectl` 命令都可以直接照抄。

---

Kubernetes 已经成为容器编排事实上的行业标准。它提供了必要的抽象，用声明式配置、简单的部署机制，加上扩缩容与自愈能力，来高效管理大规模容器化应用。

和任何系统一样，日志帮助工程师对容器、以及对运行容器的 Kubernetes 集群建立可观测性；在很多收录了 [Kubernetes 故障](https://github.com/hjacobs/kubernetes-failure-stories)的事故里，日志的关键作用都很明显。然而 Kubernetes 也带来了一批独特的日志挑战。

Kubernetes 是一个高度分布式、动态的环境。在生产环境里，你很可能跑着几十台机器、几百个容器，而它们随时可能被终止、重启或重新调度。系统这种短暂、动态的特性本身就是个挑战。

Kubernetes 集群还由多个需要监控的层组成，每层产生的日志类型都不一样。

担心了？不必。所幸关于如何获得 Kubernetes 的可观测性，已有大量材料；也有各种日志工具能与 Kubernetes 原生集成，把这件事变简单。本文会检视其中一部分工具，并梳理 Kubernetes 的日志架构。

### 一个简单例子：用 Kubelet 采集容器化应用的日志

#### 写入 stdout 与 stderr 标准输出流

能从 Kubernetes 集群采集到的第一层日志，是你的容器化应用产生的日志。最佳实践是把应用日志写到标准输出（*stdout*）和标准错误（*stderr*）流。你不必担心这些日志丢失，因为 Kubernetes 的节点代理 *kubelet* 会收集这两个流并在背后写入本地文件，于是你可以通过 Kubernetes 访问它们。

来看一个 Pod manifest 的例子，它会运行一个向 stdout 写日志的容器：

```
apiVersion: v1
kind: Pod
metadata:
  name: example
spec:
  containers:
  - name: example
    image: busybox
    args: [/bin/sh, -c, 'while true; do echo $(date); sleep 1; done']
```

应用这个 manifest：

```
kubectl apply -f example.yaml
```

查看这个容器的日志：

```
kubectl logs example
```

该命令会调用节点上的 *kubelet* 服务来取回日志。可以看到，日志是被 Kubernetes 收集并呈现的。这件事对集群中每个 Pod 的每个容器都会发生。用 *kubectl* 取日志，省去了登录集群各节点机器这一步。

kubectl 一次只能显示单个 Pod 的日志。如果你需要把许多 Pod 汇聚成一条流，就得用 [kubetail](https://github.com/johanhaleby/kubetail) 命令，或者后文会讨论的更高层日志聚合与管理工具。

#### 用 sidecar 采集日志

如果你的应用不向 stdout 和 stderr 输出，那么可以和应用一起部署一个 sidecar 容器，由它读取应用日志，再分别转写到 stdout 和 stderr。

这种 sidecar 模式还允许做一些日志加工，比如把节点上的多条日志流合并成一条，或者把一条应用日志流拆成多条逻辑流（每条由一个专门的 sidecar 实例处理）。

要持久化容器日志，常见做法是先把日志写入文件，再用 sidecar 容器处理：

```
apiVersion: v1
kind: Pod
metadata:
name: example
spec:
containers:
- name: example
image: busybox
args:
- /bin/sh
- -c
- >
while true;
do
echo "$(date)\n" >> /var/log/example.log;
sleep 1;
done
volumeMounts:
- name: varlog
mountPath: /var/log
- name: sidecar
image: busybox
args: [/bin/sh, -c, 'tail -f /var/log/example.log']
volumeMounts:
- name: varlog
mountPath: /var/log
volumes:
- name: varlog
emptyDir: {}
```

如上面的 Pod 配置所示，sidecar 容器会与应用容器跑在同一个 Pod 里，挂载同一个卷，并独立处理这些日志。

## Kubernetes 日志架构

如前所述，给 Kubernetes 做日志的一个主要挑战，是搞清楚它到底产生哪些日志、以及该怎么用。下面我会分别看节点日志与集群日志。

下图是这四类日志来源的分布，它们落在节点文件系统的不同位置，采集方式也因此不同：

{{< figure src="/images/posts/cncf/089-a-practical-guide-to-kubernetes-logging/01-layers.svg" caption="最上面一层是业务应用，只要规范地写 stdout/stderr 就能被 kubelet 接管；往下两层是 Kubernetes 自身的组件，systemd 托管的那部分进 journald、容器化的那部分进 /var/log；最下面是 events 与 audit log 这两类结构性数据，它们不走文本日志通道。" >}}

### Kubernetes 节点日志

当 Kubernetes 上的容器把日志写到 stdout 或 stderr 流，运行在该节点上的 *kubelet* 服务会接收它们，并根据 Kubernetes 中配置的日志驱动，交给容器引擎处理。

多数情况下，Docker 容器日志最终会落在宿主机的 `/var/log/containers` 目录。Docker 支持多种日志驱动，但遗憾的是 Kubernetes API 不支持配置驱动。

一旦容器终止或重启，*kubelet* 会把这些日志留在节点上。为防止这些文件吃光宿主机存储，应该在节点上设置日志轮转机制。

Kubernetes 没有内置日志轮转，但这项功能在很多工具里都有，比如 Docker 的 log-opt，或者标准 file shipper，甚至一个简单的自定义 cron 任务。当容器被从节点上驱逐时，它对应的日志文件也会一起消失。

取决于宿主机上运行的操作系统和额外服务，你可能还需要看别的日志。例如在 Linux 上，journald 的日志可以用 `journalctl` 命令取回：

```
$ journalctl -u docker

-- Logs begin at Wed 2019-05-29 10:59:24 CEST, end at Mon 2019-07-15 10:55:17 CEST. --

jul 29 10:59:35 thinkpad systemd[1]: Starting Docker Application Container Engine...

jul 29 10:59:35 thinkpad dockerd[2172]: time="2019-05-29T10:59:35.285765854+02:00" level=info msg="libcontainerd: started new docker-containerd process" p

jul 29 10:59:35 thinkpad dockerd[2172]: time="2019-05-29T10:59:35.286021587+02:00" level=info msg="parsed scheme: \"unix\"" module=grpc
```

如上例所示，Docker 容器运行时会把自己的日志写入 *journald*。节点层其他重要的 Kubernetes 系统进程还有：*kubelet*，它同样写 *journald*；以及 *kube-proxy*，即运行在每个节点上的网络代理，它写 `/var/log` 目录。

某些场景下还可能需要记录内核事件。比如你可以用 Unix 的 `dmesg` 命令打印内核消息缓冲区，以调试设备驱动问题：

```
$ dmesg

[ 0.000000] microcode: microcode updated early to revision 0xb4, date = 2019-04-01

[ 0.000000] Linux version 4.15.0-54-generic (buildd@lgw01-amd64-014) (gcc version 7.4.0 (Ubuntu 7.4.0-1ubuntu1~18.04.1)) #58-Ubuntu SMP Mon Jun 24 10:55:24 UTC 2019 (Ubuntu 4.15.0-54.58-generic 4.15.18)

[ 0.000000] Command line: BOOT_IMAGE=/boot/vmlinuz-4.15.0-54-generic root=UUID=6e228d30-6415-4b41-b992-172d6899693e ro quiet splash vt.handoff=1

[ 0.000000] KERNEL supported cpus:

[ 0.000000] Intel GenuineIntel

[ 0.000000] AMD AuthenticAMD

[ 0.000000] Centaur CentaurHauls

[ 0.000000] x86/fpu: Supporting XSAVE feature 0x001: 'x87 floating point registers'

[ 0.000000] x86/fpu: Supporting XSAVE feature 0x002: 'SSE registers'

[ 0.000000] x86/fpu: Supporting XSAVE feature 0x004: 'AVX registers'

[ 0.000000] x86/fpu: Supporting XSAVE feature 0x008: 'MPX bounds registers'

[ 0.000000] x86/fpu: Supporting XSAVE feature 0x010: 'MPX CSR'
```

### Kubernetes 系统组件日志

除了前面覆盖的 *kubelet* 与 *kube-proxy* 节点服务，在 Kubernetes 集群这一层还有可记录日志的控制面组件，以及另外一些可用数据类型（events、审计日志）。这些不同类型的数据合在一起，能让你看清 Kubernetes 作为一个系统运行得怎么样。

以下是 Kubernetes 控制面的主要系统组件：

- *kube-apiserver* —— 作为集群访问入口的 API server
- *kube-scheduler* —— 决定容器在哪运行的组件
- *etcd* —— 用作 Kubernetes 集群配置存储的键值存储

这些组件有的跑在容器里，有的跑在操作系统层面（多数情况下是 *systemd* 服务）。

*systemd* 服务写 *journald*，跑在容器里的组件把日志写到 `/var/log` 目录，除非容器引擎被配置成以别的方式输出日志。

Kubernetes 的系统组件使用它自己的日志库 —— *klog* —— 来生成日志消息。这些系统日志此前并不遵循统一结构，导致解析、查询和分析都很困难。不过 Kubernetes 近期的 [v1.19 版本](https://kubernetes.io/blog/2020/08/26/kubernetes-release-1.19-accentuate-the-paw-sitive/)给 *klog* 引入了一个新选项，支持以文本以及 JSON 格式做结构化日志。

**结构化日志（structured logging）** 在 *klog* 原生格式中提供了定义良好的结构，用一组键值对承载可变字段。使用 `--logging-format=json` 参数即可启用 JSON 输出。

需要强调的是，按 v1.19 的进度，结构化日志（文本与 JSON 两种选项）仍处于 alpha、且是逐步接入的，所以你可能遇到早期阶段的问题，例如仍有系统日志是非结构化的、日志格式发生变更、或者 klog 的部分参数尚不支持 JSON。特性状态与最新信息请查文档[此处](https://kubernetes.io/docs/concepts/cluster-administration/system-logs/)。

### Kubernetes events

Kubernetes events 可以表示任何 Kubernetes 资源的状态变化与错误，例如超出资源配额、Pod 处于 pending，也可以是任何提示性消息。

命令 `kubectl get events -n <namespace>` 返回特定 namespace 内的全部事件：

```
LAST SEEN   TYPE      REASON                  OBJECT                                  MESSAGE

4m22s       Normal    ExternalProvisioning    persistentvolumeclaim/mysql-pv-claim    waiting for a volume to be created, either by external provisioner "docker.io/hostpath" or manually created by system administrator

4m22s       Normal    Provisioning            persistentvolumeclaim/mysql-pv-claim    External provisioner is provisioning volume for claim "default/mysql-pv-claim"

4m22s       Normal    ProvisioningSucceeded   persistentvolumeclaim/mysql-pv-claim    Successfully provisioned volume pvc-b5419197-f122-4263-9c78-e9fb457db630

4m22s       Warning   FailedScheduling        pod/wordpress-57b89f8b5b-gt6bv          pod has unbound immediate PersistentVolumeClaims

4m20s       Normal    Scheduled               pod/wordpress-57b89f8b5b-gt6bv          Successfully assigned default/wordpress-57b89f8b5b-gt6bv to docker-desktop

4m18s       Normal    Pulled                  pod/wordpress-57b89f8b5b-gt6bv          Container image "wordpress:4.8-apache" already present on machine

4m18s       Normal    Created                 pod/wordpress-57b89f8b5b-gt6bv          Created container wordpress

4m18s       Normal    Started                 pod/wordpress-57b89f8b5b-gt6bv          Started container wordpress

4m22s       Normal    SuccessfulCreate        replicaset/wordpress-57b89f8b5b         Created pod: wordpress-57b89f8b5b-gt6bv
```

用 `kubectl describe pod <pod-name>` 可以获得大量关于该 Pod 的有用信息，其中包括列出最近事件的段落：

```
Events:

Type     Reason            Age                    From                     Message

----     ------            ----                   ----                     -------

Warning  FailedScheduling  9m44s                  default-scheduler        persistentvolumeclaim "mysql-pv-claim" not found

Warning  FailedScheduling  9m44s (x2 over 9m44s)  default-scheduler        pod has unbound immediate PersistentVolumeClaims

Normal   Scheduled         9m42s                  default-scheduler        Successfully assigned default/wordpress-mysql-694777bb76-tqn55 to docker-desktop

Normal   Pulled            9m40s                  kubelet, docker-desktop  Container image "mysql:5.6" already present on machine

Normal   Created           9m40s                  kubelet, docker-desktop  Created container mysql

Normal   Started           9m40s                  kubelet, docker-desktop  Started container mysql
```

> 💡 **译注**：events 与普通应用日志的关键差别在于生命周期——events 默认只保留 1 小时（由 kube-apiserver 的 `--event-ttl` 控制），而且它们存在于 etcd 而非节点文件系统。这意味着「事后回看」这件事在 events 上是不成立的：故障现场如果没人采集，就永久没了。所以生产环境通常会用 event-exporter 之类把 events 转成普通日志流送进中心后端。

### Kubernetes 审计日志

审计日志对合规很有用，因为它能帮你回答「发生了什么、谁做了什么、什么时候做的」。

Kubernetes 基于策略对 *kube-apiserver* 请求提供灵活的审计能力。这些审计记录帮你按时间顺序追踪所有活动。

下面是一条审计日志的例子：

```
{
  "kind":"Event",
  "apiVersion":"audit.k8s.io/v1beta1",
  "metadata":{ "creationTimestamp":"2019-08-22T12:00:00Z" },
  "level":"Metadata",
  "timestamp":"2019-08-22T12:00:00Z",
  "auditID":"23bc44ds-2452-242g-fsf2-4242fe3ggfes",
  "stage":"RequestReceived",
  "requestURI":"/api/v1/namespaces/default/persistentvolumeclaims",
  "verb":"list",
  "user": {
  "username":"user@example.org",
  "groups":[ "system:authenticated" ]
  },
  "sourceIPs":[ "172.12.56.1" ],
  "objectRef": {
  "resource":"persistentvolumeclaims",
  "namespace":"default",
  "apiVersion":"v1"
  },
  "requestReceivedTimestamp":"2019-08-22T12:00:00Z",
  "stageTimestamp":"2019-08-22T12:00:00Z"
}
```

想了解更多关于监控 Kubernetes 日志中的异常、以及威胁检测的内容，可以看[这篇文章](https://logz.io/blog/k8s-security-with-falco-and-cloud-siem/)。

## Kubernetes 日志工具

希望你现在对 Kubernetes 中不同的日志层次与日志类型有了更好的理解。本节检视的日志工具，在把这一切拼成一条 Kubernetes 日志管道中扮演着重要角色。

Kubernetes 自身不提供日志聚合。不过 Kubernetes 发行版本中包含了可选的日志代理，用于 Elasticsearch 以及 Stackdriver Logging（配合 Google Cloud Platform 使用），并以 Fluentd 作为节点代理。下面我逐个来看。

集群日志聚合的通用架构，是有一个本地代理（比如下文讨论的 Fluentd 或 Filebeat）负责收集数据，再发往中心日志管理。这个代理通常以 DaemonSet 形式按节点部署，采集该节点上所有日志；不过它也可以按 Pod 部署以获得更细粒度。代理还能在发送前对日志做过滤和加工，以改善日志的摄入与分析，或减少日志量。我强烈建议把节点上的元数据（本地日志代理能拿到）一并加上，例如 pod 名、cluster id 和 region，这对分析和排障帮助极大。

下图是这条链路的形状，注意元数据补齐发生在 agent 侧，而不是后端：

{{< figure src="/images/posts/cncf/089-a-practical-guide-to-kubernetes-logging/02-flow.svg" caption="DaemonSet 保证每个节点上都有且只有一个采集器实例，它读到的是本节点 /var/log 下的容器日志文件；元数据必须在离开节点前补上，因为后端只看得到日志内容，无法反查它来自哪个 Pod、哪个集群。" >}}

### Fluentd

Fluentd 是一个流行的开源日志聚合器，允许你从 Kubernetes 集群采集各类日志、加工处理，再投递到你所选的数据存储后端。

作为 Kubernetes 原生（Kubernetes-native）的工具，fluentd 能与 Kubernetes 部署无缝集成。最常见的部署方式是 daemonset，它保证每个节点上都有一个 fluentd Pod 在跑。与其他日志转发器和聚合器类似，fluentd 会给日志追加有用的元数据字段，例如 pod 名和 Kubernetes namespace，提供更多上下文。

### ELK Stack

ELK Stack（Elasticsearch、Logstash、Kibana）是另一种非常流行的、用于 Kubernetes 日志的开源工具，实际上它由四个组件构成：

- Elasticsearch —— 提供可扩展的 RESTful 搜索与分析引擎，用于存储 Kubernetes 日志
- Kibana —— 可视化层，给你一个界面来查询和可视化日志
- Logstash —— 日志聚合器，负责在日志送入 Elasticsearch 之前收集并处理它们
- Beats —— Filebeat 与 Metricbeat 是 ELK 原生的轻量数据投递器，用于把日志文件与指标送入 Elasticsearch

ELK 也可以[部署在 Kubernetes 上](https://kubernetes.io/docs/tasks/debug-application-cluster/logging-elasticsearch-kibana/)，无论本地还是云上。虽然 Beats 是 Elasticsearch 原生的投递器，但在 Kubernetes 安装中一个常见替代方案是用 Fluentd 把日志发给 Elasticsearch（有时称为 EFK stack）。

这些组件合起来为 Kubernetes 用户提供端到端的日志方案。功效虽好，但大规模部署和管理 ELK 本身就是个挑战。

Logz.io 为用户提供了使用这套 stack 做 Kubernetes 日志的全托管选项，内置集成与监控大盘。

### Google Stackdriver

最后一个但同样重要……Google Stackdriver。

Stackdriver 是另一种 Kubernetes 原生的日志工具，为用户提供集中式日志方案。如果你在用 GKE，可以用下面的命令轻松启用 Stackdriver：

```
gcloud container clusters create [CLUSTER_NAME] \
 --zone [ZONE]
 --project-id [PROJECT_ID]
 --enable-stackdriver-kubernetes \
 --cluster-version=latest
```

更多关于用 Stackdriver 记录 Kubernetes 日志的信息，请查阅 Logging Using Stackdriver。

## 结语

一旦集群跑起来、日志也到位了，你就可以确保工作负载和底层基础设施保持健康。日志还能帮你在新版本上线部署时，对可能出现的问题提前准备好，并在它们影响客户体验之前拦住它们。

Kubernetes 的 `kubectl` 和 `kubetail` 命令提供了有用的手工查日志方式，但在生产环境监控集群，需要的是集群范围的日志聚合与分析工具，例如 ELK stack。生产环境建议把日志与运行被监控应用的 Kubernetes 集群分开存放，这样即使（也正是）在集群宕机或出问题时，日志依然可用于排障。

为你的服务落地生产级日志、以及建立并调好告警，都需要时间。但一套有效的日志方案能让你把注意力放回关键的业务指标上，这反过来提升产品的可靠性、也提升公司的收入。

## kubectl logs 及其他有用的 kubectl 命令

下面列出一些有用的 `kubectl` 命令：

```
kubectl logs -f # stream logs
kubectl logs --since=1h # return logs newer than a relative duration
kubectl logs --since-time=2020-08-13T10:46:00.000000000Z # return logs after a specific date (RFC3339)
kubectl logs --previous # print the logs for the previous instance of the container
kubectl logs -c # print the logs of this container
kubectl logs -l #  print logs from all containers in pods defined by label
kubectl get events --sort-by=’.metadata.creationTimestamp’ # print all events in chronological order
kubectl describe pod  # print pod details like status or recent events
```

更多关于这些及其他命令的信息，见参考文档[此处](https://kubernetes.io/docs/reference/generated/kubectl/kubectl-commands#logs)。

## 总结

- 应用的义务只有一条：把日志写 stdout/stderr。剩下的事——落盘、轮转、采集——都是平台侧责任，谁写文件谁就得自己维护 sidecar，代价明显更高。
- 节点上的日志轮转是必须自己配的，Kubernetes 不内置；容器被驱逐时日志跟着消失，这一点在设计采集策略时容易漏。
- 四类日志来源的落点和保留期各不相同，尤其 events 默认只留 1 小时，事后回看这条路走不通，必须实时导出。
- 结构化日志（v1.19 起）只是 alpha，混合格式会持续一段时间；在采集端做解析时要做兼容，别假设全是 JSON。
- 日志存储要和业务集群物理隔离，否则集群故障时日志一起不可用——这是运维上最容易事后后悔的一条。
