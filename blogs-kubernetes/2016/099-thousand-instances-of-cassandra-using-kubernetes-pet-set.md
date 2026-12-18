# 用 Kubernetes Pet Set 跑一千个 Cassandra 实例

> 原文标题：Thousand Instances of Cassandra using Kubernetes Pet Set
> 原文链接：https://kubernetes.io/blog/2016/07/thousand-instances-of-cassandra-using-kubernetes-pet-set/
> 发布日期：2016-07-13
> 原文作者：Chris Love（Datapipe）

---

## 核心要点

- 为了给 Kubernetes 1.3 的 Pet Set 做量产验证，Datapipe 在 GCE 上跨 4 个 zone 开了 1009 个 minion 节点，部署了 1000 个 Cassandra Pod，分布在 `DC1-Data` 与 `DC1-Analytics` 两个数据中心，各 500 个。
- Pet Set 补的正是「弱身份」的缺口：它给每个 Pod 提供稳定的 DNS 名（`cassandra-0`）、与序号绑定的稳定存储、有序的启停顺序，以及可预先知晓的 peer 名单。
- 整场演示最终消耗 8072 个 CPU 核、1009 个 IP、约 380 TB SSD 持久盘，单实例规格是 8 vCPU / 30GB 内存 / 340GB SSD，一个节点只跑一个 Cassandra。
- 这份规模不是「为跑而跑」：按 Cassandra 的副本配置，即使丢掉 333 个节点也不会丢数据或丢服务，这才是它值得被当成生产就绪证据的原因。
- 1.3 的 Pet Set 仍是 alpha：删 Pet Set 不会连带删 Pet 和它的存储，改镜像只能手工重建或逐个 orphan 再更新——升级路径是这道能力当时最大的短板。
- Pet Set 并非默认选项：只有应用真的需要稳定成员身份时才用，无状态副本用 Replica Set/RC 管要简单得多。

## 导读

这篇文章回答的是「一个 alpha 特性凭什么说自己能让 Kubernetes 承载分布式有状态系统」。作者没有停在功能列表上，而是把 Pet Set 直接推到 1000 个 Cassandra 实例的规模，用一台机器一个 Pet、一块盘一个 Pet 的物理隔离方式，同时验证了稳定身份、稳定存储与有序启停这三件事。真正有价值的不是那些漂亮的资源数字，而是它对边界的交代：哪些能力是 Pet Set 给的、哪些要用户自己兜（governing Service、删 Pet 后的存储回收、升级流程），以及为什么「弱身份」在无状态场景里反而是优点。读完你能判断自己的应用该不该进 Pet Set，也能看懂 `volumeClaimTemplates` 与 `pod.alpha.kubernetes.io/initialized` 这两个细节在当时的用意。

---

