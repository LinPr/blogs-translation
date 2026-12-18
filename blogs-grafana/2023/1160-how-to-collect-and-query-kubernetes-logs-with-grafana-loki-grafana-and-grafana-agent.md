# 如何用 Grafana Loki、Grafana 和 Grafana Agent 采集并查询 Kubernetes 日志

> 原文标题：How to collect and query Kubernetes logs with Grafana Loki, Grafana, and Grafana Agent
> 原文链接：https://grafana.com/blog/how-to-collect-and-query-kubernetes-logs-with-grafana-loki-grafana-and-grafana-agent/
> 发布日期：2023-04-13

---

## 核心要点

- Kubernetes 自身不提供日志存储，容器日志只是被容器运行时写到节点的 stdout/stderr，再由 kubelet 落盘；pod 终止后日志仍留在节点上，必须自己配轮转
- Loki 有三种部署形态：单进程（单机/试用，日写入约 100GB 以内）、微服务（每个组件独立伸缩）、可伸缩模式（读写分离，可到每天数 TB）
- 本篇用 `grafana/loki` chart 的可伸缩模式部署，一条 `helm upgrade --install` 会同时拉起 gateway、read、write、backend、MinIO 和 Grafana Agent Operator
- MinIO 在这里扮演 S3 兼容对象存储，是 Loki 存 chunk 与索引的必需依赖；`loki.auth_enabled=false` 只是教程里为省掉认证代理
- 查询路径是 Grafana → Loki gateway 的 FQDN `http://loki-gateway.loki.svc.cluster.local`，数据源连通会返回「Data source connected and labels found」
- LogQL 与 PromQL 同构：`{stream="stderr"}` 这类流选择器加管道过滤是日志查询，套上 `count_over_time({stream="stderr"}[5m])` 就成了指标查询，可直接建面板、设阈值告警

## 导读

这篇教程把「在 Kubernetes 里看日志」这件事从零走通：先解释 K8s 日志与传统虚拟机日志的三点差异（谁产生、谁能看、有哪些种类），再选 Loki 的部署形态，然后用 Helm 装起 Loki + Grafana + Grafana Agent，最后在 Grafana 里做日志查询、指标查询和告警。它值得读的地方不只是命令清单，而是把每一步「为什么要这么做」交代清楚了：为什么用 MinIO、为什么数据源要填 FQDN、为什么用 `stderr` 流做示例。照着做完，你会得到一条从容器 stdout 到告警规则的可运行链路。

---

Kubernetes 里的日志能帮你跟踪集群及其应用的健康状况。日志可以用来定位和调试发生的任何问题，也能用来洞察应用与系统的表现。更进一步，采集并分析应用日志和集群日志，还能帮你发现瓶颈、优化部署以获得更好的性能。

