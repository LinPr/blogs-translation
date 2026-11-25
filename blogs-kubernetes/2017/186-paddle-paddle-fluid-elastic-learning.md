# PaddlePaddle Fluid：在 Kubernetes 上做弹性深度学习

> 原文标题：PaddlePaddle Fluid: Elastic Deep Learning on Kubernetes
> 原文链接：https://kubernetes.io/blog/2017/12/paddle-paddle-fluid-elastic-learning/
> 发布日期：2017-12-06
> 原文作者：Xu Yan、Helin Wang、Yi Wu、Xi Chen、Weibao Gong、Yi Wang（Baidu Research）、Xiang Li（CoreOS）

---

## 核心要点

- PaddlePaddle 在代号 Fluid 的新版本里发布了弹性深度学习（Elastic Deep Learning，EDL）能力，核心是一个 Kubernetes controller 加一个 auto-scaler。
- auto-scaler 通过 Kubernetes API server 观察全集群的空闲资源，据此增减分布式作业的进程数，而不是「资源不够就排队等待」。
- 新架构在原有参数服务器（parameter server）结构上引入 **master 进程**：一个作业只要还剩 3 个进程就能继续跑；即使所有进程都被杀掉，作业也能被恢复并续跑。
- 这解决了传统 SLURM / MPI / SGE 集群的典型浪费：99 个空闲节点 + 一个需要 100 个节点的作业，结果是那 99 个节点全部闲置。
- 两个实验：纯 PaddlePaddle 负载下，EDL 让资源在 20 个作业间均分而不是让队列单调增长；PaddlePaddle + Nginx 混合负载下，集群利用率维持在约 90%。
- 优先级调度让通用集群能同一时间跑 Web 服务与训练任务：Web 流量高时把进程让给 Web，流量低谷时再让训练任务吃满资源。

## 导读

深度学习作业的调度有个长期矛盾：作业规模是按峰值定的，但集群的空闲资源是按谷值分布的，中间那段差额就是纯浪费。传统 HPC 调度器（SLURM、MPI、SGE）的选择是「要么给足，要么排队」，于是一个需要 100 个节点的作业会把 99 个空闲节点罚站。PaddlePaddle 的 Fluid EDL 换了思路：把作业做成可伸缩的——进程数随空闲资源涨落，同时用 master 进程保证「进程被杀掉」不等于「作业失败」，只要还剩 3 个进程就继续训练。文章给出了两个实验的曲线解释，一个纯训练负载、一个训练与 Nginx 混合负载，后者顺带回答了「通用集群怎么按优先级共享」这个问题。读完你会理解弹性训练真正的难点不在扩容，而在缩容之后如何保证不丢状态、不退化成重新训练。

---

*编者注：本文是百度深度学习团队与 CoreOS etcd 团队的联合文章。*

两个开源社区——起源于百度的深度学习框架 PaddlePaddle，与最著名的容器化应用调度器 Kubernetes®——正在宣布 PaddlePaddle 新版本（代号 Fluid）中的弹性深度学习（Elastic Deep Learning，EDL）特性。