***编者按：**本文是[「Kubernetes 1.3 有什么新东西」系列深度文章](https://kubernetes.io/blog/2016/07/five-days-of-kubernetes-1-3)中的一篇。*

## 跑一场希腊宠物怪兽赛

在 [Kubernetes 1.3 发布](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)之际，我们想把新的 Pet Set 好好操练一遍。跑一千个 [Cassandra](https://cassandra.apache.org/) 实例，可以顺带证明 Kubernetes 1.3 已经生产就绪。往下读，你会看到我们怎么把 Cassandra 适配到 Kubernetes，以及我们做过的最大一次部署。

今天用容器跑一个基本的有状态应用并不难。挂一个 persistent volume，就能把磁盘挂进 pod，让数据活过 pod 的生命周期。但换成分布式的有状态应用，事情就开始变得棘手。Kubernetes 1.3 带来的 [Pet Set](https://kubernetes.io/docs/user-guide/petset/) 组件把这部分大大简化了。为了在真实规模上检验这个新特性，我们决定办一场希腊宠物怪兽赛（Greek Pet Monster Races）：让半人马和其他古希腊怪兽在多个可用区里跑了几十万场比赛。

[](https://upload.wikimedia.org/wikipedia/commons/thumb/4/42/Cassandra1.jpeg/283px-Cassandra1.jpeg)

熟悉这段词源的人都知道，Kubernetes 来自古希腊语 κυβερνήτης，意思是舵手、领航员、操舵者或船长。要记录比赛结果，我们得有个数据存储，于是选了 Cassandra——Κασσάνδρα，特洛伊国王 Priam 与王后 Hecuba 的女儿。既然通篇都在致敬古希腊语，那让古希腊怪兽来赛跑也就顺理成章了。

故事到这里开始有点跑偏：因为 Cassandra 后来也真的成了那些「宠物」。往下读，我们会解释。

Kubernetes 1.3 里最令人兴奋的新特性之一就是 Pet Set。Kubernetes 内部组织容器部署有多种机制，比如各种 Resource Controller 和 Daemon Set。Pet Set 是一项新能力，它让你把容器当作「宠物」（Pets）来部署。Pet Set 为宠物/Pod 部署的多个方面提供身份保证：DNS 名、一致的存储、有序的 Pod 索引。此前用 Deployment、Replication Controller 这类组件，部署出来的应用只有一种弱的、无耦合的身份。弱身份适合微服务这类应用——服务发现很重要、应用无状态、单个 pod 叫什么名字无所谓。但很多软件确实需要强身份，尤其是各种分布式有状态系统。Cassandra 就是典型：它需要一致网络身份，也需要稳定存储。

Pet Set 提供以下能力：

- 稳定的主机名，可被 DNS 中的其他成员解析。名字基于 Pet Set 名加序号，从零开始，例如 `cassandra-0`。
- Pet 的序数索引：0、1、2、3……
- 与序数、主机名绑定的稳定存储。
- 通过 DNS 做 peer 发现。对 Cassandra 来说，peer 的名字在 Pet 被创建之前就已确定。
- 启停有序。下一个要创建的是编号几的 Pet 是已知的；缩小 Pet Set 规模时，被销毁的也是确定的那一个。做「缩容前先把数据从某个 Pet 上排空」这类运维操作时，这一点很有用。

> 💡 **译注**：为什么 Pet Set 非要有序号和「governing service」？因为像 Cassandra 这样的系统，节点之间必须互相知道对方的地址。用 Deployment 时 Pod 名字是随机后缀（如 `cassandra-data-97mu5`），扩容重建后地址就变了，peer 名单没法预先写进配置。Pet Set 把名字固定成 `cassandra-0/1/2`，再配一个 headless Service（`clusterIP: None`），就能让每个 Pod 拿到 `cassandra-0.cassandra.default.svc.cluster.local` 这种稳定可解析的域名——所以清单里的 `CASSANDRA_SEEDS` 能在 Pod 还没创建时就写好。这也是为什么 Pet Set 必须指定 `serviceName`：它就是那个「governing service」。

如果你的应用命中上面一条或多条需求，它可能就是 Pet Set 的候选者。

一个贴切的类比是：Pet Set 是一群宠物狗。你养了白的、棕的、黑的各一只，棕色那只跑丢了，你换一只棕色的回来，没人会发现。但如果你日复一日地把狗全换成白的，总会有人注意到。Pet Set 让应用得以维持每个 Pet 的独特身份——或者说「毛色」。

Pet Set 的典型工作负载：

- 需要稳定成员关系的集群软件，如 Cassandra、Zookeeper、etcd、Elastic。
- 需要「任一时刻只有一个实例挂在持久卷上」的数据库，如 MySQL、PostgreSQL。

只有当应用确实需要上述部分或全部属性时才用 Pet Set。把 pod 当无状态副本管，要容易得多。

回到我们的比赛！

前面说过，Cassandra 是 Pet Set 的完美候选。Pet Set 很像 [Replica Controller](https://kubernetes.io/docs/user-guide/replication-controller/)，只是多了几个新花样。下面是一个 YAML 清单示例：

```yaml
# Headless service to provide DNS lookup
apiVersion: v1
kind: Service
metadata:
  labels:
    app: cassandra
  name: cassandra
spec:
  clusterIP: None
  ports:
    - port: 9042
  selector:
    app: cassandra-data
---
# new API name
apiVersion: "apps/v1alpha1"
kind: PetSet
metadata:
  name: cassandra
spec:
  serviceName: cassandra
  # replicas are the same as used by Replication Controllers
  # except pets are deployed in order 0, 1, 2, 3, etc
  replicas: 5
  template:
    metadata:
      annotations:
        pod.alpha.kubernetes.io/initialized: "true"
      labels:
        app: cassandra-data
    spec:
      # just as other component in Kubernetes one
      # or more containers are deployed
      containers:
      - name: cassandra
        image: "cassandra-debian:v1.1"
        imagePullPolicy: Always
        ports:
        - containerPort: 7000
          name: intra-node
        - containerPort: 7199
          name: jmx
        - containerPort: 9042
          name: cql
        resources:
          limits:
            cpu: "4"
            memory: 11Gi
          requests:
            cpu: "4"
            memory: 11Gi
        securityContext:
          privileged: true
        env:
          - name: MAX_HEAP_SIZE
            value: 8192M
          - name: HEAP_NEWSIZE
            value: 2048M
          # this is relying on guaranteed network identity of Pet Sets, we
          # will know the name of the Pets / Pod before they are created
          - name: CASSANDRA_SEEDS
            value: "cassandra-0.cassandra.default.svc.cluster.local,cassandra-1.cassandra.default.svc.cluster.local"
          - name: CASSANDRA_CLUSTER_NAME
            value: "OneKDemo"
          - name: CASSANDRA_DC
            value: "DC1-Data"
          - name: CASSANDRA_RACK
            value: "OneKDemo-Rack1-Data"
          - name: CASSANDRA_AUTO_BOOTSTRAP
            value: "false"
          # this variable is used by the read-probe looking
          # for the IP Address in a `nodetool status` command
          - name: POD_IP
            valueFrom:
              fieldRef:
                fieldPath: status.podIP
        readinessProbe:
          exec:
            command:
            - /bin/bash
            - -c
            - /ready-probe.sh
          initialDelaySeconds: 15
          timeoutSeconds: 5
        # These volume mounts are persistent. They are like inline claims,
        # but not exactly because the names need to match exactly one of
        # the pet volumes.
        volumeMounts:
        - name: cassandra-data
          mountPath: /cassandra_data
  # These are converted to volume claims by the controller
  # and mounted at the paths mentioned above.  Storage can be automatically
  # created for the Pets depending on the cloud environment.
  volumeClaimTemplates:
  - metadata:
      name: cassandra-data
      annotations:
        volume.alpha.kubernetes.io/storage-class: anything
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 380Gi
```

你大概会注意到这些容器的规格偏大。其实在生产环境用 8 CPU、16GB 内存跑 Cassandra 并不稀奇。上面有两处关键的新东西：动态卷供给（dynamic volume provisioning），以及当然，Pet Set 本身。这份清单会创建 5 个 Cassandra Pet/Pod，编号从 0 开始：`cassandra-data-0`、`cassandra-data-1`，以此类推。

为了给比赛造数据，我们用了 Kubernetes 的另一项能力：Job。我们写了几行 Python 代码，按秒生成每只怪兽的随机速度；随后把位置信息、名次、其他数据点和指标都写进 Cassandra。可视化方面，我们用 JHipster 生成了 AngularJS 前端加 Java 服务，再用 D3 画图。

其中一个 Job 的示例：

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: pet-race-giants
  labels:
    name: pet-races
spec:
  parallelism: 2
  completions: 4
  template:
    metadata:
      name: pet-race-giants
      labels:
        name: pet-races
    spec:
      containers:
      - name: pet-race-giants
        image: py3numpy-job:v1.0
        command: ["pet-race-job", "--length=100", "--pet=Giants", "--scale=3"]
        resources:
          limits:
            cpu: "2"
          requests:
            cpu: "2"
      restartPolicy: Never
```

[](https://upload.wikimedia.org/wikipedia/commons/0/0e/Polyphemus.gif)

既然聊的是怪兽，场面就得做大。我们往 [Google Compute Engine](https://cloud.google.com/compute/)（GCE）上部署了 1009 个 minion 节点，横跨 4 个 zone，跑的是一个定制版 Kubernetes 1.3 beta。之所以用 beta 代码，是因为这套演示在 1.3 正式发布之前就开始搭了。minion 节点选的是 GCE 的 n1-standard-8 机型，即 8 个虚拟 CPU、30GB 内存。这样每个节点正好跑一个 Cassandra 实例，对磁盘 I/O 也更友好。

然后宠物们就上场了。一千个，分在两个 Cassandra 数据中心。Cassandra 的分布式架构本来就是为多数据中心部署设计的。常见的做法是在同一物理或虚拟数据中心内划出多个 Cassandra 数据中心，用来隔离工作负载——数据会在所有数据中心之间复制，但各中心承担的负载不同，调优参数也就可以不同。我们部署的 `DC1-Analytics` 与 `DC1-Data` 各 500 个宠物。比赛数据由连到 `DC1-Data` 的 Python Batch Job 写入，JHipster 前端则连到 `DC1-Analytics`。

最终的数字：

- 8072 个核。master 用掉 24 个，其余都在 minion 节点上。
- 1009 个 IP 地址。
- Kubernetes 在 Google Cloud Platform 上建立了 1009 条路由。
- minion 与 master 合计使用 100510 GB 持久磁盘。
- 380020 GB SSD 持久盘：master 20 GB，每个 Cassandra Pet 340 GB。
- 部署了 1000 个 Cassandra 实例。是的，我们部署了 1000 个宠物，但有一个实在不肯入伙！从技术上讲，按这套 Cassandra 配置，即使损失 333 个节点，也不会丢服务或丢数据。

下图是这套部署的拓扑——写入侧与读取侧被拆到两个 Cassandra 数据中心，靠跨 DC 复制连起来：

![比赛数据由 batch/v1 Job 写入 DC1-Data，再经跨数据中心复制流向 DC1-Analytics，前端只读后者——这正是「同一集群里用 DC 隔离读写负载」的典型用法。](/images/posts/kubernetes/099-thousand-instances-of-cassandra-using-kubernetes-pet-set/01-flow.svg)

### 1.3 版本中 Pet Set 的限制

- Pet Set 是 alpha 资源，1.3 之前的任何 Kubernetes 版本都没有。
- 某个宠物要用的存储，要么由动态存储供给器按请求的 storage class 现开，要么由管理员预先备好。
- 删除 Pet Set 不会删除任何宠物，也不会删掉它们的存储。你得手工删宠物，可能还得手工删存储。
- 目前所有 Pet Set 都需要一个「governing service」，即一个负责宠物网络身份的 Service。这个 Service 需要用户自己创建。
- 修改已有的 Pet Set 目前是手工流程。你要么用新镜像版本重新部署一个 Pet Set，要么把宠物逐个 orphan 出来、更新镜像，它们会重新加入集群。

#### 资源与参考

- 演示源码在 [GitHub](https://github.com/k8s-for-greeks/gpmr) 上（Pet Set 示例后来合入了 Kubernetes 的 Cassandra Examples）。
- 关于 [Job](https://kubernetes.io/docs/user-guide/jobs/) 的更多信息
- [Pet Set 文档](https://github.com/kubernetes/kubernetes.github.io/blob/release-1.3/docs/user-guide/petset.md)
- 图片来源：Cassandra [图片](https://commons.wikimedia.org/wiki/File:Cassandra1.jpeg)、独眼巨人 [图片](https://commons.wikimedia.org/wiki/File:Polyphemus.gif)

## 总结

- Pet Set 的判据不是「有状态」，而是「需要强身份」：稳定 DNS 名、序号、稳定存储、有序启停、可预知的 peer 名单，命中越多越合适；一条都不命中就该用无状态副本。
- 这套 1000 实例的实验真正的价值在规模之外的物理隔离：一个节点只跑一个 Cassandra、一个 Pet 绑一块 340GB SSD，把磁盘 I/O 争抢这个 Cassandra 最怕的变量直接消掉了。
- 1.3 的 Pet Set 是 alpha，运维账要自己算：删 Pet Set 不删 Pet、不删存储，改镜像只能重建或手动 orphan，governing Service 也得自己写——这些在后续版本里被 StatefulSet 逐步补齐。
- 多数据中心不是附属话题而是设计前提：同一集群按 DC 拆读写负载、数据全量复制、各 DC 独立调优，这是 Cassandra 部署的常规做法，也是这套演示里 500+500 拆分的原因。
- 容易踩的坑是把「有序」当成性能特性：有序启停的代价是扩容变慢（必须一个一个来），在需要快速弹性伸缩的场景里，这个代价往往比它带来的确定性更贵。
