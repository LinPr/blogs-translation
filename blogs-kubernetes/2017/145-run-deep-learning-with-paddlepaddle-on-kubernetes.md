# 在 Kubernetes 上运行 PaddlePaddle 深度学习

> 原文标题：Run Deep Learning with PaddlePaddle on Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/02/run-deep-learning-with-paddlepaddle-on-kubernetes/
> 发布日期：2017-02-08
> 原文作者：Yi Wang（Baidu Research）、Xiang Li（CoreOS）

---

## 核心要点

- PaddlePaddle 是百度自 2014 年起为自家产品研发的深度学习平台，已支撑 15 条百度产品线、50 多项创新，2016 年 9 月开源。
- 选 Kubernetes 的理由是混合负载：深度学习实验、Web 服务、日志采集、Kafka、Storm/Spark/Hadoop 作业要跑在同一集群上，按昼夜潮汐共享硬件。
- PaddlePaddle 原生支持分布式训练，两种角色：parameter server 维护全局模型的分片，trainer 用本地数据算出更新并推送。
- 实践中高效的配置是 trainer 与 parameter server 数量相同、且成对部署在同一节点；只有一个 PS 时它会成为梯度聚合的瓶颈。
- 示例用一个 `parallelism: 3`、`completions: 3` 的 Job 拉起 3 个 Pod，每个 Pod 内跑一对进程；Pod 入口脚本先用 Kubernetes API 等全部 PS 就绪，再启动 trainer。
- 当前数据分片到 trainer 的映射是静态的，慢节点或挂掉的 trainer 会拖住整个作业，且 GPU 在当时还不是 Kubernetes 的一等资源。

## 导读

这篇是百度与 CoreOS 工程师合写的实践记录，回答的是「为什么把一个深度学习框架跑在容器编排系统上，以及当时还差什么」。文章前半段讲动机：深度学习项目既有变化缓慢的研究数据，也有持续涌入的产品日志，两类负载需要的硬件完全不同，只有把在线服务和离线训练放进同一个集群，才能把资源吃干。后半段讲实现：parameter server 与 trainer 的角色划分、用一个 Job 描述 N 个 Pod、入口脚本如何借 Kubernetes API 做 barrier 式同步。最后一段没有粉饰——静态分片、无法抢占重调度、GPU 半手工管理，都是当时真实存在的缺口。读完你能复现这套部署，也能判断它在什么规模下会开始难受。

---

**PaddlePaddle 是什么**

PaddlePaddle 是一个易用、高效、灵活、可扩展的深度学习平台，最初由百度研发，自 2014 年起用于把深度学习应用到百度产品中。

迄今已有 50 多项基于 PaddlePaddle 的创新，支撑着 15 条百度产品线，涵盖搜索引擎、在线广告、问答与系统安全等方向。

