# 《Designing Data-Intensive Applications》第 2 版 · 第 11 章 读透笔记

> 第 11 章 *Batch Processing*（原书 p451–486，对应本 PDF p475–510，PDF 第 475–510 页，全书 673 页）
> 页码换算：PDF 页 = 书页码 + 24（PDF 475 的页脚即 451）；正文实际写到 p485，
> PDF 第 510 页为空白页
> Martin Kleppmann / Chris Riccomini，O'Reilly
>
> **本文性质**：阅读笔记，不是原书译文。观点经过我重新组织与重述；
> 凡属我补充的解释，均标为 `💡 补充`，未标注的都是原书已有的论述。

---

## 这一章想解决什么

前面十章讲的全是「你问一句，系统尽快答一句」。这一章换了一种时间尺度：
**没有人等结果，作业自己跑完为止**。

两者的差别可以归到四个维度上：

| | 在线系统（online） | batch processing（批处理）（batch / offline） |
|---|---|---|
| 输入 | 一次请求的数据 | 只读、**有界**的输入数据集 |
| 输出 | 响应 | 每次运行**从头生成**的新数据集 |
| 主要指标 | 响应时间 | 吞吐 |
| 副作用 | 读写状态 | 尽量没有 |

这条「输入不可变 + 无副作用」的约束不是洁癖，是本章一切好处的来源：

- **人能容错**（human fault tolerance）：代码有 bug、输出脏了，回滚代码重跑即可，
  或者干脆留着旧输出、切回去（对象存储与开放表格式把这叫 time travel）。
  读写型数据库没有这个性质——坏数据写进去了，回滚代码救不回来。
- 因此**不可逆性被压到最低**，功能可以放开手脚迭代。
- 同一批文件可以被多种作业复用，包括「监控上一个作业输出是否异常」的作业。
- 比借 OLTP 库或应用服务器跑批更省资源。

代价也一并说了：多数框架**必须等整个作业跑完**下游才能用输出；输入改一个字节就要
全量重算；作业可能跑几分钟到几天；有些系统遇到故障直接整个重跑，有些则做到单任务级容错。

作者开篇引 Knuth 谈 TeX 的话作题记——系统不能太受单个人影响，真正的考验来自
不同视角的人各自拿它做实验。放在这一章并不突兀：Unix 管道、MapReduce、dataflow 引擎
正是三代人拿同一件事反复做实验的结果。

---

## 1. Unix 工具里的 batch processing

### 1.1 一行日志能榨出什么

NGINX 默认 access log 的一行，按格式定义拆开就是一条事实记录：

```
$remote_addr - $remote_user [$time_local] "$request" $status $body_bytes_sent "$http_referer" "$http_user_agent"
```

即：某时刻、某个 IP、请求了某个路径、状态码 200、响应 3377 字节、浏览器是 Chrome 137、
是从哪个页面链过来的。作者特意点明：**日志解析看起来像练手题，其实是很多公司运维的主干**，
从广告管道到支付处理都靠它——这也正是 MapReduce 与「大数据」浪潮起来的一个推力。

### 1.2 五个命令做一次 Top-5

```
cat /var/log/nginx/access.log |
  awk '{print $7}' |
  sort             |
  uniq -c          |
  sort -r -n       |
  head -n 5
```

每一步各司其职，值得记住的是**为什么非要有第一个 sort**：
`uniq` 只比较**相邻**两行，所以必须先把相同 URL 排到一起，才能让 `uniq -c` 一边去重一边计数。
后面那个 `sort -r -n` 才是真正的排序需求（按次数降序）。

想换分析口径只改一个参数：去掉 CSS 就写 `$7 !~ /\.css$/ {print $7}`，
统计客户端 IP 就换成 `{print $1}`。这种**改一个词就换一种分析**的灵活性，
是它比写程序更顺手的地方。

### 1.3 同样的活，写成 Python 会怎样

一个 `defaultdict(int)` 计数器，逐行 `line.split()[6]` 累加，最后排序取前五。
语法上不输太多，但**执行流完全不同**——这个差别在小文件上看不出来，在大文件上就是生死问题。

### 1.4 排序 vs 内存聚合：谁更好取决于工作集

| | Unix 管道 | Python 脚本 |
|---|---|---|
| 状态放哪 | 磁盘上的有序文件 | 内存里的哈希表 |
| 工作集大小 | 不需要容纳全部 key：分批排序、落盘 compaction（归并） | 只与**去重后的 key 数**有关 |
| 超出内存时 | 自动 spill 到磁盘、多路 compaction | 直接 OOM |
| 典型瓶颈 | 读盘速率 | 内存容量 |

关键概念是 **working set**：作业需要随机访问的内存量。
一百万个日志行都指向同一个 URL，哈希表里也只占「一个 URL + 一个计数器」。
所以小到中型站点，1 GB 内存够了，笔记本都能跑。

但一旦工作集超过内存，排序法的优势就出来了——它用的正是第 3 章「日志结构存储」的老套路：
内存里排好一批就落成有序段文件，再把多个有序段 compaction 成更大的有序文件。
compaction 排序的访问模式是**顺序**的，对磁盘友好（第 130 页讨论过 SSD 上顺序与随机的差距）。
GNU coreutils 的 `sort` 还会自动 spill、自动多核并行，所以那五行管道在面对大数据时
不会崩，瓶颈通常只是把输入读进来有多快。

