# 用流处理与 OLAP 构建实时分析

> 原文标题：Real-time analytics with stream processing and OLAP
> 原文链接：https://www.cncf.io/blog/2023/08/08/real-time-analytics-with-stream-processing-and-olap/
> 发布日期：2023-08-08
> 原文作者：Hubert Dulay

---

## 核心要点

- Gartner 预测：到 2024 年底，**75% 的组织**会从试点走向真正运营 AI，带动流式数据与分析基础设施增长 **5 倍**。
- 分工是明确的：**RisingWave** 负责流式预处理（收到新数据就做增量计算、立刻更新结果），**Apache Pinot** 负责低延迟 OLAP 查询服务，两者组合即可获得完整的实时分析能力。
- Apache Pinot 会自动把实时流数据与对象存储中的历史数据合并，等于**自动实现 Lambda 架构**，不必自己搭两套管道再 union。
- JSON 索引是 Pinot 的关键技巧：入库时解析 JSON 并把值放进索引，查询时不再解析原始字符串；配合 `transformConfigs` 可以在入库阶段自动补上 `__ts` 时间列。
- 全流程可在本地复现：kind 起集群、Helm 装 Kafka/Pinot/Superset、RisingWave 用 operator 装，全部跑在一台 macOS 上。
- 关键 SQL 只有三条：`CREATE SOURCE` 从 Kafka 读、`CREATE SINK`（CSAS）把富化结果写回 Kafka、Pinot 侧用 `JSON_MATCH` 与 `json_extract_scalar` 查 JSON。

## 导读

这是一篇完整的动手教程，而不是架构综述。作者要回答的是「怎么在一台笔记本上，把从 Kafka 到可视化看板的实时分析链路跑通」。技术选型上有明确的分工逻辑：流处理引擎负责「算」，OLAP 存储负责「查」，两者通过 Kafka 解耦。文中每一步都给了可直接复制的命令，包括 RisingWave 的 `CREATE SOURCE` / `CREATE SINK`、Pinot 的 schema 与 realtime table JSON、以及 Superset 的 Pinot 驱动安装方式。读完之后你能理解为什么「流处理 + OLAP」这两层不能合并成一层，以及 JSON 索引和 ingestion transform 各自解决什么问题。

---

**Gartner 指出：**

