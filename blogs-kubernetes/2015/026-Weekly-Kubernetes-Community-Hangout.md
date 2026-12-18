# Kubernetes 社区周会纪要 —— 2015 年 7 月 10 日

> 原文标题：Weekly Kubernetes Community Hangout Notes - July 10 2015
> 原文链接：https://kubernetes.io/blog/2015/07/Weekly-Kubernetes-Community-Hangout/
> 发布日期：2015-07-00

---

## 核心要点

- 讨论用 ansible 取代 salt 做集群装配：目标是把云厂商相关逻辑从脚本里清出去，让 GCE、AWS、Vagrant 不再各自用不同方式生成证书。
- ansible 方案没有 client，通过 SSH 进机器跑脚本、用 jinja2 模板做声明式收敛；集群从零装完约 6 分钟，重新部署约 25 秒。
- 主要反对意见是「改一个配置文件就要重跑全部」以及 241 步的复杂度；共识是「除了 kubelet，其他都应该跑在容器里」。
- 需求被明确为：一份有良好文档的、拉起集群所需的最少步骤清单，这样不同云厂商之间才有可比性。
- 1.0 代码冻结尚未解除：积压近 300 个 PR，当天切了修复若干问题的 cherry pick 版本 1.0.1，下周讨论补丁发布节奏。

## 导读

这篇纪要记录了两个议题：集群装配工具从 salt 迁到 ansible，以及 1.0 代码冻结如何解冻。前者的讨论比结论更有价值——它暴露了 2015 年集群安装的根本矛盾：云厂商差异（证书怎么生成、网络怎么配）被硬编码进 shell 脚本，导致每支持一家就要写一份。ansible 的做法是把所有逻辑收进一个工具，代价是「全量重跑」和 241 步的复杂度。后者的关键信息是节奏：不搞一次性放开，而是先清积压、同时保证 HEAD 与 1.0 分支的稳定。读完你会理解为什么后来会出现 kubeadm 和「容器化控制面」这条路线。

---

2015 年 7 月 13 日，星期一

每周 Kubernetes 贡献社区都会通过 Google Hangouts 线上聚会。我们希望任何感兴趣的人都能了解这个论坛上讨论了什么。

以下是今天会议的纪要：

- Eric Paris：用 ansible 替换 salt（如果我们愿意的话）
  - contrib 目录里有一个用 ansible 写的 provisioning 工具
  - 这次重写的目标是尽可能消除云厂商相关的东西
  - salt 的安装方式是：先用脚本做一堆初始化，然后用 salt 建立环境
    - 这意味着生成证书这类事情在 GCE/AWS/Vagrant 上各有各的做法
  - 对 ansible 来说，所有事情都必须在 ansible 内部完成
  - ansible 的背景
    - 它没有客户端
    - provisioner 通过 ssh 进入机器，在机器上运行脚本
    - 你定义希望集群长什么样，运行脚本，它一次性把所有东西装好
    - 如果你在某个配置文件里改了一处，ansible 会重跑所有东西（这不总是你想要的）
    - 使用 jinja2 模板
  - 先用最少的软件创建机器，然后用 ansible 把机器带到可运行状态
    - 安装所有 add-on
  - 消除 provisioner 的 shell 脚本
  - 目前完整装好一个集群大约需要 6 分钟
    - CentOS 加一些软件包
    - 重新部署到集群需要 25 秒
  - 给 Eric 的问题
    - 云厂商特定的配置放在哪？
      - ansible 配置里唯一涉及网络的是 flannel；你可以把它关掉
    - init 和 systemd 怎么办？
      - 应该可以在代码里支持，不会有麻烦（尚未实现）
  - 讨论
    - 为什么不把安装工作推进容器或 Kubernetes 配置里？
      - 要自举一个集群，只需丢一个 kubelet 和一个 manifest 进去
    - 运行一个 kubelet 并配置好网络，应该就是唯一必需的事情。我们可以做一个预配置的机器镜像，只差数据包（证书等）
      - 如果 kubelet 和 docker 还没装，ansible 脚本会装它们
    - 每个操作系统（RedHat、Debian、Ubuntu）可以有不同的镜像。我们可以把这看作构建流程的一部分，而不是安装流程的一部分。
    - 裸金属也需要有方案。
    - 支持总体目标 —— 减少 salt 配置里的特殊配置
    - 除 kubelet 之外的所有东西都应该跑在容器里（最终 kubelet 也应该如此）
      - 跑在容器里并不会降低我们现有的复杂度
      - 但它更清晰地定义了「代码期待什么」这个接口
    - 这些工具（Chef、Puppet、Ansible）把二进制分发和配置混为一谈
      - 容器更清晰地把这两个问题分开了
    - mesos 部署还没有完全自动化，但 mesos 部署是完全不同的：kubelet 被放到一个已有的 mesos 集群之上
      - bash 脚本让 mesos 的开发者能看到每个云厂商在做什么，并复用相关的部分
      - 有过很大的逆向工程曲线，但至少 bash 是可读的，salt 不是
    - OpenStack 用的也是一套不同的部署
    - 我们需要一份有良好文档的步骤清单（例如创建证书），列出拉起一个集群所必需的步骤
      - 这样可以让我们在不同云厂商之间做比较
      - 我们应该尽可能减少步骤数量
      - ansible 启动一个集群有 241 步