而 Unix 工具的死穴只有一句：**它跑在一台机器上**。数据大到内存和本地磁盘都装不下，
就该请出分布式 batch processing 框架了。

> 💡 **补充**：这个「排序法 vs 哈希法」的对照，其实就是后来所有分布式聚合引擎的
> 内部选择。排序法的好处是**结果有序、可流式 compaction、内存占用可控**，坏处是要写盘；
> 哈希法的好处是快、一次扫描，坏处是必须把某个 key 的全部数据装进内存。
> 现代引擎（如 Spark）两者都实现，由优化器按数据量与倾斜程度挑。
> 你在调优时看到「把 sort-merge 换成 hash aggregate」，本质就是在切换这一节的两种策略。

---

## 2. 分布式系统里的 batch processing

作者的类比非常值钱：**分布式 batch processing 框架 = 分布式操作系统**。
单机上跑那条管道，靠的是三样东西；分布式框架里三样一一对应：

| 单机 | 分布式对应物 | 本章位置 |
|---|---|---|
| 文件系统（经 OS 接口访问磁盘） | 分布式文件系统 / 对象存储 | §2.1、§2.2 |
| 进程调度器（分配 CPU） | 作业编排器（YARN / Kubernetes） | §2.3 |
| 用管道相连的一串进程 | 作业组成的 DAG（workflow） | §2.3.5 |

### 2.1 分布式文件系统

先把单机文件系统的层次摆出来，才能看出 DFS 差在哪：

```
应用 → VFS（统一 API） → 文件系统层（ext4 / XFS，切块 + inode/目录元数据）
     → page cache（缓存最近访问的块） → 块设备驱动 → 磁盘
```

DFS 结构一致，只是块散在很多机器上。差别集中在三点：

- **块大得多**：HDFS 默认 128 MB，JuiceFS 与不少对象存储用 4 MB，而 ext4 是 4,096 字节。
  块大 → metadata（元数据） 少（PB 级数据上这是决定性的）→ 「寻道到块」的开销相对「读块」被摊薄。
- **允许不满块**：物理设备写不了半个块，DFS 没这限制。900 MB 文件配 128 MB 块，
  就是七个满块加一个 4 MB 的尾块。
- **读块 = 发网络请求**：每台机器跑一个 daemon（HDFS 叫 DataNode，GlusterFS 叫 glusterfsd，
  本书统称 data node），对外提供读写本地块的 API；metadata 由 NameNode 之类服务维护
  （DeepSeek 的 3FS 把元数据落到 FoundationDB 这类 KV 上）。

page cache 也照搬：块本来就是 data node 上的普通文件，读写自然过 OS 的页缓存，
热块就留在内存里。有的系统还多加层，比如 JuiceFS 的客户端缓存与本地盘缓存。

VFS 的对应物是 **DFS 协议**——一个可插拔接口，谁实现谁就能被用。
最成功的例子是 S3 API 被 MinIO、Cloudflare R2、Tigris、Backblaze B2 等广泛兼容；
另一个方向是 POSIX 兼容（经 FUSE 或 NFS 接进 VFS），EFS、Archil 这类把 NFS 前端
接到分布式 metadata 与数据节点上，客户端仍只连一个 endpoint。

> 边栏 **Distributed Filesystems and Network Storage** 补了一个容易混的点：
> DFS 是 shared-nothing，NAS/SAN 是 shared-disk（集中式存储设备 + Fibre Channel 之类专用网络）。
> shared-nothing 只要普通数据中心网络和普通机器，便宜，但故障率高，所以块要 replication（复制） 多份；
> 也可以用 Reed–Solomon 纠删码，存储开销比全量 replication 低——思路同 RAID，
> 区别只是 replication 与访问都走普通网络。

replication 还有个副作用是好事：调度器可以把任务放到**存有输入副本**的节点上执行，负载更均衡。

### 2.2 对象存储

S3、GCS、Azure Blob、Swift 已经成了 DFS 的常见替代。两者边界在变模糊
（FUSE 能把 S3 挂成文件系统，JuiceFS、Ceph 同时提供对象与文件两套 API），
但作者提醒：**API 看着一样，语义、性能、一致性可能差很远**，选型时必须验证。

对象存储的模型很小：

- `s3://bucket/key`，bucket 名全局唯一，key 在 bucket 内唯一；
- `get` 读、`put` 写；**对象写入后不可变**，改就是整个重写（少数例外：Azure Blob 与
  S3 Express One Zone 支持 append）；没有 `fopen`/`fseek` 这种文件句柄。
- 看起来有目录，其实**没有目录**——斜杠只是 key 的一部分，是约定。

拿它当目录用，有两处会咬人：

- 按前缀 list 相当于 `ls -R`，会**递归**返回子路径下的对象；
- **空目录不存在**。把某前缀下的对象删光，这个「目录」就消失了；惯例是放一个 0 字节对象占位。

更麻烦的是缺失文件系统语义：硬链接、符号链接、文件锁基本没有；
rename 非原子（复制到新 key 再删旧 key），重命名「目录」得逐个对象改 key。

最后是定位差异：KV 存储优化的是 KB 级、高频低延迟读写；DFS/对象存储优化的是
MB~GB 级、低频大块读写（不过 S3 Express One Zone 已经把延迟做到单毫秒级，开始往 KV 靠）。
另一处关键区别是**计算与存储是否同址**：HDFS 允许把任务调度到有副本的机器上，省网络；
对象存储通常存算分离，多花带宽但换来 CPU/内存与存储各自独立伸缩。

