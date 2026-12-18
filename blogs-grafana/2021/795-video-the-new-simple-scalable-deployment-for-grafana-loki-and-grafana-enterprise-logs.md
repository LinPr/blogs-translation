# 视频：Grafana Loki 与 Grafana Enterprise Logs 全新的简单可扩展部署

> 原文标题：Video: The new simple, scalable deployment for Grafana Loki and Grafana Enterprise Logs
> 原文链接：https://grafana.com/blog/video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs/
> 发布日期：2021-11-19

---

## 核心要点

- 随着 Loki 2.4 与 Grafana Enterprise Logs（GEL）1.2 发布，出现了**第三种部署形态**：simple, scalable deployment，介于单二进制与完整微服务之间。
- 它引入 `read` 和 `write` 两个新 target：`read` 只服务查询，`write` 只负责日志摄入，两条路径可各自按负载独立扩缩容。
- 全程**不需要 Kubernetes**：一条 20 分钟的视频演示如何用两台空 VM 分别跑成 write 节点和 read 节点。
- 演示路径是三次迭代：单二进制（读写同机）→ 读写分离但仍用本地文件存储 → 读写分离并改用共享对象存储。
- 本地文件系统存储只适用于单个 write/read 节点；节点数超过一就必须换共享对象存储（如 S3、GCS）。
- 视频结尾所说的「生产可用」仅指读写路径的隔离；示例里 MinIO 后端 + 关闭鉴权都不适合生产，替换为 S3/GCS 并开启鉴权后才成立。

## 导读

Loki 一直有个尴尬的中间地带：单二进制跑着省事，但重查询会把写入一起拖垮；上微服务能扩，可又要 Kubernetes 和一堆运维经验。Loki 2.4 与 GEL 1.2 补上了中间那一档。这篇短文是配套视频的文字说明，交代了 `read`/`write` 两个 target 的定位、演示里三次迁移的先后顺序，以及作者特意澄清的「什么才算生产可用」。读完你能判断自己的团队该选哪一档部署，也不会被视频里那句「production-ready」误导。

---