- 1.0 代码冻结
  - 我们怎么解除代码冻结？
  - 这是下周的话题，但预告是：我们会慢慢放开，而不是彻底打开闸门
    - 我们想尽快清掉积压，同时保持 HEAD 和 1.0 分支的稳定
    - 积压了将近 300 个 PR，而且冻结期间还开发了各种并行的特性分支
  - 今天切一个 cherry pick 版本（1.0.1），修复了一些问题
  - 下周我们会讨论补丁发布的节奏

下图示意 ansible 装配集群的链路，以及讨论中提出的「只保留 kubelet 在宿主机」这一方向：

![ansible 借助 SSH 把一台最小镜像收敛成可运行的节点：装 kubelet 与 docker、配 flannel、拉起 add-on；共识是这条链路上只有 kubelet 值得留在宿主机。](/images/posts/kubernetes/026-Weekly-Kubernetes-Community-Hangout/01-provision.svg)

> 💡 **译注**：为什么「除 kubelet 外都跑在容器里」这句话重要？因为它把「安装」问题拆成了两半：二进制怎么分发（用镜像解决）和机器怎么收敛（用 kubelet + manifest 解决）。2015 年时这里还有个死结——kubelet 自己是容器运行时和 API server 的客户端，它必须先于一切存在，所以没法用 Pod 自举自己。这个死结直到 kubelet 支持以静态 Pod（`/etc/kubernetes/manifests`）方式运行，并通过 `hostPath` 挂载自己所需的证书之后才解开，也就是后来 kubeadm 采用的 self-hosting / static pod 方案。纪要里「预配置镜像只差数据包（证书等）」这句话，正是这条路线的最早表述。

- [←上一篇](https://kubernetes.io/blog/2015/07/announcing-first-kubernetes-enterprise/)
- [下一篇→](https://kubernetes.io/blog/2015/07/strong-simple-ssl-for-kubernetes/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **装配工具的真正难点是云厂商差异，而不是工具本身**。salt 的问题不在于它是 salt，而在于「生成证书」这类动作被 shell 脚本按厂商分叉了；换 ansible 只是把分叉收进了一个工具。
- **「全量重跑」是声明式收敛的固有代价**。ansible 的幂等性靠重跑保证，改动一处就重算全部；这在 241 步的规模下既是安全网也是时间成本，后来 kubeadm 的 `phase` 子命令正是为了切开这个粒度。
- **「只保留 kubelet 在宿主机」是长期正确的方向，但受自举顺序约束**。谁能先跑起来，谁就必须留在宿主机上；理解这一点才能理解后来 static pod 与 self-hosting 的设计取舍。
- **一份可比较的步骤清单比一个更聪明的脚本更有价值**。会议明确提出要「减少步骤、便于跨云对比」，这是把安装从手艺变成工程的前提。
- **发布节奏要单独治理**。1.0 冻结期间积压 300 个 PR 且并存多条特性分支，说明冻结越久、解冻越难；先切 cherry pick 补丁版本、再谈节奏，是控制风险的正确顺序。