> “到 2024 年底，75% 的组织将从试点转向真正运营[人工智能](https://www.gartner.com/smarterwithgartner/gartner-predicts-the-future-of-ai-technologies/)（AI），带动流式数据与分析基础设施增长 5 倍。”
>
> https://www.gartner.com/en/newsroom/press-releases/2020-06-22-gartner-identifies-top-10-data-and-analytics-technolo

数据流式处理越来越流行，原因有几个：

- **数据量与速度不断上升**：企业和个人产生的数据量在指数级增长。这些数据可以用来洞察客户行为、识别趋势、改进决策。
- **对实时洞察的需求**：企业需要能基于实时数据做决策。这在金融、医疗、制造等行业尤其重要，及时的选择会显著影响最终收益。
- **可扩展且价格可承受的流式平台已经可用**：现在有不少可扩展、成本可控的流式平台，企业实施流式方案的门槛因此降低。

本文会演示如何快速搭起一套支持实时分析的流式栈。为了简化环境搭建，我们使用这些技术：

- **Kubernetes（k8s）**：用于自动化部署、扩缩容和管理容器化应用的开源系统。
- **Kind**：用于运行本地 Kubernetes 集群的工具。
- **Helm**：帮助你管理 k8s 应用。
- **k9s**：基于终端的 UI，用来操作 Kubernetes 集群。
- **Apache Kafka**：分布式事件存储与流式平台。
- **RisingWave**：面向流处理的分布式 SQL 数据库。它的设计目标是降低构建实时应用的复杂度与成本。RisingWave 消费流式数据，在新数据到来时执行增量计算，并动态更新结果。作为一个数据库系统，RisingWave 会把结果保存在自己的存储中，让用户能够高效访问数据。
- **Apache Pinot**：用 Java 编写的、面向列的分布式开源数据存储。Pinot 的设计目标是低延迟执行 OLAP 查询。它适用于需要在不可变数据上做快速分析（例如聚合）的场景，同时也可以接入实时数据摄入。
- **Apache Superset**：开源的数据探索与可视化工具，能处理 PB 级数据。

## 技术选型

事件数据的准备工作会显著影响分析查询的性能。通过优化数据布局、索引与分区，可以提升数据检索与处理的效率。这包括针对分析型工作负载定制的数据反范式化、列式存储与索引策略。数据准备得当，能缩短处理时间、更快得到洞察。转换任务通常资源消耗大、处理密集，最好把转换作为数据管道中的预处理步骤，在写入面向消费者的数据存储之前完成。

[***RisingWave***](https://www.risingwave.dev/docs/current/intro/) 具备把流式数据预处理成适合 OLAP 数据存储的分析负载所需的全部能力。

[***Apache Pinot***](https://pinot.apache.org/) 提供列式存储与索引，让分析查询在 PB 级数据上依然极快。它既能从 Kafka 这类实时流平台取数，也能从对象存储摄入数据以获得历史上下文。

如果你熟悉 Lambda 架构，就会知道它同时使用批处理与流处理两条管道，再把两者合并，从而把实时数据与历史数据结合起来。合并历史数据与实时数据一直是个难题。Apache Pinot 会自动帮你完成这件事，是启用 Lambda 架构最省力的方式。

借助 ***RisingWave*** 与 ***Pinot***，用户可以同时发挥流处理与 OLAP 技术的能力，得到一个完整的解决方案。RisingWave 擅长在实时场景中高效执行预计算逻辑：每当收到一个新元组，它就触发增量计算，确保计算结果立刻更新。Pinot 则擅长高效地服务分析型负载。把 RisingWave 的结果摄入 Pinot 之后，用户就能顺畅地发出 ad-hoc 分析查询，轻松完成交互式分析。

下图是本文要搭建的整条链路：

{{< figure src="/images/posts/cncf/479-real-time-analytics-with-stream-processing-and-olap/01-pipeline.svg"
    caption="Kafka 采集原始事件，RisingWave 用 SQL 做增量计算与富化后写回 Kafka，Pinot 以 REALTIME 表摄入并提供 OLAP 查询，Superset 通过 pinotdb 驱动做可视化。" >}}

## 开始动手

我会使用 macOS 上的 **brew** 包管理器。Windows 上可以用 [Chocolatey](https://chocolatey.org/)。我们要搭的就是下面这个方案。

- **Apache Kafka** 是流式平台，负责捕获事件并发布给任何订阅的消费者。
- [**RisingWave**](https://www.risingwave.dev/docs/current/intro/) 是开源流式数据库。RisingWave 消费流式数据，在新数据到来时执行增量计算，并动态更新结果。
- [**Apache Pinot**](https://docs.pinot.apache.org/) 是实时分布式在线分析处理（OLAP）数据存储。用 Pinot 从**流式**或**批量**数据源（包括 Apache Kafka、Amazon Kinesis、Hadoop HDFS、Amazon S3、Azure ADLS 和 Google Cloud Storage）**摄入**数据并**立即查询**。

## 安装 Kubernetes 工具

这些是在本地使用 k8s 所需的工具。全文会频繁用到。

```
brew install kubectl  
brew install kind  
brew install helm  
brew install derailed/k9s/k9s
```

开始之前，你可能需要清理 docker 里未使用的本地卷来腾出空间。执行下面的命令即可。

```
docker volume prune
```

## 向本地 Helm 仓库添加 chart

Helm 本地仓库是你机器上的一个目录，用来存放 Helm chart。在 k8s 中，chart 是一个包含把应用部署到集群所需全部资源的包，包括 deployment、service、secret 和 config map 的 YAML 配置文件，用来定义应用的期望状态。

我们要部署到 k8s 的多数服务都会从 Helm chart 取用。下面为 Apache Kafka、Apache Pinot 和 Apache SuperSet 添加仓库。

```
helm repo add kafka https://charts.bitnami.com/bitnami  
helm repo add pinot https://raw.githubusercontent.com/apache/pinot/master/kubernetes/helm  
helm repo add superset https://apache.github.io/superset
```

## 启动本地 k8s 集群

首先需要用 Kind 启动一个 k8s 集群。执行下面的命令。

```
kind create cluster
```

用 `k9s` 检查集群状态，确认 kind 集群正在运行。

在 k9s 界面右上角，你会看到一些命令提示。全文我们会用这些命令进入 pod、查看日志。

## 安装 RisingWave

我们用 Kubernetes operator 而不是 Helm 来安装 RisingWave。Kubernetes operator 是一个自动管理 Kubernetes 资源的软件组件。它是自定义控制器，扩展了 Kubernetes API，代表用户创建、配置和管理复杂应用的实例。

Helm 和 operator 都是管理 Kubernetes 应用的工具，但各有强项与弱项。

Helm 是 Kubernetes 的包管理器。它让你用一个简单的声明式 YAML 文件（Helm chart）打包、部署和管理应用。Helm chart 可以用来部署各种应用，包括数据库、有状态应用和微服务。

Operator 是自定义控制器，扩展 Kubernetes API，代表用户创建、配置和管理复杂应用的实例。Operator 也能管理各种应用，包括数据库、有状态应用和微服务；它还能管理需要大量人工介入的复杂应用，比如 Kubernetes 自身。

> 💡 **译注**：这里选 operator 而不选 Helm，不是因为 operator 更“高级”，而是因为 RisingWave 是有状态的流式数据库：扩缩容时需要考虑元数据服务（etcd）、对象存储（MinIO）、计算节点的启动顺序与依赖关系。Helm 只能把资源“渲染出来”，后续的状态协调要人来做；operator 才有控制器循环去持续把实际状态拉回期望状态。判断标准很简单——如果这个组件扩缩容需要按特定顺序做额外动作，就该用 operator。

先另开一个终端执行 Kubernetes 命令，用下面的命令安装 cert-manager。`cert-manager` 把证书和证书签发者作为资源类型加入 Kubernetes 集群，简化证书的获取、续期与使用流程。

```
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.12.0/cert-manager.yaml
```

在 k9s 里检查 cert-manager，确认它在运行。

接着用下面的命令安装 RisingWave operator。

```
kubectl apply --server-side -f https://github.com/risingwavelabs/risingwave-operator/releases/latest/download/risingwave-operator.yaml
```

在 k9s 里检查 RisingWave operator。

然后执行下面的命令，部署一个以 MinIO 作为对象存储的 RisingWave 实例。MinIO 是开源对象存储服务器，是一个兼容 Amazon S3 的分布式对象存储系统。

```
kubectl apply -f https://raw.githubusercontent.com/risingwavelabs/risingwave-operator/main/docs/manifests/risingwave/risingwave-etcd-minio.yaml
```

你应该能在 k9s 里看到一组与 RisingWave 相关的 pod。

## 连接 RisingWave

RisingWave 让流与数据的管理变得简单。与 RisingWave 交互只需要兼容 Postgres 的 SQL，不需要写 Java 或 Scala 代码。因此你需要一个 Postgres 客户端来对接 RisingWave。执行下面的命令创建一个 `psql` 客户端。

```
kubectl apply -f https://raw.githubusercontent.com/risingwavelabs/risingwave-operator/main/docs/manifests/psql/psql-console.yaml
```

你应该能在 k9s 里看到可用的 `psql-console` pod。

用方向键选中 `psql-console`，按 `s` 登录 pod 里的 psql 容器。这样你就进入了可以运行 psql 客户端的命令行。执行下面的命令连上 RisingWave。

```
psql -h risingwave-etcd-minio-frontend -p 4567 -d dev -U root
```

现在你就可以用 Postgres 命令与 RisingWave 交互了。

## 安装 Kafka 并向其发布数据

另开一个终端，在其中运行 `k9s`，这样可以把 RisingWave 控制台留在这个终端里。由于 RisingWave 是流式数据库，我们可以从 Kafka 这类流平台取数。用下面的命令安装 Kafka。

```
helm install kafka bitnami/kafka
```

接下来安装一个 Kafka 客户端，用来与 Kafka 交互。

```
kubectl run kafka-client --restart='Never' --image docker.io/bitnami/kafka:3.4.0-debian-11-r33 --namespace default --command -- sleep infinity
```

回到 k9s，你应该能看到两个与 Kafka 相关的 pod。

和 psql pod 一样，你可以登录 `kafka-client` pod 执行 Kafka 命令。我们来创建一个名为 `http` 的 topic，然后从 `httpbin.org` 生产一些 JSON 数据。

```
kafka-topics.sh --bootstrap-server kafka:9092 --create --topic http  
curl http://httpbin.org/stream/10 | kafka-console-producer.sh --bootstrap-server kafka:9092 --topic http
```

## 用 RisingWave 查询 Kafka

现在 Kafka 里已有一个填满数据的 topic，我们可以在 RisingWave 里创建一张从该 topic 消费的表。把下面的 SQL 复制过去，在 RisingWave 中创建一个 SOURCE 对象。

```
CREATE SOURCE http_events (  
  id integer,  
  url varchar,  
  origin varchar,  
  headers JSONB  
)  
WITH (  
   connector='kafka',  
   topic='http',  
   properties.bootstrap.server='kafka:9092',  
   scan.startup.mode='earliest'  
)  
ROW FORMAT JSON;
```

注意其中的 Kafka 连接信息与行格式。执行下面的 select 语句，你会得到类似的输出。也注意一下 header 那个 JSON 列（可能需要向右滚动）。

```
select * from http_events limit 5;  
  
 id |             url              |    origin     |                                                               headers  
  
----+------------------------------+---------------+----------------------------------------------------------------------------------------------------------------  
----------------------  
  0 | http://httpbin.org/stream/10 | 69.206.123.45 | {"Accept": "*/*", "Host": "httpbin.org", "User-Agent": "curl/7.74.0", "X-Amzn-Trace-Id": "Root=1-64838cc4-69ffd  
00912b674f3360e6b05"}  
  1 | http://httpbin.org/stream/10 | 69.206.123.45 | {"Accept": "*/*", "Host": "httpbin.org", "User-Agent": "curl/7.74.0", "X-Amzn-Trace-Id": "Root=1-64838cc4-69ffd  
00912b674f3360e6b05"}  
  2 | http://httpbin.org/stream/10 | 69.206.123.45 | {"Accept": "*/*", "Host": "httpbin.org", "User-Agent": "curl/7.74.0", "X-Amzn-Trace-Id": "Root=1-64838cc4-69ffd  
00912b674f3360e6b05"}  
  3 | http://httpbin.org/stream/10 | 69.206.123.45 | {"Accept": "*/*", "Host": "httpbin.org", "User-Agent": "curl/7.74.0", "X-Amzn-Trace-Id": "Root=1-64838cc4-69ffd  
00912b674f3360e6b05"}  
  4 | http://httpbin.org/stream/10 | 69.206.123.45 | {"Accept": "*/*", "Host": "httpbin.org", "User-Agent": "curl/7.74.0", "X-Amzn-Trace-Id": "Root=1-64838cc4-69ffd  
00912b674f3360e6b05"}  
(5 rows)
```

## 创建 Join

现在我们创建一张包含用户信息的表。把这份信息与 http_event 数据 join，来丰富数据。

```
CREATE TABLE USERS (  
  id integer primary key,  
  name varchar,  
  ip varchar  
);  
  
INSERT INTO USERS values (1, 'foo', '69.206.123.45');  
  
--select * from http_events a join USERS b on a.origin=b.ip;
```

如果你执行那条被注释掉的 select 语句，会发现控制台会一直打印记录，直到 topic 被消费完。这就是流式数据库的特别之处：数据不停，是无界的、永不结束的。

## 把富化后的数据写回 Kafka

先为刚才在 RisingWave 里完成的富化结果再创建一个 Kafka topic。

```
kafka-topics.sh --bootstrap-server kafka:9092 --create --topic http_enrich
```

现在我们可以执行 CSAS（create sink as select ...），把结果写回 Kafka。

```
CREATE SINK http_enrich AS  
SELECT   
  b.id as id,   
  name,   
  ip,   
  url,   
  headers   
FROM http_events a JOIN USERS b ON a.origin=b.ip  
WITH (  
   connector='kafka',  
   topic='http_enrich',  
   properties.bootstrap.server='kafka:9092',  
   type='upsert',  
   primary_key='id'  
);
```

你可以在 Kafka 客户端 pod 里消费刚才创建的 `http_enrich` topic 来验证输出。执行下面的命令。

```
kafka-console-consumer.sh \  
  --bootstrap-server kafka:9092 \  
  --topic http_enrich \  
  --from-beginning
```

## 安装 Apache Pinot 以提供实时数据服务

在 macOS 终端里执行下面的命令，添加 Apache Pinot 的 chart 并部署到 k8s。

```
helm repo add pinot https://raw.githubusercontent.com/apache/pinot/master/kubernetes/helm  
helm install pinot pinot/pinot
```

接着选中 `pinot-controller-0` pod，输入 `shift-f`。这样就能把 Pinot controller 端口转发到外部，从而在浏览器里打开 Pinot 控制台。

用方向键下移到 `OK` 选中，然后打开浏览器访问 `localhost:9000`。你应该看到和下面一样的界面。

在创建表之前，我们需要调整 DefaultTenant。租户（tenant）是一个逻辑组件，定义为**一组带相同 Helix tag 的 server/broker 节点**。开箱即用时，Pinot 里的 broker 必须关联到一个租户，否则创建实时表时会报错。

## 在 Pinot 中创建带 JSON 索引的表

首先需要创建 schema。在 Pinot 控制台点击 “Tables”，再点 “Add Schema”，然后把下面的 JSON schema 复制粘贴进去。

注意 `headers` 字段里是 JSON 数据。在这个 schema 中，我们把它的数据类型定义为 STRING，并把最大长度设为 10,000 字符。定义表时，我们会给这个字段加上 JSON 索引。Pinot 会在摄入时解析这段 JSON，并把其中的值放入索引。查询时，Pinot 不再解析 JSON 字符串来查找值，而是直接搜索 JSON 索引。

***JSON 索引是一个强大的特性，它让你能在数据结构的严格与宽松约束之间取得平衡。拥有 JSON 字段，就提供了一种在不产生破坏性变更的前提下自由演进 schema 的方式。***

接下来，***我们指定一个时间戳字段 `__ts`***。这个字段并不来自 RisingWave 中的原始数据。我们会在定义表时通过摄入转换自动为它填值。

```
{  
    "schemaName": "http_enrich",  
    "dimensionFieldSpecs": [  
      {  
        "name": "headers",  
        "dataType": "STRING",  
        "maxLength": 10000  
      },  
      {  
        "name": "id",  
        "dataType": "INT"  
      },  
      {  
        "name": "ip",  
        "dataType": "STRING"  
      },  
      {  
        "name": "url",  
        "dataType": "STRING"  
      },  
      {  
        "name": "name",  
        "dataType": "STRING"  
      }  
    ],  
    "dateTimeFieldSpecs": [  
        {  
          "name": "__ts",  
          "dataType": "LONG",  
          "format": "EPOCH",  
          "granularity": "5:MINUTES"  
        }  
    ]  
  }
```

***接下来，我们需要在 Pinot 里创建一张实时表。Pinot 既能从 Kafka 这类实时来源取数，也能从 S3 这类对象存储取数。流式表类型叫 “REALTIME”，批量表类型叫 “OFFLINE”。***

点击 “Add Realtime Table”。滚动到表单底部，把下面的 JSON 复制粘贴进去。控制台会自动把值填进表单。

```
{  
    "tableName": "http_enrich",  
    "tableType": "REALTIME",  
    "tenants": {  
        "broker": "DefaultTenant",  
        "server": "DefaultTenant",  
        "tagOverrideConfig": {}  
    },  
    "segmentsConfig": {  
        "schemaName": "http_enrich",  
        "timeColumnName": "__ts",  
        "replication": "1",  
        "replicasPerPartition": "1",  
        "retentionTimeUnit": null,  
        "retentionTimeValue": null,  
        "completionConfig": null,  
        "crypterClassName": null,  
        "peerSegmentDownloadScheme": null  
    },  
    "tableIndexConfig": {  
        "loadMode": "MMAP",  
        "invertedIndexColumns": [],  
        "createInvertedIndexDuringSegmentGeneration": false,  
        "rangeIndexColumns": [],  
        "sortedColumn": [],  
        "bloomFilterColumns": [],  
        "bloomFilterConfigs": null,  
        "noDictionaryColumns": [],  
        "onHeapDictionaryColumns": [],  
        "varLengthDictionaryColumns": [],  
        "enableDefaultStarTree": false,  
        "starTreeIndexConfigs": null,  
        "enableDynamicStarTreeCreation": false,  
        "segmentPartitionConfig": null,  
        "columnMinMaxValueGeneratorMode": null,  
        "aggregateMetrics": false,  
        "nullHandlingEnabled": false,  
        "jsonIndexConfigs": {  
            "headers": {  
                "maxLevels": 2,  
                "excludeArray": false,  
                "disableCrossArrayUnnest": true,  
                "includePaths": null,  
                "excludePaths": null,  
                "excludeFields": null  
            }  
        },  
        "streamConfigs": {  
            "streamType": "kafka",  
            "stream.kafka.topic.name": "http_enrich",  
            "stream.kafka.broker.list": "kafka:9092",  
            "stream.kafka.consumer.type": "lowlevel",  
            "stream.kafka.consumer.prop.auto.offset.reset": "smallest",  
            "stream.kafka.consumer.factory.class.name": "org.apache.pinot.plugin.stream.kafka20.KafkaConsumerFactory",  
            "stream.kafka.decoder.class.name": "org.apache.pinot.plugin.stream.kafka.KafkaJSONMessageDecoder",  
            "realtime.segment.flush.threshold.rows": "0",  
            "realtime.segment.flush.threshold.time": "24h",  
            "realtime.segment.flush.threshold.segment.size": "100M"  
        }  
    },  
    "metadata": {},  
    "ingestionConfig": {  
        "filterConfig": null,  
        "transformConfigs": [{  
            "columnName": "__ts",  
            "transformFunction": "now()"  
          }]  
    },  
    "quota": {  
        "storage": null,  
        "maxQueriesPerSecond": null  
    },  
    "task": null,  
    "routing": {  
        "segmentPrunerTypes": null,  
        "instanceSelectorType": null  
    },  
    "query": {  
        "timeoutMs": null  
    },  
    "fieldConfigList": null,  
    "upsertConfig": null,  
    "tierConfigs": null  
}
```

***我们来看表配置里几个重要的部分。首先是 JSON 索引，下面这段 JSON 片段显示要索引的列是 `headers`，并且指明不索引超过 2 层深的内容。***

```
"jsonIndexConfigs": {  
            "headers": {  
                "maxLevels": 2,  
                "excludeArray": false,  
                "disableCrossArrayUnnest": true,  
                "includePaths": null,  
                "excludePaths": null,  
                "excludeFields": null  
            }  
        },
```

下面的片段是 Kafka 连接信息。

```
"streamConfigs": {  
            "streamType": "kafka",  
            "stream.kafka.topic.name": "http_enrich",  
            "stream.kafka.broker.list": "kafka:9092",  
            "stream.kafka.consumer.type": "lowlevel",  
            "stream.kafka.consumer.prop.auto.offset.reset": "smallest",  
            "stream.kafka.consumer.factory.class.name": "org.apache.pinot.plugin.stream.kafka20.KafkaConsumerFactory",  
            "stream.kafka.decoder.class.name": "org.apache.pinot.plugin.stream.kafka.KafkaJSONMessageDecoder",  
            "realtime.segment.flush.threshold.rows": "0",  
            "realtime.segment.flush.threshold.time": "24h",  
            "realtime.segment.flush.threshold.segment.size": "100M"  
        }
```

***最后，下面的片段展示了我们如何用当前时间来转换 `__ts` 时间戳列。***

Kafka 是发布-订阅式的流式平台。这意味着数据可能处于一种状态：多个消费者可以从它派生出各自所需的格式。RisingWave 已经预处理过数据并写入了 Kafka。这意味着在把数据推给 Pinot 之前，我们往往还需要一些额外的转换。

***你可以在摄入阶段定义转换，例如从嵌套对象中提取记录、对特定列应用简单转换函数、过滤掉不需要的列，以及更高级的操作，比如在数据集之间做 join。***

在 Pinot 里，我们需要提供一个 `dateTime` 字段，它才能执行时间相关的分析操作。我们可以用下面的表配置片段自动添加这个字段。这个摄入转换把 `__ts` 字段设为当前时间（从 epoch 起的毫秒数）。

```
"ingestionConfig": {  
        "filterConfig": null,  
        "transformConfigs": [{  
            "columnName": "__ts",  
            "transformFunction": "now()"  
          }]  
    },
```

## 在 Pinot 中查询 JSON 数据

接着点击 “Query Console”，在表列表里点击 “http_encrich”。这会自动从该表查询。

由于我们用了 JSON 索引，现在可以做这样的事：选出字段匹配 headers JSON 字段中某些值的记录。复制粘贴下面的 SQL 来测试。

```
select * from http_enrich  
where JSON_MATCH(headers, '"$.Host"=''httpbin.org''')  
limit 10
```

我们也可以提取值。

```
select   
  json_extract_scalar(headers, '$.User-Agent', 'STRING', 'null') agent,  
  name  
from http_enrich  
where JSON_MATCH(headers, '"$.Host"=''httpbin.org''')
```

## 安装 SuperSet 并连接 Pinot

我们已经把 Helm superset chart 加进了 Helm 仓库。但还需要修改 chart，强制它安装 Pinot 驱动，Superset 才有连接 Pinot 所需的库。新建一个名为 `supserset-values.yaml` 的文件，注意它通过 pip 安装了 `pinotdb` 模块。

```
bootstrapScript:  
  #!/bin/bash  
  pip install pinotdb
```

接下来执行下面的 helm install 命令。

```
helm install superset superset/superset -f superset-values.yaml
```

完成后回到 k9s，把 `superset-abcdef1234` pod 端口转发出来。你的 pod 名字可能不同。

在浏览器打开 `localhost:8088`，就会进入 Superset 控制台。用户名和密码都是 `admin/admin`。

去右上角创建一个数据库连接。

在下拉框中选择 Apache Pinot。

使用下面的 Pinot URL 并测试连接，应该能连通。

```
pinot://pinot-broker:8099/query/sql?controller=pinot-controller:9000
```

我们不去走完在 SuperSet 里构建看板的所有步骤，而是用它内置的 SQL 功能来测试。点击控制台顶部菜单栏的 SQL 编辑器，粘贴本文前面任意一条 SQL 语句，然后点 “Run”。

就这样！你可以继续构建数据集、图表和看板，获得数据的实时视图。

---

## 总结

- **两层职责不能合并**：RisingWave 面向“写路径”——增量计算、状态维护、把无界流变成可查询的更新结果；Pinot 面向“读路径”——列式存储、索引、低延迟聚合。把计算压进 OLAP 存储会让摄入变慢，把查询压进流引擎会丧失索引能力。
- **Kafka 在这里是解耦点，不只是缓冲**：RisingWave 用 `CREATE SINK` 把富化结果写回 Kafka，Pinot 再以 REALTIME 表独立消费。这让“重算历史”和“调整查询层 schema”可以各自进行，不必同时重启整条链路。
- **JSON 索引解决的是“schema 演进”问题**：把 `headers` 声明为 STRING 再建 JSON 索引，入库时解析一次、查询时走索引，既保留了半结构化字段的灵活性，又不必在查询时反复解析字符串。
- **时间列必须显式补齐**：Pinot 的 OLAP 操作依赖 `dateTime` 字段，而 RisingWave 侧的原始数据没有这个字段。`transformConfigs` 里的 `now()` 是把它补上的标准做法，漏掉这一步会导致时间维度的分析无法进行。
- **本地验证顺序有讲究**：先 cert-manager，再 RisingWave operator，然后实例；Pinot 侧要先确认 DefaultTenant 再建实时表。跳过前置步骤时错误信息往往指向别处，排查成本很高。