### 2.3 分布式作业编排

在单机上，是内核在做这些事：把 `awk` 的输出接到 `sort` 的输入、给每个进程分内存、
公平调度 CPU、隔离内存与 IO 边界。分布式里，这个角色叫 **job orchestrator**。

提交作业时带的是这样一份 metadata：任务数、每任务要多少内存/CPU/磁盘、作业 ID、
访问凭据、输入输出等参数、硬件要求（GPU、磁盘类型）、可执行代码位置。

编排器由三块组成（各家叫法不同，但结构几乎一致）：

| 组件 | 干什么 | 实现举例 |
|---|---|---|
| **Task executor** | 每个节点上的 daemon：拉代码、起进程、发心跳、报状态、管本机资源；配合 cgroups 做安全与性能隔离 | YARN 的 NodeManager、K8s 的 kubelet |
| **Resource manager** | 存全集群状态（硬件、任务状态、网络位置、节点存活），提供全局视图；集中式，因此可能成为扩展性与可用性瓶颈 | 状态存 ZooKeeper（YARN）/ etcd（K8s） |
| **Scheduler** | 收启停与查询请求，按请求 + 集群状态决定哪个任务跑哪个节点 | 与上面同属编排器 |

除通用调度器外，还常有**应用专属调度器**处理特殊需求（比如某查询阈值到了就自动扩只读副本）。
YARN 管它叫 ApplicationMaster，K8s 叫 operator。

### 2.3.1 资源分配：一个五节点的例子

集群 5 个节点、共 160 核，先后来了两个各要 100 核的作业。怎么排？

- 各给 80 个任务，先跑着，空出来再补剩下的 20 个；
- **gang scheduling**：一个作业的 100 个任务同时起来，跑完再给下一个；
- 第二个作业来得晚，调度器信息不全——把 100 核都给第一个，还是留一部分等一个
  「可能来也可能不来」的作业？

这个玩具例子里已经全是硬取舍：gang scheduling 要等 100 核同时可用，节点会空转、利用率掉，
多个作业都这么等还可能死锁；不预留则可能被别的作业抢走，长期凑不齐 → 饿死；
抢占（preempt）能腾位置，但被杀的任务以后要重跑，效率同样下降。

真实规模下这问题是 **NP-hard**，求最优解不现实。于是实践里用启发式：
FIFO、DRF（dominant resource fairness）、优先级队列、按容量/配额调度、各种 bin-packing。
细节超出本书范围。

### 2.3.2 调度 workflow

一个作业的输出常常是另一个（或好几个）作业的输入，于是形成 **workflow / DAG**。
为什么需要多作业串起来，作者给了三个理由：

1. 一份输出被多个团队的作业消费——写到一个公共位置，各自订阅；
2. 跨工具搬运——Spark 写 HDFS，Python 脚本再触发 Trino 查询 HDFS 并输出到 S3；
3. 管道内部本身要分阶段——上一阶段按 key A sharding（分片），下一阶段要按 key B sharding，
   那就让上一阶段直接产出下一阶段需要的 sharding 方式。

单机的管道只用一个小的内存缓冲区，满了就让生产者等（backpressure），不落文件。
Spark、Flink 也支持任务间直接传数据（跨机就走网络）。但**更常见的是落盘解耦**：
上游写 DFS/对象存储，下游去读，两个作业因此可以在不同时间跑。
下游有多个输入时，workflow 调度器会等所有上游成功后再启动它。

这里有个容易混淆的术语区分：YARN 的 ResourceManager、Spark 内置调度器都是**按单个作业**调度，
不管整个 workflow；管依赖的是 **workflow 调度器**——Airflow、Dagster、Prefect
（它们取代了 Oozie、Azkaban 这类 Hadoop 时代的工具）。50~100 个作业的 workflow 很常见，
大公司里跨团队互相读输出更是常态，所以工具支持很重要。

> 边栏还澄清了「workflow」在两处的不同含义：第 187 页的 durable execution 引擎是
> 把一串**通常发 RPC** 的步骤可靠地跑完；batch processing 语境下的 workflow 是一串**不发 RPC**、
> 只做「读数据集→写数据集」的作业。前者单次处理的数据量通常小得多，但界限并不锐利。

### 2.3.3 故障处理

长跑作业 + 大量并行任务，几乎必然会碰到 at-least-once（至少一次） 任务失败：硬件故障（尤其廉价机器）、
网络中断，或者**被调度器主动抢占**。

抢占不是意外而是策略：低优先级任务便宜、随时可被杀，高优先级任务贵。
云上的名字分别是 EC2 spot instance、Azure spot VM、GCP preemptible instance。
batch processing 多半不敏感于时延，正好用这些空闲算力降成本——代价是抢占比硬件故障**更频繁**。

好消息是 batch processing 重算输出，所以任务失败好处理：删掉半成品、换个机器重跑。
但为一个任务失败重跑整个作业太浪费，所以 MapReduce 及其后继者让并行任务**彼此独立**，
以便按单任务粒度重试。

麻烦的是「上游任务的输出要当下游输入」时怎么保证一致：

| 系统 | 中间数据放哪 | 丢了怎么办 | 代价 |
|---|---|---|---|
| **MapReduce** | 一律写回 DFS，写完才允许下游读 | 重跑上游 | DFS 写放大，慢 |
| **Spark** | 尽量留在内存，装不下 spill 到本地盘；只把最终结果写 DFS | 记 lineage，按需**重算** | 重算链可能很长 |
| **Flink** | 定期对任务做 **checkpoint** 快照 | 从快照恢复 | 快照本身有开销 |