2016 年 9 月，百度开源了 [PaddlePaddle](https://github.com/PaddlePaddle/Paddle)，它很快吸引了百度之外的众多贡献者。

**为什么把 PaddlePaddle 跑在 Kubernetes 上**

PaddlePaddle 被设计得轻量，且不依赖具体计算基础设施。用户可以把它跑在 Hadoop、Spark、Mesos、Kubernetes 等之上。我们对 Kubernetes 有浓厚兴趣，因为它的灵活性、效率以及丰富的特性。

在把 PaddlePaddle 应用到百度各类产品的过程中，我们注意到两种主要的使用形态——研究与产品。研究数据不常变化，重点是用快速实验达到预期的科学指标；产品数据则经常变化，通常来自 Web 服务产生的日志消息。

一个成功的深度学习项目同时包含研究与数据处理流水线，其中有大量参数需要调优，很多工程师会同时在不同部分上工作。

为了让项目易于管理、并高效利用硬件资源，我们希望把项目的所有部分都跑在同一个基础设施平台上。

这个平台应该提供：

- 容错。它应当把流水线的每个阶段抽象成一个服务，服务由许多进程组成，通过冗余提供高吞吐与健壮性。
- 自动扩缩容。白天通常有大量活跃用户，平台应当对在线服务扩容；夜间则应释放一部分资源给深度学习实验。
- 作业打包与隔离。它应当能把需要 GPU 的 PaddlePaddle trainer 进程、需要大内存的 Web 后端服务、需要磁盘 IO 的 CephFS 进程分配到同一个节点上，从而充分利用其硬件。

我们想要的平台，是能在同一个集群上运行深度学习系统、Web 服务器（例如 Nginx）、日志采集器（例如 fluentd）、分布式队列服务（例如 Kafka）、日志 join 组件，以及用 Storm、Spark、Hadoop MapReduce 编写的数据处理器。我们想把所有作业——在线与离线、生产与实验——都跑在同一个集群上，从而充分利用集群，因为不同种类的作业需要不同的硬件资源。

我们选择基于容器的方案，因为虚拟机引入的开销与我们对效率和利用率的目标相矛盾。

在对多种基于容器的方案做调研之后，Kubernetes 最符合我们的需求。

**在 Kubernetes 上进行分布式训练**

PaddlePaddle 原生支持分布式训练。一个 PaddlePaddle 集群中有两种角色：**parameter server** 与 **trainer**。每个 parameter server 进程维护全局模型的一个分片。每个 trainer 持有模型的本地副本，并用本地数据更新模型。训练过程中，trainer 把模型更新发送给 parameter server，parameter server 负责聚合这些更新，使 trainer 能把本地副本与全局模型同步。

*图 1：模型被切分为两个分片，分别由两个 parameter server 管理。*

> 💡 **译注**：为什么参数服务器要拆成多个分片，而不是做一个大的？因为聚合是同步点：如果所有 trainer 都只往一个 PS 推梯度，这个 PS 的聚合速度会随 trainer 数量线性变慢，成为整个作业的瓶颈。把模型切分到多个 PS 后，每个 PS 只负责一部分参数、只跟一部分 trainer 交换梯度，聚合压力被摊平。作者甚至给出经验值——trainer 与 PS 数量相同、同节点成对部署——本质是让通信尽量不跨节点。

有些方案用一组 parameter server 共同承载一个超大模型，把它放在多台主机的 CPU 内存里。但实践中我们很少遇到这么大的模型，因为受 GPU 显存限制，处理超大模型的效率会非常低。在我们的配置里，多个 parameter server 主要是为了快速通信。假设只有一个 parameter server 进程与所有 trainer 协作，这个 parameter server 就必须聚合来自全部 trainer 的梯度，从而成为瓶颈。根据我们的经验，实验上高效的配置是 trainer 与 parameter server 数量相同，并且我们通常在同一节点上跑一对 trainer 与 parameter server。在下面的 Kubernetes 作业配置中，我们启动一个运行 N 个 Pod 的 Job，每个 Pod 里有一个 parameter server 与一个 trainer 进程。

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: PaddlePaddle-cluster-job
spec:
  parallelism: 3
  completions: 3
  template:
    metadata:
      name: PaddlePaddle-cluster-job
    spec:
      volumes:
      - name: jobpath
        hostPath:
          path: /home/admin/efs
      containers:
      - name: trainer
        image: your_repo/paddle:mypaddle
        command: ["bin/bash", "-c", "/root/start.sh"]
        env:
        - name: JOB_NAME
          value: paddle-cluster-job
        - name: JOB_PATH
          value: /home/jobpath
        - name: JOB_NAMESPACE
          value: default
        volumeMounts:
        - name: jobpath
          mountPath: /home/jobpath
      restartPolicy: Never
```

从配置里可以看到，`parallelism` 与 `completions` 都设为 3。因此这个 Job 会同时启动 3 个 PaddlePaddle Pod，并在 3 个 Pod 全部结束后完成。

*图 2：由 3 个 Pod 组成的 Job A 与由 1 个 Pod 组成的 Job B 运行在两个节点上。*

下图是这套布局的关系：一个 Job 描述一组同构的 Pod，而真正的训练拓扑藏在每个 Pod 内部两个进程之间。

{{< figure src="/images/posts/kubernetes/145-run-deep-learning-with-paddlepaddle-on-kubernetes/01-job-topology.svg" caption="一个 parallelism=3 的 Job 拉起三个同构 Pod，每个 Pod 里同时跑 parameter server 与 trainer；数据被静态切成 N 份，第 i 个 trainer 读第 i 份，训练开始前先靠 Kubernetes API 等待所有 PS 就绪。" >}}

每个 Pod 的入口是 [start.sh](https://github.com/PaddlePaddle/Paddle/blob/develop/doc/howto/usage/k8s/src/k8s_train/start.sh)。它从一个存储服务下载数据，使 trainer 能从 Pod 本地磁盘快速读取。下载完成后，它运行 Python 脚本 [start\_paddle.py](https://github.com/PaddlePaddle/Paddle/blob/develop/doc/howto/usage/k8s/src/k8s_train/start_paddle.py)，该脚本启动一个 parameter server，等待所有 Pod 的 parameter server 就绪可供服务，然后再启动本 Pod 内的 trainer 进程。

这个等待是必要的，因为每个 trainer 都需要与所有 parameter server 通信，如图 1 所示。Kubernetes [API](/docs/api-reference/v1/operations/#_list_or_watch_objects_of_kind_pod) 让 trainer 可以检查 Pod 状态，因此 Python 脚本可以等到所有 parameter server 的状态变为 "running" 之后再触发训练过程。

训练真正跑起来之后，它的形状是一条同步回路：每轮迭代中，trainer 各自算出梯度、推给 parameter server 聚合，再把聚合结果拉回本地副本。

{{< figure src="/images/posts/kubernetes/145-run-deep-learning-with-paddlepaddle-on-kubernetes/02-sync-loop.svg" caption="一轮迭代的同步回路：trainer 用本地分片数据计算梯度，push 给所有 parameter server，PS 聚合后各 trainer 拉齐全局模型，然后进入下一轮。回路的每一圈都是一个全局同步点，这也是慢节点会拖住整个作业的根本原因。" >}}

目前，数据分片到 Pod/trainer 的映射是静态的。如果要运行 N 个 trainer，就需要把数据切成 N 份，并把每一份静态分配给一个 trainer。我们同样依赖 Kubernetes API 把 Job 中的 Pod 列出来，从而把 Pod/trainer 从 1 编号到 N。第 i 个 trainer 读取第 i 个数据分片。

训练数据通常存放在分布式文件系统上。实践中，在自建集群上我们使用 CephFS，在 AWS 上使用 Amazon Elastic File System。如果你有兴趣搭建一个 Kubernetes 集群来运行分布式 PaddlePaddle 训练作业，请参考[这篇教程](https://github.com/PaddlePaddle/Paddle/blob/develop/doc/howto/usage/k8s/k8s_aws_en.md)。

**下一步要做什么**

我们正在让 PaddlePaddle 与 Kubernetes 的结合更顺畅。

你也许已经注意到，当前的 trainer 调度完全依赖 Kubernetes，基于一份静态的分片映射表。这个做法起步简单，但可能带来一些效率问题。

第一，慢的或死掉的 trainer 会阻塞整个作业。初始部署之后，没有受控的抢占或重调度。第二，资源分配是静态的，因此如果 Kubernetes 上有比预期更多的可用资源，我们只能手工修改资源需求。这很繁琐，也与我们对效率和利用率的目标不一致。

为了解决上述问题，我们将增加一个理解 Kubernetes API 的 PaddlePaddle master，它可以动态增减资源容量，并以更动态的方式把分片分发给 trainer。这个 PaddlePaddle master 用 etcd 作为分片到 trainer 动态映射的容错存储。这样即使 master 崩溃，映射也不会丢失，Kubernetes 可以重启 master，作业继续运行。

另一个可能的改进是更好的 PaddlePaddle 作业配置。我们「trainer 与 parameter server 数量相同」的经验主要来自专用集群。在我们只跑 PaddlePaddle 作业的客户集群上，这个策略表现很好。但在跑多种作业的通用集群上，它未必最优。

PaddlePaddle trainer 可以利用多块 GPU 加速计算。GPU 在当时还不是 Kubernetes 的一等资源，我们只能半手工地管理 GPU。我们很愿意与 Kubernetes 社区一起改进 GPU 支持，确保 PaddlePaddle 在 Kubernetes 上跑得最好。

- 从[这里](http://get.k8s.io/)下载 Kubernetes
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提出问题（或回答问题）
- 通过 [Slack](http://slack.k8s.io/) 与社区交流
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态

---

## 总结

- 这篇文章的核心主张不是「K8s 能跑深度学习」，而是「混合负载必须共享一个集群」：白天服务、夜里训练，只有统一调度才能把 GPU 与内存的空闲时段利用起来。
- parameter server 的划分逻辑值得记住：聚合是同步点，PS 数量太少会成瓶颈，所以按 trainer 数量配 PS，并让二者同节点部署，把通信压在本机。
- 用一个 Job 的 `parallelism` 表达成员数，是当时最省事的做法，代价是「成员发现」得自己实现——示例里靠轮询 Kubernetes API 等 PS 就绪，而不是像 StatefulSet 那样有稳定序号。
- 静态分片是这套方案最大的技术债：慢 trainer 阻塞全局、资源不能动态调整、失败后无法重调度。作者给出的解法是引入一个懂 Kubernetes API 的 master，并用 etcd 保存分片到 trainer 的映射。
- 2017 年初 GPU 还不是 Kubernetes 的一等资源，这个细节比任何架构图都更能说明当时的边界：分布式训练的平台化，卡在了加速器的抽象上。
