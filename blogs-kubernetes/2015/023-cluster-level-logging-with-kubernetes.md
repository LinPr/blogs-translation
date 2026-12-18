# 用 Kubernetes 做集群级日志收集

> 原文标题：Cluster Level Logging with Kubernetes
> 原文链接：https://kubernetes.io/blog/2015/06/cluster-level-logging-with-kubernetes/
> 发布日期：2015-06-00

---

## 核心要点

- `kubectl logs` 只读取当前容器这一次运行的 Docker 日志文件；容器重建后旧日志随之消失，这是 2015 年 1.0 之前最典型的可观测性缺口。
- 集群级日志的做法是每个节点跑一个 `fluentd-cloud-logging` Pod，用 `hostPath` 把 `/var/lib/docker/containers` 挂进容器，采集所有容器的 stdout/stderr 并推到集群外（本文场景是 Google Cloud Logging）。
- 日志在 Cloud Logging 里以 `kubernetes.<pod>_<namespace>_<container>` 命名（示例为 `kubernetes.counter_default_count`），名字本身就编码了定位信息。
- 落地的日志可再导出到 Google Cloud Storage 或 BigQuery：用 `gsutil` 拉到本地配 `jq` 查，或用 SQL 直接查，后者按 `metadata.timestamp` 倒序取最新行。
- 该方案只覆盖 stdout/stderr；写在容器内文件里的日志要靠 sidecar 容器额外采集。

## 导读

这篇 2015 年 6 月的文章用一次非常朴素的实验回答了「Pod 重启后日志去哪了」：作者先 `kubectl logs` 看到一个每秒打印计数器的容器，然后 `kubectl stop` 再重建，日志从 0 重新开始，旧的那 108 行彻底消失。结论是节点级 agent + 集群外存储才是正解，Kubernetes 在 GKE/GCE 上默认用 fluentd Pod 把 Docker 日志推到 Google Cloud Logging。读完你会理解 `kubectl logs` 的能力边界、`hostPath` 采集的典型搭法，以及为什么十年后这套架构（DaemonSet + 日志后端 + 导出通道）几乎没变。

---

2015 年 6 月 11 日，星期四

一个 Kubernetes 集群通常会在后台跑着大量系统和应用 Pod。系统管理员怎么收集、管理和查询系统 Pod 的日志？用户的应用程序由许多 Pod 组成，这些 Pod 可能被重启、也可能由 Kubernetes 自动生成，用户又该怎么查它们的日志？Kubernetes 的集群级日志服务就是为了回答这些问题。