### 2.4 Hadoop 生态：本章里的零散线索

本书**没有**给 Hadoop 生态单独设节，它的各个部件是散在论证里被提到的。
但把这些碎片拼起来，正好是一张完整的旧架构图，值得单独收拢一次：

| 层 | Hadoop 时代的答案 | 本章出处 |
|---|---|---|
| 存储 | **HDFS**（默认块 128 MB），NameNode 管 metadata，DataNode 存块 | §2.1 |
| 资源与调度 | **YARN**（Yet Another Resource Negotiator），NodeManager 起任务，ResourceManager 管全局，集群状态存 ZooKeeper | §2.3 |
| 计算 | **Hadoop MapReduce**（shuffle 的讲解样本） | §3.1、§3.3 |
| SQL | **Hive**（带基于代价的优化器） | §3.5 |
| 工作流 | **Oozie**、**Azkaban** | §2.3.2 |
| 应用专属调度 | YARN 的 **ApplicationMaster** | §2.3 |

作者的判断毫不含糊：MapReduce「现在已经基本过时，在 Google 已不再使用」。
这条脉络上被点名的替代者是清楚的——

- 存储：HDFS / GlusterFS / CephFS → **S3 这类对象存储**；
- 工作流：Oozie / Azkaban → **Airflow / Dagster / Prefect**；
- 计算：MapReduce → **Spark / Flink 与数仓查询引擎**。

> 💡 **补充**：这张表解释了一个常见困惑——为什么老资料里「Hadoop」像一整套世界观，
> 而新资料里它几乎只剩 HDFS 和 YARN 两个零件。原因是 Hadoop 原本靠**捆绑**取胜：
> 存储、调度、计算、SQL、工作流一站式配齐，这在 2010 年前后是巨大优势。
> 但每一层后来都被更专精的东西替换掉了，而被替换的顺序恰好是**从上层到下层**——
> 先是计算（Spark 取代 MapReduce），再是工作流，最后存储层被对象存储蚕食。
> 所以今天说「上 Hadoop」，往往实际只需要它的存储或调度；
> 而如果新系统本来就在云上，这两样也常常不必自建。判断一个「Hadoop 集群」是否还值得维护，
> 可以照这张表逐层问：这一层有没有更便宜的替代品？

---

## 3. batch processing 编程模型

![MapReduce 的 shuffle](/images/posts/ddia/ch11/01-shuffle.svg)

map 与 reduce 都不难写，真正的成本在中间那一步：**把同 key 的数据聚到一起**。
理解了 shuffle，就理解了为什么批处理的瓶颈通常在网络与磁盘，而不在 CPU。


两种主流模型：**MapReduce** 与 **dataflow 引擎**。
作者的态度很明确——dataflow 引擎在实践中已经基本取代 MapReduce，
但 MapReduce 影响了后来几乎所有框架，所以仍值得先讲清楚。

### 3.1 MapReduce

它和前面那条 Unix 管道几乎一一对应：

| 步骤 | 做什么 | 管道里的对应 |
|---|---|---|
| 1 | 读输入文件、切成记录（记录分隔符常是 `\n`；格式如 Parquet 列式、Avro 行式） | `cat` |
| 2 | 调 **mapper**，从每条记录抽出 key/value | `awk '{print $7}'` |
| 3 | 按 key 排序（**隐式**，不用你写） | `sort` |
| 4 | 调 **reducer**，遍历已排序的 key-value | `uniq -c` |

只有 2 和 4 是你写的代码。1 由 input format parser 负责，3 是框架内建的，而这步排序
正是后面 §3.3 shuffle 的基础。

两个回调的性格很不一样：

- **Mapper**：每条记录调一次，只负责抽 key/value，可以产出 0 到多个键值对，
  **不跨记录保留状态**，所以天然可并行——可以有很多 mapper 跑在输入的不同部分上。
- **Reducer**：框架把同 key 的所有 value 收齐，用迭代器喂给它，它产出输出记录；
  不同 key 的 reducer 也能并行。

日志例子里第二步排序（按请求数排名）在 MapReduce 里要靠**第二个作业**实现，
把第一个作业的输出当输入。所以可以这样理解两者的分工：
**mapper 把数据整理成适合排序的形状，reducer 处理已经排好序的数据。**

> 边栏 **MapReduce and Functional Programming** 说明这套模型来自函数式编程：
> Lisp 的 `map` / `reduce`（fold）作为高阶函数，如今在 Python、Rust、Java 里都有。
> SQL 提供的多数操作都能建在 MapReduce 之上。关键在**避免可变状态**——
> mapper/reducer 只依赖框架显式传入的数据，框架就敢把独立的调用并行到不同节点，
> 也敢在失败后拿同样输入在另一台机器上重调。

它的两个硬伤也直说了：用裸 MapReduce API 写复杂作业**非常费劲**
（连 join 算法都得从头实现），而且**慢**——基于文件的 I/O 让作业无法 pipelining，
下游必须等上游整个写完。

### 3.2 Dataflow 引擎

Spark、Flink 的思路是：**把一个 workflow 当成一个作业**来处理，而不是拆成互不相关的子作业。
因为它们把数据在多个处理阶段之间的流动显式建模，所以叫 dataflow engine。

