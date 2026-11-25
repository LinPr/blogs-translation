# 如何在 AWS 上部署安全、可审计、可复现的 Kubernetes 集群

> 原文标题：How to deploy secure, auditable, and reproducible Kubernetes clusters on AWS
> 原文链接：https://kubernetes.io/blog/2016/04/kubernetes-on-aws_15/
> 发布日期：2016-04-15
> 原文作者：Colin Hom（CoreOS）

---

## 核心要点

- kube-aws 把整份集群定义收敛成一组可版本化的声明式模板，全部预置工作只依赖 [AWS CloudFormation](https://aws.amazon.com/cloudformation/) 与 cloud-init，不需要在用户侧再引入配置管理工具。
- 安全性的关键是 TLS 资产先经 [AWS KMS](https://aws.amazon.com/kms/) 加密再嵌入 CloudFormation JSON；把 KMS 密钥的 IAM 策略单独管理，就能把「操作 CloudFormation stack 的权限」与「读取 TLS 私钥的权限」解耦。
- 因为 KMS 负责加密，未加密的 stack JSON 本身可以放心提交进版本控制，这是「可审计」得以成立的前提。
- `--export` 会把参数化的集群定义打包成一个 JSON 文件；该文件即一份完整的 CloudFormation stack，可直接交给既有部署工具或 CloudFormation API 重放。
- 该版本对应 Kubernetes 1.2.x；kube-aws 还支持 Route53 记录托管、部署到既有 VPC，以及 `kube-aws validate` 对 cloud-init / CloudFormation 定义做静态校验。
- 项目当时仍是 pre-1.0，故障容忍（Chaos Monkey 级别）与零停机升级是尚未完成的明确缺口。

## 导读

这是 CoreOS 在 2016 年 4 月发布的 kube-aws 介绍，回答的是「怎样把一套 Kubernetes 集群当作可版本化、可重放的产物来交付，而不是一次性手工搭出来的机器」。结论是：把集群定义做成模板，把加密交给 KMS，把创建执行交给 CloudFormation 与 cloud-init，于是「安全、可审计、可复现」这三个目标同时由同一套机制满足。读完你能看清这套三段式（模板 → 加密资产 → 声明式 stack）的分工边界，也能判断它在当时补的是哪块空缺：不是编排能力，而是「集群本身的可重复交付」。文末列出的 Chaos Monkey 与零停机升级两项未完成工作，也标出了这套方案当时的能力上限。

---

在 CoreOS，我们一心想着如何大规模地在生产环境里跑 Kubernetes。今天我们很高兴分享一个工具，它让在 Amazon Web Services（AWS）上部署 Kubernetes 变得轻而易举。kube-aws 是一个把可审计、可复现的 Kubernetes 集群部署到 AWS 的工具，目前 CoreOS 自己就用它来拉起生产集群。

今天你可能是用更手工的方式把 Kubernetes 各个组件拼起来的。有了这个工具，Kubernetes 被打包成一条更顺滑的交付路径，以节省时间、减少组件间相互依赖，并快速产出生产可用的部署。

它采用一套简单的模板系统，把集群配置生成为一组声明式配置模板，这组模板可以被版本控制、被审计、被重新部署。由于整个预置过程完全由 [AWS CloudFormation](https://aws.amazon.com/cloudformation/) 和 cloud-init 完成，你这边不需要任何额外的配置管理工具。开箱即用！

想跳过介绍直接看项目，请看 [kube-aws 的最新 release](https://github.com/coreos/coreos-kubernetes/releases)，它支持 Kubernetes 1.2.x。想把集群跑起来，请看[文档](https://coreos.com/kubernetes/docs/latest/kubernetes-on-aws.html)。

**为什么是 kube-aws？安全、可审计、可复现**

kube-aws 的设计围绕三个核心目标。

**安全（Secure）**：TLS 资产在嵌入 CloudFormation JSON 之前，会先通过 [AWS Key Management Service（KMS）](https://aws.amazon.com/kms/)加密。由于 KMS 密钥的 [IAM 策略](http://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies.html)是独立管理的，运维人员可以把「对 CloudFormation stack 的操作权限」与「对 TLS 密钥的访问权限」拆开。

> 💡 **译注**：这里的分权设计才是重点。云上的常见问题是「谁能改基础设施」和「谁能拿私钥」被绑在了同一个 IAM 身份上——于是任何能重建集群的人顺手就能把证书导走。把 KMS key 的 `kms:Decrypt` 单独授给一个角色，CloudFormation 通过服务角色去解密，运维只拿到 stack 的更新权限，就切断了这条隐式通道。反过来说，如果 KMS key policy 里也对同一批人放开，这个隔离就白做了。

**可审计（Auditable）**：kube-aws 围绕「集群资产（cluster assets）」这个概念构建。这些配置与凭据资产合起来构成了对集群的完整描述。由于 TLS 资产是用 KMS 加密的，你完全可以放心地把未加密的 stack JSON 也提交进版本控制。

**可复现（Reproducible）**：`--export` 选项会把参数化的集群定义打包进一个 JSON 文件，该文件定义了一个 CloudFormation stack。这个文件可以被版本控制，也可以在需要时通过既有部署工具直接提交给 CloudFormation API。

下图是这三块的分工：模板与参数在本地渲染成一份 stack JSON，加密后的 TLS 资产跟着一起进去，最终由 CloudFormation 在 AWS 上落地资源。

{{< figure src="/images/posts/kubernetes/075-kubernetes-on-aws_15/01-flow.svg" caption="kube-aws 本身不直接调 AWS API：它只负责把模板加参数渲染成一份自包含的 CloudFormation stack JSON（TLS 资产以 KMS 密文形式内嵌），创建与更新动作全部交给 CloudFormation 执行——这正是「可审计、可重放」的来源。" >}}

**如何开始使用 kube-aws**

在这个基础之上，kube-aws 还实现了一些让 AWS 上的 Kubernetes 部署更易管理、更灵活的特性。下面举几个例子。

**Route53 集成**：kube-aws 可以把集群 DNS 记录的管理并入预置流程。

cluster.yaml

```
externalDNSName: my-cluster.kubernetes.coreos.com

createRecordSet: true

hostedZone: kubernetes.coreos.com

recordSetTTL: 300
```

**支持既有 VPC**：把集群部署到已有的 VPC 中。

cluster.yaml

```
vpcId: vpc-xxxxx

routeTableId: rtb-xxxxx
```

**校验（Validation）**：kube-aws 支持校验 cloud-init 与 CloudFormation 定义，也包括集群 stack 将要集成的任何外部资源。例如下面这份 cloud-config 里有一个拼错的参数：

userdata/cloud-config-worker

```
#cloud-config

coreos:

  flannel:  
    interrface: $private\_ipv4  
    etcd\_endpoints: {{ .ETCDEndpoints }}
```

$ kube-aws validate

> Validating UserData...  
Error: cloud-config validation errors:  
UserDataWorker: line 4: warning: unrecognized key "interrface"

要开始使用，请看 [kube-aws 文档](https://coreos.com/kubernetes/docs/latest/kubernetes-on-aws.html)。

**后续工作**

一如既往，kube-aws 的目标是让部署达到生产可用。虽然我们今天已经在 AWS 的生产环境里使用 kube-aws，但这个项目还处于 pre-1.0 阶段，还有若干方面需要演进。

**故障容忍（Fault tolerance）**：在 CoreOS 我们相信，AWS 上的 Kubernetes 是一个做容错与自愈部署的有力平台。在接下来的几周里，kube-aws 要迎接一个新挑战：扛住 [Chaos Monkey](https://github.com/Netflix/SimianArmy/wiki/Chaos-Monkey)——连控制面在内一起扛。

**零停机更新（Zero-downtime updates）**：只要采用正确的实例替换策略，更新 CoreOS 节点与 Kubernetes 组件就可以做到无停机、且组件之间不产生相互依赖。

有一个 [github issue](https://github.com/coreos/coreos-kubernetes/issues/340) 在跟踪这项工作的进展。我们期待你通过提 issue 或直接贡献代码的方式参与这个项目。

*想了解更多 Kubernetes 相关内容并结识社区，欢迎参加 [CoreOS Fest Berlin](https://coreos.com/fest/)——2016 年 5 月 9–10 日*

## 总结

- 这套方案的可复现性来自「整份集群 = 一个 JSON」：`--export` 的产物既是审计对象，也是重放输入，环境之间的差异只能通过参数体现，不能再靠人手改机器。
- 安全边界划在 KMS 上，而不是划在文件权限上。真正需要守住的是 KMS key policy 与 IAM 的分权关系；key policy 一旦放宽，密文内嵌进 JSON 也不再安全。
- 不引入外部配置管理工具是刻意的取舍：好处是依赖少、链路短，代价是 cloud-init 能表达的逻辑有限，节点上的后续变更要么重建实例，要么另外补工具。
- 拼错的 `interrface` 被 `kube-aws validate` 拦下，说明这类静态校验的价值在「提交前」——cloud-init 的失败往往发生在实例已经起来之后，届时排查成本高得多。
- 两项未完成工作（Chaos Monkey 级的故障容忍、零停机升级）决定了它的适用边界：当时适合新建生产集群，但不适合作为对可用性有严格承诺的集群的升级路径。
