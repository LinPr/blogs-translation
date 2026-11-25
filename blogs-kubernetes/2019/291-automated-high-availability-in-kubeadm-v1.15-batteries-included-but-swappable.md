# kubeadm v1.15 中的自动化高可用：自带电池，也可替换

> 原文标题：Automated High Availability in kubeadm v1.15: Batteries Included But Swappable
> 原文链接：https://kubernetes.io/blog/2019/06/24/automated-high-availability-in-kubeadm-v1.15-batteries-included-but-swappable/
> 发布日期：2019-06-24
> 原文作者：Lucas Käldström (Weaveworks)、Fabrizio Pandini (independent)

---

## 核心要点

- kubeadm v1.15 把**自动化高可用（HA）集群支持推进到 Beta**，而搭集群用的还是那两条命令：`kubeadm init` 与 `kubeadm join --control-plane`。
- 加控制平面节点只需在 `kubeadm join` 上加一个 `--control-plane` 标志，加上 init 时的 `--upload-certs`，证书不再靠人手工 `scp`。
- 不接外部 etcd 时，每加入一个控制平面节点，kubeadm 会自动往「stacked」etcd 集群里加一个以 static pod 运行的成员。
- 控制平面节点与工作节点可以**任意顺序、任意时间、甚至并行**加入；升级则用 `kubeadm upgrade apply` 起手、`kubeadm upgrade node` 补齐其余节点。
- 证书默认在 `kubeadm upgrade` 时**自动轮换**（`--certificate-renewal=false` 可关闭），另有 `kubeadm alpha certs check-expiration` 查看剩余有效期。
- 配置格式推出 **v1beta2**，v1.13 的 v1beta1 仍可用若干版本，`kubeadm config migrate` 负责自动迁移。

## 导读

搭配一个外部负载均衡器，kubeadm 现在能把「多控制平面节点 + stacked etcd」的高可用集群当作常规流程来搭，省掉过去手工传证书、手工加 etcd 成员的那一整套脚本。这篇文章讲的是 v1.15 里三件事的进展：HA 流程进入 Beta、证书管理自动化、配置文件格式升到 v1beta2；同时明确划出 kubeadm 不碰的边界——基础设施供应、第三方网络、监控日志类插件都不在它的范围内。读完你能判断自己的集群该不该用它来搭高可用，以及升级时证书会被怎么处理。

---