话虽如此，Kubernetes 并没有原生的日志管理与分析方案。它只是把容器引擎提供的日志发送到[标准流](https://en.wikipedia.org/wiki/Standard_streams)。好在你可以接入一个独立后端来存储、分析和查询日志。例如，你可以用 [Grafana Loki](https://grafana.com/oss/loki/) 这样的集中式日志方案，把整个 Kubernetes 集群的日志采集并汇总到一处。

集中式日志方案能让你做这些事：

- 审计集群上执行过的操作
- 排查应用与集群的问题
- 为性能监控策略提供洞察

本教程先细看 Kubernetes 日志到底是什么，然后带你走完下面这些流程：

1. 部署 Loki、Grafana 和 Grafana Agent
2. 用 Grafana 查询并查看 Kubernetes 日志数据
3. 用指标查询从日志中生成指标
4. 基于日志设置告警

## 什么是 Kubernetes logging？

简单来说，Kubernetes 的日志架构让 DevOps 团队能采集并查看集群上运行的应用与服务内部发生了什么。不过，Kubernetes 日志与传统服务器、虚拟机上的日志有几点不同。

- **Kubernetes 采集的日志不是应用直接提供的，而是由容器引擎或容器运行时提供的。** 这些日志由 [kubelet](https://kubernetes.io/docs/reference/command-line-tools-reference/kubelet/) 捕获，它是安装在每个节点上的 agent。默认情况下，即使 pod 已终止，kubelet 仍会把日志留在节点上。因此，配置日志轮转机制、避免节点资源被撑爆就非常关键。
- **你可以用 [`kubectl log`](https://www.ibm.com/docs/en/fci/1.1.0?topic=kubernetes-viewing-log-files-in) 命令查看 pod 的日志。** 但这类日志只是执行命令那一刻的快照。实际上你需要的，是一个能先采集日志、之后再深入分析的 backend。
- **Kubernetes 涉及多种类型的日志，即应用日志、控制面日志和[事件](https://kubernetes.io/docs/reference/kubernetes-api/cluster-resources/event-v1/)。** 后者其实是 Kubernetes 的一种对象，用来呈现节点与 pod 内部发生了什么，通常还伴随一些日志来补充事件的输出信息。

尽管 Kubernetes 日志与传统日志存在这些差异，为 Kubernetes 集群搭建日志方案、优化其运行表现依然很重要。在动手把 Grafana Loki 装进集群之前，有必要先了解 Loki 这个日志聚合组件提供的几种部署模式，这样才能理解各自的优缺点。

## Loki 部署模式

Loki 有三种[部署模式](https://grafana.com/docs/loki/latest/fundamentals/architecture/deployment-modes/)可选。大体上，这些模式让 DevOps 团队自己掌控 Loki 如何伸缩。

- **单体模式（Monolithic mode）**：顾名思义，该模式下所有 [Loki 组件](https://grafana.com/docs/loki/latest/fundamentals/architecture/components/)——distributor、ingester、ruler、querier 和 query frontend——都以单个二进制或单个进程的形式跑在一个容器里。这种做法的优点是部署与配置都简单，适合想先试试 Loki 的人。对于读写量[每天不超过 100GB](https://grafana.com/docs/loki/latest/fundamentals/architecture/deployment-modes/) 的场景也够用。
- **微服务模式（Microservices mode）**：该模式允许你把每个 Loki 组件当作独立目标来管理，团队因此能对伸缩性拥有最大控制权。不出所料，这种方案让 Loki 能处理海量日志，适合大型项目。但更强的日志处理能力，代价是更高的复杂度。
- **可伸缩模式（Scalable mode）**：该模式让 Loki 可以扩展到每天数 TB 的日志量。做法是把读路径与写路径拆成独立的微服务，于是能按需轻松扩缩容。此外，读写目标分离还能把 Loki 的性能提升到单体方案难以达到的水平。但要注意，该模式需要一个负载均衡器或 gateway 来管理读写节点之间的流量。可以想见，可伸缩部署模式适合那些每天要处理大量日志的日志方案场景。

本教程会使用可伸缩模式，这样你能看到把 Loki 用于处理大量日志有多简单。

接下来进入正题：如何真正用 Grafana Loki、Grafana 和 Grafana Agent 查询 Kubernetes 日志。

## 用 Grafana LGTM Stack 在 Kubernetes 中搭建日志方案

Grafana LGTM Stack（Loki 负责日志，Grafana 负责可视化，Tempo 负责追踪，Mimir 负责指标）是一套完整的开源可观测性生态。本教程会用到以下组件：

- **[Grafana Loki](https://grafana.com/oss/loki/)**：Loki 是一个受 Prometheus 启发、可水平扩展、高可用、多租户的日志聚合系统。正因如此，你可以把 Loki 看作这套部署的心脏，它负责处理日志。
- **[Grafana](https://grafana.com/?pg=blog&plcmt=body-txt)**：Grafana 是领先的开源可视化工具。本教程会用 Grafana 面板来可视化日志、执行查询和设置告警。
- **[Grafana Agent](https://grafana.com/docs/tempo/latest/configuration/grafana-agent/)**：你可以把 Grafana Agent 看作 LGTM Stack 的遥测采集器。虽然这里只用它采集日志，但 Grafana Agent 也以能采集应用与服务的指标、追踪而闻名。

### 前置条件

要完成这套分步教程，你需要：

1. 一个带控制面、且至少有两个 worker 节点的 Kubernetes 集群，这样才能看到 Loki 在可伸缩模式下的工作方式
2. 一台已安装并配置好 [kubectl](https://kubernetes.io/docs/tasks/tools/) 与 [Helm](https://helm.sh/docs/intro/install/) 的本地机器

### 用 Helm 部署 Loki 和 Grafana Agent

在本地机器上，用下面的命令添加 Grafana 的 Helm chart 仓库：

```
helm repo add grafana https://grafana.github.io/helm-charts
"grafana" has been added to your repositories
```

用下面的命令更新 Helm chart：

```
helm repo update
Hang tight while we grab the latest from your chart repositories...
...Successfully got an update from the "grafana" chart repository
Update Complete. ⎈Happy Helming!⎈
```

继续之前，先花点时间看看 Loki 有哪些可用 chart：

```
helm search repo loki
NAME                            CHART VERSION   APP VERSION     DESCRIPTION
grafana/loki                    4.7.0           2.7.3           Helm chart for Grafana Loki in simple, scalable...
grafana/loki-canary             0.10.0          2.6.1           Helm chart for Grafana Loki Canary
grafana/loki-distributed        0.69.6          2.7.3           Helm chart for Grafana Loki in microservices mode
grafana/loki-simple-scalable    1.8.11          2.6.1           Helm chart for Grafana Loki in simple, scalable...
grafana/loki-stack              2.9.9           v2.6.1          Loki: like Prometheus, but for logs.
grafana/fluent-bit              2.3.2           v2.1.0          Uses fluent-bit Loki go plugin for gathering lo...
grafana/promtail                6.9.0           2.7.3           Promtail is an agent which ships the contents o...
```

可以看到可选方案不少。本例中最佳选择是 `grafana/loki`。（`grafana/loki-simple-scalable` 已[被废弃](https://github.com/grafana/helm-charts/tree/main/charts/loki-simple-scalable)。）

接下来安装 `grafana/loki` chart。为日志栈单独建一个环境是良好实践，这样你能更精细地控制权限，也有助于把资源消耗管住。创建一个名为 `loki` 的新命名空间：

```
kubectl create ns loki
```

Loki 需要一个兼容 S3 的对象存储来保存 Kubernetes 集群日志。为简化操作，本教程用 [MinIO](https://min.io/)。要启用它，需要修改 Loki 的 Helm chart values 文件。

新建一个名为 `values.yml` 的文件，把下面的配置粘进去：

```
minio:
  enabled: true
```

保存后在 `loki` 命名空间里安装 `grafana/loki`：

```
helm upgrade --install --namespace loki logging grafana/loki -f values.yml --set loki.auth_enabled=false
```

输出应该类似这样：

```
Release "logging" does not exist. Installing it now.
NAME: logging
LAST DEPLOYED: Mon Feb 27 09:22:00 2023
NAMESPACE: loki
STATUS: deployed
REVISION: 1
NOTES:
***********************************************************************
 Welcome to Grafana Loki
 Chart version: 4.4.0
 Loki version: 2.7.0
***********************************************************************

Installed components:
* grafana-agent-operator
* gateway
* minio
* read
* write
* backend
```

该命令会用你改过的本地 chart 安装 Loki、Grafana Agent Operator 和 MinIO。为简化教程，这里用 `--set loki.auth_enabled=false` 避免为 [Grafana Loki 认证](https://grafana.com/docs/loki/latest/operations/authentication/)额外配置代理。

Loki 和 Grafana Agent 装好之后，下一步是搭 Grafana 前端。

### 用 Helm 部署 Grafana

Grafana 是一个强大的平台，能创建查询、设置告警、查看日志和指标等等。既然你已经添加了对应的 Helm chart，就可以在 `loki` 命名空间里安装 Grafana：

```
helm upgrade --install --namespace=loki loki-grafana grafana/grafana
```

要确认日志栈各组件（Loki、Agent、Grafana）都装好了，可以用下面的命令：

```
kubectl get all -n loki
```

输出应该类似下面这样：

```
NAME                                                READY   STATUS  RESTARTS    AGE
pod/logging-minio-0                                 1/1     Running   1 (155m ago)   40h
pod/logging-grafana-agent-operator-5c8d7bbfd9-g7m2c   1/1   Running   1 (155m ago)   40h
pod/loki-grafana-79bc49978f-9cffd                   1/1     Running   1 (155m ago)   40h
pod/logging-loki-logs-5d9xg                         2/2     Running   2 (155m ago)   40h
pod/logging-loki-logs-97786                         2/2     Running   2 (155m ago)   40h
pod/logging-loki-logs-8n22r                         2/2     Running   2 (155m ago)   40h
pod/loki-gateway-5c778d6557-jfxjj                   1/1     Running   0             18m
pod/loki-canary-xpp6v                               1/1     Running   0             18m
pod/loki-read-575457cc44-85kdb                      1/1     Running   0             18m
pod/loki-read-575457cc44-lnbh8                      1/1     Running   0             18m
pod/loki-backend-1                                  1/1     Running   0             18m
pod/loki-backend-0                                  1/1     Running   0             18m
pod/loki-read-575457cc44-jldvt                      1/1     Running   0             18m
pod/loki-backend-2                                  1/1     Running   0             18m
pod/loki-write-2                                    1/1     Running   0             18m
pod/loki-canary-wv5x5                               1/1     Running   0             16m
pod/loki-canary-qjjgn                               1/1     Running   0             16m
pod/loki-write-1                                    1/1     Running   0             16m
pod/loki-write-0                                    1/1     Running   0             15m

NAME                            TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)           AGE
service/loki-write-headless     ClusterIP   None                  3100/TCP,9095/TCP   40h
service/loki-read-headless      ClusterIP   None                  3100/TCP,9095/TCP   40h
service/loki-grafana            ClusterIP   10.43.68.47           80/TCP              40h
service/logging-minio-console   ClusterIP   10.43.86.206          9001/TCP            40h
service/logging-minio           ClusterIP   10.43.94.154          9000/TCP            40h
service/logging-minio-svc       ClusterIP   None                  9000/TCP            40h
service/loki-backend-headless   ClusterIP   None                  3100/TCP,9095/TCP   18m
service/loki-backend            ClusterIP   10.43.114.191         3100/TCP,9095/TCP   18m
service/loki-gateway            ClusterIP   10.43.138.230         80/TCP              40h
service/loki-canary             ClusterIP   10.43.85.250          3500/TCP            40h
service/loki-read               ClusterIP   10.43.69.223          3100/TCP,9095/TCP   40h
service/loki-memberlist         ClusterIP   None                  7946/TCP            40h
service/loki-write              ClusterIP   10.43.39.76           3100/TCP,9095/TCP   40h

NAME                            DESIRED   CURRENT   READY   UP-TO-DATE   AVAILABLE   NODE SELECTOR   AGE
daemonset.apps/logging-loki-logs   3        3       3       3           3                     40h
daemonset.apps/loki-canary      3        3       3       3           3                     40h

NAME                                            READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/logging-grafana-agent-operator   1/1    1           1           40h
deployment.apps/loki-grafana                    1/1     1           1           40h
deployment.apps/loki-gateway                    1/1     1           1           40h
deployment.apps/loki-read                       3/3     3           3           18m

NAME                                                        DESIRED   CURRENT   READY   AGE
replicaset.apps/logging-grafana-agent-operator-5c8d7bbfd9   1       1         1       40h
replicaset.apps/loki-grafana-79bc49978f                     1       1         1       40h
replicaset.apps/loki-gateway-5c778d6557                     1       1         1       18m
replicaset.apps/loki-gateway-5d69c5f585                     0       0         0       40h
replicaset.apps/loki-read-575457cc44                        3       3         3       18m

NAME                            READY   AGE
statefulset.apps/logging-minio   1/1     40h
statefulset.apps/loki-backend   3/3     18m
statefulset.apps/loki-write     3/3     40h
```

现在日志栈各组件都已就位。接下来把 Loki 配置成 Grafana 的数据源，这是可视化 Kubernetes 日志的必要前提。

![可伸缩模式下的一次写入与一次查询：Grafana Agent 把 Pod 日志推到 gateway，gateway 转发给 write 落进 MinIO；查询时 gateway 转发给 read，read 从 MinIO 取回 chunk。](/images/posts/grafana/1160-how-to-collect-and-query-kubernetes-logs-with-grafana-loki-grafana-and-grafana-agent/01-deploy-topology.svg)

## 在 Grafana 中配置数据源

要访问 Grafana UI，先取安装时创建的访问 token：

```
kubectl get secret --namespace loki loki-grafana -o jsonpath="{.data.admin-password}" | base64 --decode ; echo
```

把 token 抄到安全的地方，稍后要用。接着把 Grafana 的流量转发到你本地机器：

```
kubectl port-forward --namespace loki service/loki-grafana 3000:80
```

现在在浏览器里打开 `http://localhost:3000`，用户名填 `admin`，密码填刚才那个访问 token。

进入主页后，点击 **Data Sources**。

往下滚到 Loki 并点击它，把它添加为数据源。

接下来这个界面很关键。你需要填 Grafana 访问 Loki 后端所用的 URL。这个 URL 必须是完全限定域名（FQDN），格式为 `<service-name>.<namespace-of-the-service>.svc.cluster.local`。

在本教程中，这个 URL 是 `http://loki-gateway.loki.svc.cluster.local`。填好 URL 后，其余字段保持默认，点击 **Save and test**。如果看到「Data source connected and labels found」，就说明一切正常。

> 💡 **译注**：这里必须填 gateway 的 Service 而不是 `loki-read` 或 `loki-write`，是因为可伸缩模式把读路径和写路径拆成了两套目标，二者语义不同：写入要按 hash ring 分片到多个 write 副本，查询要并行扫描多个 read 副本。gateway（nginx）正是那个按 URL 前缀把请求分流到 read/write 的入口，绕过它就等于自己承担分流逻辑。用 `<svc>.<ns>.svc.cluster.local` 这种 FQDN 而不是 ClusterIP，则是为了让配置在 Pod 重建、IP 变化后依然有效。

Loki 配置成 Grafana 数据源之后，你就可以在 UI 里管理日志了。

## 在 Grafana 中管理日志

本节会讲如何用 Grafana Loki 查询日志、从日志生成指标，最后基于指标设置告警。

### 如何在 Grafana 中查询日志

在 Loki 里，你用 [LogQL](https://grafana.com/docs/loki/latest/logql/) 这个受 [PromQL](https://prometheus.io/docs/prometheus/latest/querying/basics/) 启发的查询语言，通过 Kubernetes 标签与标签选择器来选定特定的日志流。此外，LogQL 支持两类查询：[日志查询](https://grafana.com/docs/loki/latest/logql/log_queries/)和[指标查询](https://grafana.com/docs/loki/latest/logql/metric_queries/)。

先从日志查询开始。点击左侧的指南针图标进入 Grafana Explore 视图。默认选中的是 **Query Builder**，它的目的是让不熟悉 LogQL 语法的用户更容易构建查询。不过本教程要用 LogQL，所以点开 **Code** 标签页。

本教程会使用 `{label="label selector"}`，这是较简单的 LogQL 表达式之一。为验证它，我们将查询标准错误流 `stderr` 的日志输出，因为这样后面创建指标和告警会更容易。

在 **Label browser** 输入框里粘贴下面这段 LogQL：

```
{stream="stderr"} |= ``
```

先别管 `|=` 这个正则管道，稍后会讲。现在直接点右上角的 **Run query** 按钮。输出应该类似下面这样。

顶部会显示日志量，底部是实际的日志内容，效果等同于使用 `kubectl logs` 命令。另外顶部还有一个帮助框，解释所用的 LogQL 代码。

上面的界面只展示了 [Grafana Explore](https://grafana.com/docs/grafana/latest/explore/) 能力的一小部分。你可以添加更多查询、查看查询历史、自定义视图等等。

在 Grafana Explore 里还能做另一件事：执行指标查询。这类查询让你把日志画成图表，便于更容易地发现规律。

### 如何在 Grafana 中执行指标查询

先回顾上一节用到的代码：

```
{stream="stderr"} |= ``
```

还记得你略过了正则表达式 `|=`。在 LogQL 里，你可以用管道接正则来过滤日志。例如，下面这个查询只会取 `stderr` 流里包含 `level=error` 的日志：

```
{stream="stderr"} |= `level=error`
```

管道查询与正则表达式的能力让你可以构造复杂查询，但它们仍然只是日志查询。要得到指标查询，你需要用一个能「量化某个条件出现次数」的函数。

看看下面这段代码：

```
count_over_time({stream="stderr"} |= `level=error` [5m])
```

如你所料，`count_over_time` 的作用是统计日志查询在一段时间内的出现次数——本例中是每五分钟一次。

试一下：把上面的代码填进 **Label browser** 输入框，点 **Run query**。结果应该类似下面这样。

顶部会简要解释 LogQL 代码，底部把日志画成折线图。这个例子显示三条线，对应三个 `loki-read` pod 中的错误。

和之前一样，你可以按自己的喜好自定义这个视图。也可以点 **Add to dashboard** 按钮把这个面板加进面板库。

### 如何基于日志设置告警

Grafana 最有用的特性之一是它强大的[告警系统](https://i.imgur.com/OuxS1gF.png)。要设置告警，点击左侧的铃铛图标进入 **Alerting** 视图。

接着点击 **New alert rule** 按钮，会进入一个和 Explore 类似的界面。你在这里用上一节相同的 LogQL 查询来设置告警。代码的简要解释和从指标查询得到的图表都会再次出现。不过你会注意到还多了一条红色水平线，这条线对应触发告警的阈值。

把阈值设为 400 之后，本例中只有蓝线代表的那个 pod 会触发告警。

往下滚，你会看到还有很多其他选项可以配置告警，包括通知。

## 结语

Kubernetes 改变了云原生开发；但这个体系的一个短板是，它不提供[日志的原生存储方案](https://kubernetes.io/docs/concepts/cluster-administration/logging/)。

本教程用一个可伸缩部署模式下的 Grafana Loki，走通了为 Kubernetes 搭建开源日志方案的全流程。也演示了如何用 Grafana 不仅可视化日志，还通过创建查询、关联指标、基于日志建立告警，来拓展你对日志数据的理解。

---

## 总结

- **K8s 日志的采集点只有一个：节点上的容器日志文件。** kubelet 负责落盘与轮转，容器重启或 Pod 删掉后文件仍在节点上——所以「采集」这件事必须由 DaemonSet 类的 agent 完成，而不是应用自己 push。
- **部署模式要按日写入量选。** 100GB/天以内用单体模式成本最低；再往上选可伸缩模式，但要接受多一个 gateway 与读写两套目标带来的运维复杂度。
- **MinIO 不是可选项而是依赖。** Loki 只索引标签、把压缩后的 chunk 存对象存储，所以 S3 兼容存储是必需品；生产上应换成真正的对象存储并开启多副本。
- **数据源填 gateway 的 FQDN。** 这是可伸缩模式的流量入口；填错成 read 或 write 的 Service，写路径会失败或查询只能看到一部分数据。
- **LogQL 的日志查询与指标查询是同一条管道的两个出口。** 加上 `|=` 是过滤，套上 `count_over_time()`、`rate()` 之类的聚合函数就变成可画图、可告警的时序，这也是「从日志直接长出 SLO」的路径。
- 一句话：Loki 的价值不在「能存日志」，而在「用标签索引把日志查询成本压到和指标查询同一量级」。
