# Grafana Labs 如何把 Loki 与 Kubernetes Events 有效配对

> 原文标题：How Grafana Labs Effectively Pairs Loki and Kubernetes Events
> 原文链接：https://grafana.com/blog/how-grafana-labs-effectively-pairs-loki-and-kubernetes-events/
> 发布日期：2019-08-22

---

## 核心要点

- Kubernetes 只把 Events 保留 **1 小时**（为了减轻 etcd 压力），所以故障复盘时它往往已经消失；把 Events 写进 Loki 才能长期留存并按标签查询。
- 落地方案不是给 Promtail 加新 source，而是复用 Heptio 的 **eventrouter**：把集群 Events 以 JSON 打进 stdout，再由 Promtail 抓取。
- Promtail 的 **pipeline stages** 负责把 `event.metadata.namespace` 抽成 Loki label，于是 `{name="eventrouter"}` 之外还能按 namespace 切片查询。
- namespace 提取配置只有 9 行，却是「日志变结构化、可检索」的关键一步；代价是索引随 namespace 数量增长，取值过多的场景要当心基数。
- 遗留问题在展示层而非存储层：2019 年的 Explore 对整块 JSON 日志渲染体验很差，作者把它列为下一步改进项。

## 导读

这篇文章回答一个很具体的问题：生产事故复盘时最缺的那份证据——Kubernetes Events——怎么才能不丢。答案是把它当普通日志灌进 Loki，借助 eventrouter 采集、借助 Promtail 打标签，从而在 Grafana 里按时间与 namespace 检索。读完你会拿到一条可直接照抄的采集链路、一段可复制粘贴的 pipeline 配置，以及一个清醒的认知：真正的瓶颈在 UI 如何呈现 JSON 日志，而不在存储能塞多少条 Events。

---

