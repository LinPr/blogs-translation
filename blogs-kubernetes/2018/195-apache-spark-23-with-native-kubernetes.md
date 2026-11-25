# Apache Spark 2.3 原生支持 Kubernetes

> 原文标题：Apache Spark 2.3 with Native Kubernetes Support
> 原文链接：https://kubernetes.io/blog/2018/03/apache-spark-23-with-native-kubernetes/
> 发布日期：2018-03-06

---

## 核心要点

- Spark 2.3 起可以在**已有的 Kubernetes 1.7+ 集群**上原生运行 Spark 作业，集群侧不需要任何额外组件或改动。
- 落地只需要两样东西：一个打包好 Spark 发行版的容器镜像，以及给 Spark Application 用的 RBAC 角色。
- 原生模式把 Spark Application 变成一个 **custom controller**：driver 直接调 API server 创建 executor pod，取代了 Standalone 模式那种粗粒度部署。
- 因此 Spark 作业能直接复用 Kubernetes 的 namespace、quota、可插拔鉴权与日志体系，实现多租户与细粒度管理。
- 2.3 首发范围有限：只支持 Java / Scala 应用，依赖资源可从 HTTP、GCS、HDFS 等位置拉取；PySpark、SparkR、client 模式与 Kerberized HDFS 仍在开发中。
- 社区同时在推进 `spark-submit` 的 Kubernetes Operator，把「声明式提交 Spark 作业」补齐。

## 导读

数据处理的默认平台长期是 YARN/Hadoop 那一套独立栈，而 Kubernetes 想做的正是把所有工作负载的控制面收拢到一处。Spark 2.3 的原生 Kubernetes 支持就是这条路线上的关键一步：不装 operator、不改集群，只靠自定义资源与自定义控制器，让 driver 自己成为「会创建 pod 的控制器」。这篇 2018 年 3 月的文章由 Google 的两位工程师写就，讲清了为什么要把 Spark 搬上 Kubernetes、原生模式与 Standalone 模式的差别、以及一个三 executor 的 Pi 示例怎么跑起来。读完你能判断自己的集群是否满足前提（1.7+、RBAC、镜像），也能知道当年还缺哪些能力。

---

### Kubernetes 与大数据

