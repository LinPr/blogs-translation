# 把 Cloud Native 用在你的数据库即服务上

> 原文标题：Cloud Native for your database as a service
> 原文链接：https://www.cncf.io/blog/2025/07/21/cloud-native-for-your-database-as-a-service/
> 发布日期：2025-07-21

---

## 核心要点

- 方案把四类数据库引擎（PostgreSQL、MongoDB、Elastic、Cassandra）各拆成多个 CRD 变体，按「是否持久化 / 是否复制 / 是否分片」组合，共形成 14 个可交付的数据库服务模板。
- PostgreSQL 的四个变体是 ephemeral、persistent、PostgreSQLReplicated（ephemeral / persistent 两种）；高可用靠 Patroni 补上 Log-Shipping Standby Servers 缺失的自动故障转移，备份用 WAL-G 写进 AWS S3。
- MongoDB 除单实例与副本集（默认 3 节点）外，还用三组模板拼出分片集群：ConfigServer、ReplicaSet、ShardRouter，各 3 副本。
- 横向的共性能力全部由 CNCF 项目兜住：cert-manager 负责 TLS 证书，Prometheus + Grafana 负责监控，每个数据库实例旁边挂一个 exporter sidecar，把指标暴露在 `/metrics` 上供 Prometheus 抓取。
- 扩缩容完全复用 Kubernetes 原生能力：内存 limit、CPU request 可调，持久化模板还能调存储容量，复制模板通过加副本数做水平扩展。
- 原文的结论是这套 DBaaS 属于 Infosys 的交付实践，但文章没有给出性能数据或成本对比，真正的价值在「变体矩阵」这个设计模式本身。

## 导读

这篇文章要解决的是一个很实际的问题：当企业想给内部团队提供「数据库即服务」，但既不想绑死在某家云厂商的托管数据库上，也不想让每个团队自己从零搭 PostgreSQL 主备，有没有一套可以标准化交付的做法？答案是有的，而且几乎不需要自己造轮子——把每种数据库引擎按「持久化与否 / 复制与否 / 分片与否」拆成若干 CRD 变体，把 TLS、监控、备份这些横向能力交给 cert-manager、Prometheus、WAL-G，把扩缩容交给 Kubernetes 原生机制。文章逐引擎列举了这套变体矩阵，其中 PostgreSQL 部分讲得最细（Patroni 做故障转移、WAL-G 做备份）。读完你能拿到一个可以直接套用的分类框架，也能看清这套方案没有覆盖什么。

---

关系型数据库在很多组织里都有很长的历史。它们支撑着满足当前业务需求的现有应用，背后有丰富的工具链支持，也有大量具备实现与维护能力的员工。

但组织正在越来越多地考虑替代传统关系型基础设施的方案。动机大致有几类：

- **技术驱动**——比如需要处理新的多结构数据类型，或者要突破现有系统的容量上限。
- **寻找可行替代**——希望摆脱昂贵的专有数据库软件与硬件。
- **敏捷与开发速度**——企业希望更快响应市场变化，拥抱敏捷开发方法。

针对这些新需求的许多方案，源头都在知名云服务商那里。为满足现代应用构建中的各种诉求，业界发展出了种类繁多的关系型与 NoSQL 数据库技术：

- 开发者面对的应用会产生海量、快速变化的新数据类型——结构化、半结构化、非结构化和多态数据。
- 小团队以敏捷冲刺方式工作，快速迭代，每一两周就推一次代码，有些甚至一天推多次。
- 过去只服务有限受众的应用，现在以服务形式交付，必须始终在线、可从多种设备访问、可全球扩展到数百万用户。
- 组织开始转向用开源软件、通用服务器和云计算构建的横向扩展（scale-out）架构，取代大型单体服务器与存储基础设施。

**提供的接口与服务**

这套数据库方案提供数据库引擎与存储，用来运行使用数据库的应用。对外提供的接口就是对应数据库产品自身的接口。下面按数据库类型列出各类变体方案。整体形状如下——四类引擎共用同一套平台能力，各自再按持久化 / 复制 / 分片拆变体：

