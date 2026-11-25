# Kubernetes 日志记录最佳实践

> 原文标题：Kubernetes logging best practices
> 原文链接：https://www.cncf.io/blog/2023/07/03/kubernetes-logging-best-practices/
> 发布日期：2023-07-03
> 原文作者：Selvam R（DevOps Engineer，KCD Chennai Blogathon 获奖者）

---

## 核心要点

- 容器日志的生命周期只有三站：容器运行时写到节点上的 `/var/log/containers`、由以 DaemonSet 方式运行的采集代理（Fluentd / Fluent Bit / Logstash）tail 并富化，最后转发到 Elasticsearch、Splunk、Kafka 一类的集中后端。
- 集中式日志是排障的前提：Kubernetes 的组件日志分散在 API server、kubelet、容器运行时与业务 Pod 里，「多副本 + 经常重建」让 `kubectl logs` 只能覆盖单点与当下。
- 落盘前必须做的三件事：开启日志轮转（否则节点磁盘撑满会被 kubelet 驱逐）、改用 JSON 结构化输出、在日志里带上时间戳 / 主机名 / 请求 ID 以便关联。
- 敏感信息要「不写」而不是「写完再遮」；确需出现在日志里的 PII，用 `priv` 或 `****` 这类统一格式打标掩码。
- 多 Pod 排障用 Kubetail / Stern / Kail 替代原生 `kubectl logs`，查 Loki 里的历史日志用 Logcli；控制面组件（API server、controller manager、scheduler、etcd）的 Pod 都在 `kube-system` 命名空间，可以直接按 `<组件>-<节点名>` 的模式 tail。

## 导读

这篇文章回答一个很朴素但经常被做错的问题：在 Kubernetes 上，日志到底该按什么姿势采、怎么存、怎么看。作者先把日志的产生与采集链路讲清楚（容器运行时写盘 → 节点上的采集 DaemonSet → 集中后端），再给出九条可以逐条落地的实践，最后用一组 `kubetail` 命令示范多 Pod 与控制面组件的日志查看方式。它不涉及指标与链路追踪，是一份纯粹的「日志卫生」清单——尤其在磁盘轮转和敏感信息两处，踩坑成本最高。

---

## 什么是 Kubernetes 日志？

Kubernetes 日志指的是对 Kubernetes 集群及其上运行的应用所产生的日志数据进行捕获与存储的过程。这些数据包含应用性能、错误、告警以及其他事件的信息。Kubernetes 日志对于分布式系统的调试与排障至关重要，开发者、运维人员和安全团队都依赖它来监控并维持应用的健康状态。

## Kubernetes 日志是怎么工作的？

Kubernetes 日志由集群的多个组件产生，包括 Kubernetes API server、kubelet、容器运行时，以及跑在集群上的应用。这些日志由一个以 Kubernetes Pod 形式运行的日志代理采集并聚合，再发送到集中位置做存储与分析。

> 💡 **译注**：这里容易误解的一点是「日志代理跑成 Pod」——它通常是 **DaemonSet**，保证每个节点上一个副本，因为日志文件只存在于产生它的那个节点上。如果代理本身是普通 Deployment，副本数少于节点数，就会有节点的日志永远采不到；这也是为什么排查「某些 Pod 没日志」时，第一步应该看采集 DaemonSet 的副本数是否等于节点数。

Kubernetes 中最常用的日志代理是 Fluentd，它是一个开源的数据收集器，可以采集、转换日志数据并转发到多种目标，包括 Elasticsearch、Splunk 和 Kafka。其他常用的日志代理还有 Logstash 和 Fluent Bit。

下图是使用 Fluentd 做日志采集的流程示意：

{{< figure src="/images/posts/cncf/444-kubernetes-logging-best-practices/01-logging-pipeline.svg"
    caption="容器日志先由运行时写到节点上的 /var/log/containers，节点上的 Fluentd（DaemonSet）tail 这些文件、补充 Pod 元数据后转发到集中式后端；应用侧只需要把结构化日志打到 stdout/stderr。" >}}

**Kubernetes 日志的最佳实践：**

以下是在 Kubernetes 环境中做日志记录的一些最佳实践：

1. 使用集中式日志方案 —— 集中式日志方案让你能在一个中心位置存储和分析日志，排障和监控应用性能都会更容易。Elasticsearch、Splunk 和 Loggly 是配合 Kubernetes 使用的常见集中式日志方案。