过去一年里，开源社区一直在努力让数据处理、数据分析和机器学习工作负载在 Kubernetes 上获得一等公民待遇。Kubernetes 新增的扩展能力——比如[自定义资源](https://kubernetes.io/docs/concepts/api-extension/custom-resources/)和[自定义控制器](https://kubernetes.io/docs/concepts/api-extension/custom-resources/#custom-controllers)——可以用来与具体应用和框架做深度集成。

传统上，数据处理类工作负载跑在 YARN/Hadoop 这样的专用栈里。但把各类工作负载的控制面统一到 Kubernetes 上，会简化集群管理，也能提升资源利用率。

> "Bloomberg 在机器学习和 NLP 上投入巨大，为的是让客户在驱动投资决策的新闻与金融资讯上获得竞争优势。把数据科学平台建在 Kubernetes 之上，我们就能以一致、易用的方式，把 Spark、TensorFlow 以及我们规模可观的 GPU 资源开放给公司 5000 多名软件工程师。"
> —— Steven Bower，Bloomberg 搜索与数据科学基础设施团队负责人

### Apache Spark + Kubernetes 登场

带原生 Kubernetes 支持的 [Apache Spark 2.3](http://spark.apache.org/releases/spark-release-2-3-0.html)，把两个知名开源项目的最佳部分合到了一起：一个是大规模数据处理框架 Apache Spark，另一个是 Kubernetes。

Apache Spark 是数据科学家必不可少的工具，从大规模数据转换到分析再到机器学习，它提供了稳健的平台。数据科学家正在大规模采用容器来改善工作流，享受依赖打包、可复现产物等好处。而 Kubernetes 已经是管理容器化环境的事实标准，让 Spark 支持 Kubernetes API 是顺理成章的事。

从 Spark 2.3 开始，用户可以在已有的 Kubernetes 1.7+ 集群里运行 Spark 工作负载，并利用 Apache Spark 管理分布式数据处理任务的能力。Spark 工作负载可以直接借助 Kubernetes 集群实现多租户与共享——通过 [Namespace](https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/) 和 [Quota](https://kubernetes.io/docs/concepts/policy/resource-quotas/)，也可以使用[可插拔鉴权](https://kubernetes.io/docs/admin/authorization/)和[日志](https://kubernetes.io/docs/concepts/cluster-administration/logging/)这类管理特性。最妙的是，它不需要你在 Kubernetes 集群上做任何改动或新增安装：只要[做一个容器镜像](https://spark.apache.org/docs/latest/running-on-kubernetes.html#docker-images)、为 Spark Application 配好[相应的 RBAC 角色](https://spark.apache.org/docs/latest/running-on-kubernetes.html#rbac)，就万事俱备了。

具体来说，Kubernetes 上的原生 Spark Application 充当一个[自定义控制器](https://kubernetes.io/docs/concepts/api-extension/custom-resources/#custom-controllers)，它响应 Spark 调度器发出的请求，在集群里创建 Kubernetes 资源。与[在 Kubernetes 中以 Standalone 模式部署 Apache Spark](https://kubernetes.io/blog/2016/03/using-Spark-and-Zeppelin-to-process-Big-Data-on-Kubernetes) 相比，原生方式提供了对 Spark Application 的细粒度管理、更好的弹性，以及与日志和监控方案的无缝集成。社区还在探索更高级的用法，比如管理流式工作负载，以及接入 [Istio](https://istio.io/) 这样的服务网格。

下图示意一次 `spark-submit` 在集群里引发的变化：

{{< figure src="/images/posts/kubernetes/195-apache-spark-23-with-native-kubernetes/01-submit-flow.svg"
    caption="提交路径：spark-submit 通过 k8s:// 把请求发给 API server，由它创建 driver pod；driver 再以控制器身份创建并 watch executor pod，不再依赖任何集群侧常驻组件。" >}}

> 💡 **译注**：为什么「不改集群」也能做到？因为 Spark 没有往 Kubernetes 里装任何东西，它只是把 Kubernetes 当成一个可用 REST 调用的资源池：`spark-submit` 用 `--master k8s://` 指向 API server，然后用自己的 service account 直接创建 pod。driver 进程内部保留了 Spark 的调度逻辑，对外表现为一个 reconcile 循环——这就是它被称为 custom controller 的原因。代价是权限必须提前给足（RBAC），否则 driver 连 executor 都创建不出来。

要在自己的 Kubernetes 集群上试一遍，先下载官方 [Apache Spark 2.3 发行版](https://spark.apache.org/downloads.html)的二进制包。下面以计算数学常数 Pi 为例，让它在三个分别运行于独立 pod 的 Spark executor 上执行。请注意这要求：集群版本为 Kubernetes 1.7 或以上、有一个已配置好能访问该集群的 [kubectl](https://kubernetes.io/docs/tasks/tools/install-kubectl/) 客户端，以及 default namespace 和 service account 具备必要的 [RBAC 规则](https://spark.apache.org/docs/latest/running-on-kubernetes.html#rbac)。

```
$ kubectl cluster-info  

Kubernetes master is running at https://xx.yy.zz.ww

$ bin/spark-submit

   --master k8s://https://xx.yy.zz.ww

   --deploy-mode cluster

   --name spark-pi

   --class org.apache.spark.examples.SparkPi

   --conf spark.executor.instances=5

   --conf spark.kubernetes.container.image=

   --conf spark.kubernetes.driver.pod.name=spark-pi-driver

   local:///opt/spark/examples/jars/spark-examples_2.11-2.3.0.jar
```

想观察 Spark 在集群上创建了哪些资源，可以在另一个终端窗口里执行下面的 kubectl 命令。

```
$ kubectl get pods -l 'spark-role in (driver, executor)' -w

NAME              READY STATUS  RESTARTS AGE

spark-pi-driver   1/1 Running  0 14s

spark-pi-da1968a859653d6bab93f8e6503935f2-exec-1   0/1 Pending 0 0s
```

作业执行期间，可以通过下面的命令流式查看结果：

```
$ kubectl logs -f spark-pi-driver
```

应用结束后，你应该能在 driver 日志里看到算出的 Pi 值。

在 Spark 2.3 中，我们首先支持用 Java 和 Scala 编写的 Spark 应用，并支持从 HTTP、GCS、HDFS 等多种数据源做资源本地化。我们也特别关注了 Spark executor 的失败与恢复语义，为后续演进打好基础。现在就可以从[开源文档](https://spark.apache.org/docs/latest/running-on-kubernetes.html)开始上手。

### 参与进来

近期还有大量值得期待的工作要做。我们正在推进动态资源分配、集群内依赖暂存、对 PySpark 与 SparkR 的支持、对启用 Kerberos 的 HDFS 集群的支持，以及 client 模式和常见 Notebook 交互式执行环境的支持。对于喜欢 Kubernetes 声明式管理方式的人，我们还在为 `spark-submit` 开发一个 [Kubernetes Operator](https://coreos.com/operators/)，让用户可以声明式地指定并提交 Spark Application。

而这只是开始！我们非常希望你能参与进来，帮助项目继续演进。

衷心感谢来自多个组织的 Apache Spark 与 Kubernetes 贡献者，他们为此投入了数百小时。我们期待看到更多人参与贡献，推动项目进一步发展。

---

## 总结

1. **「原生支持」的实质是把 Spark 的调度循环搬进集群**。Standalone 模式下 Kubernetes 只是个跑容器的底座，Spark 自己维护 master/worker；原生模式下 driver 直接对 API server 做 reconcile，pod 的生命周期由 Spark 掌握，因此才能做到按应用粒度的弹性与状态可见。
2. **前提条件只有三条：1.7+ 集群、镜像、RBAC**。这降低了试用门槛，但也意味着权限模型必须提前想清楚——driver 需要创建 pod、configmap、service 的权限，给多了是安全隐患，给少了作业起不来。
3. **收益主要来自「复用 Kubernetes 的行政能力」**：namespace 划分租户、quota 限制用量、审计与日志沿用集群既有方案，而不是再造一套 YARN 队列。
4. **2.3 的边界要记住**：只有 Java/Scala，driver 只支持 cluster 模式，PySpark、SparkR、Kerberized HDFS 都还没有。想用 Python 生态的话，当年只能等后续版本。
5. **这条路线后来成了主流**：文中提到的 `spark-submit` Operator（即后来的 Spark Operator）与动态资源分配，确实是之后几年 Spark on Kubernetes 的主要演进方向。
