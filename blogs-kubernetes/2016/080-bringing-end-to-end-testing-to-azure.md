# 把 Kubernetes 端到端测试带到 Azure（上）

> 原文标题：Bringing End-to-End Kubernetes Testing to Azure (Part 1)
> 原文链接：https://kubernetes.io/blog/2016/06/bringing-end-to-end-testing-to-azure/
> 发布日期：2016-06-06
> 原文作者：Travis Newhouse（AppFormix）

---

## 核心要点

- AppFormix 交付了一个在 Azure 上跑 e2e 测试的每日夜间 CI job；跑了几周就发现并修掉了 Kubernetes 里的两个问题。
- 前提是先把「能用 `cluster/kube-up.sh` 自动建集群」的部署脚本补回来——这条脚本路径在 2015-10-16 被删掉（commit 8e8437d），因为它自 1.0 之前就失效了。
- 集群用 Ubuntu VM + SaltStack 部署，网络用 OpenVPN 在 master 与各 minion 之间建隧道，每个 minion 预留一个 /24 子网给它的 Pod。
- 所有容器走 Linux 网桥 `cbr0` 出网，宿主机上要手工补路由表项让 `cbr0` 与 `tun0` 配对，这样跨宿主的 Pod 才能互通。
- 认证方面：master 生成自签证书与密钥给 kube-apiserver 用，minion 跳过该校验证书；服务之间用集群脚本生成的用户名/密码，写进各节点的 kubeconfig。
- 遗留缺口有两个：`pkg/cloudprovider/` 的 Azure 实现（load balancer、instance 信息）还没写完，所以只有一部分 e2e 场景通过；脚本仍在用已废弃的 Azure Service Management API，应迁到 Azure Resource Manager API。

## 导读

这篇是「Kubernetes 在 Azure 上怎么做持续验证」的上篇，回答的是：为什么社区版 Azure 支持一直停在「文档 + 手工脚本」，以及把它接进 `kube-up.sh` 框架要补哪些东西。结论是部署脚本本身不难，难的是网络与认证的胶水——OpenVPN 隧道加 `cbr0` 路由、自签证书加用户名密码。读完你能看清一条 e2e CI 链路的前置条件清单：能一键建集群、能反复建、能跑最新 master 的代码，也就能理解为什么「development distro」和「versioned distro」是两种完全不同的维护承诺。

---