能力上比 MapReduce 宽：仍支持逐条记录调用的低层 API，但也提供 `join`、`group by`
这类高层算子；靠 sharding 并行，靠网络把上游任务输出拷给下游；算子不再必须严格交替
map → reduce，可以自由组合。这些 API 用的是关系式的积木——
按字段 join、按 key 分组、按条件过滤、按计数/求和聚合——内部都落到下一节的 shuffle。

相比 MapReduce，收益列了六条，值得逐条对照：

1. **排序只在需要的地方做**，不再默认夹在每对 map/reduce 之间；
2. 连续多个**不改变 sharding**的算子（map、filter）可以合成一个任务，省掉数据拷贝；
3. join 与依赖全部显式声明，调度器知道「什么数据要在哪里」，于是能做**本地性优化**——
   把消费者放到生产者同一台机器上，走共享内存缓冲区而不是网络；
4. 算子间的中间状态留在内存或本地盘即可，比写 DFS/对象存储（要复制多份、每份都落盘）I/O 少得多。
   MapReduce 对 mapper 输出已经这么做了，dataflow 引擎把它推广到**所有**中间状态；
5. 算子**输入就绪就能开跑**，不必等前一阶段整体结束；
6. 复用已有进程跑新算子，省掉 MapReduce 每任务起一个 JVM 的启动开销。

同样的计算，dataflow 引擎通常显著更快。思想源头是 Dryad、Nephele 这些研究系统。

### 3.3 Shuffle：batch processing 的地基

输入输出都大到装不下一台机器，就需要一个**两端都 sharding**的分布式排序算法，这就叫 **shuffle**。

先纠正一个语义陷阱：洗牌（shuffle a deck）是打乱成随机顺序，
而这里的 shuffle 产出的是**有序**结果，没有任何随机性。

MapReduce、Spark、Flink、Daft、Dataflow、BigQuery 都实现了可扩展的 shuffle。
书里拿 Hadoop MapReduce 讲，但概念通用。以输入分三片（m1、m2、m3）、
reducer 也三个为例：

```
map 端：
  每个 map task 读一片输入，逐条喂给 mapper
  mapper 输出键值对 → 按 key 的哈希决定写进哪个 reducer 的文件
  → 每个 mapper 为每个 reducer 各建一个文件（如 m1→r2）
  → 写的同时在文件内排序：内存里先攒有序批次，落成段文件，再逐级归并

reduce 端：
  各 reducer 连到每个 mapper，把自己那份有序文件拷到本地盘
  → 拿到全部 mapper 的份额后，按序归并（mergesort 式）
  → 同 key 的记录现在相邻，即使来自不同 mapper
  → reducer 每个 key 调一次，迭代器给出该 key 的所有 value

输出：
  reducer 的输出顺序写入「一个 reduce task 一个文件」（r1、r2、r3）
  → 这些就是输出数据集的分片，写回 DFS / 对象存储
```

注意两个数量关系：**map task 数由输入 sharding 数决定，reduce task 数由作业作者配置**，两者可以不等。
而「同 key 必到同一个 reducer」是靠 `hash(key) % 分区数` 保证的——和第 7 章按 key 哈希 sharding 是同一套。

现代系统的 shuffle 更讲究：BigQuery 之类把数据尽量留在内存、并写往专门的 external sorting service，
既加速又靠 replication 提供容错。

### 3.4 Join 与 Grouping

![分布式 join 的两种哈希策略](/images/posts/ddia/ch11/02-join-algorithms.svg)

选哪种取决于两边大小：一大一小就广播，两边都大就只能按 key 分区。


书里的例子很典型：左边是登录用户的行为事件（activity events / clickstream，事实表），
右边是用户资料库（维度表），合起来就是 star schema（星型模式）。想分析「某些页面是不是更受年轻人欢迎」，
就得用 `date_of_birth` 把两张表 join 起来——而两张表都大到必须 sharding。

MapReduce 里能借的力就是 shuffle 的性质：**同 key 的键值对，不管原来在哪个 sharding，都会聚到同一个 reducer**。
于是拿 user ID 当 key：

- mapper A 扫行为事件，输出 `userID → 页面 URL`；
- mapper B 扫用户库，输出 `userID → 出生日期`。

shuffle 之后，某个 reducer 手里同时有这个人的生日和他所有的浏览记录。
再让排序把「用户库来的那条」排在前面（`secondary sort`），reducer 就很简单：
把第一条 value 当生日存进局部变量，然后遍历同 user ID 的事件，逐条输出「URL + 生日」。

这个算法的漂亮之处在于：**任一时刻内存里只有一条用户记录，全程不需要发网络请求**。
它叫 **sort-merge join**——mapper 输出按 key 排序，reducer 再把两侧的有序列表 compaction。

接下来第二个作业把 key 换成 URL 再 shuffle 一次，reducer 遍历某个 URL 的所有浏览记录
（已带生日），按年龄段计数即可——这就是 group by + 聚合。

### 3.4.1 三种 join 算法对照

书里只展开了 sort-merge join；下面这张表把 batch processing 里最常见的三种放一起，便于横向比较：

