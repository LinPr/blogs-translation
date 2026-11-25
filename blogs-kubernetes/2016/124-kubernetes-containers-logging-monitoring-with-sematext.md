# 用 Sematext 做 Kubernetes 容器的日志与监控

> 原文标题：Kubernetes Containers Logging and Monitoring with Sematext
> 原文链接：https://kubernetes.io/blog/2016/11/kubernetes-containers-logging-monitoring-with-sematext/
> 发布日期：2016-11-18
> 原文作者：Stefan Thies（Sematext）

---

## 核心要点

- Kubernetes 的容器生命周期高度自动化，静态地「盯住某几个容器」的监控方式必然失效，必须让采集器随节点自动铺开。
- 用 DaemonSet 部署 Sematext Docker Agent，每个节点一个 Pod，新节点加入集群时会被自动补上采集器，无需人工干预。
- 指标在四个层级聚合：集群、主机/节点、Docker Image、Docker Container；由于 Kubernetes 用 pod 名做容器名前缀，按 pod 名过滤可一次选中一个 Pod 的所有容器。
- 必须持续观察容器磁盘占用、内存与内存失败计数、CPU 限流时间：镜像自带操作系统，单个应用镜像就可能占 150–700 MB。
- 日志采集的关键不在「收」，而在「打标签」——namespace、pod 名、容器名、镜像名、UID 被拆成独立字段后，才能按 Pod 检索与排障。

## 导读

这篇文章回答的是 2016 年一个很具体的运维问题：集群里的 Pod 是调度器随时创建、销毁的，那么监控和日志到底该「装在哪」「按什么维度看」？作者的答案是 DaemonSet——把采集器变成每个节点上的常驻 Pod，让 Kubernetes 自己保证覆盖面。文章给出了完整的 YAML、部署命令与状态观察方法，也解释了为什么磁盘、内存失败计数、CPU 限流这几类指标在容器场景下比在物理机上更关键。读完你会得到一套可以直接照抄的采集器部署方式，以及一套「指标按四层聚合、日志按五个 Kubernetes 字段拆分」的观测模型。

---

