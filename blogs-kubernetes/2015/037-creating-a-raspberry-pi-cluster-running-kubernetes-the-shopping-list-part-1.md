# 搭一个跑 Kubernetes 的树莓派集群：采购清单（第一部分）

> 原文标题：Creating a Raspberry Pi cluster running Kubernetes, the shopping list (Part 1)
> 原文链接：https://kubernetes.io/blog/2015/11/creating-a-raspberry-pi-cluster-running-kubernetes-the-shopping-list-part-1/
> 发布日期：2015-11-25
> 原文作者：Arjen Wassink（Quintor）

---

## 核心要点

- 5 块 Raspberry Pi 2 model B 组出 20 个 CPU 核的集群，总花费约 380 美元，功耗低、体积小，比同等核数的服务器便宜一个量级。
- 选 Pi 2 而不是 Pi 1 的理由只有两条：4 核 900MHz 对 2 核 700MHz，1GB 内存对 512MB——这样才能每块板上跑多个容器。
- 每块 Pi 配 16GB micro SD 卡是保守选择，事后看 8GB 就够；省钱可以用 4 块板方案再省约 90 美元（换 5 口 USB 充电器）。
- 堆叠机箱选 ModMyPi 而不是 GeauxRobot，因为后者更小，塞不下 Anker USB 适配器与 D-Link 交换机。
- 装配本身没什么技术含量：拼堆叠机箱、把板子拧到亚克力板上、泡棉双面胶固定交换机与电源、插 USB 与网线。
- 系统装 HypriotOS（基于 Raspbian，自带 Docker 支持），按 Hypriot 的教程把 Linux 与 Docker 跑起来；Kubernetes 留给下一篇。

## 导读

这是两篇系列文章的第一篇，回答的是「我也想搭一个树莓派 Kubernetes 集群，该买什么」。作者把在 Quintor 真实搭出来的集群拆成采购清单、选型理由和装配步骤三部分，每一项都给了单价与链接，总计约 380 美元。读完你能拿到一份可以直接下单的清单，也能理解清单里每个数字背后的取舍：为什么是 Pi 2、为什么 16GB 卡、为什么机箱不能换更便宜的。至于 Kubernetes 本身怎么装，作者明确留到第二篇。

---