| | **Sort-merge join** | **Broadcast hash join** | **Partitioned hash join**（shuffle hash join） |
|---|---|---|---|
| 适用前提 | 两侧都大，但能按同一 key sharding | 一侧**小到能塞进内存**（几十 MB~几 GB） | 两侧都大，且已按 join key sharding |
| 数据怎么动 | 两侧都 shuffle，按 key compaction | 小表**广播**到所有节点，大表原地不动 | 两侧各自 shuffle 到同一分区，再在分区内建哈希表 |
| 内存需求 | 极小（流式归并，一条记录级） | 小表**全部**驻留内存 | 每个分区的一侧建哈希表 |
| 网络开销 | 大（两侧全量重分布） | 小（只复制小表） | 大（两侧全量重分布） |
| 能否处理数据倾斜 | 好（排序天然稳） | 与倾斜无关（大表不参与哈希） | 差（某 key 过大则该分区 OOM） |
| 输出是否有序 | **有序**（省掉后续 sort） | 无序 | 无序 |
| 书里是否展开 | ✅ 是 | ❌ 否 | ❌ 否 |

> 💡 **补充**：上表后两列是本文补的，原书没有展开，但理解它们能解释很多实际现象。
> **Broadcast hash join** 是优化器最爱的招：小表（比如几千行的维度表）直接分发到每个执行器，
> 大表边扫边探哈希表，一次扫描、零 shuffle。所以「维度表要小」是有硬性工程含义的。
> **Partitioned hash join** 则是把 shuffle 当分组手段：先按 key 把两侧都打到同一分区，
> 分区内一侧建表、另一侧探测。它比 sort-merge 快，因为不需要排序；但它对**热 key**
> 极其脆弱——某个 key 占了半张表，那一个分区就会 OOM，而 sort-merge 只会变慢不会崩。
> 这也解释了为什么优化器明知哈希更快，仍要留排序这条路：**倾斜是分布式 join 的常态**。

### 3.5 查询语言

背景判断：分布式 batch processing 的基础设施已经成熟到能在上万台机器上处理 PB 级数据，
「物理上跑起来」基本不是问题了，于是注意力转向**编程模型**。

结果就是大家一致投向 SQL。理由很实在：老数仓本来就用 SQL，分析工具和 ETL 工具都支持它，
所有开发者与分析师都会。除了少写代码，两个附带好处：

- **可交互**：分析师、产品、销售财务可以自己在终端或 GUI 里探索数据，
  batch processing 系统因此也能承接探索性查询；
- **执行更高效**：查询引擎要把 SQL 翻成语法树、再翻成物理算子，这个翻译过程正好是优化机会。
  Hive、Trino、Spark、Flink 都有基于代价的优化器，能看 join 输入的统计特征自动选算法，
  甚至重排 join 顺序以减少中间状态。

SQL 之外仍有小众选择：Apache Pig（把管道一步步写出来，而不是一个大 SQL）、
受它影响的 Morel、JSON 系查询语言（`jq`、JMESPath、JSONPath），
以及图查询（TinkerPop 的 Gremlin）。

> 边栏 **Batch Processing and Cloud Data Warehouses Converge** 讲了一段收敛史：
> 数仓原来是专用硬件 appliance + SQL；MapReduce 一派用通用语言、任意数据格式换扩展性与灵活性。
> 后来两边互相靠拢——批框架支持 SQL、用 Parquet 列存 + 优化执行引擎把关系查询做快；
> 数仓上云、实现了批框架那套调度/容错/shuffle，很多也用分布式文件系统。
> 现在 BigQuery 有 DataFrame 库，Snowflake 的 Snowpark 接 Pandas，
> Airflow/Prefect/Dagster 也都能编排云数仓。
>
> 但**并非所有作业都适合 SQL**：迭代式图算法（PageRank）、复杂 ML、
> 以及包含图像/视频/音频这类非关系、多模态数据的 AI 处理，都不好写。
> 云数仓也有自己的短板：列存下逐行计算效率差（这类活更适合别的 API 或批系统），
> 且通常更贵——大作业放 Spark/Flink 往往更省钱。
> 结论不是「选哪个」，而是按成本、便利、实现难度、可得性来定；
> 大企业往往同时有多种系统因而有选择余地，小公司则常常只养一套。

### 3.6 DataFrame

数据科学家习惯 R 与 Pandas 的 DataFrame：一组行、同列同类型，
不写一个大 SQL，而是调函数做 filter / join / sort / aggregate。

矛盾在于：DataFrame 原本是**本地、内存内**的，只能用单机装得下的数据；
而科学家想用同一套 API 去操作 batch processing 环境里的大数据集（SQL 与 MapReduce 都不合他们手感）。
于是 Spark、Flink、Daft 都提供了分布式 DataFrame。

作者提醒了一个**迁移陷阱**：

- 本地 DataFrame 通常**有索引、有顺序**；分布式 DataFrame 一般**没有**。
  依赖行序或索引写出来的逻辑，搬到集群上行为会变，性能也可能突然变差。
- 执行语义也不同：Pandas 调一个方法就立刻执行；Spark 会先把所有 DataFrame API 调用
  **翻成查询计划**，做优化，再交给分布式 dataflow 引擎跑。
- Daft 这类框架还同时支持客户端与服务端计算：小的内存内操作在客户端做，大数据集送服务端；
  两端靠 Apache Arrow 这类列式格式共享同一份数据模型。

---

## 4. batch processing 用在哪儿

作者的定位很干脆：**batch processing 擅长批量处理大数据，不擅长低延迟**。
所以凡是「数据多、且新鲜度不重要」的地方都有它。听起来限制很大，实际覆盖了大半数据处理：

- 会计与库存对账（核对交易与银行账户、库存）[30]；
- 制造业的需求预测，周期性批作业 [31]；
- 电商、媒体、社交训练推荐模型 [32, 33]；
- 很多金融系统本身就是批的——美国银行网络几乎完全跑在批作业上 [34]。