2. 实施日志轮转 —— 日志轮转是指删除或归档旧日志，避免磁盘空间被写满的过程。为 Kubernetes 日志配置轮转是必需的，否则磁盘迟早会用尽。

3. 使用结构化日志 —— 结构化日志以结构化的方式格式化日志消息，让日志数据的搜索、过滤和分析都更容易。用 JSON 或其他结构化格式替代纯文本，从中提取信息会方便得多。

4. 避免记录敏感信息 —— 不要在 Kubernetes 日志里记录密码、API key 以及其他凭据这类敏感信息。这些信息应该改用环境变量或 Secret 安全存放。

5. 带上上下文信息 —— 在日志里加入时间戳、主机名、请求 ID 这类上下文信息，能让日志事件的关联和问题排查容易得多。

6. 为隐私信息打标：
   为保证敏感数据的安全与隐私，建议对日志中出现的敏感信息打标或掩码。可以用 `priv` 或 `****` 这类统一格式来标识并遮蔽密码、信用卡号、个人可识别信息（PII）等敏感数据。

7. 使用不同的日志级别：
   使用不同的日志级别，可以按严重程度或重要性给日志消息分类。常见级别包括 DEBUG、INFO、WARNING、ERROR 和 CRITICAL。在排障和调试时，借助合适的级别可以按重要性过滤并排序日志消息。

8. 把日志流式发送到日志服务器：
   不要只依赖本地日志文件，建议把日志流式发送到集中式日志服务器或日志管理系统。这样日志会被集中采集和存储，搜索、分析以及更长时间的保留都更容易。常用的日志服务器与管理系统包括 Elasticsearch、Splunk 和 Graylog。

9. 启用日志轮转：
   配置日志轮转，避免日志文件无限增长、占用过多磁盘空间。通过设置轮转参数，你可以控制日志文件大小、保留的文件数量以及轮转频率。这样日志会被高效管理，磁盘空间问题也就不会出现。

`kubectl logs` 是 Kubernetes 里获取日志的标准命令，但除此之外还有若干开源 CLI 工具提供了额外的功能和更强的日志采集能力。其中之一是 kubetail，它允许你同时 tail 多个 Pod 的日志。以下是一些可以在 Kubernetes 中用于日志采集的开源 CLI 工具：

1. **Kubetail：**
   Kubetail 是一个简单的工具，可以 tail Kubernetes 集群内多个 Pod 的日志。它把多个 Pod 的日志聚合起来流式输出到你的终端，让你能一次查看来自多个来源的实时日志。在排查分布式系统或跨多个 Pod 观察应用行为时，Kubetail 特别好用。

2. **Stern：**
   Stern 是另一个专为 Kubernetes 设计的强大日志 tail 工具。它可以 tail 集群内多个 Pod 和容器的日志，并提供带颜色的输出便于区分。Stern 还支持基于正则的过滤，方便你把注意力集中在特定的日志消息或模式上。

3. **Kail：**
   Kail 是一个 CLI 工具，可以从集群内多个 Pod 流式传输并 tail 日志。它支持原始格式和 JSON 格式的日志输出，能适应不同场景。Kail 还提供按标签或命名空间过滤日志的选项，方便你按需收窄日志输出范围。

4. **Logcli：**
   Logcli 是 Loki 生态的一部分，提供一个命令行界面来查询存放在 Loki（一个可水平扩展的日志聚合系统）中的日志。它允许你按多种参数检索日志，包括标签、时间范围和日志级别。如果你用的是基于 Loki 的集中式日志方案，Logcli 能帮你高效地查询与分析日志。

这些开源 CLI 工具为 Kubernetes 中的日志采集与分析提供了额外的功能和灵活性。你可以根据具体需求，选择最适合自己、且能与现有日志基础设施良好集成的工具。

请注意，使用任何第三方工具时，都要确保来源可信，并查阅其文档了解安装与使用说明。

在 Kubernetes 环境里检查日志有很多命令可用。下面列出配合 kubetail 查看 Kubernetes 日志的一组命令：

1. Tail 指定 Pod 的日志：

这条命令会流式输出并显示指定 Pod 的日志。你也可以写上多个 Pod 名，同时 tail 多个 Pod 的日志。

```bash
kubetail <pod-name>
```

2. Tail 匹配某个标签选择器的 Pod 日志：