在 [AppFormix](http://www.appformix.com/)，持续集成测试是我们文化的一部分。我们看到了定期运行端到端测试的诸多好处，包括把回归降到最少、确保软件作为一个整体协同工作。为了给客户提供高质量体验，我们要求不仅能对自己的应用跑端到端测试，还要能对整个编排栈跑。我们的客户正在把 Kubernetes 作为首选的容器编排技术，并且他们在「容器在哪里执行」这件事上要求有选择权，从私有基础设施到公有云厂商，包括 Azure。经过几周的工作，我们很高兴地宣布，我们贡献了一个在 Azure 平台上执行 e2e 测试的每夜持续集成 job。仅仅每夜跑了几周，我们就已经在 Kubernetes 中发现并修复了两个问题。我们希望这个 e2e job 的贡献能帮助社区在 Kubernetes 演进过程中维持对 Azure 平台的支持。

本文描述我们为 Azure 平台实现部署脚本的历程。这些部署脚本是我们贡献的 e2e 测试 job 的前置条件，因为它们让 e2e job 能够测试 Kubernetes master 分支上的最新提交。在后续的一篇文章中，我们会介绍这些有助于维持 Azure 平台支持的 e2e 测试细节，以及如何把联邦式（federated）e2e 测试结果贡献给 Kubernetes 项目。

**背景**

Kubernetes 被设计为可在任意 IaaS 上运行，[方案指南](https://kubernetes.io/docs/getting-started-guides/#table-of-solutions)也覆盖了许多平台，包括 [Google Compute Engine](https://kubernetes.io/docs/getting-started-guides/gce/)、[AWS](https://kubernetes.io/docs/getting-started-guides/aws/)、[Azure](https://kubernetes.io/docs/getting-started-guides/coreos/azure/) 和 [Rackspace](https://kubernetes.io/docs/getting-started-guides/rackspace/)。但 Kubernetes 项目把这些称为「versioned distro」，因为它们只针对某个特定的 Kubernetes 二进制发行版做过测试。另一方面，「development distro」被自动化 e2e 测试每天用来验证最新的 Kubernetes 源码，并作为代码提交的门禁检查。

当我们第一次调研 Azure 上已有的 Kubernetes 支持时，我们找到了用 CoreOS 和 Weave 在 Azure 上运行 Kubernetes 的文档。文档里包含[部署脚本](https://kubernetes.io/docs/getting-started-guides/coreos/azure/)，但这些脚本不符合「development distro」所要求的 `cluster/kube-up.sh` 自动建集群框架。更进一步，也不存在一个持续集成 job 用这些脚本来跑端到端测试场景（即 Kubernetes 仓库 `test/e2e` 里的那些）验证 Kubernetes。

在对项目历史做了一些额外调查之后（旁注：`git log --all --grep='azure' --oneline` 相当有用），我们发现此前存在过一组与 `cluster/kube-up.sh` 框架集成的脚本。这些脚本在 2015 年 10 月 16 日被丢弃（[commit 8e8437d](https://github.com/kubernetes/kubernetes/pull/15790)），因为它们在 Kubernetes 1.0 之前就已经不工作了。我们以这些提交为起点，着手把脚本更新到可用状态，并创建一个受支持的持续集成 job 来帮助长期维护。

**集群部署脚本**

为了在 Azure 上用 Ubuntu VM 搭起 Kubernetes 集群，我们沿着此前被放弃的提交打下的基础走，尽量复用已有代码。方案用 SaltStack 做部署，用 OpenVPN 做 master 与 minion 之间的网络。SaltStack 也被其他若干方案用于配置管理，例如 AWS、GCE、Vagrant 和 Vsphere。把这个被丢弃的提交复活只是起点，但我们很快意识到有几个关键环节需要处理：

- 用 SaltStack 在节点上安装 Docker 与 Kubernetes
- 配置服务间的认证
- 配置网络

集群搭建脚本确保 Docker 被安装，把 Kubernetes 的 Docker 镜像拷到 master 和 minion 节点上并加载。在 master 节点上，SaltStack 启动 kubelet，kubelet 再去启动以下以容器形式运行的 Kubernetes 服务：kube-api-server、kube-scheduler 和 kube-controller-manager。在每个 minion 节点上，SaltStack 启动 kubelet，由它启动 kube-proxy。

Kubernetes 的各服务之间通信时必须认证。例如 minion 要向 master 上的 kube-api 服务注册。在 master 节点上，脚本生成自签证书与密钥，供 kube-api 用于 TLS。minion 被配置为跳过对 kube-api（自签）TLS 证书的校验。我们把服务配置为使用用户名和密码凭据，用户名与密码由集群搭建脚本生成，并保存在各节点的 kubeconfig 文件中。

> 💡 **译注**：这里「minion 跳过证书校验」并不是疏忽，而是当时自建集群的常见妥协：自签证书的 CN/SAN 往往不包含 minion 侧访问用的地址，而分发一份可信 CA 又需要额外的配置通道。代价是 minion 到 apiserver 这一段失去了对服务端身份的验证，只靠用户名/密码做客户端认证；这也是后来 `kubeadm`、TLS bootstrap 与 service account token 一整套机制要解决的问题。

最后，我们实现了网络配置。为了让脚本保持参数化、尽量减少对目标环境的假设，脚本会创建一个新的 Linux 网桥设备（`cbr0`），并确保所有容器都通过该接口访问网络。为了配置网络，我们用 OpenVPN 在 master 与 minion 节点之间建立隧道。对每个 minion，我们预留一个 `/24` 子网给它的 Pod 使用。Azure 给每个节点分配了各自的 IP 地址。我们还为这个网桥补上了必要的路由表项，让它使用 OpenVPN 接口。这是保证不同宿主机上的 Pod 能互相通信的必要条件。master 与 minion 上的路由如下：

下图示意这套脚本铺出来的网络分层：

![从 SaltStack 拉起的控制面，到 OpenVPN 隧道，再到 minion 上 cbr0 → tun0 的 Pod 出口，三层叠起来才构成一个可用的 development distro。](/images/posts/kubernetes/080-bringing-end-to-end-testing-to-azure/01-layers.svg)

###### master

```
Destination     Gateway         Genmask         Flags Metric Ref    Use Iface

10.8.0.0        10.8.0.2        255.255.255.0   UG    0      0        0 tun0

10.8.0.2        0.0.0.0         255.255.255.255 UH    0      0        0 tun0

10.244.1.0      10.8.0.2        255.255.255.0   UG    0      0        0 tun0

10.244.2.0      10.8.0.2        255.255.255.0   UG    0      0        0 tun0

172.18.0.0      0.0.0.0         255.255.0.0     U     0      0        0 cbr0
```

###### minion-1

```
10.8.0.0        10.8.0.5        255.255.255.0   UG    0      0        0 tun0

10.8.0.5        0.0.0.0         255.255.255.255 UH    0      0        0 tun0

10.244.1.0      0.0.0.0         255.255.255.0   U     0      0        0 cbr0

10.244.2.0      10.8.0.5        255.255.255.0   UG    0      0        0 tun0
```

###### minion-2

```
10.8.0.0        10.8.0.9        255.255.255.0   UG    0      0        0 tun0

10.8.0.9        0.0.0.0         255.255.255.255 UH    0      0        0 tun0

10.244.1.0      10.8.0.9        255.255.255.0   UG    0      0        0 tun0

10.244.2.0      0.0.0.0         255.255.255.0   U     0      0        0 cbr0
```

[图 1 - OpenVPN 网络配置](https://3.bp.blogspot.com/-U2KYWNzJpFI/V3QMYbKRX8I/AAAAAAAAAks/SqEvCDJHJ8QtbB9hJVM8WAkFuAUlrFl8ACLcB/s1600/Kubernetes%2BBlog%2BPost%2B-%2BKubernetes%2Bon%2BAzure%2B%2528Part%2B1%2529.png)

**后续工作**

部署脚本实现之后，一部分 e2e 测试用例已经在 Azure 平台上通过。每夜结果发布在 [Kubernetes 测试历史仪表盘](http://storage.googleapis.com/kubernetes-test-history/static/index.html)。Weixu Zhuang 在 Kubernetes GitHub 上提交了一个[pull request](https://github.com/kubernetes/kubernetes/pull/21207)，我们正在与 Kubernetes 社区积极合作，把每夜 e2e 测试 job 所需的 Azure 集群部署脚本合并进去。这些部署脚本为 Kubernetes 在 Azure 上提供了一个最小可用环境。要继续推进这项工作还有若干后续步骤，我们希望社区参与进来一起完成。

- 只有一部分 e2e 场景能通过，因为一些云厂商接口还没有 Azure 的实现，例如 load balancer 和 instance 信息。为此我们寻求社区输入与帮助，来定义 cloudprovider 接口（`pkg/cloudprovider/`）的 Azure 实现。这些接口将支撑起「Kubernetes Pod 对外暴露」和集群 DNS 之类的特性。
- Azure 提供了与服务交互的新 API。已提交的脚本目前使用 Azure Service Management API，[而它已被废弃](https://azure.microsoft.com/en-us/documentation/articles/azure-classic-rm/)。部署脚本应当改用 Azure Resource Manager API。

AppFormix 团队很高兴能为 Kubernetes 社区贡献 Azure 支持。我们期待收到反馈，一起把 Azure 上的 Kubernetes 做得更好。

*编者注：想为 Kubernetes 做贡献，从[这里](https://github.com/kubernetes/kubernetes/issues?q=is%3Aopen+is%3Aissue+label%3Ahelp-wanted)参与。你有自己的 Kubernetes 故事想讲，[告诉我们](https://docs.google.com/a/google.com/forms/d/1cHiRdmBCEmUH9ekHY2G-KDySk5YXRzALHcMNgzwXtPM/viewform)！*

第二部分见[这里](https://kubernetes.io/blog/2016/07/bringing-end-to-end-kubernetes-testing-to-azure-2)。

## 总结

- 「能在 Azure 上跑 Kubernetes」和「能被 e2e 持续验证」是两件事：前者只要文档和手工脚本，后者要求集群能被 `kube-up.sh` 反复自动重建，并且用的是 master 分支的最新代码。
- 让跨宿主 Pod 互通的最小方案就是「overlay 隧道 + 每节点一个 Pod 子网 + 一条指向隧道的路由」，本文的 OpenVPN + `cbr0` 是这个方案的朴素形态；它的运维成本随节点数线性上升，这正是后来各种 CNI 插件要接手的地方。
- 认证是这类脚本最容易埋雷的部分：自签证书 + 跳过校验 + 用户名密码，能跑起来但在安全上是半成品，升级到正式集群时应替换为 CA 分发与证书轮换。
- 判断「通过率」时要看 cloudprovider 接口的完成度：load balancer 与 instance 元数据没实现，依赖它们的 e2e 场景就不可能通过，这不是脚本质量的问题。
- 用已废弃的 API（Azure Service Management）能换来短期可用，但会在下一次平台升级时变成阻断项，脚本类贡献要预留 API 迁移的预算。