Fluid EDL 包含一个 [Kubernetes controller](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-api-machinery/controllers.md)、一个 [*PaddlePaddle auto-scaler*](https://github.com/PaddlePaddle/cloud/tree/develop/doc/edl/experiment#auto-scaling-experiment)（根据集群中的空闲硬件资源改变分布式作业的进程数），以及一套新的容错架构，具体描述见 [PaddlePaddle 设计文档](https://github.com/PaddlePaddle/Paddle/blob/develop/doc/design/cluster_train/README.md)。

工业级深度学习需要大量算力。研究实验室与公司通常会搭建由 SLURM、MPI 或 SGE 管理的 GPU 集群。这些集群要么在作业所需资源小于空闲资源时运行它，要么让作业排队等上一段不可预期的时间。这种做法有缺陷：假设集群有 99 个可用节点，而提交的作业需要 100 个，这个作业就只能干等，一个可用节点都用不上。Fluid 与 Kubernetes 配合来支撑弹性深度学习作业——这类作业往往拿不到最优资源配比——办法是尽早把潜在的算法问题暴露出来。

另一个挑战是，工业用户倾向于把深度学习作业当作完整数据流水线（包括 Web 服务器与日志采集器）中的一个子阶段来运行。这样的通用集群需要基于优先级的弹性调度。于是就可以做到：Web 流量高峰期把更多进程分给 Web 服务器作业、更少给深度学习；Web 流量低谷时再优先照顾深度学习。Fluid 与 Kubernetes 的 API server 通信，以理解全局图景，并编排各个作业所属的进程数量。

在这两种场景下，PaddlePaddle 作业都能容忍进程数的突增与骤减。我们通过实现一套新设计做到了这一点：在旧的 PaddlePaddle 架构之上引入了一个 master 进程，旧架构的描述见[之前的一篇博客](https://kubernetes.io/blog/2017/02/run-deep-learning-with-paddlepaddle-on-kubernetes)。在新设计里，只要一个作业还剩 3 个进程，它就能继续运行；在极端情况下所有进程都被杀掉，作业也可以被恢复并继续。

各组件与调度回路长这样：

{{< figure src="/images/posts/kubernetes/186-paddle-paddle-fluid-elastic-learning/01-fluid-arch.svg" caption="Fluid EDL 的进程结构：master 协调 trainers 与 parameter servers；独立的 auto-scaler 从 API server 读取全局资源视图，直接增删作业内的进程数，因此缩容不等于作业失败。" >}}

> 💡 **译注**：为什么强调「还剩 3 个进程」这个下限？分布式训练里，每个 worker 通常要持有自己那部分数据与梯度状态，任意一个进程消失都可能让整个作业无法继续。Fluid 的做法是把「状态归谁管」重新切分：训练进度与参数由 parameter servers 持有，作业的生命周期由新增的 master 进程持有，trainer 变成相对无状态的执行单元。于是杀掉若干 trainer 只是减小并行度，master 仍在、PS 仍在，作业就能继续收敛。反过来说，如果连 PS 或 master 都被清掉，3 个进程的下限就守不住了——这也是为什么这个数字不是随便定的。

我们针对两个用例测试了 Fluid EDL：1）Kubernetes 集群只运行 PaddlePaddle 作业；2）集群同时运行 PaddlePaddle 与 Nginx 作业。

在第一个测试中，我们以 10 秒间隔逐个启动最多 20 个 PaddlePaddle 作业。每个作业有 60 个 trainer 和 10 个 parameter server 进程，会持续运行数小时。我们把这个实验重复了 20 次：10 次关闭 FluidEDL，10 次开启 FluidEDL。图 1 中，实线对应前 10 次实验，虚线对应其余。图的上半部分可以看到，没有 EDL 时 pending 作业数单调递增；而开启 EDL 后，资源被均匀分配给所有作业。Fluid EDL 会杀掉一些已有进程，为后来的新作业腾出空间。两种情况下集群的利用率是相同的（见图的下半部分）。

| [原文配图](https://1.bp.blogspot.com/-sp_sVZvhMbU/WiYgXMLQKuI/AAAAAAAAAIM/uc_3iT9BZmAtQGiGGSErgueHK71uWMBCACEwYBhgL/s1600/figure-1.png) |
| *图 1. Fluid EDL 在作业之间均匀分配资源。* |

在第二个测试中，每次实验运行 400 个 Nginx pod，它们比 6 个 PaddlePaddle 作业优先级更高。初始时每个 PaddlePaddle 作业有 15 个 trainer 和 10 个 parameter server。我们每 90 秒杀掉 100 个 Nginx pod，直到只剩 100 个，然后再每 90 秒把 Nginx 作业增加 100 个。图 2 的上半部分展示了这个过程。图的中部显示，Fluid EDL 会通过减少 Nginx pod 自动启动一些 PaddlePaddle 进程，随后又通过增加 Nginx pod 杀掉 PaddlePaddle 进程。结果是集群利用率维持在约 90%（见图的下部）。关闭 Fluid EDL 时，没有 PaddlePaddle 进程被自动增加，利用率随 Nginx pod 数量的变化而波动。

| [原文配图](https://4.bp.blogspot.com/-gOMFfnaygSU/WiYgXO_KJ0I/AAAAAAAAAII/lMLjTGNGYhsovwKornCzMZBhEdMdPI5HACLcBGAs/s1600/figure-2.png) |
| *图 2. Fluid 随 Nginx 进程数的变化调整 PaddlePaddle 进程。* |

我们会继续推进 FluidEDL，欢迎意见与贡献。请访问 [PaddlePaddle 仓库](https://github.com/PaddlePaddle/cloud)，在那里可以找到[设计文档](https://github.com/PaddlePaddle/cloud/tree/develop/doc/design)、[简单教程](https://github.com/PaddlePaddle/cloud/blob/develop/doc/autoscale/example/autoscale.md)以及[实验细节](https://github.com/PaddlePaddle/cloud/tree/develop/doc/edl/experiment)。

---

## 总结

- **弹性的价值在「部分资源也能用」。** 传统调度器的二值决策（放得下就跑，放不下就等）会让 99/100 这种接近满足的情况完全空转；把作业切成可伸缩的进程集合，同样的空闲资源就能立刻产生训练吞吐。
- **缩容不丢状态的代价是重新切分职责。** 引入 master 进程、把参数与训练进度交给 parameter servers，才让「杀掉 trainer 只是降低并行度」成立；3 个进程的下限正是这套职责划分的边界。
- **auto-scaler 是全局视角的组件。** 它不和单个作业绑定，而是从 API server 读取整集群的资源与作业情况再分配，所以才能实现「让 20 个作业均分资源」这种跨作业的公平性目标。
- **优先级调度是混合负载的前提。** 通用集群里 Web 服务与训练任务共存时，谁先拿资源必须是显式策略，否则训练会把在线服务的余量吃光；EDL 的贡献是让被抢占的那一方能优雅伸缩而不是直接失败。
- **适用边界**：这套机制假设作业本身对进程数变化是鲁棒的（有 PS 与 master 兜住状态）。对 must-run-to-completion 且无法中途改并行度的作业，弹性反而会带来额外的不确定性。