我们在 Grafana Labs 内部铺开 [Loki](https://grafana.com/oss/loki?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text) 之后，想要的日志就不只是普通应用日志了。特别是在排查由配置、[Kubernetes](https://kubernetes.io/) 或节点重启引起的中断时，我们发现 Kubernetes events 极其有用。

## 工作原理

Kubernetes 的 events 特性让你能看到集群里的所有变更，只要把它们取出来就能得到一个简单概览：

```
➜  ~ kc get events
LAST SEEN   TYPE  REASON            KIND      MESSAGE
38m       Normal   Killing          Pod       Killing container with id docker://grafana:Need to kill Pod
38m       Normal   SuccessfulDelete ReplicaSet   Deleted pod: grafana-54f599867-xqdw7
38m       Normal   Scheduled        Pod       Successfully assigned default/grafana-5c6c645897-s4c2b to gke-ops-tools1-gke-u-ops-tools1-gke-u-14d4793c-6kc4
38m       Normal   Pulling          Pod       pulling image "grafana/grafana-dev:master-d54851f8e21347da81a74b60bae0601d53184439"
38m       Normal   Pulled           Pod       Successfully pulled image "grafana/grafana-dev:master-d54851f8e21347da81a74b60bae0601d53184439"
38m       Normal   Created          Pod       Created container
38m       Normal   Started          Pod       Started container
14m       Normal   Killing          Pod       Killing container with id docker://grafana:Need to kill Pod
38m       Normal   SuccessfulCreate ReplicaSet   Created pod: grafana-5c6c645897-s4c2b
14m       Normal   SuccessfulDelete ReplicaSet   Deleted pod: grafana-5c6c645897-s4c2b
14m       Normal   Scheduled        Pod       Successfully assigned default/grafana-844858cf5f-fqhn6 to gke-ops-tools1-gke-u-ops-tools1-gke-u-14d4793c-ks8l
14m       Normal   Pulling          Pod       pulling image "grafana/grafana-dev:master-81c42fc912cba9c3e553d5ac433147a04638a045"
14m       Normal   Pulled           Pod       Successfully pulled image "grafana/grafana-dev:master-81c42fc912cba9c3e553d5ac433147a04638a045"
14m       Normal   Created          Pod       Created container
14m       Normal   Started          Pod       Started container
14m       Normal   SuccessfulCreate ReplicaSet   Created pod: grafana-844858cf5f-fqhn6
38m       Normal   ScalingReplicaSet   Deployment   Scaled up replica set grafana-5c6c645897 to 1
38m       Normal   ScalingReplicaSet   Deployment   Scaled down replica set grafana-54f599867 to 0
14m       Normal   ScalingReplicaSet   Deployment   Scaled up replica set grafana-844858cf5f to 1
14m       Normal   ScalingReplicaSet   Deployment   Scaled down replica set grafana-5c6c645897 to 0
```

它也会记录节点何时失去响应、某个 Pod 何时被杀掉以及被杀的原因。

## Grafana Labs 如何配对 Loki 与 Kubernetes Events

最近一次排查[我们的那次生产环境中断](https://grafana.com/blog/2019/07/24/how-a-production-outage-was-caused-using-kubernetes-pod-priorities/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)时，Kubernetes events 确实派上了用场：

```
15m 15m 1 ingester-6f9b57ccbd-rq9qs.15b2d20d55e14865 Pod Normal Preempted default-scheduler by /querier-9467b8d85-7kwf5 on node gke-us-central1-us-central1-bigger-no-6dc155a4-jsqx
```

把 events 持久化并支持查询很重要，但不幸的是 Kubernetes 为了减少 etcd 压力只保留 **1 小时**的 events。而 Loki 恰恰很适合存储和查询这类事件。

我开始探索 Grafana Labs 能把 events 送进 Loki 的各种方式，包括往 Promtail 自身加一个 source。幸运的是，我发现 2018 年被 [VMware 收购](https://ir.vmware.com/overview/press-releases/press-release-details/2018/VMware-to-Acquire-Heptio-to-Accelerate-Enterprise-Adoption-of-Kubernetes--On-Premises-and-across-Multi-Cloud-Environments/default.aspx)的 Heptio 早就为这个场景造好了 [eventrouter](https://github.com/heptiolabs/eventrouter)——从 Kubernetes 抽取 events 并发送给第三方服务。

eventrouter 的一个好处是可插拔，你可以自己写一个 *Loki sink*。但也可以把 events 以 JSON 写到 stdout，再用 Promtail 去抓，我走的就是这条路。

下图是这条采集链路：eventrouter 订阅集群 Events 并转成 JSON 行输出，Promtail 读文件、打标签后推给 Loki，最后在 Grafana 里查询。

![Events 从 kube-apiserver 到 Grafana 的四段链路：eventrouter 负责订阅与转 JSON，Promtail 负责尾随、pipeline 打标签与推送，Loki 负责索引标签与存储日志块。](/images/posts/grafana/247-how-grafana-labs-effectively-pairs-loki-and-kubernetes-events/01-flow.svg)

部署 eventrouter 之后，用 `{name=’eventrouter’}` 查询就能在 Kubernetes 里看到 events，非常简单。但随后我注意到 events 数量太多，于是决定至少应该能按 namespace 选择或排序 events。

为此，我利用 Promtail 的 [pipeline 配置](https://grafana.com/docs/loki/latest/clients/promtail/pipelines?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)，把 namespace 作为额外的 label 加到发往 Loki 的日志上：

```
- match:
  selector: '{name="eventrouter"}'
  stages:
  - json:
      expressions:
        namespace: event.metadata.namespace
  - labels:
    namespace: ""
```

这段配置会从 event 的 JSONPath 中取出 namespace，并把它加成 label。

结果是，我可以只查 *grafana-com* 这个 namespace 里的全部 events，查询形如 `{name="eventrouter", namespace="grafana-com"}`，其余命名空间的事件直接不进入候选集。

> 💡 **译注**：这里的关键是「label 决定索引，正文决定存储」。Loki 只为 label 建索引，日志行本身压进 chunk 里不建索引，所以给每个 namespace 单独加一个 label 会让索引变大，但换来 `{name="eventrouter"}` 之后还能按 namespace 精准切片、避免全表扫描。反过来说，如果 namespace 数量极大或取值近乎唯一，这条配置就会撞上高基数问题——那正是 Loki 有意规避的模式。`labels` stage 里值写成空字符串 `""`，意思是「沿用前面 stages 抽取出来的同名值」，不是空标签。

## 下一步

虽然我们很高兴现在能存储和检索 events 了，但我们发现处理 JSON 日志时 UI 还相当欠缺。当我们要找的只是几个 key 的取值时，我个人觉得整块 JSON blob 很分散注意力，所以我们正在研究改进 JSON 日志处理的方式。

## 更多关于 Loki

去年 12 月在 KubeCon 北美站发布的 [Loki](https://github.com/grafana/loki)，是一个[受 Prometheus 启发的服务](https://grafana.com/blog/2018/12/12/loki-prometheus-inspired-open-source-logging-for-cloud-natives/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)，它优化了存储、搜索与聚合，同时让日志能在 Grafana 里原生地轻松探索。Loki 在设计上既能[以微服务形态、也能以单体形态](https://grafana.com/blog/2019/04/15/how-we-designed-loki-to-work-easily-both-as-microservices-and-as-monoliths/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)轻松运行，并且能[把日志和指标关联起来](https://grafana.com/blog/2019/05/06/how-loki-correlates-metrics-and-logs--and-saves-you-money/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)，帮用户省钱。

不到一年之后，Loki 在 GitHub 上已有近 6,500 颗星，并正[快速接近 GA](https://grafana.com/blog/2019/05/23/grafana-labs-at-kubecon-lokis-march-toward-ga/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)。

在 Grafana Labs，我们一直在努力开发让它成为现实的关键特性，包括 [loki-canary 对缺失日志的早期检测](https://grafana.com/blog/2019/07/18/lokis-path-to-ga-loki-canary-early-detection-for-missing-logs/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)、[Docker 日志驱动插件与对 systemd 的支持](https://grafana.com/blog/2019/07/15/lokis-path-to-ga-docker-logging-driver-plugin-support-for-systemd/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)，以及通过 [pipeline stage 给非结构化日志添加结构](https://grafana.com/blog/2019/07/25/lokis-path-to-ga-adding-structure-to-unstructured-logs/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)。

你也可以阅读我们关于 Loki 查询优化的三篇系列文章，涵盖[对 Go 的运用](https://grafana.com/blog/2019/08/15/lokis-path-to-ga-query-optimization-part-one/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)、[迭代器](https://grafana.com/blog/2019/08/19/lokis-path-to-ga-query-optimization-part-two/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)以及[数据摄入保留与 label 查询](https://grafana.com/blog/2019/08/20/lokis-path-to-ga-query-optimization-part-three/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)。

记得常回来看看更多[关于 Loki 的内容](https://grafana.com/categories/loki/?pg=how-grafana-labs-effectively-pairs-loki-and-kubernetes-events&plcmt=in-text)。

## 总结

- 「Events 只留 1 小时」是 etcd 的自我保护，不是 bug；把 Events 外置到 Loki 是绕开这个硬限制最省事的方式，采集侧几乎不需要改代码。
- 选 eventrouter 而不是自研，说明 2019 年 Loki 生态的插件化思路已经够用：它把「从 API server 订阅事件并序列化」这段脏活扛掉，留给你的只有 sink 或 stdout 二选一。
- namespace 打 label 是这套方案里唯一需要自己拿主意的地方——它让查询变快，但也把高基数风险引了进来，namespace 的基数决定了这步是否划算。
- 采集与存储都不是难点，展示才是：整块 JSON 在当时的 Explore 里几乎不可读，这也是后来 Loki 在结构化展示上持续投入的原因。