### 4.1 ETL

从生产库抽取、转换、加载到下游（多为数仓），ETL 与 ELT 本节的「ETL」一并代表。
批作业特别合适，因为数据转换大多是「embarrassingly parallel」的：过滤、投影、
以及数仓里常见的各种转换都能并行做。

配套优势是调度器：调度、编排、调试都成熟；失败常自动重试以覆盖瞬时故障，
反复失败则标为 failed，让人一眼看出管道里哪一环断了。Airflow 这类还内置了
MySQL、PostgreSQL、Snowflake、Spark、Flink 等几十种系统的 source/sink/query operator，
调度器与处理系统贴得紧，数据集成就简单。

可调试性也很关键：坏文件能直接翻出来看哪里不对，改完重跑即可。
比如某个输入文件缺了转换作业要用的字段，数据工程师能立刻定位，是改转换逻辑还是改上游作业。

组织层面有个趋势：数据管道过去由单一数据工程团队管（让做产品功能的团队写复杂批管道确实不公平），
如今编程模型与 metadata 管理的进步让各团队能自己维护。data mesh [35, 36]、
data contract [37]、data fabric [38] 这些实践提供了标准与工具，让团队能安全地把数据发布给全公司。

还有一层融合：数据管道与分析查询不只共享处理模型，还开始共享**执行引擎**——
很多 ETL 作业和读它输出的分析查询都跑成 SparkSQL、Trino、DuckDB 查询。
应用工程、数据工程、分析工程、业务分析之间的界线因此更模糊了。

### 4.2 分析（Analytics）

分析型查询（OLAP）本来就是扫大量记录做分组聚合，完全可以在批系统里跑。
分析师写 SQL，查询引擎读写 DFS/对象存储；表 metadata（表与文件的映射、列名与类型）
由 Iceberg 这类表格式与 Unity 这类 catalog 管理——这个架构就是 **data lakehouse** [39]。

两种查询形态：

| | Pre-aggregation | Ad hoc |
|---|---|---|
| 做什么 | 汇总进 OLAP cube 或 data mart 以加速查询 | 回答具体业务问题、查用户行为、排障 |
| 何时跑 | 按固定周期（由 workflow 调度器管） | 随时，迭代式 |
| 响应时间 | 不是重点（预计算阶段） | **重要**，直接影响分析师的等待 |
| 落到哪 | 数仓，或 Druid / Pinot 这类实时 OLAP | 批框架直接查 |

有了 SQL，批框架就能接表格与可视化工具：Tableau 有 SparkSQL、Presto 连接器，
Superset 支持 Trino、Hive、Spark SQL、Presto 等——这些最终都是在跑批作业。

### 4.3 机器学习

ML 是 batch processing 的重度用户，三类典型用途：

- **Feature engineering**：过滤、转换原始数据成可训练的形式。预测模型多要数值，
  文本、离散值都得先转成数值。
- **Model training**：训练数据是输入，训练出的**模型权重**是输出。
- **Batch inference**：数据大、又不需要实时结果时批量预测，也包括在测试集上评估。

框架层面有 Spark MLlib、Flink FlinkML，提供特征工程工具、统计函数、分类器。

推荐与排序这类应用还重度依赖**图处理**：很多图算法就是「沿一条边跳一次，
把信息从相邻顶点带过来，反复直到条件满足（没有边可走，或指标收敛）」。
图 batch processing 流行 **BSP**（bulk synchronous parallel）模型，也叫 Pregel 模型
（Google 的 Pregel 论文让它流行），实现有 Giraph、Spark GraphX、Flink Gelly。

LLM 的数据准备与训练也离不开 batch processing。原始文本（比如网页内容）通常就在 DFS/对象存储里，
预处理步骤恰好都很「批」：

- 从 HTML 抽纯文本、修掉畸形文本；
- 检测并去掉低质量、不相关、重复的文档；
- 分词（tokenize）并转成 embedding（每个词的数值表示）。

Kubeflow、Flyte、Ray 这类框架就是为这种负载造的——OpenAI 的 ChatGPT 训练流程里就用了 Ray [43]。
它们内置对接 PyTorch、TensorFlow、XGBoost 等库，也内置特征工程、训练、批量推理、微调的支持。

最后是交互层：科学家常在 Jupyter、Hex 这类 notebook 里试数据，
cell 依次执行产出表格、图或数据，而很多 notebook 背后就是经 DataFrame API 或 SQL 调 batch processing 系统。

### 4.4 把 derived data（派生数据） 服务出去（Serving Derived Data）

批作业常生产预计算/derived data 集——商品推荐、面向用户的报表、ML 特征——
这些数据最终要从 DFS/对象存储搬回生产库、KV 或搜索引擎里去服务线上流量。

**诱人的错做法**：在批作业里直接用数据库客户端，一条一条写进生产库。
能用（前提是防火墙允许批环境直连生产库），但作者列了三条反对理由：

1. **每条记录一次网络请求**，比批任务的正常吞吐慢几个数量级，客户端库就算支持 batching 也不够；
2. 批作业常几十上百任务并行，若都以 batch processing 的速率同时写同一个库，库很容易被打垮，
   连查询性能都受影响，进而牵连系统其他部分 [44]；
3. 批作业本该给「全有或全无」的输出保证——成功即每个任务 exactly-once（恰好一次） 的结果，
   整体失败则没有输出。但**在作业内部写外部系统会产生无法隐藏的可见副作用**，
   于是半成品的中间结果会暴露给别的系统；任务失败重启还可能重复写。

