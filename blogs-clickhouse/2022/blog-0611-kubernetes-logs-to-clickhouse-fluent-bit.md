# 用 Fluent Bit 把 Kubernetes 日志发送到 ClickHouse

> 原文标题：Sending Kubernetes logs To ClickHouse with Fluent Bit
> 原文链接：https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit
> 发布日期：2022-10-27
> 原文作者：Calyptia

---

## 核心要点

- 环境基线是 **AWS Kubernetes Service v1.23.8** + **Fluent Bit v1.9.9**；自建 ClickHouse 需要 **22.6 以上**版本，否则用 ClickHouse Cloud 更省事。
- Fluent Bit 的价值不只是转发日志：通过 `kubernetes` filter 它能调 Kubernetes API，给每条日志补上 namespace、pod、host 等上下文，省掉在管道里额外做 join 的功夫。
- 关键做法是把要作为主键的字段从 JSON 里「抬」到消息顶层：用 `nest` filter 把杂项收进 `log` 列，再用一段 `lua` filter 把 `host`、`pod_name` 提到根上并显式声明类型。
- 建表时 `host`、`pod_name` 用 `LowCardinality(String)`、其余动态字段塞进 `JSON` 列，`ORDER BY tuple(host, pod_name, timestamp)` 直接决定稀疏主索引，扫描量因此大幅下降。
- 因为 JSON 类型当时是实验性的，需要 `SET allow_experimental_object_type = 1`（ClickHouse Cloud 上要开支持工单）。
- Helm chart 默认 **1 秒 flush 一次**，而 ClickHouse 偏好**单批至少 1000 行**——按日志量调大 flush 间隔是必须做的一步。

## 导读

这是「用 Fluent Bit 把日志送进 ClickHouse」系列的第二篇，第一篇处理的是 Nginx 原始访问日志，这一篇处理 Kubernetes 日志——后者多出来的难点在于日志本身是结构化 JSON，且需要注入集群上下文。文章给出一条完整可跑通的路径：改 Helm chart 的 `filters` 和 `outputs`、建一张 `MergeTree` 表、`helm install`、`SELECT` 验证，最后接到 Grafana 看板。读完你能拿到一份可直接抄的 values.yaml 片段，以及一条在 ClickHouse 里做日志 schema 设计的核心原则：**预期出现的字段就从 JSON 里提出来显式定类型，只把真正动态的字段留在 JSON 里**。

---

本文是系列文章之一：

  - [用 Fluent Bit 把 Kubernetes 日志发送到 ClickHouse](https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit)

## 引言

