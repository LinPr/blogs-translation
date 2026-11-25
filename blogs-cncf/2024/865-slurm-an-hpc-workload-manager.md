# Slurm：一个 HPC 工作负载管理器

> 原文标题：Slurm: An HPC workload manager
> 原文链接：https://www.cncf.io/blog/2024/07/08/slurm-an-hpc-workload-manager/
> 发布日期：2024-07-08

---

## 核心要点

- Slurm 是开源的集群资源管理与作业调度系统，按 SchedMD 的说法，全球 TOP500 超算中约 65% 在用它。
- 架构只有三块：`slurmctld` 统管集群内所有守护进程、资源与作业（生产上通常配一个被动备份接管）；`slurmdbd` 把作业记账等有状态数据落进 MySQL；每台计算节点跑 `slurmd` 接收作业、启动任务。
- 安装不难，但调优很耗时——Slurm 最大的资产与最大的负债是同一件事：极度灵活，可深度贴合硬件，也容易配错。
- 一个 `#SBATCH` 脚本就能把同一个 MPI 程序从本机 12 核扩到跨 3 节点、乃至上千核，跨节点通信由 `mpirun` 负责。
- 在 Kubernetes 上跑 MPI 不是不行，但要额外引入 Kubeflow 与 mpi-operator，且代码**必须**跑在容器里，容器内还得有可用的 `sshd`——`mpirun` 靠它连进每个 worker Pod。
- 两者的分工正在被重新划：Kubernetes 有节点弹性伸缩而 Slurm 没有，Slurm 有细粒度资源分区而 Kubernetes 需要插件补；融合方向是 SUNK（Slurm on Kubernetes），由 SchedMD 与 CoreWeave 开发，仍处早期。

## 导读

这篇文章回答一个具体问题：批处理型的高性能计算负载，到底该交给 Slurm 还是 Kubernetes。作者先用一个能真跑起来的 MPI「乒乓」程序演示 Slurm 的作业模型——从本机 12 核到跨 3 节点，只改一个提交脚本；然后拆开 Slurm 的部署拓扑（controller 的两个守护进程 + 计算节点的 `slurmd`），再逐项对比在 Kubernetes 上复现同样工作所需的代价。结论不是「谁替代谁」，而是「Kubernetes 今天能跑一部分，但两者的强项几乎互补，融合工具还没成熟」。读完你能判断自己那类负载该走哪条路，也看得清 SUNK 这类项目在补什么。

---