随着最近 [Loki 2.4 的发布](https://grafana.com/blog/2021/11/10/loki-2.4-is-easier-to-run-with-a-new-simplified-deployment-model/?pg=video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs&plcmt=in-text)以及 [Grafana Enterprise Logs](https://grafana.com/blog/2021/02/17/introducing-grafana-enterprise-logs-a-core-part-of-the-grafana-enterprise-stack-integrated-observability-solution/?pg=video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs&plcmt=in-text) 1.2 的到来，我们很高兴地介绍一种全新的部署架构。

在此之前，如果你想扩展一套 Loki 安装，只有两个选项：1）跑多个单二进制实例（不推荐！）；2）把 Loki 按微服务方式运行。

第一个选项容易上手，但会带来脆弱的运行环境——一波很重的查询负载就能把数据摄入打挂，而且问题往往很难排查。第二个选项扩展性很好，但要求你使用 Kubernetes，并且具备扎实的 Kubernetes 经验。

这就是我们引入第三种部署架构的原因，我们称之为**简单可扩展部署（simple, scalable deployment）**。

这种部署引入了两个新 target：`read` 和 `write`，用一套简单的方式把读路径与写路径分开。读路径负责响应查询，并可以独立于写路径扩缩容；写路径负责数据摄入。为了帮你上手这套新架构，我录了一段 20 分钟的演示，讲如何在 VM 上把它跑起来。（不需要 Kubernetes！）

在上述视频里，我把两台空 VM 分别变成了一台 write 实例和一台 read 实例，两者都能独立扩展。为此我走了几轮迭代：先把 GEL 以单二进制模式部署（读写路径都在同一实例上）；然后迁移到一读一写两个节点，但仍在用本地文件存储；最后迁移到一读一写两个节点，并使用共享的对象存储后端。

需要说清楚的是，任何拥有多于一个 write 节点和/或 read 节点的部署都不支持本地文件系统存储；示例里用它只是为了快速把环境跑起来。

另外也要澄清视频结尾关于「生产可用架构（production-ready architecture）」的说法：我指的是写路径与读路径的隔离。我们最终完成的部署仍在使用 MiniIO 作为后端，并且关闭了鉴权——这两点在真实生产环境里都不推荐。不过，同一份配置，只要开启鉴权并把 MinIO 换成 S3、GCS 这类生产级的对象存储后端，就已经准备好上生产了，并且确实能让你按负载独立扩展 read 和 write 节点。

下图是读写两条路径在该架构下的分工：

![simple, scalable deployment：同一份配置分别以 -target=write 和 -target=read 启动，写路径与读路径各自独立扩容。](/images/posts/grafana/795-video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs/01-read-write.svg)

供参考，下面是视频中那份最终配置的副本。

```yaml
auth_enabled: false

server:
 http_listen_port: 3100

memberlist:
 join_members:
  - loki:7946

common:
 replication_factor: 1
 path_prefix: /var/lib/enterprise-logs
 ring:
  kvstore:
   store: memberlist
 s3:
  endpoint: minio:9000
  insecure: true
  bucketnames: loki-data
  access_key_id: loki
  secret_access_key: supersecret
  s3forcepathstyle: true

ingester:
 chunk_idle_period: 1h
 max_chunk_age: 1h
 chunk_retain_period: 30s

schema_config:
 configs:
  - from: 2020-10-24
    store: boltdb-shipper
    object_store: filesystem
    schema: v11
    index:
    prefix: index_
    period: 24h

ruler:
 alertmanager_url: http://localhost:9093
```

> 💡 **译注**：为什么「本地文件存储」这条限制不是产品偷懒，而是架构必然？读路径和写路径拆开之后，`read` 节点只能自己去对象存储里把 chunk 拉下来查——它根本看不到 `write` 节点所在机器上的本地盘。所以只要 read 与 write 不在同一台机器上，本地文件系统就已经不是「共享的」了，查询会直接查不到数据。同理，`memberlist` 环把多个节点组成一个集群，环成员之间也需要共享同一份索引与 chunk 存储。理解这一点，也就明白了为什么「单机本地盘」是单二进制模式的专属特权，以及为什么这套架构的迁移最后一步必然是换到 S3/GCS。另外注意示例里的 `schema_config` 写的仍是 `object_store: filesystem`，而 `common.s3` 配的是 MinIO——视频讲的是演示过程的配置，实际落地时这两处要保持一致。

以下是 [GEL](https://grafana.com/docs/enterprise-logs/latest/gel-releases/?pg=blog&plcmt=in-text) 和 [Loki](https://github.com/grafana/loki/releases) 最新版本的下载链接。

希望你喜欢这个视频教程，也希望它能让 Loki 和 GEL 更快地跑起来。

一如既往，我们非常看重社区的反馈，所以请告诉我们你在使用 GEL 和 Loki 的简单可扩展部署架构时的体验。你可以在 Grafana Labs 的[社区论坛](https://community.grafana.com/c/grafana-loki/41/?pg=blog&plcmt=in-text)找到我们，也可以在社区 Slack 的 [#Loki](https://grafana.slack.com/archives/CEPJRLQNL) 频道找到我们。

你也可以[进一步了解 Loki](https://grafana.com/oss/loki/?pg=video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs&plcmt=in-text)；如果想试用 Grafana Enterprise Logs，欢迎[联系我们](https://grafana.com/contact?about=grafana-enterprise-logs&pg=video-the-new-simple-scalable-deployment-for-grafana-loki-and-grafana-enterprise-logs&plcmt=in-text)！

---

## 总结

- **新增的是第三档，而不是替代前两档。** 单二进制适合入门与中小规模，微服务适合每天数百 TB 且团队有强 Kubernetes 能力，simple, scalable 填补中间：要读写独立伸缩，但不想背 Kubernetes。
- **`read` / `write` 两个 target 是这套架构的全部机关。** 同一份配置文件、同一个二进制，只靠启动参数区分角色，因此不需要为读节点和写节点维护两套配置。
- **扩容之前先把存储换掉。** 多于一个 write 或 read 节点时本地文件存储就不成立，必须用 S3/GCS 这类共享对象存储；这一步没做，读写分离等于白拆。
- **别把演示配置直接搬上生产。** 示例里的 MinIO、`auth_enabled: false`、`replication_factor: 1` 都是为了在单机上快速跑通，生产至少要换成真实对象存储、开启鉴权并调整副本因子。
- **容易踩的坑：** 把视频里的 `common.s3` 与 `schema_config.object_store: filesystem` 一起照抄，导致写入落本地、查询找不到数据；以及误以为「读写分离」就等于「高可用」——它解决的是负载隔离，不是节点故障切换。
