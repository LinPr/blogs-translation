# Kubernetes 1.3 的性能与可扩展性进展：2000 节点、60000 Pod

> 原文标题：Updates to Performance and Scalability in Kubernetes 1.3 -- 2,000 node 60,000 pod clusters
> 原文链接：https://kubernetes.io/blog/2016/07/update-on-kubernetes-for-windows-server-containers/
> 发布日期：2016-07-07
> 原文作者：Wojciech Tyczynski（Google）

---

## 核心要点

- Kubernetes 1.3 把官方支持规模从 1.2 的 1000 节点推到 2000 节点、60000 Pod，绝大多数 API 调用的延迟比 1 秒 SLO 还好一个数量级。
- 1.3 最大的可扩展性改动是给 API 加了基于 Protocol Buffer 的序列化格式，控制面组件之间的通信全部改用 protobuf，JSON 只为向后兼容保留。
- etcd 里存的集群状态在这一版还没换成 protobuf，因为升级机制没做完；作者预计 1.4 切换，实验显示这能再降低 30% 的 Pod 启动端到端延迟。
- 2000 节点真集群太贵太慢，所以日常回归靠 Kubemark：真 master + 2000 个「hollow-node」，单个 1 核机器能跑 14 个空壳节点。
- hollow-node 复用真实 Kubelet 代码、只注入 fake Docker client，因此它对 apiserver 的负载与真节点接近；Pod 启动延迟与真集群差异可忽略，API 延迟差值一般小于 2 倍但趋势完全一致。
- 超过 2000 节点的集群不是不能跑，而是性能可能退化、不再满足官方 SLO——「支持」二字是被 SLO 定义死的。

## 导读

这篇文章回答的是「1.3 到底能撑多大，凭什么这么说」。作者先交代度量方法的唯一变化（压测改成多 namespace），再给 2000 节点集群的实测结果，然后把最大的那个改动——protobuf 序列化——讲清楚它为什么只改控制面、为什么 etcd 存储格式要再等一个版本。后半篇是全文更有长期价值的部分：为了让性能回归能天天跑，他们造了 Kubemark，用「真控制面 + 假节点」的仿真集群替代真集群。读完你能理解大集群性能问题的瓶颈为什么总落在序列化与 API 往返上，也能判断什么时候可以直接信任仿真集群的数字、什么时候必须上真集群。

---