Kubernetes 的集群级日志允许我们收集日志，并让这些日志的生命周期超出 Pod 容器镜像、Pod 乃至整个集群的生命周期。本文假设集群在创建时已经启用了集群级日志支持，把日志发送到 [Google Cloud Logging](https://cloud.google.com/logging/docs/)。创建 [Google Container Engine](https://cloud.google.com/container-engine/)（GKE）集群时这是一个可选项；而在开源的 [Google Compute Engine](https://cloud.google.com/compute/)（GCE）Kubernetes 发行版里，它默认开启。集群创建好之后，你会看到一批系统 [Pod](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/docs/pods.md) 在运行，它们分别负责监控、日志，以及为 Kubernetes service 名字提供 DNS 解析：

```
$ kubectl get pods
```

```
NAME                                           READY     REASON    RESTARTS   AGE

fluentd-cloud-logging-kubernetes-minion-0f64   1/1       Running   0          32m

fluentd-cloud-logging-kubernetes-minion-27gf   1/1       Running   0          32m

fluentd-cloud-logging-kubernetes-minion-pk22   1/1       Running   0          31m

fluentd-cloud-logging-kubernetes-minion-20ej   1/1       Running   0          31m

kube-dns-v3-pk22                               3/3       Running   0          32m

monitoring-heapster-v1-20ej                    0/1       Running   9          32m
```

下面这张图展示的是同一份信息：这些 Pod 可能被放置在哪些具体节点上。

[](https://1.bp.blogspot.com/-FSXnrHLDMJs/Vxfzx2rsreI/AAAAAAAAAbk/PaDTpksKEZk4e8YQff5-JhGPoEpgyWaHgCLcB/s1600/cloud-logging.png)

下面是每个节点上具体在跑什么的特写。

[](https://4.bp.blogspot.com/-T7kPtjq8O9A/Vxfz6k7XogI/AAAAAAAAAbo/-59dO6F58sERDOQGJ7872ex_KkEKFpArwCLcB/s1600/0f64.png)

[](https://3.bp.blogspot.com/-5VRLexsSJwA/Vxf0F0ccVDI/AAAAAAAAAbs/rh4KGFc95-cIdrTxAujYH2LMrCQ8vrdzQCLcB/s1600/27gf.png)

[](https://4.bp.blogspot.com/-UXOxauNy8FQ/Vxf0SaGujNI/AAAAAAAAAb0/Pnf6e_iiUfoKkooGyrF3Gmd8wh0vPrteQCLcB/s1600/pk22.png)

[](https://2.bp.blogspot.com/-UgpwCx4BNwQ/Vxf0Wc8-HwI/AAAAAAAAAb4/g3D1bE74FQA2k9uwc9ZbZuB1N7MTU7swgCLcB/s1600/20ej.png)

第一张图画的是一个 GCE 集群上的四个节点，每个 VM 节点的名字放在紫色底框里。每个节点的内网 IP 和公网 IP 显示在灰色框里，每个节点上运行的 Pod 显示在绿色框里。每个 Pod 框都标出了 Pod 名字、它所在的 namespace、Pod 的 IP 地址，以及作为 Pod 执行的一部分所运行的镜像。可以看到每个节点上都跑着一个 `fluentd-cloud-logging` Pod，它负责收集同一节点上各容器的日志输出，并发送到 Google Cloud Logging。其中一个节点上跑着提供[集群 DNS 服务](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/docs/dns.md)的 Pod，另一个节点上跑着提供监控支持的 Pod。

为了讲清集群级日志是如何工作的，我们先从一个合成的日志生成器 Pod 定义 [counter-pod.yaml](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/examples/blog-logging/counter-pod.yaml) 开始：

```
  apiVersion : v1  
  kind : Pod  
  metadata :  
    name : counter  
  spec :  
    containers :  
   - name : count  
      image : ubuntu:14.04  
      args : [bash, -c,   
            'for ((i = 0; ; i++)); do echo "$i: $(date)"; sleep 1; done']
```

这个 Pod 定义里有一个容器，容器启动时会运行一段 bash 脚本。脚本只是每秒输出一次计数器的值和当前日期，然后无限循环下去。我们来创建这个 Pod。

```
$ kubectl create -f counter-pod.yaml

pods/counter
```

可以观察一下正在运行的 Pod：

```
$ kubectl get pods
```

```
NAME                                           READY     REASON    RESTARTS   AGE

counter                                        1/1       Running   0          5m

fluentd-cloud-logging-kubernetes-minion-0f64   1/1       Running   0          55m

fluentd-cloud-logging-kubernetes-minion-27gf   1/1       Running   0          55m

fluentd-cloud-logging-kubernetes-minion-pk22   1/1       Running   0          55m

fluentd-cloud-logging-kubernetes-minion-20ej   1/1       Running   0          55m

kube-dns-v3-pk22                               3/3       Running   0          55m

monitoring-heapster-v1-20ej                    0/1       Running   9          56m
```

这一步可能需要几分钟来下载 `ubuntu:14.04` 镜像，期间 Pod 状态会显示为 Pending。

现在有一个节点在运行 counter Pod 了：

[](https://4.bp.blogspot.com/-BI3zOVlrHwA/Vxf0KwcqtCI/AAAAAAAAAbw/vzv8X8vQrso9Iycx4qQHuOslE8So7smLgCLcB/s1600/27gf-counter.png)

等 Pod 状态变成 Running，我们就可以用 `kubectl logs` 命令查看这个 counter Pod 的输出。

```
$ kubectl logs counter

0: Tue Jun  2 21:37:31 UTC 2015

1: Tue Jun  2 21:37:32 UTC 2015

2: Tue Jun  2 21:37:33 UTC 2015

3: Tue Jun  2 21:37:34 UTC 2015

4: Tue Jun  2 21:37:35 UTC 2015

5: Tue Jun  2 21:37:36 UTC 2015
```

这条命令从 Docker 日志文件里读取正在该容器中运行的镜像的日志文本。我们也可以连进运行中的容器，观察正在跑的计数器 bash 脚本。

```
$ kubectl exec -i counter bash

ps aux

USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND

root         1  0.0  0.0  17976  2888 ?        Ss   00:02   0:00 bash -c for ((i = 0; ; i++)); do echo "$i: $(date)"; sleep 1; done

root       468  0.0  0.0  17968  2904 ?        Ss   00:05   0:00 bash

root       479  0.0  0.0   4348   812 ?        S    00:05   0:00 sleep 1

root       480  0.0  0.0  15572  2212 ?        R    00:05   0:00 ps aux
```

如果因为某种原因，这个 Pod 里的镜像被杀死然后由 Kubernetes 重启，会发生什么？我们还能看到容器上一次运行留下的日志行，紧接着是重启后容器的日志行吗？还是会丢掉原容器执行期间的日志行，只看到新容器的日志？我们来试试。先停掉当前运行中的 counter。

```
$ kubectl stop pod counter

pods/counter
```

现在重新启动 counter。

```
$ kubectl create -f counter-pod.yaml

pods/counter
```

等容器重启完，再取一次日志。

```
$ kubectl logs counter

0: Tue Jun  2 21:51:40 UTC 2015

1: Tue Jun  2 21:51:41 UTC 2015

2: Tue Jun  2 21:51:42 UTC 2015

3: Tue Jun  2 21:51:43 UTC 2015

4: Tue Jun  2 21:51:44 UTC 2015

5: Tue Jun  2 21:51:45 UTC 2015

6: Tue Jun  2 21:51:46 UTC 2015

7: Tue Jun  2 21:51:47 UTC 2015

8: Tue Jun  2 21:51:48 UTC 2015
```

糟糕！这个 Pod 里容器第一次运行时的日志行全丢了。理想情况下，我们希望保留 Pod 中每个容器每一次运行的所有日志行；更进一步，即使 Pod 被重启，我们也希望保留 Pod 中容器曾经输出过的全部日志行。别担心，这正是 Kubernetes 集群级日志提供的功能。集群创建时，可以用运行在每个节点上的 [Fluentd](http://www.fluentd.org/) agent 把每个容器的标准输出和标准错误输出采集进 [Google Cloud Logging](https://cloud.google.com/logging/docs/) 或者 Elasticsearch，再用 Kibana 查看。本文聚焦 Google Cloud Logging。

当 Kubernetes 集群在创建时启用了向 Google Cloud Logging 输出日志，系统会在集群的每个节点上创建一个名为 `fluentd-cloud-logging` 的 Pod 来收集 Docker 容器日志。这些 Pod 就是本文开头第一次执行 `get pods` 时列出的那些。

这个日志采集 Pod 的定义大致如下 [fluentd-gcp.yaml](https://github.com/GoogleCloudPlatform/kubernetes/blob/master/cluster/saltbase/salt/fluentd-gcp/fluentd-gcp.yaml)：

```
apiVersion: v1

kind: Pod

metadata:

  name: fluentd-cloud-logging

spec:

  containers:

  - name: fluentd-cloud-logging

    image: gcr.io/google\_containers/fluentd-gcp:1.6

    env:

    - name: FLUENTD\_ARGS

      value: -qq

    volumeMounts:

    - name: containers

      mountPath: /var/lib/docker/containers

  volumes:

  - name: containers

    hostPath:

      path: /var/lib/docker/containers
```

这个 Pod 定义把宿主机上存放 Docker 日志文件的目录 `/var/lib/docker/containers` 映射到容器内同名路径。Pod 里跑一个镜像 `gcr.io/google\_containers/fluentd-gcp:1.6`，它被配置为从日志目录收集 Docker 日志文件并写入 Google Cloud Logging。每个集群节点上都跑一个这样的 Pod 实例。如果这个 Pod 挂了，Kubernetes 会注意到并自动重启它。

下图示意日志从容器输出到集群外存储的路径：

![每个节点一个 fluentd Pod 通过 hostPath 读取本机所有容器的 Docker 日志文件，再转发到集群外后端；这也是后来 DaemonSet 日志采集的标准形态。](/images/posts/kubernetes/023-cluster-level-logging-with-kubernetes/01-flow.svg)

> 💡 **译注**：为什么非得把 `/var/lib/docker/containers` 挂进容器？因为 Docker 默认把每个容器的 stdout/stderr 以 JSON 行格式写到宿主机上的这个目录，容器内部看不到宿主机的这个路径；而日志里含有容器 ID、时间戳等元数据，只有直接读原始文件才能拿到完整信息。后来 Kubernetes 把这套约定固化成 `/var/log/containers/*.log` 符号链接加 `/var/log/pods/` 目录，agent 只需要挂载 `/var/log` 一个目录——但「节点级 agent + hostPath」这个骨架从未改变。

我们可以在 Google Developer Console 的 Monitoring 分区下点击 Logs，然后选择 counter 容器的日志，它的名字会是 `kubernetes.counter\_default\_count`。这个名字标识了发生日志采集的 Pod 名字（`counter`）、namespace（`default`）和容器名字（`count`）。用这个名字，我们就能从下拉菜单里只筛出 counter 容器的日志：

*(image-counter-new-logs.png)*

在 Developer Console 里查看日志时，可以看到容器两次运行的日志都在。

*(image-screenshot-2015-06-02)*

注意第一个容器一直数到 108，然后被终止了；下一个容器镜像重启后，计数又从 0 开始。同理，如果我们删掉 Pod 再重建，只要 Pod 运行过，我们都能拿到其中所有容器实例的日志。

采集进 Google Cloud Logging 的日志还可以导出到多种其他目标，包括 [Google Cloud Storage](https://cloud.google.com/storage/) bucket 和 [BigQuery](https://cloud.google.com/bigquery/)。在 Cloud Logging 控制台里用 Exports 标签页指定日志要流到哪里（或者直接打开[设置页](https://pantheon.corp.google.com/project/_/logs/settings)）。

我们可以用 SQL 查询从 BigQuery 里查已采集的日志，下面的查询会返回 counter 的日志行，最新的行排在最前。

SELECT metadata.timestamp, structPayload.log FROM [mylogs.kubernetes\_counter\_default\_count\_20150611] ORDER BY metadata.timestamp DESC

下面是一段示例输出：

***(image-bigquery-log-new.png)***

我们也可以把日志从 Google Cloud Storage bucket 拉到自己的台式机或笔记本上，再在本地搜索。下面的命令会把某个集群里 counter Pod 的日志拉下来，这个集群本身位于一个名为 `myproject` 的 GCE 项目里；这里只拉取 2015-06-11 这一天的日志。

```
$ gsutil -m cp -r gs://myproject/kubernetes.counter\_default\_count/2015/06/11 .
```

现在就可以对采集到的日志跑查询了。下面的例子用 [jq](http://stedolan.github.io/jq/) 程序只提取日志行。

```
$ cat 21\:00\:00\_21\:59\:59\_S0.json | jq '.structPayload.log'

"0: Thu Jun 11 21:39:38 UTC 2015\n"

"1: Thu Jun 11 21:39:39 UTC 2015\n"

"2: Thu Jun 11 21:39:40 UTC 2015\n"

"3: Thu Jun 11 21:39:41 UTC 2015\n"

"4: Thu Jun 11 21:39:42 UTC 2015\n"

"5: Thu Jun 11 21:39:43 UTC 2015\n"

"6: Thu Jun 11 21:39:44 UTC 2015\n"

"7: Thu Jun 11 21:39:45 UTC 2015\n"
```

本文简要触及了在 Kubernetes 部署上支撑集群级日志收集的底层机制。这里的方案只适用于收集 Pod 容器中运行进程的标准输出和标准错误输出。要收集存放在文件里的其他日志，可以用 sidecar 容器把需要的文件收集起来，具体做法见这篇文档：[用 Fluentd 收集容器内的日志文件并发送到 Google Cloud Logging 服务](https://github.com/GoogleCloudPlatform/kubernetes/tree/master/contrib/logging/fluentd-sidecar-gcp)。

- [←上一篇](https://kubernetes.io/blog/2015/06/Weekly-Kubernetes-Community-Hangout/)
- [下一篇→](https://kubernetes.io/blog/2015/06/slides-cluster-management-with/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **`kubectl logs` 是调试工具，不是日志存储**。它读的是节点上当前容器这一次运行的日志文件，Pod 重建、节点回收、容器轮转都会让它失效；把它当审计或排障依据，早晚会踩到「历史日志消失」这一坑。
- **集群级日志的关键是把日志搬出集群**。节点级 agent + `hostPath` 挂载 + 外部后端，三件套确定了日志的持久性边界：宿主机磁盘只当缓冲，真正的保留策略由后端决定。
- **命名规则就是查询索引**。`kubernetes.<pod>_<namespace>_<container>` 让「按 Pod / namespace / 容器」筛选成为可能，这也是后来标签（label）体系的雏形。
- **只覆盖 stdout/stderr**。写文件的应用需要 sidecar 采集；这条边界到今天仍然成立（对应的是容器日志轮转与 sidecar 采集容器）。
- **导出通道比后端更重要**。能导出到 Object Storage 与 BigQuery，意味着日志可以脱离原始后端做长周期存储与 SQL 分析——这是成本与保留期解耦的起点。
