# 用 OperatorHub.io 自动化集群运维

> 原文标题：Automate Operations on your Cluster with OperatorHub.io
> 原文链接：https://kubernetes.io/blog/2019/02/28/automate-operations-on-your-cluster-with-operatorhub.io/
> 发布日期：2019-02-28

---

## 核心要点

- 2019 年 2 月 28 日，Red Hat 联合 AWS、Google Cloud、Microsoft 上线 **OperatorHub.io**，这是第一个集中收录「运维就绪」Operator 的公共 registry。
- 上架门槛有三条硬指标：能展示集群生命周期能力、以 **CSV（ClusterServiceVersion）** 打包并交由 **OLM** 维护、面向目标用户的文档达标；此外还会扫描已知漏洞。
- Operator 是 2016 年 CoreOS 引入的模式：用一个自定义控制器 watch 自家 CRD，reconcile 循环把 `spec` 里的期望状态落地。
- 开发者侧的收益是「可被发现」：`EtcdCluster` 这类 CR 的示例由作者亲自提供，用户不必读源码就知道怎么声明 `size: 3`、`version: 3.3.12`。
- 上架流程是 fork `community-operators` 仓库、按约定目录结构提 PR；初期人工审核，自动化在路上。
- 首批列表已包含 Prometheus、etcd、Jaeger、Vitess、MongoDB Enterprise、Redis、Couchbase、CrunchyData PostgreSQL、Percona MySQL 等 Operator。

## 导读

这篇是 OperatorHub.io 的发布公告，回答的问题是：为什么 Kubernetes 生态需要一个 Operator 的「应用商店」，以及什么样的 Operator 才有资格进去。文章用 etcd 的例子说明 Operator 如何用一份 CR 声明「我要一个 3 节点、v3.3.12 的集群」，再讲清 CSV + OLM 这套打包与生命周期管理的关系。读完你能判断一个 Operator 的成熟度处在能力谱的哪一段，也知道把自己的 Operator 提交上架需要准备哪些 YAML。

---

开发者与 Kubernetes 管理员一直面对的一个重要挑战是：没有办法快速找到那些**在运维层面已经就绪**的常见服务。通常，某个服务存在对应的 Operator——这个模式 2016 年被提出，之后一直在积累势头——就是该服务在 Kubernetes 上运维就绪的良好信号。然而在此之前，并不存在一个 Operator 的 registry 来简化这类服务的发现。

为了帮助解决这个挑战，今天 Red Hat 联合 AWS、Google Cloud 和 Microsoft 一起发布 OperatorHub.io。OperatorHub.io 让开发者和 Kubernetes 管理员能够找到并安装经过筛选的、由 Operator 支撑的服务，这些服务具备基础文档、由社区或厂商活跃维护、通过了基础测试，并且为在 Kubernetes 上优化生命周期管理做过打包。

OperatorHub.io 里目前的 Operator 只是开始。我们邀请 Kubernetes 社区一起参与，通过开发、打包并在 OperatorHub.io 上发布 Operator，共同建设一个活跃的 Operator 社区。

## OperatorHub.io 提供什么？

OperatorHub.io 的设计同时照顾 Kubernetes 开发者和使用者的需求。对前者，它提供一个公共 registry，开发者可以把 Operator 连同描述、版本、镜像、代码仓库这类相关信息一起发布，并且已经打包好、可直接安装。当新版本发布时，他们也可以更新已发布的 Operator。

对用户，则可以在一个中心位置发现并下载 Operator，那里的内容已经按前面说的标准筛过，也扫描过已知漏洞。此外，开发者可以用他们引入的 `CustomResources` 给出规范化的示例，引导 Operator 的使用者如何与应用交互。

## 什么是 Operator？

Operator 最早由 CoreOS 在 2016 年提出，被 Red Hat 和 Kubernetes 社区用来打包、部署和管理 Kubernetes 原生应用。Kubernetes 原生应用指的是既部署在 Kubernetes 上、又通过 Kubernetes API 和 kubectl 这类通用工具来管理的应用。

Operator 实现为一个自定义控制器，它 watch 特定 Kubernetes 资源的出现、修改或删除。这些资源通常就是 Operator「拥有」的 `CustomResourceDefinitions`。在这些对象的 spec 属性里，用户声明应用或操作的期望状态。Operator 的 reconcile 循环会拾取这些声明，执行所需动作以达到期望状态。例如，「创建一个高可用的 etcd 集群」这个意图，可以通过创建一个 `EtcdCluster` 类型的新资源来表达：

```yaml
apiVersion: "etcd.database.coreos.com/v1beta2"
kind: "EtcdCluster"
metadata:
  name: "my-etcd-cluster"
spec:
  size: 3
  version: "3.3.12"
```

结果是，`EtcdOperator` 会负责创建一个运行 v3.3.12 的 3 节点 etcd 集群。同样地，可以定义一个 `EtcdBackup` 类型的对象，表达「把 etcd 数据库一致地备份到 S3 bucket」这个意图。

## 如何创建并运行一个 Operator？