更好的做法是**推给流**（如 Kafka topic），第 12 章细讲。Elasticsearch、Pinot、Druid、
Venice [45] 这类 derived data 存储、以及 ClickHouse 这类云数仓，都内置了从 Kafka 摄取的能力。
这样做解决了几个问题：

- 流系统为**顺序写**优化，正合批作业的批量写模式；
- 流系统当**缓冲区**，下游按自己的节奏限速读，生产流量不受影响；
- 一个批作业的输出可被多个下游消费；
- 流系统可以做**安全边界**，部署在 DMZ 里，隔开 batch processing 网络与生产网络。

> 💡 **补充**：「流只解决吞吐，不解决原子性」这点值得展开。作者在正文里点明：
> 全有或全无仍需额外机制——作业完成时向下游发通知，下游在那之前把收到的数据
> 当作**未提交**状态藏起来（类似 read-committed 隔离）。
> 工程上这通常落成一个「版本号/水位」：先写数据到 `v42` 前缀，全部写完再原子地切指针。
> 这一招在 lakehouse 里叫 commit，在搜索索引里叫 alias 切换，本质是同一件事——
> **用一次 metadata 操作，把「可见性」从「数据写入」里解耦出来**。

另一种更常见于**数据库初始化（bootstrapping）**的做法：在批作业里**直接造一个新数据库**，
把生成的文件批量导入（bulk load）。很多系统有专用工具，如 TiDB 的 Lightning、
Pinot 的 Hadoop import 作业；RocksDB 还提供从批作业批量导入 SST 文件的 API。
这方式极快，也让系统能原子地在数据集版本间切换；
反过来，这种「整库重建」的模式做**增量更新**很困难。
所以实际常见混用：Venice 的 hybrid store 就同时支持按行增量更新与整库切换。

---

## 本章取舍总表

| 决策 | 选 A | 选 B | 倾向 |
|---|---|---|---|
| 排序 vs 哈希聚合 | 能 spill、结果有序、内存可控，但要写盘 | 快、一次扫描，但工作集必须进内存 | 去重 key 少 → 哈希；数据大 → 排序 |
| DFS vs 对象存储 | 计算可下推到数据所在节点，语义完整 | 存算分离、伸缩独立、便宜，但无语义（rename/锁/目录） | 新系统默认对象存储，除非依赖本地性 |
| 单作业调度 vs workflow 调度 | 简单，单个作业内自治 | 能表达跨作业依赖与重试语义 | 作业超两个就用 workflow 调度器 |
| MapReduce vs dataflow | 模型简单、边界清晰 | 快得多、算子自由组合、省 I/O | 新项目一律 dataflow |
| 精确容错 vs 便宜算力 | 恢复快，成本高 | spot/抢占实例省钱，任务随时被杀 | 长作业要用 spot 就必须做到任务级重试 |
| SQL vs 通用代码 | 优化器、可交互、生态全 | 图算法、复杂 ML、多模态数据表达力强 | 能用 SQL 就用，剩下交给 DataFrame/自定义算子 |
| 直写生产库 vs 走流 | 链路短 | 有缓冲、有 backpressure（背压）、可多消费、能做安全边界 | **别直写生产库** |
| 增量更新 vs 整库重建 | 省资源，但难保证原子切换 | 快、切换原子，但增量做不了 | 首次导入整库重建，之后走增量 |

---

## 三点读后感

**一、这一章真正的主题不是「大数据」，是「不可变输入带来的可重跑性」。**
MapReduce、Spark、Flink 的差别都在工程层，而「输入只读、输出每次重造」这个前提才是
batch processing 能容忍失败、能回滚、能让人犯错的原因。作者为此造了个词——human fault tolerance。
把这条想清楚，就会明白为什么「批作业里顺手写一下生产库」是原则性错误：
它把唯一一个可回滚的系统，变成了一个会留下不可逆痕迹的系统。

**二、shuffle 是本章的技术核心，join 只是它的应用。**
从 Unix 的 `sort | uniq` 到 PB 级 shuffle，同一条思路贯穿：
**先把同 key 的东西弄到一起，再逐个 key 处理**。理解了这一点，
sort-merge join、group by、二次排序、乃至第 12 章 stream processing（流处理） 的 keyed state，
都是同一件事的不同外衣。而所谓「分布式 join 优化」，多半只是
在「要不要为这次分组付 shuffle 的代价」上做加减法。

**三、本章的诚实之处在于承认 MapReduce 已经死了。**
「现在它在 Google 已不再使用」这句话，很多教材不会写。作者写它，
是为了腾出位置讲真正重要的东西：dataflow 引擎、查询优化器、DataFrame。
这也透出全书的一贯态度——**讲机制而不讲产品**。十年后 Spark 可能也不在了，
但「shuffle + 有界输入 + 派生输出」这套模型不会。

---

## 下一章

第 12 章 *Stream Processing*（p487 起）把本章的前提**拆掉一半**：
输入不再是**有界**的，而是随着时间不断到来的无界流，于是作业永不「完成」。
作者开篇就点明这个假设有多关键——MapReduce 里那个中心的排序操作，
必须读完全部输入才能开始输出，因为最后一条记录可能就是 key 最小、该排第一的那条；
而无界流下这种「等全部到齐」根本不成立。
批与流在机制上相似，但对「无界」这个假设的处理方式，会彻底改变系统设计。