这条命令会流式输出并显示所有匹配该标签选择器的 Pod 的日志。

```bash
kubetail -l <label-selector>
```

3. Tail 指定命名空间内 Pod 的日志：

这条命令会流式输出并显示指定命名空间内所有 Pod 的日志。

```bash
kubetail -n <namespace>
```

4. 用通配符表达式 tail 多个 Pod 的日志：

这条命令允许你指定多个 Pod 名，或用通配符表达式来 tail 多个 Pod 的日志。例如：

```bash
kubetail my-app-*
```

这会 tail 所有以 `my-app-` 开头的 Pod 的日志。

5. 在日志输出中带上时间戳：

这条命令会显示带时间戳的日志，让你看到日志消息是何时产生的。

```bash
kubetail -t <pod-name>
```

6. 停止 tail 指定 Pod 的日志：

这条命令会停止流式输出并显示指定 Pod 的日志。

```bash
kubetail --stop <pod-name>
```

以上是配合 kubetail 在 Kubernetes 集群中高效 tail 多个 Pod 日志的一些常用命令。使用之前请先安装并配置好 kubetail，安装说明与其他特性请参考 kubetail 的文档。

使用 kubetail 时，你也可以通过指定 Pod 名来查看 Kubernetes 控制面组件的日志。以下是查看几个常用控制面组件日志的方式：

1. 查看 Kubernetes API server 的日志：

把 `<node-name>` 替换为 API server Pod 所在节点的实际名称。这条命令会 tail API server 的日志。

```bash
kubetail -n kube-system kube-apiserver-<node-name>
```

2. 查看 Kubernetes controller manager 的日志：

把 `<node-name>` 替换为 controller manager Pod 所在节点的名称。这条命令会 tail controller manager 的日志。

```bash
kubetail -n kube-system kube-controller-manager-<node-name>
```

3. 查看 Kubernetes scheduler 的日志：

把 `<node-name>` 替换为 scheduler Pod 所在节点的名称。这条命令会 tail scheduler 的日志。

```bash
kubetail -n kube-system kube-scheduler-<node-name>
```

4. 查看 etcd 集群的日志：

把 `<node-name>` 替换为 etcd Pod 所在节点的名称。这条命令会 tail etcd 集群的日志。

```bash
kubetail -n kube-system etcd-<node-name>
```

记得把 `<node-name>` 替换成对应控制面组件 Pod 实际所在的节点名。`-n kube-system` 参数用于指定控制面组件通常部署的命名空间。

通过 tail 这些控制面组件的日志，你可以监控它们的活动、发现异常或错误，并深入了解 Kubernetes 集群的行为。

## 结论

Kubernetes 日志是在 Kubernetes 上运行应用的关键一环。集中式日志方案、日志轮转、结构化日志、避免敏感信息、带上上下文信息，都是 Kubernetes 环境中日志记录的优秀实践。遵循这些实践，你的 Kubernetes 日志会被安全地存储、易于搜索与分析，并能帮你快速定位问题。

---

## 总结

- **链路只有三段，责任要分清**：容器只管把结构化日志写到 stdout/stderr；kubelet 与容器运行时负责落盘与轮转；采集代理（DaemonSet）负责 tail、富化、转发。哪一段没配好，都表现为「后端查不到日志」。
- **轮转是硬要求，不是优化项**。节点磁盘被日志写满会直接触发 kubelet 的磁盘压力驱逐，影响的是整台节点上的所有 Pod，而不仅仅是你自己的应用。
- **结构化 + 上下文决定可用性**。纯文本日志在多副本、多服务的分布式系统里几乎无法关联；JSON 加上时间戳、主机名、请求 ID，才能把一次请求在各服务间的日志串起来。
- **敏感信息的安全边界在写入侧**。「不记录」永远优于「记录后掩码」，因为掩码一旦漏掉某个字段，泄露就已经发生了；确实要出现在日志里的 PII 才用 `priv` / `****` 统一打标。
- **查看工具按场景选**：实时 tail 多 Pod 用 Kubetail / Stern / Kail；查历史与按标签检索用 Logcli（Loki）；控制面排障按 `<组件>-<节点名>` 定位到 `kube-system` 里的具体 Pod。
- **这篇是「日志卫生」清单，不含可观测性的另外两条腿**。指标与链路追踪需要另外的方案，日志只解决「发生了什么」这一层。
