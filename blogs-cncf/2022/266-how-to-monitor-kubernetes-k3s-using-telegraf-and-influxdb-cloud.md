# 如何用 Telegraf 与 InfluxDB Cloud 监控 Kubernetes K3s

> 原文标题：How to monitor Kubernetes K3s using Telegraf and InfluxDB cloud
> 原文链接：https://www.cncf.io/blog/2022/11/03/how-to-monitor-kubernetes-k3s-using-telegraf-and-influxdb-cloud/
> 发布日期：2022-11-03
> 原文作者：Ignacio Van Droogenbroeck

---

## 核心要点

- 整套方案只有两个组件：每个 K3s 节点上一个 Telegraf DaemonSet（用 `telegraf-ds-k3s` chart），指标推到集群外的 InfluxDB Cloud。
- 选 `telegraf-ds-k3s` 而不是官方 Telegraf chart 的原因很具体：官方 chart 默认去监控 Docker，而 K3s 用的是 containerd，这部分输入用不上。
- 输出插件从 `influxdb`（v1）改成 `influxdb_v2`，需要填 `bucket`、`organization`、`token` 三个字段，指向 `https://<region>.aws.cloud2.influxdata.com`。
- 采集间隔从默认 10s 改成 1m，作者的理由是「不需要每 10 秒一份数据」——这是控制写入量与成本最直接的一个旋钮。
- DaemonSet 意味着 chart 会自动在每个节点起一个 Pod，无需逐节点安装；用 `helm upgrade --install -f values.yaml` 一条命令完成部署。

## 导读

这是一篇偏操作手册的文章：作者用三节点的 DigitalOcean K3s 集群做演示，把「在 K3s 上装 Telegraf、把指标写到 InfluxDB Cloud、在 Explore 里看到数据」这条路径完整走了一遍。值得注意的不是命令本身，而是两个设计选择：一是监控数据必须落在被监控集群之外，否则节点挂了监控也一起消失；二是采集间隔与写入量之间存在直接的取舍。手上有 K3s 或其它轻量 Kubernetes 发行版的读者可以照着做，把 values.yaml 里三处占位符换成自己的即可。

---