本文延续我们[关于用 Fluent Bit 把日志数据发送到 ClickHouse Cloud](https://clickhouse.com/blog/nginx-logs-to-clickhouse-fluent-bit) 的系列，这次聚焦 Kubernetes 日志。随着 ClickHouse 越来越成为接收日志的热门后端，而 Kubernetes 几乎已是容器编排和软件部署的事实标准，Fluent Bit 提供了一种简单、开箱即用的方式把这两者连起来。我们会演示如何部署 Fluent Bit 来采集 Kubernetes 日志，另外还会给出一些在 ClickHouse 里为日志数据设计 schema 的简单建议。

## 环境

* AWS Kubernetes Service v1.23.8
* Fluent Bit v1.9.9

ClickHouse 这边我们推荐试试无服务器的 [ClickHouse Cloud](https://clickhouse.cloud/signUp)，它有相当慷慨的免费试用额度，足够跟着本文做完。另外，本文所有说明也应当兼容 **22.6 以上**的自管版本。

## Kubernetes 日志

在[上一篇文章](https://clickhouse.com/blog/nginx-logs-to-clickhouse-fluent-bit)里，我们把原始的 Nginx 日志发到了 ClickHouse。这里我们看更进阶的用例：Kubernetes 日志。Fluent Bit 的一个好处是，它除了在摄取时把日志解析成众所周知的格式，还能给日志补充上下文——这对运维和工程师排查具体问题时非常有用。

比如在 Kubernetes 场景下，Fluent Bit 可以跟 Kubernetes API 通信，给每条日志消息补上 namespace、pod 以及其他重要信息。下图展示了这一点。

![fluent-bit-kubernetes.png](https://clickhouse.com/uploads/fluent_bit_kubernetes_0427f8250b.png)

{{< figure src="/images/posts/clickhouse/blog-0611-kubernetes-logs-to-clickhouse-fluent-bit/01-flow.svg" caption="Fluent Bit 的采集链路：tail 读容器日志文件，kubernetes filter 查 API 补 namespace/pod 元数据，nest + lua 把关键字段提到顶层，最后由 http output 以 JSONEachRow 写入 ClickHouse。" >}}

## 修改 Helm Chart

要在 Kubernetes 上部署，我们先从开源仓库 [https://github.com/fluent/helm-charts](https://github.com/fluent/helm-charts) 取 Fluent Bit 的 Helm chart。

```bash
wget https://github.com/fluent/helm-charts/releases/download/fluent-bit-0.20.9/fluent-bit-0.20.9.tgz
tar -xzvf fluent-bit-0.20.9.tgz
cd fluent-bit
```

我们会修改 `fluent-bit` 目录根下的 [values.yaml](https://github.com/fluent/helm-charts/blob/757f8e26184c6bb886950dae7bcda6e2a74a5526/charts/fluent-bit/values.yaml#L309) 文件里两个关键位置。这些改动将用于生成我们的 Fluent Bit 配置。Helm chart 本身会在每台节点上部署一个负责日志采集的 [daemonset](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/)。

在 `filters` 键下，我们会加上与上一篇文章相同的 [nest filter](https://docs.fluentbit.io/manual/pipeline/filters/nest)，把所有字段挪到 `log` 列下。

JSON 类型对日志中动态的那部分很好用，但我们目前没法用它创建出来的列做主键。[主键](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-intro)是 ClickHouse 加速查询性能的关键组件，总体上应该匹配那些我们最可能用来做过滤的列。作为示例，我们稍后会建表，把主键设为 `host`、`pod_name` 和 `timestamp` 三个字段——按 host、pod、时间戳来筛日志，作为第一版看来是 Kubernetes 日志相当常见的用法。显然，这取决于你的用例和典型诊断路径，我们鼓励大家读一读[这里](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-design)关于优化和配置主键的内容。因此，要把这些列当主键用，就必须把它们从 JSON 的 `log` 字段里挪到消息的根上。为此我们用一个 [lua filter](https://docs.fluentbit.io/manual/pipeline/filters/lua)。目前这一步是必要的，因为 nest filter 的 lift 功能不具备选择性，而 [modify filter](https://docs.fluentbit.io/manual/pipeline/filters/modify) 不幸地[不支持嵌套字段](https://github.com/fluent/fluent-bit/issues/2152#issuecomment-1049615508)。为达成目的，我们在 [values.yaml](https://github.com/fluent/helm-charts/blob/757f8e26184c6bb886950dae7bcda6e2a74a5526/charts/fluent-bit/values.yaml#L276) 里设置 `luaScripts` 键：

```yml
luaScripts:
  functions.lua: |
    function set_fields(tag, timestamp, record)
          record['host'] = record['log']['kubernetes']['host']
          record['log']['kubernetes']['host'] = nil
          record['pod_name'] = record['log']['kubernetes']['pod_name']
          record['log']['kubernetes']['pod_name'] = nil
          return 2, timestamp, record
    end
```

于是我们的 filters 配置变成：

```yml
## https://docs.fluentbit.io/manual/pipeline/filters
filters: |
  [FILTER]
      Name kubernetes
      Match kube.*
      Merge_Log On
      Keep_Log Off
      K8S-Logging.Parser On
      K8S-Logging.Exclude On

  [FILTER]
      Name nest
      Match *
      Operation nest
      Wildcard *
      Nest_under log

  [FILTER]
    Name lua
    Match *
    script /fluent-bit/scripts/functions.lua
    call set_fields
```

在 [Output 部分](https://github.com/fluent/helm-charts/blob/757f8e26184c6bb886950dae7bcda6e2a74a5526/charts/fluent-bit/values.yaml#L319)，我们会把默认的 Elasticsearch 配置换成 ClickHouse HTTP output。记得把 `host`、`port` 和 `http_passwd` 参数换成你自己的 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 配置。提醒一下，用户可以在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 服务的连接设置里找到 HTTP 相关参数。

![connection-details.gif](https://clickhouse.com/uploads/connection_details_4bf6eb8788.gif)

注意：与上一篇里用的 `jsonlogs` 表不同，这里我们给数据用了单独的表 `kube`。这张表我们在下面创建。

```yml
## https://docs.fluentbit.io/manual/pipeline/outputs
outputs: |
  [OUTPUT]
    name http
    tls on
    match *
    host <YOUR CLICKHOUSE CLOUD HOST>
    port 8443
    URI /?query=INSERT+INTO+fluentbit.kube+FORMAT+JSONEachRow
    format json_stream
    json_date_key timestamp
    json_date_format epoch
    http_user default
    http_passwd <YOUR PASSWORD>
```

完整示例配置的副本可以在[这里](https://gist.github.com/gingerwizard/7783e1884cb457d7e25cf39f0fe14381)找到。

## 创建表

为了接收日志，我们需要在 ClickHouse 里建表。

如果你还没在本系列上一篇文章里创建数据库：

```sql
CREATE DATABASE fluentbit
```

建好数据库后，我们需要通过实验性开关 `allow_experimental_object_type` 启用 JSON 对象类型；在 [ClickHouse Cloud](https://clickhouse.cloud/signUp) 上则要开工单申请：

```sql
SET allow_experimental_object_type = 1
```

设置好之后，我们就能按给的结构建表了。注意我们是通过 `ORDER BY` 子句指定主键的。把 `host` 和 `pod_name` 两列显式声明在消息根上，而不是依赖 ClickHouse 把它们在 JSON 列里动态推断成简单的 `String`，让我们能更紧凑地定义它们的类型——两者都用 `LowCardinality(String)`，因为 IO 减少，它们的压缩率和查询性能都会更好。我们还建了常规的 `log` 列，用来容纳消息里其余字段。

```sql
CREATE TABLE fluentbit.kube
(
    timestamp DateTime,
    log JSON,
    host LowCardinality(String),
    pod_name LowCardinality(String)
)
Engine = MergeTree ORDER BY tuple(host, pod_name, timestamp)
```

建好之后，就可以部署 Fluent Bit 来发送我们的 Kubernetes 日志了。

## 应用 Helm Chart

现在可以在 `fluent-bit` 目录下用下面的命令部署 helm chart：

```bash
helm install . --generate-name

NAME: chart-1666796050
LAST DEPLOYED: Wed Oct 26 15:54:11 2022
NAMESPACE: default
STATUS: deployed
REVISION: 1
```

要确认安装成功，列出 default namespace 里的 pod。注意在生产环境里你的 namespace 和输出可能不同：

```bash
kubectl get pods
NAME                                READY   STATUS    RESTARTS   AGE
chart-1666796050-fluent-bit-bczgc   1/1     Running   0          65s
chart-1666796050-fluent-bit-mw27h   1/1     Running   0          65s
```

几分钟后，我们应该开始看到日志流向 ClickHouse。在 [clickhouse-client](https://clickhouse.com/docs/en/interfaces/cli/) 里执行一个简单的 SELECT。注意必须以 `FORMAT` 选项才能让结果以 JSON 格式返回，这里我们只关注能提取出 host 和 pod_name 的日志消息。

```sql
SET output_format_json_named_tuples_as_objects = 1
SELECT * FROM fluentbit.kube LIMIT 10 FORMAT JSONEachRow
```

```sql
clickhouse-cloud :) SELECT * FROM fluentbit.kube WHERE host != '' AND pod_name != '' LIMIT 2 FORMAT JSONEachRow

SELECT *
FROM fluentbit.kube
WHERE (host != '') AND (pod_name != '')
LIMIT 1
FORMAT JSONEachRow
```

```json
{
  "timestamp": "2022-10-26 15:13:41",
  "log": {
    "kubernetes": {
      "annotations": {
        "checksum/config": "9787019d9ab49da594ab2636487dd89fbe22cc819fa100b97534277015b9a22d",
        "checksum/luascripts": "84ee9e1eee2352af076ebec7a96ff7bcfd6476d4da3aa09c7c02c3b2902a768f",
        "kubernetes.io/psp": "eks.privileged"
      },
      "container_hash": "",
      "container_image": "cr.fluentbit.io/fluent/fluent-bit:1.9.9",
      "container_name": "fluent-bit",
      "docker_id": "80c28b724a3c18e5847c887d5a1d5f7df5bf1335b0b49e50e82fd6a43d4f7131",
      "labels": {
        "app.kubernetes.io/instance": "chart-1666797215",
        "app.kubernetes.io/name": "fluent-bit",
        "controller-revision-hash": "96df88b78",
        "k8s-app": "",
        "pod-template-generation": "1"
      },
      "namespace_name": "default",
      "pod_id": "388d2e57-1239-45cc-9b63-3a69b96050ac"
    },
    "log": "[2022/10/26 15:13:41] [error] [output:http:http.0] qm5u2tm7n9.us-east-2.aws.clickhouse.cloud:8443, HTTP status=404\n",
    "stream": "stderr",
    "time": "2022-10-26T15:13:41.445772997Z"
  },
  "host": "ip-192-168-88-154.us-east-2.compute.internal",
  "pod_name": "chart-1666797215-fluent-bit-blz9c"
}
```

现在我们可以像分析 Nginx 访问日志那样分析这些数据了。比如「每个 Kubernetes namespace 送来了多少条日志？」这个问题，一个简单的 GROUP BY 就能回答：

```sql
clickhouse-cloud :) SELECT
    count(),
    namespace
FROM fluentbit.kube
GROUP BY log.kubernetes.namespace_name AS namespace

┌─count()─┬─namespace───┐
│      12 │             │
│    2680 │ default     │
│      14 │ kube-system │
└─────────┴─────────────┘

3 rows in set. Elapsed: 0.006 sec. Processed 2.71 thousand rows, 43.27 KB (453.55 thousand rows/s., 7.25 MB/s.)
```

## 可视化 Kubernetes 数据

在[上一篇文章](https://clickhouse.com/blog/nginx-logs-to-clickhouse-fluent-bit)里，我们用 Grafana 的 [Explore 功能](https://grafana.com/docs/grafana/latest/explore/)来可视化日志。虽然探索式分析很有用，但用户通常更想把日志做成看板，并与其他来源（如链路追踪和指标）关联起来。用上面的数据集，我们可以搭一个非常简单的看板来可视化 Kubernetes 集群的状态。这个看板可以从[这里](https://grafana.com/grafana/dashboards/17284)下载，然后[导入 Grafana](https://grafana.com/docs/grafana/v9.0/dashboards/export-import/)，如下所示——注意看板 id 是 `17284`。只读版本也发布在[这里](https://snapshots.raintank.io/dashboard/snapshot/yz0rOGp68hwiFN5dTz1syFY2Gd2D097z?orgId=2)。欢迎你用自己的数据扩充和丰富它，并把成果分享出来！注意在这个看板里我们把 host 等同于 Kubernetes 节点。关于使用 ClickHouse 官方 Grafana 插件的更多细节，见[这里](https://clickhouse.com/docs/en/connect-a-ui/grafana-and-clickhouse)。

![dashboard-grafana-k8-logs.gif](https://clickhouse.com/uploads/dashboard_grafana_k8_logs_238ae799b5.gif)

## 最佳实践

ClickHouse 新增的 JSON 设置带来的第一个好处是，我们不必指定嵌套 JSON 的 schema，一切都开箱即用。日志里出现的任何新字段都会自动在 ClickHouse 里为它创建新列。我们鼓励用户只把这项能力用于动态列。对于预期每条消息都会出现、且类型已知的字段，我们鼓励把它们从 JSON 字段里提到根上并显式定义类型。此外，尽可能删除不用的字段以最小化存储，并避免列爆炸。因此在任何生产环境里，你的 lua 脚本可能会长得多。除了允许更精确的类型（比如低精度整数）以获得更好性能，用户还可以利用 codec 做压缩。

**注意：JSON Object 类型是实验性的，仍在持续改进。我们关于这个特性的建议也在演进，因此在后续版本中可能变化。**

最后，默认情况下 Fluent Bit Helm chart 配置为[每 1 秒刷写一批](https://github.com/fluent/helm-charts/blob/757f8e26184c6bb886950dae7bcda6e2a74a5526/charts/fluent-bit/values.yaml#L248)。ClickHouse 偏好[至少 1000 行一批](https://clickhouse.com/docs/en/about-us/performance/#performance-when-inserting-data)。你可能想根据 Kubernetes 集群产生的日志量调整这个刷写时间，以[避免常见问题](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse)。

> 💡 **译注**：为什么非要费劲用 lua filter 把 `host`、`pod_name` 从 JSON 里抬到顶层？因为 ClickHouse 的稀疏主索引是建在表声明列上的——`ORDER BY tuple(host, pod_name, timestamp)` 只能引用顶层列。留在 `JSON` 列里的字段虽然能查，但 ClickHouse 读不到它们的统计信息来做分区/粒度裁剪，等于每次查询都要扫过整个 JSON blob。把高频过滤字段提出来并声明成 `LowCardinality(String)`，既省 IO 又省存储，这也是本文「动态字段留 JSON、已知字段提到顶层」这条原则的由来。

## 结论

本文我们配置了 Fluent Bit，把日志从 Kubernetes 环境路由到 ClickHouse 以便快速分析。我们讲了如何用新的实验性 JSON 类型来帮助存储日志数据，并给出了一些关于其用法的简单最佳实践。在后续文章中，我们会演示如何大规模存储日志数据，以及如何构建端到端的可观测性方案。

*如果你热衷最新技术并热爱开源，我们正在招聘[集成团队](https://clickhouse.com/company/careers)，非常期待收到你的来信。*

## 总结

- **链路四段：** `tail` 读容器日志 → `kubernetes` filter 调 API 补元数据 → `nest`/`lua` 调整字段位置 → `http` output 以 `JSONEachRow` 写入 ClickHouse。
- **主键字段必须提到顶层。** JSON 类型创建的列目前不能做主键，而 `ORDER BY` 又只认顶层列，所以 `host`、`pod_name` 要用 lua filter 从嵌套结构里提出来。
- **实验性开关要记得开。** 建表前先 `SET allow_experimental_object_type = 1`；ClickHouse Cloud 上这个开关需要开工单，不是自助可设。
- **Schema 原则：** 已知字段显式定类型（并用 `LowCardinality` + codec），只有真正动态的字段留在 `JSON` 列里，否则会列爆炸。
- **刷写频率要调。** Helm chart 默认 1 秒 flush，ClickHouse 建议单批 ≥1000 行；日志量小的集群照默认跑会攒出一堆小 part，撞上常见的「too many parts」问题。