随着 [1.3 版本发布](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/)，我们很高兴地宣布 Kubernetes 现在支持 2000 节点集群，而且 Pod 启动的端到端时间还更好了。我们的 API 调用延迟都在 1 秒的 [Service Level Objective（SLO）](https://en.wikipedia.org/wiki/Service_level_objective)之内，且大多数比这个目标还好一个数量级。跑比 2000 节点更大的部署是可能的，但性能可能退化，从而不再满足我们严格的 SLO。

这篇博文讨论 Kubernetes 1.3 的详细性能结果，以及我们从 1.2 到 1.3 做了哪些改动才拿到这些结果。我们还会介绍 Kubemark——一个我们已经集成进持续测试框架的性能测试工具，用来发现性能与可扩展性回归。

**评估方法**

我们在[上一篇博文](https://kubernetes.io/blog/2016/03/1000-nodes-and-beyond-updates-to-Kubernetes-performance-and-scalability-in-12)里描述过测试场景。自 1.2 发布以来最大的变化是：API 响应性测试现在会创建并使用多个 namespace。具体到 2000 节点 / 60000 Pod 的集群测试，我们创建 8 个 namespace。之所以这么改，是因为我们相信这种超大集群的用户很可能用很多 namespace，至少整个集群 8 个是跑不掉的。

**来自 Kubernetes 1.3 的指标**

那么 1.3 的性能如何？下图给出 2000 节点与 1000 节点集群的 Pod 启动端到端延迟。作为对照，我们也给出了 Kubernetes 1.2 在 1000 节点集群上的同一指标。

接下来的几张图是 v1.3 2000 节点集群的 API 响应延迟。

**我们是怎么做到这些改进的？**

1.3 为可扩展性做的最大改动，是给 API 增加一个高效的、基于 [Protocol Buffer](https://developers.google.com/protocol-buffers/) 的序列化格式，作为 JSON 之外的另一种选择。它主要面向 Kubernetes 控制面组件之间的通信，但所有 API server 客户端都可以用。现在所有 Kubernetes 控制面组件之间的通信都走它，而系统出于向后兼容仍然支持 JSON。

我们还没把 etcd 里存储集群状态的格式改成 Protocol Buffers，因为升级机制仍在开发中。但我们已经非常接近完成，预计会在 Kubernetes 1.4 把存储格式切到 Protocol Buffers。我们的实验显示，这应该能再降低 30% 的 Pod 启动端到端延迟。

> 💡 **译注**：为什么换个序列化格式就能快这么多？在大集群里，apiserver 的 CPU 时间大头花在给同一份对象反复编解码上——一次 watch 事件要序列化一遍，几百个 controller 各自反序列化一遍，2000 个 kubelet 又要各自解析一遍。JSON 是文本格式，解析要逐字符扫描、还要分配大量临时字符串；protobuf 是带长度前缀的二进制格式，字段按编号直接读取，省掉了键名与转义。这也是为什么 1.3 只改「控制面之间」就能见效——那正是编解码次数最多的地方。而 etcd 存储格式之所以要等，是因为它一旦变了，回滚和滚动升级就要考虑「新旧版本的 apiserver 如何读同一份数据」，这比换一个 wire format 难得多。

**我们怎么在规模上测试 Kubernetes？**

起 2000 节点的集群又贵又慢。虽然每个版本至少要跑一次真集群、以采集真实世界的性能与可扩展性数据，但我们同样需要一个轻量机制：能快速评估各种性能改进想法，并且能持续运行以及时发现性能回归。为此我们造了一个工具，叫「Kubemark」。

**「Kubemark」是什么？**

Kubemark 是一个性能测试工具，让用户在仿真集群上做实验。我们用它来度量大规模集群的性能。

一个 Kubemark 集群由两部分组成：一个运行着正常 master 组件的真 master 节点，以及一组「空壳」（hollow）节点。前缀「hollow」的意思是，某个组件的实现/实例化中，一部分「活动部件」被 mock 掉了。最好的例子是 hollow-kubelet：它假装自己是一个普通 Kubelet，但不启动任何容器、不挂任何卷。它只是声称自己做了，所以从 master 组件的视角看，它的行为与真 Kubelet 无异。

我们希望 Kubemark 集群尽可能接近真集群，因此用真实的 Kubelet 代码，只注入一个 fake 的 Docker client。同理，hollow-proxy（KubeProxy 的等价物）复用真实 KubeProxy 代码，注入一个 no-op 的 Proxier 接口（以避免真的去改 iptables）。

多亏这些改动：

- 很多 hollow-node 可以跑在同一台机器上，因为它们不修改自己所处的环境；
- 没有真容器在跑、也不需要容器运行时（例如 Docker），我们在一台 1 核机器上能跑到 14 个 hollow-node；
- 而 hollow-node 对 API server 产生的负载与它们的「完整」对应物大致相当，因此能给性能测试提供接近真实的压力（唯一本质差异是我们没有模拟现实中可能出现的错误，例如容器启动失败——未来可以给这个框架加上这类支持）。

**我们怎么搭 Kubemark 集群？**

我们借助 Kubernetes 自身的能力来创建 Kubemark 集群——把 Kubemark 集群跑在 Kubernetes 上。下面详细说明。

要创建一个 N 节点的 Kubemark 集群，我们会：

- 先建一个普通 Kubernetes 集群，用来跑 N 个 hollow-node（例如要建 2000 节点的 Kubemark 集群，就建一个含 22 台 8 核节点的普通 Kubernetes 集群）；
- 建一台专用 VM，在上面启动 Kubemark 集群的所有 master 组件（etcd、apiserver、controllers、scheduler……）；
- 在基础 Kubernetes 集群上调度 N 个「hollow-node」Pod。这些 hollow-node 被配置为与运行在专用 VM 上的 Kubemark API server 通信；
- 最后，把 addon Pod（目前只有 Heapster）调度到基础集群上，并配置它们与 Kubemark API server 通信。

做完这些，你就有了一个可用的 Kubemark 集群，可以在上面跑（性能）测试。我们有在 Google Compute Engine（GCE）上完成所有这些步骤的脚本。更多细节见我们的[指南](https://github.com/kubernetes/kubernetes/blob/release-1.3/docs/devel/kubemark-guide.md#starting-a-kubemark-cluster)。

有一件事值得提：跑 Kubemark 的同时，我们其实也在顺带测试 Kubernetes 的正确性。很明显，如果下面那层基础 Kubernetes 集群本身不正常，你的 Kubemark 集群也不可能正常工作。

下图示意这种「真控制面 + 假节点」的分离结构，注意 hollow-node 是被调度成基础集群里的普通 Pod 的：

{{< figure src="/images/posts/kubernetes/100-update-on-kubernetes-for-windows-server-containers/01-flow.svg" caption="压测客户端打的是 Kubemark 自己的 apiserver，这个 apiserver 与真 etcd、调度器一起跑在专用 VM 上；2000 个 hollow-node 只是基础集群里的 Pod，它们不启动容器，但对 apiserver 的 watch/list 负载与真 kubelet 相当。" >}}

**真集群与 Kubemark 中测得的性能对比**

关键在于，Kubemark 集群的性能与真集群大体相似。就 Pod 启动端到端延迟而言，如下图所示，差异可以忽略不计。

至于 API 响应性，差距更大一些，但一般小于 2 倍。不过趋势完全一致：真集群上的改进/回归，会在 Kubemark 的指标上表现为相似百分比的下降/上升。

**结论**

我们会继续改进 Kubernetes 的性能与可扩展性。这篇博文：

- 展示了 1.3 版本在满足响应性 SLO 的前提下可以扩展到 2000 节点；
- 解释了自 1.2 以来我们为提升可扩展性所做的主要改动；
- 介绍了 Kubemark——我们的仿真框架，它让我们能快速评估代码改动的性能影响，既用于试验性能改进想法，也用于在持续测试基础设施中发现回归。

欢迎加入我们的社区，一起构建 Kubernetes 的未来！如果你对可扩展性特别感兴趣，可以通过以下方式参与：

- 在我们的 [Slack 频道](https://kubernetes.slack.com/messages/sig-scale/)与我们交流；
- 加入可扩展性[特别兴趣小组](https://github.com/kubernetes/community/blob/master/README.md#special-interest-groups-sig)，每周四太平洋时间上午 9 点在这个 [SIG-Scale Hangout](https://plus.google.com/hangouts/_/google.com/k8scale-hangout) 上开会。

想了解更多 Kubernetes 项目的信息，请访问 [kubernetes.io](http://kubernetes.io/) 并在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio)。

## 总结

- 「支持 2000 节点」是一句被 SLO 限定的话：99% 的 API 调用在 1 秒内返回、99% 的 Pod 在 5 秒内启动，两条同时成立才算数；超规模跑得动不等于被支持。
- 1.3 的收益主要来自 protobuf 替换 JSON，针对的是控制面内部的编解码开销；而 etcd 存储格式的切换被单独拆到 1.4，因为滚动升级与回滚的兼容性远比 wire format 难处理。
- Kubemark 的价值在于可重复：真集群每版本只跑一次用来校准，日常回归用仿真集群，代价是它不模拟错误（容器起不来、节点掉线），所以故障相关的结论不能只靠它。
- 读这类性能文要盯住度量定义的变更：1.3 把压测从单 namespace 改成 8 个 namespace，这不是细节，而是让结果更贴近真实超大集群的用法，也让与老数据的对比需要注意前提。
- 容易踩的坑是拿「hollow-node 单机 14 个」去估算容量：那只是因为空壳节点不跑容器，它衡量的是控制面负载能力，不是节点上真实工作负载的密度。