{{< figure src="/images/posts/cncf/1246-cloud-native-for-your-database-as-a-service/01-engine-matrix.svg"
    caption="四类数据库引擎的变体矩阵：横向复用 Kubernetes 的扩缩容与持久卷，纵向由各引擎自己的复制 / 分片机制决定能力差异。" >}}

**PostgreSQL 的数据库方案**

PostgreSQL 的数据库方案定义为三个变体（原文如此——下面实际列出了四个）：

#### ***PostgreSQL（Ephemeral，临时）***

这个服务提供单个 PostgreSQL 实例，不带持久化存储。因此它适用的场景是：

- 不需要复制
- 不需要高可用
- 数据库只是临时需要，比如在自动化测试期间

#### ***PostgreSQL（persistent，持久化）***

与上一个变体唯一的区别是：数据库数据存放在持久化存储上。因此该变体可用于：

- 不需要复制
- 不需要高可用
- 数据库之后还要复用

#### ***PostgreSQLReplicated（Ephemeral）***

这个变体至少提供两个 PostgreSQL 实例：一个是主实例，另一个以复制模式运行但没有存储。该变体还可用于：

- 需要复制
- 需要高可用
- 数据库之后不需要复用

#### ***PostgreSQLReplicated（persistent）***

这个变体至少提供两个 PostgreSQL 实例：一个是主实例，另一个以复制模式运行，数据库数据存放在持久化存储上。

此外，这个变体还可用于：

- 创建并保存一个数据库供之后复用
- 复用一个已有数据库
- 需要增加副本数量

**PostgreSQL 各变体如何满足 NFR 要求**

Postgres 数据库的访问管理已与 LDAP 目录集成。

所有变体都可以**扩缩容**：内存 limit、CPU request 可调；持久化模板还可以额外调整持久存储的容量。复制类模板可以利用 Kubernetes 的内置能力来扩缩。

所有到数据库的连接都配置了 TLS 加密，保证服务器与客户端之间的数据传输安全。这里用到另一个 CNCF 工具 **cert-manager** 来创建和管理证书。

PostgreSQL 集群的监控使用 **Prometheus** 和 **Grafana**。每个 PostgreSQL 实例旁边都以 sidecar 容器方式部署了一个 PostgreSQL exporter。`postgresql_exporter` 用户连接到 PostgreSQL 数据库容器，采集若干指标。PostgreSQL exporter 把这些指标暴露在 `/metrics` 端点上，随后 Prometheus 容器抓取 `postgres_exporter` 容器的 `/metrics` 端点。

