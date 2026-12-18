# 在 Kubernetes 1.2 上用 Spark 与 Zeppelin 处理大数据

> 原文标题：Using Spark and Zeppelin to process big data on Kubernetes 1.2
> 原文链接：https://kubernetes.io/blog/2016/03/using-spark-and-zeppelin-to-process-big-data-on-kubernetes/
> 发布日期：2016-03-30
> 原文作者：Zach Loafman（Google）

---

## 核心要点

- Kubernetes 1.2 起可以把 Spark、Zeppelin 与云原生应用混跑在同一个集群，不必再为数据处理单独维护 YARN/HDFS 那一套栈。
- 部署只需 `kubectl create -f kubernetes/examples/spark`，示例目录一次性拉起 1 个 Zeppelin、1 个 Spark master、3 个 Spark worker。
- Zeppelin 在这套模型里的角色是 Spark Driver：它拿数据、提交给 master，master 把 task 分发给 worker 计算。
- Spark 镜像内建 Google Cloud Storage connector，把模型写进 GCS 桶就能跨 Pod 生命周期复用，比每次重算快。
- 用 `kubectl autoscale` 给 Spark worker 的 ReplicationController 挂 HPA（`--min=1 --cpu-percent=80 --max=10`），可以免去手工调副本数。
- 真正让 HPA 显形的门槛在于作业时长：示例的 `rank = 100` 跑太快，改成 `rank = 200` 才能看到工作池扩缩。

## 导读

这是一篇实操型文章，回答的是「2016 年想把 Apache Spark 跑起来，为什么要在 Kubernetes 上跑、又该怎么跑」。作者的论证分三层：先说清 Kubernetes 相对 Standalone/YARN/Mesos 三种既有部署方式的三个好处（统一接口、提高机器利用率、靠 QoS 做隔离），再给出一套可复现的 GKE 实操流程（建集群、拉起 Spark+Zeppelin、port-forward、导入 Notebook 跑推荐模型），最后补上两个可选增强——GCS 持久化模型和 HPA 自动扩缩 worker 池。读完你能拿到一条完整的验证路径，同时也会看到 1.2 时代大数据负载的典型局限：Spark 在 Kubernetes 上还不是一等公民，弹性靠 RC + HPA 硬凑，模型持久化要靠云厂商的存储 connector。

---