在比利时的 Devoxx 和摩洛哥的 Devoxx 上，Ray Tsang 和我展示了我们在 Quintor 搭的一个树莓派集群，上面跑着 HypriotOS、Docker 和 Kubernetes。没看到演讲的同学，可以看看[这个精简版的 demo](https://www.youtube.com/watch?v=AAS5Mq9EktI)，或者 Ray 那场关于[在 Kubernetes 中开发与部署 Java 微服务](https://www.youtube.com/watch?v=kT1vmK0r184)的完整演讲。演讲收获了不少称赞，但被问得最多的一个问题是：他们自己该怎么搭一个 Pi 集群！我们就来讲这件事，分两篇。第一篇讲集群的采购清单，第二篇演示怎么把它跑起来……

### 等等！到底为什么要搭一个跑 Kubernetes 的树莓派集群？

我们在 Quintor 搭这个 Pi 集群有两个重要理由。首先，我们想在真实硬件上大规模地试验容器技术。用虚拟机也能玩容器，但 Kubernetes 在裸金属上同样跑得很好。为了探索那是什么感觉，我们像在生产数据中心里搭机器集群那样搭了一个树莓派集群。这让我们得以理解和模拟：当把 Kubernetes 迁到自家数据中心时，它会怎么工作。

其次，我们不想为这次探索烧掉预算。还有什么比树莓派更便宜呢！如果你想搭一个包含很多节点的集群，每个节点的性价比就得好。我们的 Pi 集群有 20 个 CPU 核，比很多服务器都多，却只花了不到 400 美元。此外总功耗低、体积小，对这类演示系统来说非常合适。

那么废话少说，直接看硬件。

### 采购清单：

| 数量 | 物品 | 价格 |
| --- | --- | --- |
| 5 | Raspberry Pi 2 model B | [~$200](https://www.raspberrypi.org/products/raspberry-pi-2-model-b/) |
| 5 | 16 GB micro SD 卡 class 10 | ~ $45 |
| 1 | D-Link Switch GO-SW-8E 8 口交换机 | [~$15](http://www.dlink.com/uk/en/home-solutions/connect/go/go-sw-8e) |
| 1 | Anker 60W 6 口 PowerPort USB 充电器（白色） | [~$35](http://www.ianker.com/product/A2123122) |
| 3 | ModMyPi Multi-Pi 可堆叠树莓派机箱 | [~$60](http://www.modmypi.com/raspberry-pi/cases/multi-pi-stacker/multi-pi-stackable-raspberry-pi-case) |
| 1 | ModMyPi Multi-Pi 可堆叠树莓派机箱 - Bolt Pack（螺栓包） | [~$7](http://www.modmypi.com/raspberry-pi/cases/multi-pi-stacker/multi-pi-stackable-raspberry-pi-case-bolt-pack) |
| 5 | Micro USB 线（白色）1 英尺 | ~ $10 |
| 5 | UTP cat5 网线（白色）1 英尺 | ~ $10 |

总共约 380 美元，你就有了一套和我们一样的树莓派集群搭建套件！[1](#1)

### 我们的一些考量

我们在集群里用的是 Raspberry Pi 2 model B 板子，而不是 Pi 1，原因是 CPU 更强（四核 @ 900MHz 对双核 @ 700MHz）、内存更大（1GB 对 512MB）。这些规格让我们能在每块 Pi 上跑多个容器，从而正经地试验 Kubernetes。

我们给每块 Pi 选了 16GB 的 SD 卡，好在文件系统存储上留点余量。事后看，8GB 似乎就够了。

注意，GeauxRobot 的可堆叠机箱看起来是 ModMyPi 可堆叠机箱的替代品，但它更小，可能导致 Anker USB 适配器放不进去、D-Link 网络交换机也不好摆。所以我们坚持用 ModMyPi 的机箱。

### 把它装起来

搭这个树莓派集群相当直接。大部分工作是把可堆叠机箱拼起来，再把 Pi 板固定到亚克力板上。我们用双面泡棉胶带固定网络交换机和 USB 适配器，在大多数情况下这个强度足够了。最后，我们把 USB 线和 UTP 网线接好。接下来，我们在每块 Pi 上装了 HypriotOS。HypriotOS 是面向树莓派、基于 Raspbian 的 Linux 系统，扩展了 Docker 支持。Hypriot 团队有一篇很棒的教程：[在你的树莓派上开始用 Docker](http://blog.hypriot.com/getting-started-with-docker-on-your-arm-device/)。照着这篇教程，就能让所有 Pi 都跑起 Linux 和 Docker。

做到这里，你就齐活了！下一步是在树莓派集群上跑 Kubernetes，我们会在[下一篇](https://kubernetes.io/blog/2015/12/creating-raspberry-pi-cluster-running)里讲，敬请期待！

\*\*[1]\*\* 改成 4 块 Pi 的堆叠（而不是 5 块）可以省约 90 美元。这也意味着你可以用 5 口的 Anker USB 充电器，而不是 6 口的。

## 总结

- 这个集群的价值不在性能，而在「可触摸的分布式系统」：真实的多节点、真实的网络、真实的调度失败与重试，比在单机上跑 VM 更接近生产直觉。
- 清单里真正决定成败的是三个配件，而不是板子本身：机箱尺寸要能同时容纳 USB 充电器与交换机、SD 卡要留够余量、电源要按板数匹配口数。
- 成本优化的杠杆是「少一块板」而不是「换更便宜的板」：从 5 块降到 4 块能省约 90 美元（约占总价四分之一），代价是少 4 个核。
- 内存是这类小集群最容易低估的资源：1GB 是能同时跑多个容器的下限，Pi 1 的 512MB 基本排除了这种用法。
- 容易踩的坑：机箱可堆叠但内部空间不足、SD 卡速度等级不够导致镜像写入慢、USB 充电器总功率不够导致高负载下板子掉电重启。

---

> 💡 **译注**：为什么这类「玩具集群」值得认真记录采购细节？因为在树莓派上跑 Kubernetes 遇到的第一个障碍往往不是软件，而是供电与存储——5 块 Pi 同时启动的峰值电流、SD 卡上跑 etcd 的写入延迟，都会让集群表现出「莫名其妙不稳定」的症状，而查错时最容易忽略的正是这些物理层因素。作者把机箱尺寸、充电器口数、SD 卡容量都写清楚，本质上是把这些隐性约束显式化。