[kubeadm](https://kubernetes.io/docs/setup/independent/create-cluster-kubeadm/) 是一个让 Kubernetes 管理员能快速、轻松引导出「最小可用」集群的工具，这样搭出来的集群完全符合 [Certified Kubernetes](https://github.com/cncf/k8s-conformance/blob/master/terms-conditions/Certified_Kubernetes_Terms.md) 的规范要求。它自 2016 年起由 [SIG Cluster Lifecycle](https://github.com/kubernetes/community/tree/master/sig-cluster-lifecycle) 持续开发，并已在 [2018 年底从 beta 毕业为正式可用（GA）](https://kubernetes.io/blog/2018/12/04/production-ready-kubernetes-cluster-creation-with-kubeadm/)。

在这个重要里程碑之后，kubeadm 团队现在把注意力放在核心功能集的稳定性上，并致力于让已有功能走向成熟。

这篇文章要介绍的就是 kubeadm v1.15 版本带来的改进。

## kubeadm 的边界

kubeadm 专注于以用户友好的方式，完成「把最小可用、安全可靠的集群跑起来」所必需的那些动作。kubeadm 的作用范围被限制在本机文件系统与 Kubernetes API 之内，它的定位是**上层工具的一块可组合积木**。

kubeadm 的接口核心非常简单：新的控制平面节点由你运行 **`kubeadm init`** 创建，工作节点由你运行 **`kubeadm join`** 加入控制平面。此外它还提供一组管理已引导集群的常用工具，比如控制平面升级、token 与证书续期。

为了让 kubeadm 保持精简、专注、与厂商/基础设施无关，以下任务被明确排除在范围之外：

- 基础设施供应（provisioning）
- 第三方网络
- 非关键插件，例如监控、日志与可视化
- 特定云厂商的集成

这些任务由 SIG Cluster Lifecycle 的其他项目承担，比如用 [Cluster API](https://github.com/kubernetes-sigs/cluster-api) 做基础设施的供应与管理。

反过来说，kubeadm 只覆盖每个 Kubernetes 集群都有的那个共同部分：[控制平面](/docs/concepts/overview/components/#control-plane-components)。

## kubeadm v1.15 有什么新东西？

### 高可用进入 Beta

我们很高兴地宣布，在 kubeadm v1.15 中，对高可用集群的自动化支持毕业为 **Beta**。这里要大声感谢所有参与这项工作的贡献者，以及早期采用者们到目前为止给出的宝贵反馈！

那么 kubeadm 里的自动化高可用到底是怎么工作的？

好消息是：创建高可用集群用的也是你熟悉的 `kubeadm init` / `kubeadm join` 流程，唯一的区别是——添加更多控制平面节点时，要给 `kubeadm join` 传 `--control-plane` 标志。

这个功能有 3 分钟的录屏演示：[asciinema](https://asciinema.org/a/252343)。

一句话说清流程：

1. **准备一个负载均衡器。** 你需要一个*外部负载均衡器*；不过提供它不在 kubeadm 的范围内。

   - 社区会为这项任务提供一组参考实现
   - HAproxy、Envoy，或者云厂商提供的同类负载均衡器都能胜任
2. **在第一个控制平面节点上运行 kubeadm init**，只需少量改动：

   - 创建一个 [kubeadm 配置文件](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-init/#config-file)
   - 在配置文件里把 `controlPlaneEndpoint` 字段设置为你的负载均衡器可被访问的地址
   - 带上 `--upload-certs` 标志运行 init：`sudo kubeadm init --config=kubeadm-config.yaml --upload-certs`
3. **在你想扩容控制平面节点集合的任何时候，运行 kubeadm join --control-plane**

   - 控制平面节点与普通节点可以按任意顺序、在任何时间加入
   - 要执行的命令由上面的 `kubeadm init` 给出，形式如下：

   ```
   kubeadm join [LB endpoint] \
      --token ... \
      --discovery-token-ca-cert-hash sha256:... \
      --control-plane --certificate-key ...
   ```

下图是这套拓扑的形状：所有客户端与节点只认识负载均衡器，控制平面节点躲在它后面，每个节点上的 etcd 以 static pod 形式组成一个集群。

{{< figure src="/images/posts/kubernetes/291-automated-high-availability-in-kubeadm-v1.15-batteries-included-but-swappable/01-ha-topology.svg"
    caption="kubeadm 高可用拓扑：`controlPlaneEndpoint` 指向外部负载均衡器，流量再分发到各控制平面节点的 kube-apiserver；不接外部 etcd 时，每节点上的 etcd 成员以 static pod 运行，共同组成 stacked etcd 集群。" >}}

对于想了解细节的人：让这个功能成立的东西不少，其中最值一提的是这几项：

- **自动的证书传输**。kubeadm 实现了自动拷贝证书的能力，把「要让集群工作起来、必须在所有控制平面节点之间共享」的那些 CA 证书与密钥自动分发出去。给 `kubeadm init` 传 `--upload-certs` 即可启用；更多细节见[配置与部署 HA 控制平面](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/)。这是一个显式的 opt-in 功能，你当然也可以按自己偏爱的方式手工分发证书。
- **动态增长的 etcd 集群**。当你不提供外部 etcd 集群时，kubeadm 会自动加入一个新的 etcd 成员，以 static pod 形式运行。所有 etcd 成员被并进一个「stacked」etcd 集群，随着你的高可用控制平面一起生长。
- **并发加入**。与工作节点已有的行为类似，控制平面节点可以在任何时候加入、可以乱序、甚至可以并行。
- **可升级**。kubeadm 的升级流程做了改进，以正确处理 HA 场景：像往常一样用 `kubeadm upgrade apply` 发起升级之后，用户现在可以在其余控制平面节点与工作节点上使用 `kubeadm upgrade node` 来完成整个升级过程。

下图单独展开证书这一环，因为它是「为什么不再需要手工 scp」的关键：

{{< figure src="/images/posts/kubernetes/291-automated-high-availability-in-kubeadm-v1.15-batteries-included-but-swappable/02-cert-flow.svg"
    caption="证书传输流程：`kubeadm init --upload-certs` 把共享的 CA 证书与密钥写进集群内的 `kubeadm-certs` Secret，新控制平面节点执行 `kubeadm join --control-plane` 时凭 `--certificate-key` 取回并落盘。" >}}

最后也值得注意：专门为「确保 kubeadm 的高可用长期稳定」而新建了一整套测试套件。

### 证书管理

在 kubeadm v1.15 中，证书管理变得更简单、更健壮了。

如果你定期做 Kubernetes 版本升级，那么 kubeadm 现在会在 `kubeadm upgrade` 时[自动轮换你的全部证书](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-certs/#automatic-certificate-renewal)，从而替你把这个集群保持在较新、也相对安全的状态。

如果你更愿意手工续期，可以给 `kubeadm upgrade` 系列命令传 `--certificate-renewal=false` 来选择退出自动轮换，然后用 `kubeadm alpha certs renew` 命令做[手工证书续期](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-certs/#manual-certificate-renewal)。

还有更多。

新增了一条 `kubeadm alpha certs check-expiration` 命令，让用户可以[检查证书到期时间](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-certs/#check-certificate-expiration)。输出大致如下：

```
CERTIFICATE                EXPIRES                  RESIDUAL TIME   EXTERNALLY MANAGED
admin.conf                 May 15, 2020 13:03 UTC   364d            false
apiserver                  May 15, 2020 13:00 UTC   364d            false
apiserver-etcd-client      May 15, 2020 13:00 UTC   364d            false
apiserver-kubelet-client   May 15, 2020 13:00 UTC   364d            false
controller-manager.conf    May 15, 2020 13:03 UTC   364d            false
etcd-healthcheck-client    May 15, 2020 13:00 UTC   364d            false
etcd-peer                  May 15, 2020 13:00 UTC   364d            false
etcd-server                May 15, 2020 13:00 UTC   364d            false
front-proxy-client         May 15, 2020 13:00 UTC   364d            false
scheduler.conf             May 15, 2020 13:03 UTC   364d            false
```

可以预期，后续版本中 kubeadm 在证书管理上还会有更多工作，包括引入 ECDSA 密钥、以及更好地支持 CA 密钥轮换。另外，目前挂在 `kubeadm alpha` 下的命令预计很快会升到顶层。

> 💡 **译注**：`check-expiration` 里那一列 `EXTERNALLY MANAGED` 才是这个功能真正的意义所在。kubeadm 此前默认把所有证书「自己管」，如果你用的是 cert-manager 之类的外部签发体系，升级时的自动轮换就可能把外部签发的证书覆盖掉，集群随即出现 `x509` 报错。这一列就是告诉你「这张证书其实不归我管」，从而在自动化与外部 PKI 之间留出边界。同理，`--certificate-renewal=false` 的存在不是为了图省事，而是给那些证书生命周期由别的系统负责的集群留一条退路。

### 改进的配置文件格式

你大概很难找到两个配置完全相同的 Kubernetes 集群，因此需要按环境定制集群的搭建方式。配置组件的一种方式是用命令行标志（flag），但这有几个可扩展性上的限制：

- **难维护。** 当一个组件的标志集膨胀到 30+ 个标志，配置它就变得非常痛苦。
- **升级复杂。** 标志被删除、弃用或变更时，你必须在升级二进制的同时升级参数。
- **只能表达键值。** 有很多类型的配置根本无法用 `--key=value` 语法表达。
- **命令式。** 与 Kubernetes API 对象本身是声明式指定不同，标志参数在设计上就是命令式的。

对 Kubernetes 组件来说这是个关键问题，因为有些组件有 150+ 个标志。在 kubeadm 上，我们在开创 ComponentConfig 这条路：给用户一小批标志，但最重要的是，为进阶场景提供一个**声明式、带版本的配置文件**。我们把它叫做 *ComponentConfig*，具备以下特性：

- **可升级**：你可以升级二进制，同时继续使用现有的旧 schema。自动迁移。
- **可编程**：用 JSON/YAML 表达的配置可以做一致、可编程的操作。
- **可表达**：可以使用并应用进阶的配置模式。
- **声明式**：OpenAPI 信息可以轻松暴露出来，或用于生成文档。

在 kubeadm v1.15 中，我们改进了结构，并发布新的 **v1beta2** 格式。需要重点说明的是，v1.13 发布的现有 **v1beta1** 格式还会在好几个版本中继续可用。这意味着你可以把 kubeadm 升到 v1.15，同时继续使用既有的 v1beta1 配置文件。等你准备好利用 v1beta2 的改进时，可以用 `kubeadm config migrate` 命令做一次自动的 schema 迁移。

今年之内，我们希望能把这个 schema 毕业到正式可用（GA）的 `v1`。如果你对这项工作感兴趣，也欢迎加入 [WG Component Standard](https://github.com/kubernetes/community/tree/master/wg-component-standard)。

## 下一步是什么？

### 2019 年的计划

我们会把精力集中在三件事上：把配置文件格式毕业到 GA（`kubeadm.k8s.io/v1`）、把这套超级简单的高可用流程推进到 stable、以及围绕运行集群所需的证书轮换提供更好的工具。

除了章程里的这三个关键里程碑，我们还想改进以下方面：

- 支持把 Windows 节点加入 kubeadm 集群（带端到端测试）
- 改善上游 CI 信号，主要是 HA 与升级方向
- 统一 Kubernetes 制品的构建与安装方式
- 利用 Kustomize 支持进阶的、分层的、声明式的配置

不过我们不保证这些交付物一定能在今年发布，因为这是社区的共同努力。如果你希望这些事情发生，请加入我们的 SIG 并开始贡献！尤其是 ComponentConfig 相关的 issue 需要更多关注。

### kubeadm 现在有 logo 了！

在本周期里，[Dan Kohn](https://github.com/dankohn) 提出由 CNCF 帮忙为 kubeadm 设计 logo。[Alex Contini](https://github.com/alexcontini) 做了 19（！）个不同的 logo 方案供社区投票。公开投票持续了大约一周，我们收到 386 份回答。获胜方案拿到 17.4% 的选票。换句话说，现在我们有官方 logo 了！

## 参与贡献

如果这一切听起来让人兴奋，**加入我们**！

[SIG Cluster Lifecycle](https://github.com/kubernetes/community/tree/master/sig-cluster-lifecycle) 有很多不同的子项目，kubeadm 只是其中之一。这块拼图还有很多片，我们还有很多事要做。

如果你想开始贡献，这些链接比较顺手：

- 你可以在 YouTube 上观看 SIG Cluster Lifecycle 的[新贡献者入门](https://www.youtube.com/watch?v=Bof9aveB3rA)课程
- 留意我们各个仓库里带 “good first issue”、“help wanted” 和 “sig/cluster-lifecycle” 标签的 issue（例如 [kubernetes/kubeadm](https://github.com/kubernetes/kubeadm)）
- 在 Slack 里加入 [#sig-cluster-lifecycle](https://kubernetes.slack.com/messages/sig-cluster-lifecycle)、[#kubeadm](https://kubernetes.slack.com/messages/kubeadm)、[#cluster-api](https://kubernetes.slack.com/messages/cluster-api)、[#minikube](https://kubernetes.slack.com/messages/minikube)、[#kind](https://kubernetes.slack.com/messages/kind) 等频道
- 加入我们公开的双周 SIG Cluster Lifecycle Zoom 会议，时间为太平洋时间周二上午 9 点
  - 查看[会议记录](https://docs.google.com/document/d/1Gmc7LyCIL_148a9Tft7pdhdee0NBHdOfHS1SAF0duI4/edit)以参加
- 加入我们公开的每周 kubeadm Office Hours Zoom 会议，时间为太平洋时间周三上午 9 点
  - 查看[会议记录](https://docs.google.com/document/d/130_kiXjG7graFNSnIAgtMS1G8zPDwpkshgfRYS0nggo/edit)以参加
- 看看 KubeCon Barcelona 上的 [SIG Cluster Lifecycle 介绍](https://youtu.be/bA2M41J4wvg)与 [kubeadm Deep Dive](https://youtu.be/spXSSIbZTqM) 两场分享

### 致谢

如果没有那些一直在为 SIG Cluster Lifecycle 与 kubeadm 做贡献的优秀的人，这个版本不可能完成。我们想感谢所有 kubeadm 贡献者，以及那些让自己的开发者能投入 Kubernetes 工作的公司！

特别要感谢让这一切成为可能的 [kubeadm 子项目 owners](https://github.com/kubernetes/kubernetes/blob/master/cmd/kubeadm/OWNERS)：

- Tim St. Clair，[@timothysc](https://github.com/timothysc)，SIG Cluster Lifecycle 联合主席，VMware
- Lucas Käldström，[@luxas](https://github.com/luxas)，SIG Cluster Lifecycle 联合主席，Weaveworks
- Fabrizio Pandini，[@fabriziopandini](https://github.com/fabriziopandini)，Independent
- Lubomir I. Ivanov，[@neolit123](https://github.com/neolit123)，VMware
- Rostislav M. Georgiev，[@rosti](https://github.com/rosti)，VMware

## 总结

- **HA 进入 Beta 的含义是「流程已经收敛」**：外部负载均衡器照旧由你提供，其余步骤（init 时上传证书、join 时加 `--control-plane`）都由 kubeadm 处理，不再需要为一台台控制平面节点写脚本。
- **两道显式开关决定谁来管证书**：init 侧的 `--upload-certs` 决定是否走自动分发，升级侧的 `--certificate-renewal=false` 决定是否让 kubeadm 轮换证书。两个都不开，就回到了手工时代，集群仍然能用。
- **etcd 有两种形态，别混用**：默认是随控制平面一起生长的 stacked etcd（成员以 static pod 跑在控制平面节点上）；一旦你提供外部 etcd，kubeadm 就不再自动加成员，那套运维归你。
- **升级顺序是有讲究的**：`kubeadm upgrade apply` 只在第一个控制平面节点上执行，其余控制平面节点与工作节点都用 `kubeadm upgrade node`，HA 场景下尤其不要漏掉控制平面节点。
- **v1beta2 不是强制迁移**：v1beta1 配置文件在 v1.15 上照旧能用，`kubeadm config migrate` 只是把旧文件翻成新 schema，可以等有需要时再迁移。
- **一句话**：kubeadm 的「自带电池」指的是开箱可用的高可用与证书流程，「可替换」指的是负载均衡器、证书分发方式乃至整个配置文件都能换掉。