下面我们要探索 [Slurm](https://github.com/SchedMD/slurm)——一个流行的开源高性能计算（HPC）工作负载管理器，搞清楚它是什么、人们为什么用它、以及它和 Kubernetes 有什么不同。

先交代背景：当我们说高性能计算时，主要指那些需要在非常强大的计算机系统上耗费大量时间的计算任务，而且这些任务往往被设计成可以在超级计算机或大型集群内部的资源上[高度并行化](https://en.wikipedia.org/wiki/Parallel_computing)。

这类作业在科学研究、[计算机模拟](https://en.wikipedia.org/wiki/Computer_simulation)、[人工智能](https://en.wikipedia.org/wiki/Artificial_intelligence)与[机器学习](https://en.wikipedia.org/wiki/Machine_learning)任务中非常常见。

## Slurm 是什么？

这里几乎可以直接引用 Slurm 仓库的 [README](https://github.com/SchedMD/slurm/blob/master/README.rst#slurm-workload-manager)。

> Slurm 是一个面向 Linux（*主要是* Linux）的开源集群资源管理与作业调度系统，追求简单、可伸缩、可移植、容错，并且不绑定特定互连网络。作为集群资源管理器，Slurm 提供三项关键能力：
>
> - 第一，把资源（计算节点）的独占和/或非独占访问权，在某个时间段内分配给用户，让他们能完成工作。
> - 第二，提供一套框架，用于在被分配的那组节点上启动、执行、监控工作（*通常是一个并行作业*）。
> - 最后，通过管理待处理作业的队列，对相互冲突的资源请求进行仲裁。

简而言之，Slurm 是一个主要为管理共享[计算集群](https://en.wikipedia.org/wiki/Computer_cluster)上运行的[批处理](https://en.wikipedia.org/wiki/Batch_processing)工作负载而设计的系统。Slurm 可以配置来运行任何类型的批处理作业，但最常见的用法，是在支持多用户并行计算任务的系统上。

据 [SchedMD](https://www.schedmd.com/)——Slurm 社区的主要支持与开发公司——的说法，全球 [TOP500 超级计算机](https://top500.org/lists/top500/2024/06/)中约 65% 在使用 Slurm。

继续阅读

- 值得关注的 [Top 3 AI 边缘趋势](https://www.cncf.io/blog/2024/08/02/top-3-edge-ai-trends-to-look-for-in-2024/)
- 了解最重要的 5 个[云计算趋势](https://www.cncf.io/blog/2024/05/03/top-5-cloud-computing-trends-of-2024/)
- 值得关注的[开源软件与 AI 趋势](https://www.cncf.io/blog/2024/04/26/open-source-software-in-ai-and-cloud-trends-to-watch-in-2024-thoughts-from-the-netris-community/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

### 一点历史

20 世纪 90 年代中期，随着 Linux 越来越流行，人们越来越有兴趣用商用硬件和 [Beowulf](https://en.wikipedia.org/wiki/Beowulf_cluster) 这类项目，让大规模计算处理变得更可及。

2001 年，美国[劳伦斯利弗莫尔国家实验室](https://www.llnl.gov/)（LLNL）的工程师开始研究如何从专有 HPC 系统迁移到开源方案。他们判断当时没有好用的资源管理器，这直接催生了 Slurm，最初版本于 2002 年发布。

> [Slurm 这个名字是在致敬](https://slurm.schedmd.com/slurm_design.pdf)《[飞出个未来](https://www.imdb.com/title/tt0149460/)》（Futurama）里的[汽水](https://futurama.fandom.com/wiki/Slurm)。

多年来，Slurm 演进到能支持各种各样的硬件配置；2010 年，一些初始的调度逻辑被加入 Slurm，使它既能当独立的资源管理器，也能当调度器。

## 架构

和许多同类系统一样，一套 Slurm 部署至少包含一个控制节点和至少一个计算节点，两者可以位于同一台物理机器上。

下图是这套架构的骨架：

{{< figure src="/images/posts/cncf/865-slurm-an-hpc-workload-manager/01-architecture.svg"
    caption="Slurm 的部署拓扑：用户通过 sbatch/squeue 提交与查询，slurmctld 分配资源并下发任务，slurmd 在计算节点上接收、启动、监控作业；作业记账经 slurmdbd 落进 MySQL。" >}}

### 控制器

有两个守护进程负责管理集群。这两个进程可以跑在单个节点上，也可以拆开，取决于管理员对性能与韧性的要求。

#### slurmctld

`slurmctld` 是 Slurm 的主管理守护进程。集群内所有守护进程、资源与作业都由它负责。因为它是集群里的关键组件，通常会给它配一个被动备份，一旦主守护进程失效，备份可以接管管理职责。

#### slurmdbd

`slurmdbd` 提供一套面向 [MySQL 数据库](https://en.wikipedia.org/wiki/MySQL)的接口，Slurm 用它存放有状态数据，比如作业记账记录。

### 计算节点

计算节点就是那些把自身资源开放给集群中待调度作业使用的节点。

#### slurmd

`slurmd` 是跑在每台计算节点上的守护进程，负责接受工作、启动任务，以及总体上管理该节点上的工作负载。

> 💡 **译注**：为什么 Slurm 要把「管资源」和「记账」拆成两个守护进程？因为两者的可用性要求不同。`slurmctld` 在内存里维护整个集群的节点状态与作业队列，重启一次就要从状态文件恢复、期间无法接受提交，所以它要的是低延迟和快速故障切换；`slurmdbd` 承载的是历史记账数据，写入可以慢、可以攒批，但绝不能因为 MySQL 抖动而拖垮调度主循环。拆开之后，`slurmctld` 在 `slurmdbd` 不可用时依然能继续调度作业——记账先缓存，等 `slurmdbd` 回来再补写。这也解释了为什么小规模部署可以直接把 `slurmdbd` 和 `slurmctld` 放同一台机器，而大规模部署会把它们分开甚至给 MySQL 单独一台。

## 安装

SchedMD 维护着 Slurm 的核心文档，[当前的安装文档](https://slurm.schedmd.com/quickstart_admin.html#quick_start)可以在他们的网站上找到。

让 Slurm 跑起来并不特别困难，但要按你的需求把它调好，可能相当耗时。由于性能通常是这类集群的首要关注点，而 Slurm 又要在极其宽泛的硬件与软件库组合上工作，把安装调优到「能把硬件用到最好、且该有的软件都齐备以顺畅支撑将要运行的作业类型」的程度，需要投入大量精力。

集群最低限度需要：节点名解析、一个 MySQL 实例、共享块存储、一个同步时钟源、同步的用户账号、用于用户认证的 [Munge](https://dun.github.io/munge/) 守护进程、一整套自行编译的 Slurm 可执行文件，以及各种配置文件。

除此之外，节点上还需要具备大多数作业运行所需的各类硬件、编程语言、库与其他工具。这可能包括 GPU 及其相关工具链（CUDA/cuDNN）、MPI 库、用于[容器支持](https://slurm.schedmd.com/containers.html)的 OCI 运行时，等等。

Slurm 最大的资产与最大的负债，就是它有多灵活。这使它能够针对组织的需求做高度优化，同时也让它很容易被配错。

## 工作负载

为了提供一些具体语境，我们来看一个示例用户作业与工作流，它会用到 Slurm 的部分特性。

下面的 `mpi-ping-pong.py` 是一个 [Python](https://www.python.org/) 脚本，它利用 MPI 在我们配置的任意多个并行进程之间传递一条消息（*“球”*），模拟一场伪[乒乓/网球](https://en.wikipedia.org/wiki/Table_tennis)比赛。

### 本地测试

要运行这段代码，你只需要在系统里装好 [Python](https://www.python.org/downloads/)、[OpenMPI](https://docs.open-mpi.org/en/v5.0.x/installing-open-mpi/quickstart.html) 和 [mpi4py](https://mpi4py.readthedocs.io/en/stable/install.html)。

[mpi-ping-pong.py](https://github.com/superorbital/mpi-playground/blob/main/containers/mpi-ping-pong/mpi-ping-pong.py) 属于很多人所说的[易并行](https://en.wikipedia.org/wiki/Embarrassingly_parallel)工作负载——它几乎不费任何力气就能扩展。

如果你在本地系统上运行这个 Python 应用，会看到类似这样的输出：

```
$ python ./mpi-ping-pong.py

Hello, World! I am 🏓 Player (Rank)  0 . Process  1  of  1  on  laptop.local
Player (Rank)  0 's receiving 🏓 neighbor is Player (Rank) 0 and my sending 🏓 neighbor is Player (Rank) 0.
Player 0 started round 1 by hitting the 🏓 ball towards the wall.
Player 0 received the 🏓 ball that bounced off the wall.
Player 0 started round 2 by hitting the 🏓 ball towards the wall.
Player 0 received the 🏓 ball that bounced off the wall.
…
Player 0 started round 299 by hitting the 🏓 ball towards the wall.
Player 0 received the 🏓 ball that bounced off the wall.
🎉 Player 0 won the game of 🏓 ping pong, since they were playing alone! 🎉
```

如你所见，应用运行得很正常，并且只用了单个 rank/进程（*在这个例子里，就是一个 CPU 核心*）。由于这场乒乓赛只有单个进程参与，程序实际上是在给自己发消息、从自己收消息。

不过，假设我们至少有两个 CPU 核心，就可以借助 MPI 命令行工具 `mpirun`，用任意多个核心来运行这个应用。

要在本地系统上跑 12 个应用实例，让它们跨 12 个核心并行通信，可以这样做：

> **注意**：这些消息会有些乱序。这是并行计算和缓冲等的固有特性。要处理这一点，你大概需要把所有消息发回单个进程，由它来排序和打印。

```
$ mpirun -np 12 ./mpi-ping-pong.py

Player (Rank)  0 's receiving 🏓 neighbor is Player (Rank) 11 and my sending 🏓 neighbor is Player (Rank) 1.
Hello, World! I am 🏓 Player (Rank)  0 . Process  1  of  12  on  laptop.local
Player (Rank)  1 's receiving 🏓 neighbor is Player (Rank) 0 and my sending 🏓 neighbor is Player (Rank) 2.
Hello, World! I am 🏓 Player (Rank)  1 . Process  2  of  12  on  laptop.local
Player (Rank)  2 's receiving 🏓 neighbor is Player (Rank) 1 and my sending 🏓 neighbor is Player (Rank) 3.
Hello, World! I am 🏓 Player (Rank)  2 . Process  3  of  12  on  laptop.local
…
🛑 Player 0 is bored of 🏓 ping pong and is quitting! 🛑
🛑 Player 1 is bored of 🏓 ping pong and is quitting! 🛑
🛑 Player 2 is bored of 🏓 ping pong and is quitting! 🛑
…
🎉 Player 11 won the game of 🏓 ping pong, since everyone else quit! 🎉
```

### 用 Slurm 扩展到超大规模

现在，假设我们想把它跑到几百个 CPU 上。只要集群里有足够多的系统支撑这份工作量，Slurm 让这件事变得轻而易举。

在 Slurm 里，你可以用一个 shell 脚本（*例如 /shared_storage/mpi-ping-pong.slurm*）定义批处理作业，内容大致如下：

```
#!/bin/bash

#SBATCH -J mpi-ping-pong                         # Name the job
#SBATCH -o /shared_storage/mpi-ping-pong-%j.out  # The standard output file
#SBATCH -e /shared_storage/mpi-ping-pong-%j.err  # The standard error file
#SBATCH -t 0-2:00:00         # Run for a max time of 0d, 2h, 0m, 0s
#SBATCH --nodes=3            # Request 3 nodes
#SBATCH --ntasks-per-node=1  # Request 1 cores or task per node

echo "Date start                = $(date)"
echo "Initiating Host           = $(hostname)"
echo "Working Directory         = $(pwd)"
echo ""
echo "Number of Nodes Allocated = ${SLURM_JOB_NUM_NODES}"
echo "Number of Tasks Allocated = ${SLURM_NTASKS}"
echo ""

mpirun python /shared_storage/mpi-ping-pong.py
RETURN=${?}

echo ""
echo "Exit code                 = ${RETURN}"
echo "Date end                  = $(date)"
echo ""
```

每一行 `#SBATCH` 都定义了一个用于该作业的 [`sbatch`](https://slurm.schedmd.com/sbatch.html) 命令行参数。在这个例子里，我们要求工作负载跑在 3 个节点上，并且每个节点只用单核。

假设集群里所有计算节点配置正确，我们的 Python 脚本也存在于共享存储的 */shared_storage/mpi-ping-pong.py*，那么就可以这样把作业提交给集群：

```
$ sbatch /shared_storage/mpi-ping-pong.slurm

Submitted batch job 87
```

这个作业会跑得非常快；如果需要，我们还可以用 `squeue` 和 `sinfo` 这类命令，在它运行时查看集群与作业的状态。

作业结束后，我们可以查看 `/shared_storage/mpi-ping-pong-87.err` 和 `/shared_storage/mpi-ping-pong-87.out`，看到应用的全部输出。在这个例子里，错误文件是空的，输出文件长这样：

```
Date start                = Tue May 14 10:15:02 PM UTC 2024
Initiating Host           = worker-0
Working Directory         = /shared_storage

Number of Nodes Allocated = 3
Number of Tasks Allocated = 3

Hello, World! I am 🏓 Player (Rank)  1 . Process  2  of  3  on  worker-1
Player (Rank)  1 's receiving 🏓 neighbor is Player (Rank) 0 and my sending 🏓 neighbor is Player (Rank) 2.
Hello, World! I am 🏓 Player (Rank)  2 . Process  3  of  3  on  worker-2
Player (Rank)  2 's receiving 🏓 neighbor is Player (Rank) 1 and my sending 🏓 neighbor is Player (Rank) 0.
Hello, World! I am 🏓 Player (Rank)  0 . Process  1  of  3  on  worker-0
Player (Rank)  0 's receiving 🏓 neighbor is Player (Rank) 2 and my sending 🏓 neighbor is Player (Rank) 1.
Player 0 sent the 🏓 ball to Player 1.
Player 1 received the 🏓 ball from Player 0.
Player 1 sent the 🏓 ball to Player 2.
Player 2 received the 🏓 ball from Player 1.
Player 2 sent the 🏓 ball to Player 0.
Player 0 received the 🏓 ball from Player 2.
Player 0 started round 2 by sending the 🏓 ball to Player 1.
…
Player 0 started round 900 by sending the 🏓 ball to Player 1.
🛑 Player 0 is bored of 🏓 ping pong and is quitting! 🛑
Player 1 received the 🏓 ball from Player 0.
Player 1 sent the 🏓 ball to Player 2.
🛑 Player 1 is bored of 🏓 ping pong and is quitting! 🛑
Player 2 received the 🏓 ball from Player 1.
🎉 Player 2 won the game of 🏓 ping pong, since everyone else quit! 🎉

Exit code                 = 0
Date end                  = Tue May 14 10:15:03 PM UTC 2024
```

仔细看每个 rank/进程的 `Hello, World!` 行，你会发现它们跑在完全不同的节点上（*worker-[0-2]*），但应用的行为依然完全符合预期，消息在跑于不同系统、不同核心上的进程之间愉快地传递。正因如此，如果我们需要，可以用 Slurm 轻松地把应用跑到几百甚至几千个核心上。

## Kubernetes

那么，今天我们能只用 Kubernetes 干完这些事吗？答案是「能，也不能」。

Slurm 真正的威力在于：你对它怎么构建、怎么把资源分配给工作负载、以及工作负载运行时怎么分区，有极其细致的控制权。

### MPI——消息传递接口

虽然在 Kubernetes 里把应用跑在单个 Pod 中很容易，但要真正发挥我们所期望的 MPI 能力，光起步就得先安装并使用 [KubeFlow](https://www.kubeflow.org/) 以及 [KubeFlow 的 beta 版 MPI Operator](https://github.com/kubeflow/mpi-operator)。你可能还会想考虑 [Kubernetes 原生的作业排队支持](https://kueue.sigs.k8s.io/)。

> 撰写本文时，[KubeFlow v1.8.0 不支持高于 v1.26 的 Kubernetes 版本](https://github.com/kubeflow/manifests/tree/v1.8.0?tab=readme-ov-file#prerequisites)。

使用 Kubernetes 的一个显而易见副作用是：我们**必须**把代码跑在一个或多个容器里。Slurm 也能这么做，但那不是硬性要求。我们还需要确保容器里正确安装并配置了 Python、MPI 和 `sshd`——运行应用和管理各个 MPI worker Pod 都需要它们。之所以需要 `sshd`，是因为 `mpirun` 正是靠它连进每个 Pod，去启动并行实例。配合 `mpi-operator` 使用的、我们需要应用到 Kubernetes 集群的清单文件，名字就叫 [mpijob.yaml](https://github.com/superorbital/mpi-playground/blob/main/manifests/mpi-ping-pong/mpijob.yaml)。

> 你也能在[这个 GitHub 仓库](https://github.com/superorbital/mpi-playground)里找到[我们所运行容器的 Dockerfile](https://github.com/superorbital/mpi-playground/blob/main/containers/mpi-ping-pong/Dockerfile)。

假设 Kubeflow 和 mpi-operator 已在集群中正确安装，那么应用 **MPIJob** 清单应该「直接就能跑」：

```
$ git clone https://github.com/superorbital/mpi-playground.git
$ cd mpi-playground
$ kubectl apply -f ./manifests/mpi-ping-pong/mpijob.yaml
mpijob.kubeflow.org/mpi-ping-pong created
```

> **注意**：如果你想自己试一遍，很可能会发现最省事的做法是每次都先删掉 **MPIJob** 再重新应用。
>
> `kubectl delete mpijobs.kubeflow.org mpi-ping-pong`

下面的动图里，你会看到清单被应用，随后 launcher 与 worker Pod 被拉起；worker 完成后，launcher 也会完成，并打印出 launcher 日志。

事件顺序大致是这样：

1. 所需数量的 worker 被启动，每个 worker 容器内运行 `sshd`。
2. launcher 被启动，执行所需的 `mpirun` 命令。
3. `mpirun` 连接到每个 worker，启动各自的任务。
4. worker 完成任务并退出。
5. launcher 完成并退出。

launcher 的 Pod 日志里会包含我们通常能从 `mpirun` 会话看到的所有输出。

所以，今天在 Kubernetes 里跑至少一部分 MPI 风格的作业在技术上是可行的，但实用性如何呢？

Kubernetes 的一大优势是它的伸缩能力。Slurm 没有任何集群伸缩功能，而 Kubernetes 集群可以被设计成：为一个非常大的工作流扩容节点，等工作流结束、那些节点不再被即将到来的工作流需要时，再缩回去。

但我认为真正的答案是：这很大程度上取决于你想做什么、你对 Kubernetes 集群的搭建有多大控制权，以及你愿意为让它跑起来投入多少精力。

下图把两条路径的取舍并排放在一起：

{{< figure src="/images/posts/cncf/865-slurm-an-hpc-workload-manager/02-slurm-vs-k8s.svg"
    caption="同一个 MPI 作业的两种落地方式：左侧 Slurm 走 sbatch → slurmctld → slurmd → mpirun；右侧 Kubernetes 需先装 Kubeflow 与 mpi-operator，容器内还要有 sshd 供 mpirun 连接各 worker Pod。" >}}

### 人工智能与机器学习

虽然技术细节不同，但本文的大部分基本观察同样适用于人工智能（AI）、机器学习（ML）和深度学习（DL）应用。在大多数情况下，这些工作负载会大量使用配备先进 GPU 的系统，以显著提升计算任务的性能。确保每个进程对所需硬件资源的独占访问，往往是任务成功与性能的关键。

### Kubernetes 上的 Slurm

过去几年里，[SchedMD 的 CTO Tim Wickberg](https://www.linkedin.com/in/timwickberg/) 做过一个题为《[Slurm and/or/vs Kubernetes](https://slurm.schedmd.com/SC23/Slurm-and-or-vs-Kubernetes.pdf)》的演讲，讨论 Slurm 与 Kubernetes，并探索如何扩展这两个工具以发挥各自强项、整体提升高性能工作负载管理器的现状。

在寻找这两个工具、两个社区之间协同效应的努力中，产出了 [SUNK](https://www.coreweave.com/blog/sunk-slurm-on-kubernetes-implementations) 这个项目，它代表 ***S**l**U**rm o**N** **K**ubernetes*。这是 [SchedMD](https://www.schedmd.com/) 与 [CoreWeave](https://www.coreweave.com/) 在做的一个早期项目，目标是让 Slurm 工作负载跑在 Kubernetes 集群里。如果你想了解这项工作的更多细节，可以看[在 YouTube 上正式介绍该项目的 CoreWeave 演讲](https://www.youtube.com/watch?v=48ONt0UKiew)，也可以拿一份[演讲幻灯片的 PDF](https://slurm.schedmd.com/SLUG23/CoreWeave-SLUG23.pdf)。代码一旦发布，应该会出现在 [github.com/coreweave/sunk](https://github.com/coreweave/sunk)。

### Kubernetes 的设备管理

来自 [ARM research](https://www.arm.com/resources/research) 的 [Smarter Device Project](https://community.arm.com/arm-research/b/articles/posts/a-smarter-device-manager-for-kubernetes-on-the-edge) 也是一个有意思的 [Kubernetes 应用](https://github.com/smarter-project/smarter-device-manager)，对这类工作负载可能有用——它让在 Kubernetes 内暴露、预留和管理任意 Linux 设备（*例如 /dev/video\**）成为可能。

对 GPU 而言，[NVIDIA 有一个设备插件](https://catalog.ngc.nvidia.com/orgs/nvidia/containers/k8s-device-plugin)提供类似能力，通常与他们的 [gpu-operator](https://github.com/NVIDIA/gpu-operator) 一起部署。这也让 Kubernetes 具备了 GPU 时间分片这类特性，类似于 Slurm 中通用的 [GPU 分片](https://slurm.schedmd.com/gres.html#Sharding)。

## 结语

对于一个在计算集群内需要特定资源的并行应用来说，Slurm 是非常有用的工具。它是为一类工作负载设计的，而这类负载处在 Kubernetes「无状态微服务」这个关注范围之外。不过即使在今天，Kubernetes 也能不需要太多周折地跑起其中一部分工作负载；只是要真正把 Kubernetes 的优势用在这类更传统的高性能计算负载上，还需要 SUNK 和 `mpi-operator` 这类项目达到合理成熟度。再往后，可能会出现新项目重新审视现有做法，从零构建 Kubernetes 原生的工具——发挥平台已有的强项，同时扩展它处理那些传统上由 Slurm 之类的工具负责的负载的能力。

## 延伸阅读

- [机器学习，讲清楚](https://mitsloan.mit.edu/ideas-made-to-matter/machine-learning-explained)
- [机器学习教程](https://www.geeksforgeeks.org/machine-learning/)
- [MPI 介绍](https://carleton.ca/rcs/rcdc/introduction-to-mpi/)
- [一份全面的 MPI 教程资源](https://mpitutorial.com/)
- **多节点机器学习入门**
  - [1：搭建 HPC 集群](https://www.unitary.ai/articles/intro-to-multi-node-machine-learning-1-setting-up-an-hpc-cluster)
  - [2：使用 Slurm](https://www.unitary.ai/articles/intro-to-multi-node-machine-learning-2-using-slurm)
  - *截至 05/16/2024 尚未发布* – [3：多节点训练](https://www.unitary.ai/articles/intro-to-multi-node-machine-learning-3-multi-node-training)
- [Kubeflow MPI Operator 与行业采用情况介绍](https://blog.kubeflow.org/integrations/operators/2020/03/16/mpi-operator.html)

## 致谢

> - 封面图由 [Pixabay](https://pixabay.com//?utm_source=link-attribution&utm_medium=referral&utm_campaign=image&utm_content=3100049) 的 [dlohner](https://pixabay.com/users/dlohner-4631193/?utm_source=link-attribution&utm_medium=referral&utm_campaign=image&utm_content=3100049) 提供
> - Slurm 架构概览图由 SchedMD 为其[网络概览](https://slurm.schedmd.com/network.html)提供。

## 术语与参考

- **HPC** – high-performance computing，[高性能计算](https://en.wikipedia.org/wiki/High-performance_computing)
- **LLNL** – Lawrence Livermore National Laboratory，[劳伦斯利弗莫尔国家实验室](https://en.wikipedia.org/wiki/Lawrence_Livermore_National_Laboratory)
- **Slurm 历史** – [schedmd.com](https://www.schedmd.com/about-schedmd/slurm-history)
- **GPU** – graphics processing unit，[图形处理器](https://en.wikipedia.org/wiki/Graphics_processing_unit)
- **CUDA®** – Compute Unified Device Architecture，[NVIDIA 并行计算平台](https://developer.nvidia.com/cuda-toolkit)
- **cuDNN** – NVIDIA CUDA® Deep Neural Network library，[深度学习原语库](https://developer.nvidia.com/cudnn)
- **MPI** – Message Passing Interface，[消息传递接口](https://www.open-mpi.org/)
- **OCI** – Open Container Initiative，[容器镜像与运行时标准](https://en.wikipedia.org/wiki/Open_Container_Initiative)
- **Rank** – 每个进程在 communicator 内都有一个唯一的整数标识，取值在 0 到「进程数减一」之间，用于区分不同进程（[参考](https://www.uio.no/studier/emner/matnat/ifi/INF3380/v11/undervisningsmateriale/inf3380-week06.pdf)）
- **CPU** – central processing unit，[中央处理器](https://en.wikipedia.org/wiki/Central_processing_unit)
- **AI** – Artificial Intelligence，[人工智能](https://www.ibm.com/topics/artificial-intelligence)
- **ML** – Machine Learning，[机器学习](https://www.ibm.com/topics/machine-learning)
- **DL** – Deep Learning，[深度学习](https://www.ibm.com/topics/deep-learning)
- **ARM** – Advanced RISC Machine，[ARM 架构](https://en.wikipedia.org/wiki/ARM_architecture_family)

---

## 总结

- Slurm 的定位很窄也很扎实：管理共享集群上的批处理作业，把「资源在什么时间段归谁」这件事做对，再在这份分配上启动和监控并行任务。
- 三组件模型是最小认知单元：`slurmctld` 管状态与调度（要配备份），`slurmd` 在执行侧接收任务，`slurmdbd` 把记账数据外置到 MySQL 以免拖累调度主循环。
- 安装门槛低、调优门槛高。灵活度既是它能在上千种硬件组合上跑起来的原因，也是配置故障的主要来源。
- 作业模型的关键抽象是 `#SBATCH`：把资源需求声明在脚本头部，同一份应用代码从 12 核到上千核不需要改动。
- 「Slurm 还是 Kubernetes」不是二选一。Kubernetes 缺的是细粒度分区与 MPI 原生支持（要靠 Kubeflow + mpi-operator + 容器内 `sshd` 拼），Slurm 缺的是节点弹性伸缩；两边都在向对方补课（SUNK、`mpi-operator`）。
- 一句话概括：Slurm 擅长「把大作业切成许多强耦合进程塞进固定机器」，Kubernetes 擅长「把无状态服务弹性铺开」——今天想兼得，还得靠早期阶段的融合项目。