用容器管理微服务，通常要借助集群管理器与编排工具。每种容器平台在「如何部署容器」「如何在每个集群节点上调度任务」上的选项都略有不同。由于 Sematext 本行做的就是[容器监控与日志](http://sematext.com/kubernetes)，分享这些工具的知识——尤其是与容器可观测性和 DevOps 相关的部分——是我们工作的一部分。今天我们带来一份 Kubernetes 上容器监控与日志采集的教程。

**动态部署需要动态监控**

容器与微服务生命周期的高度自动化，使得 Kubernetes 的监控比传统、更静态的部署方式更具挑战性。任何「盯死某个应用容器」的静态方案都不会奏效，因为 Kubernetes 会按既定的部署规则自行做决策。而且需要监控的不只是部署上去的微服务：同样重要的是观察 Kubernetes 核心服务自身的指标与日志，例如运行 etcd、controller-manager、scheduler、apiserver 的 Kubernetes Master，以及运行 kubelet 和 proxy 服务的 Kubernetes Worker（旧称 minion）。有一个集中的地方来盯住所有这些服务及其指标和日志，有助于发现集群基础设施中的问题。Kubernetes 核心服务可以装在裸金属上、虚拟机里，也可以用 Docker 以容器方式安装。把核心服务容器化部署，对部署与监控操作都有好处——容器监控工具可以同时覆盖核心服务与应用容器。那么，这样一个复杂且动态的环境该怎么监控？

**面向 Kubernetes 指标与日志的 Agent**

有不少[开源的 Docker 监控与日志项目](https://sematext.com/blog/2016/07/19/open-source-docker-monitoring-logging/)，你可以把它们拼凑成一套（或多套）监控与日志采集系统。好处是代码全都免费；坏处是费时间——初次搭建费时间，后续维护也费时间。这正是我们做 [Sematext Docker Agent](http://sematext.com/docker) 的原因：一个现代的、能感知 Docker 的指标、事件与日志采集 Agent。它以极小的容器形式运行在每个 Docker 主机上，采集所有集群节点、所有容器的日志、指标和事件。它会发现所有容器（一个 Pod 里可能有多个容器），如果核心服务是以 Docker 容器方式部署的，也会发现 Kubernetes 核心服务的容器。下面看看怎么部署这个 Agent。

**把 Agent 部署到所有 Kubernetes 节点**

Kubernetes 提供了 [DaemonSet](http://kubernetes.io/v1.1/docs/admin/daemons.html)，它保证当节点加入集群时，Pod 也被加到这些节点上。我们可以利用这一点，轻松地把 Sematext Agent 部署到每个集群节点！

**为 Kubernetes 配置 Sematext Docker Agent**

假设你已经为 Kubernetes 的指标与事件创建了一个 SPM 应用，为 Kubernetes 日志创建了一个 Logsene 应用，各自带有自己的 token。Sematext Docker Agent 的 [README](https://github.com/sematext/sematext-agent-docker) 列出了全部配置项（例如按特定 Pod/镜像/容器过滤），这里我们保持简单。

- 下载最新的 sematext-agent-daemonset.yml（纯文本）模板（下面也一并给出）
- 把它保存到磁盘上某处
- 把 `SPM_TOKEN` 和 `LOGSENE_TOKEN` 占位符替换成你的 SPM 与 Logsene 应用 token

```yaml
apiVersion: extensions/v1beta1
kind: DaemonSet
metadata:
  name: sematext-agent
spec:
  template:
    metadata:
      labels:
        app: sematext-agent
    spec:
      selector: {}
      dnsPolicy: "ClusterFirst"
      restartPolicy: "Always"
      containers:
      - name: sematext-agent
        image: sematext/sematext-agent-docker:latest
        imagePullPolicy: "Always"
        env:
        - name: SPM_TOKEN
          value: "REPLACE THIS WITH YOUR SPM TOKEN"
        - name: LOGSENE_TOKEN
          value: "REPLACE THIS WITH YOUR LOGSENE TOKEN"
        - name: KUBERNETES
          value: "1"
        volumeMounts:
          - mountPath: /var/run/docker.sock
            name: docker-sock
          - mountPath: /etc/localtime
            name: localtime
      volumes:
        - name: docker-sock
          hostPath:
            path: /var/run/docker.sock
        - name: localtime
          hostPath:
            path: /etc/localtime
```

**以 DaemonSet 方式运行 Agent**

用 *kubectl* 激活 Sematext Agent Docker：

```
> kubectl create -f sematext-agent-daemonset.yml

daemonset "sematext-agent-daemonset" created
```

现在检查 Agent 是否已部署到所有节点：

```
> kubectl get pods

NAME                   READY     STATUS              RESTARTS   AGE

sematext-agent-nh4ez   0/1       ContainerCreating   0          6s

sematext-agent-s47vz   0/1       ImageNotReady       0          6s
```

状态显示 "ImageNotReady" 或 "ContainerCreating" 可能会持续一小会儿，因为 Kubernetes 必须先下载 sematext/sematext-agent-docker 镜像。sematext-agent-daemonset.yml 中设置的 `imagePullPolicy: "Always"` 保证 Sematext Agent 会使用 Docker Hub 上的镜像自动更新。

再检查一次，就会看到 Sematext Docker Agent 已部署到（所有）集群节点：

```
> kubectl get pods -l sematext-agent

NAME                   READY     STATUS    RESTARTS   AGE

sematext-agent-nh4ez   1/1       Running   0          8s

sematext-agent-s47vz   1/1       Running   0          8s
```

部署后不到一分钟，你就应该能看到 Kubernetes 的指标与日志了！下面给出各种开箱即用报表的截图，以及各项指标含义的说明。

下图示意这套采集链路的结构——一个 DaemonSet 在每个节点各放一个 Agent，Agent 直连本机 Docker socket 收集所有容器的指标与日志，再分别发往 SPM 与 Logsene：

{{< figure src="/images/posts/kubernetes/124-kubernetes-containers-logging-monitoring-with-sematext/01-flow.svg" caption="DaemonSet 让采集器随节点自动铺开：每个 Agent 只读本机 docker.sock，指标与日志分两路发往 SPM 与 Logsene。" >}}

**解读 Kubernetes 指标**

来自所有 Kubernetes 节点的指标都被采集到同一个 SPM 应用中，该应用在多个层级上聚合指标：

- 集群（Cluster）——所有节点聚合后的指标，展示在 SPM overview 中
- 主机/节点层级——按节点聚合的指标
- Docker Image 层级——按镜像名聚合的指标，例如所有 nginx web 服务器容器
- Docker Container 层级——单个容器的指标

*（原文图：Kubernetes 集群的主机与容器指标）*

每张明细图表都带有 Node、Docker Image、Docker Container 的过滤选项。由于 Kubernetes 会把 pod 名用在 Docker 容器名里，在 Docker Container 过滤框中按 pod 名搜索，就能轻松选中某个特定 Pod 的所有容器。

我们来看看 SPM 提供的几项 Kubernetes（以及 Docker）关键指标。

主机指标，例如 CPU、内存和磁盘空间使用率。Docker 镜像与容器比装在主机上的普通进程更占磁盘。举例来说，一个应用镜像可能包含一整套 Linux 操作系统，视基础镜像大小与容器内安装的工具而定，体积可能达到 150–700 MB。数据容器同样占用主机磁盘。根据我们的经验，关注磁盘空间并使用清理工具，对 Docker 主机的持续运行至关重要。

容器数量（Container count）——表示每台主机上正在运行的容器数。

*（原文图：各 Kubernetes 节点上容器数量的时间曲线）*

容器内存与内存失败计数（Container Memory and Memory Fail Counters）。这些指标值得关注，而且对应用调优非常重要。内存 limit 应当匹配所部署 Pod（应用）的实际占用，避免出现 Kubernetes 使用默认 limit 的情况（例如为 namespace 定义的默认值），那可能导致容器被 OOM kill。内存失败计数反映容器内内存分配失败的次数；一旦发生 OOM kill，就会触发一个 Docker Event。由于 [Sematext Docker Agent](https://github.com/sematext/sematext-agent-docker) 会采集所有 Docker Event，这个事件就会显示在 SPM 中。最佳实践是分几轮迭代来调内存设置：

- 监控应用容器的内存使用
- 根据观察结果设置内存 limit
- 继续监控内存、内存失败计数以及 Out-Of-Memory 事件。如果发生 OOM 事件，可能需要调高容器内存 limit，或者需要通过调试找出内存消耗过高的原因。

*（原文图：容器内存使用量、limit 与内存失败计数）*

容器 CPU 使用率与被限流的 CPU 时间（Container CPU usage and throttled CPU time）。CPU 使用可以通过 CPU shares 限制——与内存不同，CPU 使用并不是硬性上限。只要资源可用，容器可以使用更多 CPU；但在其他容器也需要 CPU 的情况下，限制会生效，CPU 会被限流到该上限。

还有[更多值得关注的 docker 指标](https://sematext.com/blog/2016/06/28/top-docker-metrics-to-watch/)，例如容器的磁盘 I/O 吞吐、网络吞吐和网络错误，不过接下来我们先看 Kubernetes 日志。

> 💡 **译注**：为什么内存要「按观察结果迭代设置」而不能一次拍定？容器内存超限时内核 OOM killer 直接杀进程，应用没有机会优雅退出；而 limit 设得过松，节点整体内存压力上来后依然会被内核挑中杀掉，只是被杀的是「别人」。所以先观察真实占用峰值、再设略高于峰值的 limit、然后盯住 fail counter 与 OOM 事件，是唯一能收敛的做法——这也是后来 Kubernetes 把 requests/limits 与 QoS 分级绑在一起的原因。

**理解 Kubernetes 日志**

Kubernetes 容器的日志与 Docker 容器日志差别不大。但 Kubernetes 用户需要查看已部署 Pod 的日志。因此，让日志搜索具备 Kubernetes 特有的信息非常有用，例如：

- Kubernetes 命名空间（name space）
- Kubernetes Pod 名
- Kubernetes 容器名
- Docker 镜像名
- Kubernetes UID

Sematext Docker Agent 会从 Docker 容器名中提取这些信息，并给所有日志打上上述信息标签。把这些数据提取到独立字段中，就能非常容易地查看已部署 Pod 的日志、基于日志构建报表、排障时快速定位到有问题的 Pod，等等！如果 Kubernetes 核心组件（例如 kubelet、proxy、api server）是通过 Docker 部署的，Sematext Docker Agent 也会采集 Kubernetes 核心组件的日志。

*（原文图：Logsene 中来自 Kubernetes 容器的全部日志）*

Logsene 与 Sematext Docker Agent 还开箱提供了许多其他有用的特性，例如：

- 自动的日志格式检测与解析

  - Sematext Docker Agent 内置了识别和解析多种日志格式的模式
- 针对特定镜像与应用类型的自定义模式定义
- [为容器日志自动做 Geo-IP 富化](https://sematext.com/blog/2016/04/11/automatic-geo-ip-enrichment-for-docker-logs-2/)
- 日志过滤，例如排除噪声大的服务
- 对特定日志字段中的敏感数据（电话号码、支付信息、认证 token）做脱敏
- 基于日志的告警与定时报表
- 结构化日志分析，例如在 Kibana 或 Grafana 中

这些主题大多在我们的 [Docker Log Management](https://sematext.com/blog/2015/08/12/docker-log-management/) 一文中有所描述，同样适用于 Kubernetes 日志管理。如果你想了解更多 [Docker 监控](http://blog.sematext.com/2016/01/12/docker-swarm-collecting-metrics-events-logs/)的内容，可以在我们的[博客](https://sematext.com/blog/tag/docker,kubernetes)上继续阅读。

- [下载](http://get.k8s.io/) Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

## 总结

- DaemonSet 是「每个节点都要有一个」这类负载的标准载体：新节点加入时由控制器自动补齐，比手工 `docker run` 靠谱得多。
- 指标要按四层看：集群层判断整体水位，主机层定位是哪台机器，Image 层找通用镜像问题，Container 层才落到具体 Pod。
- 磁盘是容器场景下最容易被忽视的资源——基础镜像自带操作系统，几个应用就能吃掉可观空间。
- 内存 limit 缺失时容器会继承 namespace 默认值，这是 OOM kill 的常见根因；调参要按「观察 → 设置 → 继续观察 fail counter」的循环来。
- CPU shares 是软限制而非硬上限，因此「CPU 使用率高」本身不等于故障，要结合 throttled 时间一起判断。
- 日志的价值取决于标签：没有 namespace/pod/container/image/UID 这些字段，日志就只是一堆文本，排障时无从下钻。