***编者按：**这是[深入解读 Kubernetes 1.2 新特性系列](https://kubernetes.io/blog/2016/03/five-days-of-kubernetes-12)的第五篇。*

随着大数据使用量呈指数级增长，许多 Kubernetes 客户表示希望在自家的 Kubernetes 集群上运行 [Apache Spark](http://spark.apache.org/)，以利用容器的可移植性与灵活性。幸运的是，从 Kubernetes 1.2 开始，你可以拥有一个平台，让 Spark、Zeppelin 以及你的其他应用并排运行。

### 为什么是 Zeppelin？

[Apache Zeppelin](https://zeppelin.incubator.apache.org/) 是一个基于 Web 的 Notebook，支持交互式数据分析。Zeppelin 会把 Spark 作为它的后端之一连接上去。Zeppelin 让用户能以简单的方式与 Spark 集群交互，不必去折腾命令行解释器或 Scala 编译器。

### 为什么是 Kubernetes？

在 Kubernetes 之外运行 Spark 有很多方式：

- 用专属资源以 Standalone 模式运行
- 跑在 [YARN](https://hadoop.apache.org/docs/current/hadoop-yarn/hadoop-yarn-site/YARN.html) 集群上，与 Hadoop 和 HDFS 共处
- 跑在 [Mesos](http://mesos.apache.org/) 集群上，与其他 Mesos 应用并存

那么，为什么要（在 Kubernetes 上）跑 Spark？

- **统一的集群接口**：Kubernetes 能管理范围很广的负载；不必再为数据处理维护 YARN/HDFS，又为其他应用另外维护一个容器编排器。
- **提升服务器利用率**：让 Spark 与云原生应用共享节点。比如你可能有一个流式应用在给 Spark 流处理管道喂数据，或者有一个 nginx Pod 在提供 Web 流量——不需要静态地把节点切分开。
- **负载之间的隔离**：Kubernetes 的 [Quality of Service](https://github.com/kubernetes/kubernetes/blob/release-1.2/docs/proposals/resource-qos.md) 机制让你可以安全地把 Spark 这类批处理负载与对延迟敏感的服务共调度在同一批节点上。

### 启动 Spark

本演示使用 [Google Container Engine](https://cloud.google.com/container-engine/)（GKE），但只要装好了 Kubernetes 集群，这些步骤在任何地方都适用。首先创建一个带 storage-full scope 的 Container Engine 集群。这些 Google Cloud Platform scope 会允许集群写入一个私有的 Google Cloud Storage 桶（为什么需要它，后面会讲）：

```
$ gcloud container clusters create spark --scopes storage-full
--machine-type n1-standard-4
```

*注意*：我们用 n1-standard-4（比默认节点规格更大）是为了演示 Horizontal Pod Autoscaling 的一些特性。不过 Spark 在默认的 n1-standard-1 上也完全跑得动。

集群创建完成后，就可以用 Kubernetes GitHub 仓库里的配置文件在 Kubernetes 上启动 Spark 了：

```
$ git clone https://github.com/kubernetes/kubernetes.git
$ kubectl create -f kubernetes/examples/spark
```

`kubernetes/examples/spark` 是一个目录，所以这条命令会让 kubectl 创建该目录下所有 YAML 文件里定义的全部 Kubernetes 对象。你不必克隆整个仓库，但这样做能让本演示的步骤稍微轻松一点。

这些 Pod（尤其是 Apache Zeppelin）个头不小，所以 Docker 拉镜像可能要花一些时间。等一切跑起来，你应该能看到类似下面的输出：

```
$ kubectl get pods
NAME READY STATUS RESTARTS AGE
spark-master-controller-v4v4y 1/1 Running 0 21h
spark-worker-controller-7phix 1/1 Running 0 21h
spark-worker-controller-hq9l9 1/1 Running 0 21h
spark-worker-controller-vwei5 1/1 Running 0 21h
zeppelin-controller-t1njl 1/1 Running 0 21h
```

可以看到 Kubernetes 正在运行一个 Zeppelin 实例、一个 Spark master 和三个 Spark worker。

### 为 Zeppelin 建立安全代理

接下来你会从本地机器到 Zeppelin 建立一条安全代理，好让你从本机访问集群里跑的 Zeppelin 实例。（注意：你需要把这条命令里的 Pod 名换成你集群上实际创建出来的 Zeppelin Pod。）

```
$ kubectl port-forward zeppelin-controller-t1njl 8080:8080
```

这条命令先与 Kubernetes 集群和 Pod（`zeppelin-controller-t1njl`）建立一条安全链路，然后把相应端口（8080）转发到本地端口 8080，从而让你安全地使用 Zeppelin。

### Zeppelin 起来了，接下来做什么？

在我们的示例里，会演示如何构建一个简单的电影推荐模型。它基于 [Spark 官网上的代码](http://spark.apache.org/docs/1.5.2/mllib-collaborative-filtering.html)，我们做了一点小改动，好让它在 Kubernetes 场景下更有意思。

安全代理起来之后，访问 <http://localhost:8080/>。你应该能看到类似这样的欢迎页面：

[](https://1.bp.blogspot.com/-rk6iWAauxGM/VvwPoE25QFI/AAAAAAAAA6c/NOBZzIWfTYEqJin-tWY1zrePPOqr3TZWQ/s1600/Spark2.png)

点击「Import note」，随便起个名字（比如「Movies」），然后点击「Add from URL」。URL 处填：

```
https://gist.githubusercontent.com/zmerlynn/875fed0f587d12b08ec9/raw/6
eac83e99caf712482a4937800b17bbd2e7b33c4/movies.json
```

接着点击「Import Note」。这样你就得到了一份为本次演示准备好的 Zeppelin note。此时你应该有一个叫「Movies」的 Notebook（或者你起的任何名字）。点击这份 note，你应该能看到类似这样的界面：

[](https://2.bp.blogspot.com/-qyjtrUpXisg/VvwPvSPnWNI/AAAAAAAAA6g/Son7C2yWolk28KLSy63acGPnuFGjJEoeg/s1600/Spark1.png)

现在你可以点击 PySpark 代码块右上角附近的播放按钮，就会创建一个新的、驻留内存的电影推荐模型！在 Spark 的应用模型里，Zeppelin 扮演的是 [Spark Driver Program](https://spark.apache.org/docs/1.5.2/cluster-overview.html)，它和 Spark 集群的 master 交互来完成任务。在这个例子里，跑在 Zeppelin Pod 里的 driver program 取回数据、发给 Spark master，master 再把工作分派给各个 worker，worker 用 driver 里的代码算出一个电影推荐模型。如果数据集更大、放在 Google Cloud Storage（GCS）里，同样很容易从 GCS 拉数据。下一节我们会讲怎么把数据保存到 GCS。

下图示意这套演示里的执行路径：

![Zeppelin 充当 Spark Driver：它持有 PySpark 代码与数据源，把作业提交给 master，再由 master 分发给三个 worker 计算。](/images/posts/kubernetes/068-using-spark-and-zeppelin-to-process-big-data-on-kubernetes/01-flow.svg)

### 使用 Google Cloud Storage（可选）

本演示会用 Google Cloud Storage，它让我们的模型数据能存活于单个 Pod 的生命周期之外。面向 Kubernetes 的 Spark 内建了 [Google Cloud Storage](https://cloud.google.com/storage/) connector。只要你能从 Kubernetes 节点所在的 Google Container Engine 项目里的虚机访问到你的数据，你就能通过 Spark 镜像上的 GCS connector 访问这些数据。

如果你愿意，可以改动 note 顶部的变量，让示例真的保存并恢复电影推荐引擎的模型——只要把这些变量指向你有权限访问的 GCS 桶即可。如果想创建一个 GCS 桶，可以在命令行里这样做：

```
$ gsutil mb gs://my-spark-models
```

你需要把这个 URI 改成对你而言唯一的名字。这会创建一个桶，你可以在上面的示例里使用它。

#### 注意：

「计算模型并保存」比「计算模型然后丢掉」慢得多，这是预期之中的。不过如果你打算复用模型，那么「算一次、存下来、每次用时恢复」要比每次丢掉重算更快。

### 配合 Spark 使用 Horizontal Pod Autoscaling（可选）

Spark 对 worker 的来去有一定弹性，这给了我们一个机会：可以用 [Kubernetes Horizontal Pod Autoscaling](https://kubernetes.io/docs/user-guide/horizontal-pod-autoscaling/) 自动扩缩 Spark worker 池，为 worker 设定目标 CPU 阈值和池子的最小/最大规模。这样就不必手工配置 worker 的副本数了。

像这样创建 Autoscaler（注意：如果你没有改集群的机器规格，你大概想把 `--max` 限制得小一点）：

```
$ kubectl autoscale --min=1 --cpu-percent=80 --max=10 \
  rc/spark-worker-controller
```

要看到 autoscaling 的完整效果，先等 ReplicationController 回落到一个副本。用 `kubectl get rc` 观察 spark-worker-controller 的「replicas」列回落到 1。

我们之前跑的那个负载结束得太快，对 HPA 来说没什么看头。要让负载真正跑得够久、从而看到 autoscaling 生效，把代码里的 `rank = 100` 改成 `rank = 200`。点击播放后，Spark worker 池应该会迅速增长到 20 个 Pod。作业完成后，worker 池需要最多 5 分钟才会回落到一个副本。

### 结论

本文展示了如何在 Kubernetes 上运行 Spark 和 Zeppelin，以及如何用 Google Cloud Storage 保存 Spark 模型、如何用 Horizontal Pod Autoscaling 动态调整 Spark worker 池的规模。

这是我们将陆续发布的「如何在 Kubernetes 上运行大数据框架」系列的第一篇——敬请期待！

欢迎加入社区，和我们一起构建 Kubernetes 的未来！参与方式有很多。如果你对 Kubernetes 和大数据特别感兴趣，可以关注：

- 我们的 [Big Data Slack 频道](https://kubernetes.slack.com/messages/sig-big-data/)
- 我们的 [Kubernetes Big Data Special Interest Group 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-big-data)
- 大数据「Special Interest Group」，每周一太平洋时间下午 1 点（13:00）在 [SIG-Big-Data hangout](https://plus.google.com/hangouts/_/google.com/big-data) 开会

当然，想了解项目整体情况，请访问 [www.kubernetes.io](http://www.kubernetes.io/)。

> 💡 **译注**：为什么 Zeppelin 在这里是 Driver 而不是「又一个 UI」？Spark 的运行模型要求存在一个 driver program，负责创建 `SparkContext`、把用户代码拆成 task、再向集群管理器申请资源。Zeppelin 的 Spark interpreter 就活在 Zeppelin 的 JVM 里，所以 Notebook 里每个段落执行的其实是 driver 端的代码，真正的分布式计算发生在 worker 上。这解释了两条实践后果：一是 `kubectl port-forward` 只是让你访问 Notebook 界面，计算并不经过你的本机；二是 driver 一旦跟着 Zeppelin Pod 一起死掉，内存里的模型就没了——这正是后文要引入 GCS connector 的原因。

## 总结

- 文章真正的主张不是「Spark 能跑在 Kubernetes 上」，而是「跑在 Kubernetes 上能省掉一整套并行的资源管理层」：统一接口、共享节点、QoS 隔离这三点是相对 YARN/Mesos 的差异化理由。
- 整套演示的入口是 `kubectl create -f` 一个目录，这说明 1.2 时代的「部署 Spark」本质上就是一组 RC + Service，还没有 operator 那种生命周期管理。
- `kubectl port-forward` 是理解安全边界的关键：它不暴露公网端口，只是把本地端口隧道到 Pod，这也是当时访问集群内 Web 界面的标准做法。
- 模型持久化必须外置：Spark 镜像内建 GCS connector，把模型写进桶才能跨 Pod 复用；「算一次存下来」比「每次重算」快，但前提是你有可写的对象存储。
- HPA 这一节有一处数字对不上：命令里写的是 `--max=10`（10 个 worker 副本），正文却说工作池会涨到 20 个 Pod。原文没有解释差额来源，照抄数字时最好自己实测一遍，别把 20 当成 HPA 的上限。
- 局限也很清楚：这套方案对 Spark 的弹性支持是「RC + HPA + CPU 阈值」的粗粒度组合，没有 shuffle 感知、没有作业队列，只适合做技术验证而非生产调度。