PostgreSQL 通过 [Log-Shipping Standby Servers](https://www.postgresql.org/docs/9.6/static/warm-standby.html) 的概念提供**高可用**，但这不包含自动故障转移处理。自动故障转移可以用 **Patroni 框架**实现，这套数据库方案提供的复制变体就用了 Patroni。

> 💡 **译注**：为什么「高可用」和「自动故障转移」必须分开讲？Log-Shipping Standby 做的事只是把主库的 WAL 持续送到备库并让它保持恢复状态——数据是有的，但「谁来判断主库死了、让备库转正、再把其他副本和新主库对齐」这套决策它不管，得靠人或者外部工具。Patroni 的价值就在这：它用分布式一致性存储（Etcd、Consul、ZooKeeper 或 Kubernetes API）持有「谁是主」的唯一答案，通过租约续期判断主库是否失联，然后执行晋升并把旧主库降级、重建（rewind）。所以选了复制变体却没配 Patroni 的后果是：主库挂掉后备库数据是最新的，但整个集群仍然不可写，直到有人手工介入——这通常被误判成「高可用已经做了」。

持久化变体的备份与恢复由 **WAL-G** 开源框架管理。该框架用于把在线备份与 WAL 文件备份保存在 AWS S3 作为存储。

**PostgreSQL 方案的架构**

{{< figure src="/images/posts/cncf/1246-cloud-native-for-your-database-as-a-service/02-monitoring-path.svg"
    caption="DBaaS 的监控链路：每个数据库实例旁挂一个 exporter sidecar，把指标暴露在 /metrics，由 Prometheus 拉取，Grafana 负责看板与告警。" >}}

**MongoDB 的数据库方案**

MongoDB 的方案定义为四个变体：

##### **MongoDB（ephemeral）**

这个变体提供单个 MongoDB 实例，使用非持久化存储，不做复制。它使用 Wired Tiger 存储引擎。

##### **MongoDB（persistent）**

这个变体提供单个 MongoDB 实例，使用**持久化**存储，**不做复制**。

##### **MongoDBReplicated（persistent）**

这个变体提供多个 MongoDB 实例，使用持久化存储，因此具备：

- 冗余与数据可用性
- 复制
- 自动故障转移
- 读操作可横向扩展

默认参数会创建三个 MongoDB 节点。

#### **MongoDBReplicatedSharded（persistent）**

该方案由三个模板协同工作，提供一个带复制与分片的 MongoDB 服务。

##### ***MongoDBConfigServer（persistent）***

##### ***ReplicaSet（persistent）***

这个变体提供一个复制的配置服务器（见下文的橙色部分）。该组件由其他组件在内部使用。

这个变体提供三副本的 MongoDB 复制服务器（见下文绿色部分）。

##### ***ShardRouter***

这个变体为分片服务器提供三副本的路由器（见下文绿色部分）。

**MongoDB 各变体如何满足 NFR 要求**

MongoDB 提供基于角色的方式，对用户访问数据或执行数据库功能进行授权。角色由一组权限组成，拥有特定角色的用户即具备这些权限。除了一组内置角色，也可以定义应用专用的角色。

所有到数据库的连接都配置了 TLS 加密，保证服务器与客户端之间的数据传输安全。这里同样用到 CNCF 工具 **cert-manager** 来创建和管理证书。

所有变体都可以扩缩容：内存 limit、CPU request 可调；持久化模板还可以额外调整持久存储容量。

复制类模板可以利用 Kubernetes 的内置能力扩缩。水平扩展通过为某个组件增加额外实例（副本）来实现，具体做法在使用说明中有描述。

所有数据都存在 MongoDB 实例里。使用复制模板可以获得更多实例，从而在主实例不可用时依然保证可用性。副本数量在组件的配置中设定，详见该组件的使用说明。

监控同样使用 **Prometheus** 和 **Grafana**。Prometheus 是 Kubernetes 环境下最流行的监控框架之一。每个运行 MongoDB Pod（副本集成员）的节点上，都有一个 `mongodb_exporter` 的 sidecar 容器。exporter 充当 MongoDB 实例与指标服务器 / Prometheus 之间的接口。这个指标服务器也运行在一个独立的 Pod 里，可供整个 namespace 访问。MongoDB exporter 把指标暴露在 `/metrics` 端点上，Prometheus 容器随后抓取 `mongodb_exporter` 容器的 `/metrics` 端点。MongoDB exporter 按固定间隔从 MongoDB 容器采集指标，并以 HTTP 端点形式暴露，供 Prometheus 访问和抓取。

持久化变体的备份与恢复由 **Percona** 的一致性备份方案（一个开源框架）管理。该框架会考虑复制延迟、复制优先级，并优先选择 `hidden` 成员，以此自动发现健康的备份成员；它还能跨多个独立分片创建集群一致的备份。

**Elastic 的数据库方案**

Elastic 的方案定义为四个变体：

##### **Kibana（persistent）**

这个变体提供 Elasticsearch 的图形界面，充当观察数据库的窗口。

##### **Logstash**

Logstash 镜像被设计为可通过位于 GIT 服务器上的仓库来自定义数据与功能。要使用它，你需要提供一个源仓库。

##### **Elasticsearch（ephemeral）**

这个变体提供一个不带持久化存储的 Elasticsearch 实例。

##### **Elasticsearch（persistent）**

Elasticsearch 是一个开源搜索与分析引擎，基于 Apache Lucene 搜索引擎。

##### **ElasticsearchReplicatedSharded（persistent）**

这个变体提供一个 Elasticsearch 集群，具备：

- 复制
- Data + Admin + Client 节点角色
- 读操作可扩展
- 自动故障转移
- 分片

**Elastic 各变体如何满足 NFR 要求**

所有版本都可以扩缩容：内存 limit、CPU request 可调；持久化模板还可以额外调整持久存储容量。

复制类模板版本可以利用 Kubernetes 的内置能力扩缩。水平扩展通过为某个组件增加额外实例（副本）实现。

Elastic 的授权与认证是可插拔的，通过配置文件进行配置。

**Cassandra 的数据库方案**

Cassandra 的方案定义为四个变体：

##### **Cassandra（ephemeral）**

这个变体提供以下能力：

- ACID 兼容
- 存储过程
- 复杂事务

##### **CassandraReplicatedSharded（Ephemeral）**

这个变体提供一个具备复制能力的原生集群：

- 复制
- 分片
- 无单点故障
- 持续可用
- 多地域

##### **Cassandra（persistent）**

这个变体提供相同的功能，唯一区别是数据库存储具备持久性。

##### **CassandraReplicatedSharded（persistent）**

这个变体提供一个原生集群，具备：

- 复制
- 分片
- 无单点故障
- 持续可用
- 多地域

**Cassandra 各变体如何满足 NFR 要求**

Cassandra 的认证是可插拔的，在配置文件中配置。默认发行版自带两个选项。

默认情况下，Cassandra 配置为不进行认证检查，因此不需要凭据。这个设置用于完全关闭认证。但要注意：使用认证是 Cassandra 权限子系统的必要条件，所以一旦关闭认证，权限也就实际上关闭了。

默认发行版包含 **PasswordAuthenticator**，它把加密后的凭据存放在系统表中，可用于启用简单的用户名 / 密码认证。

Cassandra 的授权是可插拔的，通过 `cassandra.yaml` 中的 **authorizer** 设置进行配置。默认发行版自带两个选项。

所有版本都可以扩缩容：内存 limit、CPU request 可调；持久化模板还可以额外调整持久存储容量。

复制类模板版本可以利用 Kubernetes 的内置能力扩缩。水平扩展通过为某个组件增加额外实例（副本）实现。

**结论**

总的来说，由 Kubernetes 和 Prometheus 等 CNCF 技术驱动的数据库即服务（DBaaS）方案，提供了一种可扩展且高效的数据库管理方式。借助 PostgreSQL 的可靠性和 MongoDB 的灵活性，组织可以简化数据库管理，把精力集中在应用开发上。作为全球数字服务领导者，Infosys 展示了企业如何借 CNCF 之力驾驭 DBaaS，交付高可用、高性价比的云原生方案。这种做法能在现代环境中保证快速可扩展性、运营效率与灵活性。

---

## 总结

1. **核心设计是「变体矩阵」而不是「一个万能数据库」。** 每个引擎按持久化 / 复制 / 分片三个维度切分，用户按场景选 CRD 变体，而不是给一个实例打一堆参数开关。这个模式的好处是每个变体的语义清晰、可测试。
2. **横向能力全部外置。** TLS 归 cert-manager，监控归 Prometheus + Grafana（exporter 作为 sidecar），备份归 WAL-G 或 Percona 的备份框架，扩缩容归 Kubernetes。数据库镜像本身不需要内建这些能力，这也是它能同时支持四种引擎的原因。
3. **PostgreSQL 的坑在「有高可用但没自动故障转移」。** Log-Shipping Standby 只是把 WAL 送到备机，主库挂了仍需要人工切换，所以复制变体必须引入 Patroni——这一点在选型时最容易漏。
4. **注意原文的三个不一致之处**：PostgreSQL 一节说「三个变体」但列了四个；MongoDB 一节点名了三个组件却没给架构图；Cassandra 一节把「ACID 兼容、存储过程」当作 ephemeral 变体的能力列出，而这两项与是否持久化其实无关。翻译保留了原文表述，但不应据此推断实现细节。
5. **这套方案没回答的问题**：连接池与读写分离怎么做、跨可用区拓扑怎么摆、备份恢复的 RTO/RPO 是多少。如果要拿它当生产方案，这三项需要自己补。