一条入门路径是 [Operator Framework](https://github.com/operator-framework)，这个开源工具包提供 SDK、生命周期管理、计量与监控能力。它让开发者能构建、测试和打包 Operator。Operator 可以用多种编程与自动化语言实现，包括 Go、Helm 和 Ansible，这三种 SDK 都直接支持。

如果你有兴趣创建自己的 Operator，我们建议从 Operator Framework 的[入门文档](https://github.com/operator-framework/getting-started)看起。

Operator 在[能力谱](https://github.com/operator-framework/operator-sdk/blob/master/doc/images/operator-capability-level.png)上的位置各不相同，从基础功能一直到针对某个应用具备特定运维逻辑、能自动化备份/恢复/调优这类高级场景。除了基础安装，高级 Operator 被设计为更平滑地处理升级、并自动对故障作出反应。目前 OperatorHub.io 上的 Operator 覆盖整个成熟度区间，我们预期它们会随着时间继续成熟。

OperatorHub.io 上的 Operator 不必用 SDK 实现，但都要通过 [Operator Lifecycle Manager](https://github.com/operator-framework/operator-lifecycle-manager)（OLM）打包部署。其格式主要由一份 YAML manifest 构成，称为 [`ClusterServiceVersion`](https://github.com/operator-framework/operator-lifecycle-manager/blob/master/doc/design/building-your-csv.md)，它提供信息说明该 Operator 拥有或依赖哪些 `CustomResourceDefinitions`、需要什么 RBAC 定义、镜像存在哪里等等。这份文件通常还伴随若干额外的 YAML 文件，用来定义 Operator 自己的 CRD。当用户请求安装某个 Operator 时，OLM 会处理这些信息，完成依赖解析与自动化。

> 💡 **译注**：CSV 之所以是安装单位而不是「一个 Deployment + 一堆 CRD」，是因为 OLM 要在**装之前**就回答三个问题：这个 Operator 依赖哪些其他 Operator、它需要哪些 RBAC 权限、它的升级路径长什么样。这些信息只有写成声明式的 manifest 才能被程序解析，所以 CSV 本质上是 Operator 交给集群的「安装契约」——没有它，registry 就只能存一堆 YAML，谈不上自动解析依赖和托管升级。

## 在 OperatorHub.io 上架意味着什么？

要想上架，Operator 必须成功展示集群生命周期能力、打包为可由 OLM 维护的 CSV，并且面向其目标用户具备合格的文档。

目前已在 OperatorHub.io 上架的 Operator 例子包括：Amazon Web Services Operator、Couchbase Autonomous Operator、CrunchyData 的 PostgreSQL、etcd Operator、Jaeger Operator for Kubernetes、Kubernetes Federation Operator、MongoDB Enterprise Operator、Percona MySQL Operator、PlanetScale 的 Vitess Operator、Prometheus Operator 和 Redis Operator。

## 想把自己的 Operator 加到 OperatorHub.io？按这些步骤来

如果你已经有 Operator，请用 [community-operators](https://github.com/operator-framework/community-operators/) 仓库的 fork，按[贡献指南](https://www.operatorhub.io/contribute)操作。每份贡献都包含 CSV、该 Operator 需要的全部 `CustomResourceDefinitions`、访问控制规则、安装运行所需的容器镜像引用，以及特性描述、支持的 Kubernetes 版本这类其他信息。包含多个版本 Operator 的完整示例可以参考 [EtcdOperator](https://github.com/operator-framework/community-operators/tree/master/community-operators/etcd)。

在你自己的集群上测试过 Operator 之后，按[这个目录结构](https://github.com/operator-framework/community-operators#adding-your-operator)整理好所有 YAML 文件，向[社区仓库](https://github.com/operator-framework/community-operators)提交 PR。Operator 的后续版本也可以用同样方式发布。初期会人工 review，自动化正在路上。被 maintainer 合并之后，它就会连同文档和便捷的安装方式一起出现在 OperatorHub.io 上。

## 想了解更多？

- 参加即将举办的 Kubernetes Operator Framework 动手工作坊：3 月 7 日在 Pasadena 的 [ScaleX](https://www.socallinuxexpo.org/scale/17x/presentations/workshop-kubernetes-operator-framework)，以及 3 月 11 日在 Santa Clara 的 [OpenShift Commons Gathering on Operating at Scale](https://commons.openshift.org/gatherings/Santa_Clara_2019.html)
- 收听 Daniel Messer 和 Diane Mueller 的 [OpenShift Commons Briefing「The State of Operators」](https://www.youtube.com/watch?v=GgEKEYH9MMM&feature=youtu.be)
- 加入社区在线讨论：[Kubernetes-Operator Slack Channel](https://kubernetes.slack.com/messages/CAW0GV7A5) 与 [Operator Framework Google Group](https://groups.google.com/forum/#!forum/operator-framework)
- 最后，读一读如何把你的 Operator 加到 OperatorHub.io：<https://operatorhub.io/contribute>

---

## 总结

- **Operator 解决的是「day 2」问题。** 装一个数据库容易，难的是升级、备份、故障恢复；Operator 把这些运维知识编码进 reconcile 循环，这也是 OperatorHub.io 强调「运维就绪」而非「能装上」的原因。
- **能力谱决定预期。** 同一批上架 Operator 里，有的只做安装，有的能做备份恢复与自动反应，选型时应按能力谱判断，而不是按是否在列表里判断。
- **CSV + OLM 是上架的实际门槛。** Operator 不必用 Operator Framework SDK 写，但必须产出 CSV 并交给 OLM 维护；这一步是把「一个项目」变成「可被自动安装的东西」的分界线。
- **适用边界：** 公告写于 2019 年，文中 AKS/OLM 生态还在早期，列表中各项目的成熟度差异很大；OperatorHub.io 随后成为社区与厂商 Operator 目录的事实入口，但具体条目需要按当下状态重新核实。
- **容易踩的坑：** 把 Operator 当成「带 CRD 的 Helm chart」。区别在于有没有持续 reconcile——只做一次性渲染部署的，升级与漂移修复仍然要人来兜。