轻量级 Kubernetes，也就是 [K3s](https://github.com/k3s-io/k3s)，是一种内存占用只有一半的 Kubernetes 安装形态。

你是否需要监控运行 K3s 的节点，以了解集群状态？你是否还需要知道 Pod 的表现、它们消耗的资源以及网络流量？本文将展示如何用 Telegraf 与 InfluxDB Cloud 监控 K3s。

我在 [Kubernetes](https://www.influxdata.com/solutions/kubernetes-monitoring-solution/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-10_k8-demo_global&utm_content=tns) 上跑了一个博客和另外一些资源。具体来说，它们运行在 DigitalOcean 上一个三节点的 K3s 集群里，而我用 Telegraf 与 InfluxDB 监控所有东西。

我将演示如何监控这个集群、确认一切按预期运行，以及当某事不符合预期时如何定位问题。

监控这个集群我用了两个组件：

[InfluxDB Cloud](https://www.influxdata.com/products/influxdb-cloud/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-10_k8-demo_global&utm_content=tns)：从外部做监控是理想选择，因为如果在集群内部做监控，节点挂了监控方案也跟着挂，那就毫无意义了。你可以[在这里](https://cloud2.influxdata.com/signup/)免费获得 InfluxDB 账号。

{{< figure src="/images/posts/cncf/266-how-to-monitor-kubernetes-k3s-using-telegraf-and-influxdb-cloud/02-out-of-cluster.svg"
    caption="把时序库放在集群内与放在集群外的对比：观测系统的可用性必须高于被观测对象，否则故障时刻拿不到最需要的数据。" >}}

接下来，我们需要安装 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/?utm_source=vendor&utm_medium=referral&utm_campaign=2022-10_k8-demo_global&utm_content=tns) 的 Helm chart，具体是[这一个](https://artifacthub.io/packages/helm/telegraf-ds-k3s/telegraf-ds-k3s)，因为它不带 Docker engine 支持——如果你跑的是 K3s，本来也不需要它。

下图示意采集侧的结构：

{{< figure src="/images/posts/cncf/266-how-to-monitor-kubernetes-k3s-using-telegraf-and-influxdb-cloud/01-collect.svg"
    caption="Telegraf 的采集面：DaemonSet 在每个 K3s 节点各跑一个 Pod，用 inputs.* 采集主机、Kubernetes 与进程指标，再通过 influxdb_v2 输出插件写到集群外的 InfluxDB Cloud。" >}}

## 配置 InfluxDB Cloud

我们要做的第一件事是在 InfluxDB Cloud 创建一个账号。然后进入 Data 区，点击 **Buckets**，再点击 **Create Bucket**。

给 bucket 取个名字，然后点击 **Create**。

我们的 bucket 列表应该长这样。成功创建 bucket 之后，我们创建一个访问 token，以便往这个 bucket 写数据。为此进入 **Tokens** 标签页。

在这个区域，点击 **Generate Token** 并选择 **Read/Write Token** 选项。

我们指定一个名称、选择要与此 token 关联的 bucket，然后点击 **Save**。

完成之后，新 token 会出现在 token 列表里。

为了结束这一部分，我们还需要 Org ID 以及指向 Telegraf 的 URL。

Org ID 就是你注册 InfluxDB Cloud 时使用的邮箱。URL 我从地址栏获取。就我而言，创建 InfluxDB Cloud 账号时选择了美国西部，所以我的 URL 是这样的：

<https://us-west-2-1.aws.cloud2.influxdata.com>

现在 InfluxDB Cloud 配置好了，我们需要配置节点。

如前所述，我们将使用一个 Helm Chart。我修改了这个 Helm Chart 以适配 K3s，因为默认情况下它会尝试监控 Docker，而这个 Kubernetes 发行版并不使用 Docker。

如果你没有安装 Helm，可以执行这条命令安装：

```
$ curl https://raw.githubusercontent.com/helm/helm/master/scripts/get-helm-3 |bash
```

安装完成后，从[这里](https://github.com/xe-nvdk/awesome-helm-charts/blob/main/telegraf-ds-k3s/values.yaml)下载 values.yaml 文件。

你也可以直接抓取原始文件，用 `wget` 下载到 master 节点上。

```
$ wget https://raw.githubusercontent.com/xe-nvdk/awesome-helm-charts/main/telegraf-ds-k3s/values.yaml
```

现在我们需要对这个文件做点修改。打开它，修改 Output 部分。默认情况下文件长这样：

```
## Exposed telegraf configuration
## ref: https://docs.influxdata.com/telegraf/v1.13/administration/configuration/
config:
  # global_tags:
  #   cluster: "mycluster"
  agent:
    interval: "10s"
    round_interval: true
    metric_batch_size: 1000
    metric_buffer_limit: 10000
    collection_jitter: "0s"
    flush_interval: "10s"
    flush_jitter: "0s"
    precision: ""
    debug: false
    quiet: false
    logfile: ""
    hostname: "$HOSTNAME"
    omit_hostname: false
  outputs:
    - influxdb:
        urls:
          - "http://influxdb.monitoring.svc:8086"
        database: "telegraf"
        retention_policy: ""
        timeout: "5s"
        username: ""
        password: ""
        user_agent: "telegraf"
        insecure_skip_verify: false
  monitor_self: false
```

但由于我们要用 InfluxDB Cloud，必须做一些调整。修改后的版本大致如下：

```
...
 
## Exposed telegraf configuration
## ref: https://docs.influxdata.com/telegraf/v1.13/administration/configuration/
config:
  # global_tags:
  #   cluster: "mycluster"
  agent:
    interval: "1m"
    round_interval: true
    metric_batch_size: 1000
    metric_buffer_limit: 10000
    collection_jitter: "0s"
    flush_interval: "10s"
    flush_jitter: "0s"
    precision: ""
    debug: false
    quiet: false
    logfile: ""
    hostname: "$HOSTNAME"
    omit_hostname: false
  outputs:
    - influxdb_v2:
        urls:
          - "https://us-west-2-1.aws.cloud2.influxdata.com"
        bucket: "kubernetes"
        organization: "miemail@midominio.com"
        token: "WIX6Fy-v10zUIag_dslfjasfljadsflasdfjasdlñjfasdlkñfj=="
        timeout: "5s"
        insecure_skip_verify: false
  monitor_self: false
```

如果我们需要调整其它值，比如采集间隔，改 `interval` 即可。例如我并不需要每 10 秒一份数据，所以把它改成了 1 分钟。

接下来就是关键时刻！我们要安装 Helm Chart，看看一切是否按预期工作。取决于你的 K3s 配置，你可能需要通过 `KUBECONFIG` 环境变量传入集群配置。

```
$ exportKUBECONFIG=/etc/rancher/k3s/k3s.yaml
```

完成后，我们添加 [Awesome-Helm-Charts](https://github.com/influxdata/helm-charts/tree/gh-pages) 仓库。

```
$ helm repo add awesome-helm-charts https://xe-nvdk.github.io/awesome-helm-charts/
```

然后更新我们已配置的仓库内容。

```
$ helm repo update
```

最后，安装这个仓库，并把我们刚在 `values.yaml` 中修改好的配置传进去。

```
$ helm upgrade --install telegraf-ds-k3s -f values.yaml awesome-helm-charts/telegraf-ds-k3s
```

终端应返回类似这样的内容：

```
Release "telegraf-ds-k3s" does not exist. Installing it now.
NAME: telegraf-ds-k3s
LAST DEPLOYED: Fri Jun 25 22:47:22 2021
NAMESPACE: default
STATUS: deployed
REVISION: 1
TEST SUITE: None
NOTES:
To open a shell session in the container running Telegraf run the following:
 
- kubectl exec -i -t --namespace default $(kubectl get pods --namespace default -l app.kubernetes.io/name=telegraf-ds -o jsonpath='{.items[0].metadata.name}') /bin/sh
 
To tail the logs for a Telegraf pod in the Daemonset run the following:
 
- kubectl logs -f --namespace default $(kubectl get pods --namespace default -l app.kubernetes.io/name=telegraf-ds -o jsonpath='{ .items[0].metadata.name }')
 
To list the running Telegraf instances run the following:
 
- kubectl get pods --namespace default -l app.kubernetes.io/name=telegraf-ds -w
```

这个输出说明 Helm chart 部署成功。请记住这是一个 DaemonSet，它会自动把 Helm Chart 安装到这个集群的每个节点上。

要检查一切是否正常运行，使用以下命令：

```
$ kubectl get pods
```

可以看到我们的 Pod 活得好好的。

```
AME                    READY   STATUS    RESTARTS   AGE
telegraf-ds-k3s-w8qhc   1/1     Running   0          2m29s
```

如果你想确认日志按预期工作，执行：

```
$ kubectl logs -f telegraf-ds-k3s-w8qhc
```

终端应输出类似这样的内容：

```
2021-06-26T02:55:22Z I! Starting Telegraf 1.18.3
2021-06-26T02:55:22Z I! Using config file: /etc/telegraf/telegraf.conf
2021-06-26T02:55:22Z I! Loaded inputs: cpu disk diskio kernel kubernetes mem net processes swap system
2021-06-26T02:55:22Z I! Loaded aggregators:
2021-06-26T02:55:22Z I! Loaded processors:
2021-06-26T02:55:22Z I! Loaded outputs: influxdb_v2
2021-06-26T02:55:22Z I! Tags enabled: host=k3s-master
2021-06-26T02:55:22Z I! [agent] Config: Interval:10s, Quiet:false, Hostname:"k3s-master", Flush Interval:10s
```

看起来一切正常，但关键时刻到了。进入我们的 InfluxDB Cloud 账号，导航到 **Explore** 区域，选择 bucket 后应该能看到一些 measurement，当然还有一些数据。

正如你所见，这个过程并不像看上去那么复杂。Helm chart 简化了我们的工作，从今往后我们可以用一个外部系统观察集群里正在发生什么。

> 💡 **译注**：为什么「监控放在集群外」不是洁癖而是必要条件？因为监控要回答的恰恰是「集群为什么坏了」——如果时序库和采集器与被监控节点共享同一个故障域，那么节点或 etcd 出问题时你既收不到告警、也查不到历史曲线，只剩下「最后一条数据」这个时间戳。用托管服务换来的不是省事，而是把观测链路从被观测对象的故障域里摘出去。代价同样真实：采集器到 InfluxDB Cloud 的出口网络成为新的单点，断网期间 Telegraf 只能靠 `metric_buffer_limit` 缓冲（默认 10000 个指标），超出就丢点。所以生产上还要额外监控「最近一次成功写入的时间」这个指标本身。

---

## 总结

- **这套方案的最小构成只有两件：节点上的采集器 + 集群外的时序库**。Telegraf 的 `inputs` / `outputs` 插件模型让「换后端」只是改一段 YAML。
- **选 chart 要看发行版的容器运行时**。K3s 用 containerd，官方 Telegraf chart 默认带的 Docker 输入是无效配置，`telegraf-ds-k3s` 就是为此裁掉的版本。
- **`influxdb` 与 `influxdb_v2` 是两套输出插件**，不能混用：v1 用 `database` + `urls`，v2 用 `bucket` + `organization` + `token`。写 InfluxDB Cloud 必须走 v2。
- **采集间隔是成本与分辨率之间的旋钮**。从 10s 改到 1m，写入量降到 1/6，代价是短时尖峰可能被平均掉；对容量规划类查询够用，对秒级排障不够。
- **部署形态决定了运维方式**：DaemonSet 保证新节点自动被采集，但也意味着任何 values 改动都要滚动重启所有节点上的采集 Pod。
- 一句话概括：监控 K3s 的难点不在装不上 Telegraf，而在于想清楚数据必须离开被监控的故障域、以及你愿意为多高的时间分辨率付多少写入成本。
