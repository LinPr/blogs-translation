# 逐步指南：安全地升级你的 EKS 集群

> 原文标题：A step-by-step guide to securely upgrading your EKS clusters
> 原文链接：https://www.cncf.io/blog/2024/05/13/a-step-by-step-guide-to-securely-upgrading-your-eks-clusters/
> 发布日期：2024-05-13

---

## 核心要点

- Kubernetes 遵循 **N-2 支持策略**：只为最近三个 minor 版本提供安全修复与 bug 补丁，minor 版本大约**每年发布三次**。
- 在 EKS 上，minor 版本发布后有 **14 个月标准支持**，随后进入 **12 个月扩展支持**（按集群小时额外计费）；扩展支持结束后集群会被**自动升级**到最旧的受支持扩展版本。
- 升级必须**一次只跨一个 minor 版本**，控制面与数据面之间 EKS 托管节点组只允许**一个 minor 的 skew**。
- 推荐的环境顺序是 **Dev → Staging（soak 1–2 周）→ Production**，并且有人建议等到 **patch .2** 再开始装新 minor 版本。
- 升级前必须先盘点所有直接与 Kubernetes API 交互的 add-on：CNI、CSI、Ingress Controller、Cluster Autoscaler、持续交付系统、监控与日志 agent，以及 Karpenter、Service Mesh。
- 控制面升级由 AWS 执行六步流程（预检、备份快照、起新控制面、兼容性测试、切换 endpoint、关停旧控制面），**数据面由你自己负责**。

## 导读

这是一份面向平台团队的实操指南，回答的是「EKS 该多久升一次、按什么顺序升、升之前要检查什么」。它先把时间压力摆清楚：标准支持 14 个月、扩展支持 12 个月，逾期不升就会被自动升级——那是最糟糕的一种升级方式，因为你失去了对时机和节奏的控制。然后给出可执行的部分：环境推进顺序、AWS 与客户的责任边界、控制面升级的六个阶段、八步升级清单、四类必须提前处理的 add-on，以及 Pluto / Nova / kubepug / eksup / GoNoGo / Velero 这几个能减轻工作量的开源工具。最后附了 1.24 到 1.30 的破坏性变更速查，可以直接当升级前的 checklist 用。

---

作为一个敏捷的开源项目，Kubernetes 一直在演进，云计算的整体格局也是如此。对很多组织来说，紧跟最新版本并不现实，而且不追最新版本也有充分理由——发布后的头几周尤其如此。但落后太多同样不是好主意：你不仅会错过重要的安全、兼容性和性能更新，旧版本的支持也会终止。举例来说，如果你在用 [Amazon Elastic Kubernetes Service](https://aws.amazon.com/eks/)（EKS），1.24 的标准支持已于 2024 年 1 月 31 日结束，1.25 于 2024 年 5 月 1 日结束，接着是 1.26 的 6 月 11 日和 1.27 的 7 月 24 日。

## 如何升级 EKS 集群

EKS 是 Amazon 提供的托管 Kubernetes 服务，很多组织用它来部署、管理和扩展容器化应用。本指南会带你走一遍升级 EKS 集群所需的步骤，包括何时升级、如何升级，以及能让升级更安全更省力的工具。

## 多久升级一次 Kubernetes

Kubernetes 社区遵循 N-2 支持策略，即为最近三个 minor 版本提供安全修复与 bug 补丁。社区大约每年发布三个新的 minor 版本；对 Amazon EKS 而言，minor 版本在发布后的前 14 个月处于标准支持期，之后进入为期 12 个月的扩展支持期（按集群小时额外收费）。扩展支持期一结束，你的 EKS 集群就会被自动升级到当前仍受支持的最旧的扩展版本。这种情况远非理想：你对升级过程几乎没有选择权，而且不久之后还是得升到[更新的版本](https://kubernetes.io/releases/)。

下面是接下来几个 Kubernetes 版本的日程：

*来源：[Amazon EKS Kubernetes versions](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html)*

对大多数组织来说，要预期定期评估新的 Kubernetes 版本。很多团队在不同环境里管理着多个版本。例如，你可能先在开发环境里把新版本跑上一两周，然后在测试环境和 staging 环境重复这个过程。在把新版本推到生产之前，确保你已经积累至少一周的数据，这样才能知道上线时不会踩到意外的坑。

每个 Kubernetes 版本都包含控制面与数据面；请确保控制面和数据面运行的是同一个 Kubernetes minor 版本。Kubernetes 允许版本之间存在一定的 [skew](https://kubernetes.io/releases/version-skew-policy/#supported-versions)，但支持范围因组件和集群开发工具而异。

- **控制面**：在 EKS 集群中，控制面由 AWS 管理。你可以通过 AWS API 发起控制面版本升级。
- **数据面**：在这里，数据面版本指的是节点上运行的 kubelet 版本。即使在同一个集群里，不同节点也可能运行不同版本。可以用 `kubectl get nodes` 命令查看所有节点的版本。

> 💡 **译注**：为什么强调「一次只跨一个 minor」？因为 Kubernetes 的弃用策略是「先标记弃用、再跨若干版本移除」，而很多移除动作和 API 版本转换只保证相邻版本之间的转换路径可用。跨版本升级时，中间那些被移除的 API 你从未在某个版本上「路过」，升级工具也就无从提示你哪些对象需要改写——这类问题往往在控制面切换之后才以工作负载无法创建的形式暴露出来。

## 分阶段推进 EKS 升级

就升级本身而言，这是正确的升级顺序。不过我们建议：在日常运行中，你的 dev / stage / test 集群应尽可能与生产保持一致。

### 先更新开发集群

你应当先升级开发环境。这样能保证你跟上了最新的 K8s 更新。如果最新版本有严重问题，你可以快速定位，并在把最新 EKS 版本推到 staging 之前找到解法。

### 再推到 Staging

下一个要升级的环境通常是 staging。开发环境里没修掉的遗留问题，应当在这里被捕获。这是上生产前的最后一步，所以最好在这里留出「浸泡时间」（soak time）——我们留一到两周。

### 为上生产做准备

目标是让生产版本尽可能与 staging 对齐。这样开发者的日子会好过一些，因为他们不必为太多版本维护代码。约定的浸泡时间过后，升级生产环境的风险应该已经很小，那就尽快升。不要因为担心推上生产，就掉进「升级循环半途而废」的陷阱。

#### *关于 minor 版本升级的说明*

有些实践者建议，在 patch `.2` 出来之前不要安装新的 minor 版本。换句话说，他们可能建议等到 1.30.2 可用之后，再装 1.30.0 这样的大版本。从那之后你才能开始升级流程，从 dev 到 staging 再到 production。这个建议源于多年的经验——到 `.2` 版本时，大规模测试已经完成，主要问题也已经被发现并解决。通常，等你完成 dev 升级并推到 staging 时，`.3` 版本已经发布了。

下图是环境推进的顺序与节奏：

{{< figure src="/images/posts/cncf/815-a-step-by-step-guide-to-securely-upgrading-your-eks-clusters/02-env-promotion.svg"
    caption="环境推进顺序：先在开发环境暴露版本本身的问题，再在 staging 浸泡一到两周捕获遗留问题，最后才升生产；浸泡期满后应尽快推进而不是继续拖延。" >}}

## 共担责任模型

EKS 客户负责发起集群控制面和数据面的升级。控制面的升级由 AWS 执行，但数据面（包括 Fargate Pod 与各个 add-on）由你负责。

### 集群升级

EKS 支持原地（in-place）升级集群，这样可以保持资源与配置的一致性，最大限度减少对用户的中断，并保留现有工作负载与资源的信息。你一次只能升级一个 minor 版本。

如果需要跨多个版本更新，就必须顺序升级。这种方式会增加停机的风险。这种情况下，可以考虑评估[蓝绿集群升级](https://aws.amazon.com/blogs/containers/kubernetes-cluster-upgrade-the-blue-green-deployment-strategy/)策略：一套环境（blue）跑当前的 Kubernetes 版本，另一套（green）跑新版本。

## AWS 如何管理 EKS 升级

AWS 负责管理 EKS 控制面的升级过程，确保从一个 Kubernetes 版本平滑过渡到下一个。下面是 AWS 升级 EKS 控制面所经历的步骤：

- **升级前检查**：AWS 执行升级前检查，评估当前集群状态，并评估新版本与你工作负载的兼容性。一旦检测到问题，升级过程就会停止。
- **备份与快照**：接着，AWS 备份现有控制面，并为 etcd 数据存储创建快照，以保证数据一致性，并在升级失败时允许回滚。
- **新控制面**：AWS 用新的 Kubernetes 版本创建一套新控制面，它与现有控制面并行运行。
- **兼容性测试**：接下来，AWS 测试新控制面与工作负载的兼容性，运行自动化测试以验证应用是否仍按预期工作。它分析的是应用健康状态，而不检查可能已弃用或移除的 API。（[Pluto](https://www.fairwinds.com/blog/pluto-finds-deprecated-kubernetes-api-versions-3-questions) 是一个开源工具，可以在你的代码仓库和 Helm release 中找出已弃用的 Kubernetes API 版本。）
- **切换控制面 endpoint**：此时，AWS 把控制面 endpoint（API server）切换到新控制面。
- **关停旧控制面**：升级完成后，AWS 终止旧控制面并清理与之关联的所有资源。

下图是这六个阶段的顺序：

{{< figure src="/images/posts/cncf/815-a-step-by-step-guide-to-securely-upgrading-your-eks-clusters/01-control-plane-upgrade.svg"
    caption="AWS 托管侧的控制面升级六阶段：旧控制面在新控制面通过兼容性测试之前持续服务，endpoint 切换是整条链路上真正不可逆的一步。" >}}

## 升级顺序

要升级一个 EKS 集群，我们建议按下面的步骤走：

1. [查阅 Kubernetes 与 EKS 两边的发布说明。](https://aws.github.io/aws-eks-best-practices/upgrades/#use-the-eks-documentation-to-create-an-upgrade-checklist)
2. [检查各 add-on 的兼容性。](https://aws.github.io/aws-eks-best-practices/upgrades/#upgrade-add-ons-and-components-using-the-kubernetes-api) 升级你的 Kubernetes add-on 和自定义 controller；[GoNoGo](https://www.fairwinds.com/blog/gonogo-checks-kubernetes-add-ons) 是一个检查 Kubernetes add-on 的开源工具。
3. [找出并修复工作负载中对已弃用、已移除 API 的使用。](https://aws.github.io/aws-eks-best-practices/upgrades/#identify-and-remediate-removed-api-usage-before-upgrading-the-control-plane) Pluto 可以帮你做这件事。
4. [确认（如果你在用的）Managed Node Group 与控制面处于同一个 K8s 版本。](https://docs.aws.amazon.com/eks/latest/userguide/update-managed-node-group.html) EKS 托管节点组以及由 EKS Fargate Profile 创建的节点，其数据面与控制面之间只允许一个 minor 的 skew。
5. [备份集群（如果需要）。](https://aws.github.io/aws-eks-best-practices/upgrades/#backup-the-cluster-before-upgrading)
6. [更新控制面。](https://docs.aws.amazon.com/eks/latest/userguide/update-cluster.html)
7. [升级集群数据面](https://docs.aws.amazon.com/eks/latest/userguide/update-cluster.html)。升级节点，使其与升级后的集群处于同一个 Kubernetes minor 版本。
8. [更新 kubectl。](https://docs.aws.amazon.com/eks/latest/userguide/install-kubectl.html)

## 建立一份 EKS 升级检查清单

EKS 的 Kubernetes [版本文档](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html)给出了每个版本的详细变更列表，你应当用它为每次升级构建一份检查清单。要了解具体 EKS 版本升级的注意事项，请查阅文档，找出每个版本的重要变更与考量。

### 升级关键 add-on 与组件

在开始集群升级之前，先弄清当前在用哪些版本的 Kubernetes 组件。给你的集群组件做个盘点，尤其是那些直接与 Kubernetes API 交互的组件。一个典型的集群里有多个依赖 Kubernetes API 的工作负载，它们提供重要功能。这些集群组件通常包括：

- 集群 autoscaler
- 容器网络接口（CNI）
- 容器存储驱动（CSI）
- 持续交付系统
- Ingress controller
- 监控与日志 agent

务必检查是否还有其他直接与 Kubernetes API 交互的工作负载或 add-on。有时可以通过查看以 `*-system` 结尾的 namespace 来识别关键集群组件。接下来查阅这些关键组件的文档，评估版本兼容性，以及升级是否有前置条件。有些组件可能要求你先做更新或调整配置，才能升级集群。

下面是一些常见 add-on（链接指向升级文档）：

- [Amazon VPC CNI plugin for Kubernetes 自管 add-on](https://docs.aws.amazon.com/eks/latest/userguide/managing-vpc-cni.html)。如果你把它作为 Amazon EKS Add-on 安装，一次只能升级一个 minor 版本。
- [Kubernetes kube-proxy 自管 add-on](https://docs.aws.amazon.com/eks/latest/userguide/managing-kube-proxy.html)。
- [CoreDNS 自管 add-on](https://docs.aws.amazon.com/eks/latest/userguide/managing-coredns.html)。
- [AWS Load Balancer Controller](https://docs.aws.amazon.com/eks/latest/userguide/aws-load-balancer-controller.html)**。** AWS Load Balancer Controller 必须与你部署的 EKS 版本兼容。
- [Amazon Elastic Block Store（Amazon EBS）Container Storage Interface（CSI）driver](https://docs.aws.amazon.com/eks/latest/userguide/managing-ebs-csi.html)。
- [Amazon Elastic File System（Amazon EFS）CSI driver](https://docs.aws.amazon.com/eks/latest/userguide/efs-csi.html)。
- [Kubernetes Metrics Server](https://kubernetes-sigs.github.io/metrics-server/)。
- [Kubernetes Cluster Autoscaler](https://github.com/kubernetes/autoscaler/releases)。Cluster Autoscaler 与 Kubernetes scheduler 紧密耦合，升级集群时必须一起升级。找到与你的 Kubernetes minor 版本对应的最新 release 地址。
- [Karpenter。](https://karpenter.sh/v0.27.3/faq/#which-versions-of-kubernetes-does-karpenter-support)
- Service mesh，例如 [Linkerd2](https://github.com/linkerd/linkerd2) 或 [Istio](https://github.com/istio/istio)。

有些 add-on（例如 VPC CNI 插件和 kube-proxy）可以通过 Amazon EKS Add-on 安装，这是通过 EKS API 管理 add-on 之外的另一种选择。你可以考虑用这种方式管理这些 add-on，因为这样只需一条命令就能更新 add-on 版本。例如：

```
aws eks update-addon --cluster-name my-cluster --addon-name vpc-cni --addon-version version-number \
  --service-account-role-arn arn:aws:iam::111122223333:role/role-name --configuration-values '{}' --resolve-conflicts PRESERVE
```

要检查目前是否有 EKS Add-on，执行：

```
aws eks list-addons --cluster-name <cluster name> --output table
```

```
--------------------------------------------------------
|                       ListAddons                     |
+----------------+
||    addons    ||
|+--------------+|
||    coredns   ||
||  kube-proxy  ||
||   vpc-cni    ||
|+--------------+
```

***注意：*** 在控制面升级期间，Amazon **不会**自动升级 EKS Add-on。你必须自己发起 EKS add-on 更新，并选择要升到哪个版本。参考[关于 add-on 版本兼容性的指引](https://aws.github.io/aws-eks-best-practices/upgrades/#upgrade-add-ons-and-components-using-the-kubernetes-api)，从所有可用版本中挑一个兼容的。记住，Amazon EKS Add-on 一次只能升级一个 minor 版本。

## 确认 EKS 的前置要求

AWS 要求你的账号里存在若干特定资源，才能升级控制面，包括：

- **IP 地址**：Amazon EKS 要求你创建集群时指定的子网中至少有 5 个可用 IP 地址。

  确认子网有足够 IP 可供升级：

  ```
  CLUSTER=<cluster name>
  aws ec2 describe-subnets --subnet-ids \
    $(aws eks describe-cluster --name ${CLUSTER} \
    --query 'cluster.resourcesVpcConfig.subnetIds' \
    --output text) \
    --query 'Subnets[*].[SubnetId,AvailabilityZone,AvailableIpAddressCount]' \
    --output table
  ----------------------------------------------------
  |                   DescribeSubnets                |
  +---------------------------+--------------+-------+
  |  subnet-0ce25bacdb030ce4f |  us-west-2a  |  8136 |
  |  subnet-0c173097d592e96e4 |  us-west-2c  |  8051 |
  |  subnet-06a36d93ad471d420 |  us-west-2b  |  8127 |
  +---------------------------+--------------+-------+
  ```

  （可以用 [VPC CNI Metrics Helper](https://github.com/aws/amazon-vpc-cni-k8s/blob/master/cmd/cni-metrics-helper/README.md) 为虚拟私有云（VPC）指标创建 CloudWatch dashboard。）

- **EKS IAM**：控制面的身份与访问管理（IAM）角色必须在账号中，且具备所需权限。
- **EKS 安全组**：控制面的主安全组必须在账号中可用，且具备所需的访问规则。
- **集群 IAM 角色权限**：如果集群启用了 secret 加密，确认集群 IAM 角色有权使用 AWS Key Management Service（AWS KMS）密钥。

## EKS 升级可用的开源工具

[云原生生态](http://cncf.io/)持续扩张与成熟，因此有大量开源工具可以帮助团队应对 Kubernetes 升级并不令人意外。下面是几个能帮上 EKS 升级的工具，附示例与说明。

### Pluto

[Pluto](https://pluto.docs.fairwinds.com/) 是 Fairwinds 开源的一款工具，用来查找已弃用 apiVersion 的使用情况。Pluto 支持扫描运行中的集群、manifest 文件和 Helm chart。它还提供了可以接入 CI 流程的 GitHub Action。Pluto 会基于 API 路径告诉你能否安全升级——检查你的配置或 Helm chart 里是否在调用已弃用或已移除的 API 路径。可以用下面的命令对本地文件运行 Pluto：

```
pluto detect-files
```

也可以用下面的命令检查 Helm：

```
pluto detect-helm -owide
```

把它加进 CI 相当容易；这对管理很多集群的人很有帮助。

#### Helm 与 API 资源（集群内）

```
$ pluto detect-all-in-cluster -o wide 2>/dev/null

NAME              NAMESPACE   KIND                VERSION                     REPLACEMENT            DEPRECATED   DEPRECATED IN   REMOVED   REMOVED IN

testing/viahelm   viahelm     Ingress             networking.k8s.io/v1beta1   networking.k8s.io/v1   true         v1.19.0         true      v1.22.0

webapp            default     Ingress             networking.k8s.io/v1beta1   networking.k8s.io/v1   true         v1.19.0         true      v1.22.0

eks.privileged    PodSecurityPolicy   policy/v1beta1                       true         v1.21.0         false     v1.25.0
```

这条命令合并了所有可用的集群内检测结果，同时展示来自 Helm release 和 API 资源的发现。

```
NAME             KIND              VERSION          REPLACEMENT    REMOVED   DEPRECATED   REPL AVAIc
eks.privileged   PodSecurityPolicy policy/v1beta1                  false     true         true
```

一旦确定哪些工作负载和 manifest 需要更新，你可能会发现需要改 manifest 里的资源版本（例如把 `networking.k8s.io/v1beta1` 改成 `networking.k8s.io/v1`）。这可能还需要同步更新资源规格。取决于你替换的是哪个资源，可能还需要做额外调研。

如果资源类型不变、只是 API 版本要更新，可以用 `kubectl-convert` 命令自动转换 manifest 文件。例如，要把旧版的 Deployment 转成 `apps/v1`，执行：

```
kubectl-convert -f <file> --output-version <group>/<version>
```

想了解更多，请参考 Kubernetes 网站上的 [install kubectl convert plugin](https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/#install-kubectl-convert-plugin)。

### Nova

[Nova](https://www.fairwinds.com/blog/find-outdated-helm-charts-with-nova) 是 Fairwinds 的另一个开源工具，帮你检查 Helm release 是否需要升级。通常 CNI 和其他依赖是通过 Helm 安装的。Nova 是一种快速的方法，用来确认你在运行最新版本。一如既往，请查看 patch notes，确认你目标版本是否受支持。

安装这个 Go 二进制并对集群运行：

```
$ go install github.com/fairwindsops/nova@latest

$ nova find

Release Name      Installed    Latest     Old       Deprecated
============      =========    ======     ===       ==========
cert-manager      v0.11.0      v0.15.2    true      false
insights-agent    0.21.0       0.21.1     true      false
grafana           2.1.3        3.1.1      true      false
metrics-server    2.8.8        2.11.1     true      false
nginx-ingress     1.25.0       1.40.3     true      false
```

要检查过期的容器镜像而不是 Helm release：

```
$ nova find --container

Container Name                              Current Version    Old     Latest     Latest Minor     Latest Patch
==============                              ===============    ===     ======     =============    =============
k8s.gcr.io/coredns/coredns                  v1.8.0             true    v1.8.6     v1.8.6           v1.8.6
k8s.gcr.io/etcd                             3.4.13-0           true    3.5.3-0    3.4.13-0         3.4.13-0
k8s.gcr.io/kube-apiserver                   v1.21.1            true    v1.23.6    v1.23.6          v1.21.12
k8s.gcr.io/kube-controller-manager          v1.21.1            true    v1.23.6    v1.23.6          v1.21.12
k8s.gcr.io/kube-proxy                       v1.21.1            true    v1.23.6    v1.23.6          v1.21.12
k8s.gcr.io/kube-scheduler                   v1.21.1            true    v1.23.6    v1.23.6          v1.21.12
```

### kubepug

正式名称是 `KubePug/Deprecations`，这个开源工具用于帮助用户评估 K8s 集群的健康状况与性能。它以 kubectl 插件的形式工作，具备以下能力：

1. 下载生成的 `data.json` 文件，其中包含指定 Kubernetes 版本的 API 弃用信息。
2. 扫描运行中的 Kubernetes 集群，判断是否有对象会受弃用影响。
3. 向用户展示受影响的对象。

#### 特性

- 通过 `kubeconfig` 或当前活跃集群对 Kubernetes 集群运行。
- 可以针对一组独立的 manifest 或文件执行。
- 允许你指定用于校验的目标 Kubernetes 版本。
- 提供关于你应采用哪个替代 API 的信息。
- 根据目标集群版本，提供该 API 在哪个版本被弃用或移除的详细信息。

执行下面的命令把 kubepug 作为 Krew 插件安装：

```
kubectl krew install deprecations
```

### eksup

[eksup](https://github.com/clowdhaus/eksup) 是一个命令行界面（CLI），旨在为用户提供为升级做准备的全面信息与工具。它通过给出相关洞察与操作建议，帮助理顺升级流程。

```
A CLI to aid in upgrading Amazon EKS clusters

Usage: eksup <COMMAND>

Commands:
  analyze  Analyze an Amazon EKS cluster for potential upgrade issues
  create   Create artifacts using the analysis data
  help     Print this message or the help of the given subcommand(s)

Options:
  -h, --help     Print help
  -V, --version  Print version
```

#### 功能

1. **分析集群**：用 eksup 对照下一个 Kubernetes 版本评估你的集群，找出可能影响升级过程的问题。
2. **生成 Playbook**：基于集群的分析结果生成定制的 playbook，列出升级步骤，包括必要的操作与修复措施。
3. **编辑 Playbook**：生成的 playbook 可编辑，你可以调整升级步骤以匹配集群配置与业务需求。也可以把升级过程中获得的洞察记录进去。
4. **增强协作**：升级往往先在非生产集群上进行，因此你可以把这一阶段发现的附加步骤与洞察记录下来，用来改进生产集群的升级流程。
5. **保留历史产物**：你可以把 playbook 留存为历史参考。这有助于确保每一轮升级都能利用此前的经验，提高后续升级的效率。

### GoNoGo

[GoNoGo](https://github.com/FairwindsOps/GoNoGo) 是 Fairwinds 的另一个开源工具。它帮你定义并发现某个用 Helm 安装的 add-on 是否可以安全升级。

```
gonogo --help
The Kubernetes Add-On Upgrade Validation Bundle is a spec that can be used to define and then discover if an add-on upgrade is safe to perform.

Usage:
  gonogo [flags]
  gonogo [command]

Available Commands:
  check       Check for Helm releases that can be updated
  completion  Generate the autocompletion script for the specified shell
  help        Help about any command
  version     Prints the current version of the tool.

Flags:
  -h, --help      help for gonogo
  -v, --v Level   number for the log level verbosity

Use "gonogo [command] --help" for more information about a command.
```

### Velero

另一个可以使用的社区支持开源工具是 [Velero](https://velero.io/)，它能让你为现有集群创建备份，然后把备份应用到新集群。AWS 资源（包括 IAM）不包含在 Velero 备份中，所以你需要自行重建。

## 改进 EKS 升级流程的更多建议

### 配置 `PodDisruptionBudgets` 与 `topologySpreadConstraints`

要确保工作负载在数据面升级期间保持可用，你需要恰当地配置 `PodDisruptionBudgets` 和 `topologySpreadConstraints`。请记住，并非所有工作负载都需要同样的可用性水平，所以要评估工作负载的规模与需求。

如果工作负载通过 topology spread 分布在多个可用区与主机上，迁移到新数据面时不发生中断的可能性会更高。

下面这个工作负载配置的例子，保证 80% 的副本始终可用，并高效地把副本分散到不同可用区与主机：

```
# Source: basic-demo/templates/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: demo-basic-demo
  labels:
    app.kubernetes.io/name: basic-demo
    app.kubernetes.io/instance: demo
spec:
  selector:
    matchLabels:
      app.kubernetes.io/name: basic-demo
      app.kubernetes.io/instance: demo
  template:
    metadata:
      labels:
        app.kubernetes.io/name: basic-demo
        app.kubernetes.io/instance: demo
    spec:
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: kubernetes.io/hostname
          whenUnsatisfiable: ScheduleAnyway
        - maxSkew: 1
          topologyKey: zone
          whenUnsatisfiable: DoNotSchedule
      containers:
        - name: basic-demo
          image: "quay.io/fairwinds/docker-demo:1.2.0"
          imagePullPolicy: Always

          ports:
            - name: http
              containerPort: 8080
              protocol: TCP

# Source: basic-demo/templates/pdb.yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: demo-basic-demo
spec:
  minAvailable: 80%
  selector:
    matchLabels:
      app.kubernetes.io/name: basic-demo
      app.kubernetes.io/instance: demo
```

### AWS Resilience Hub

[AWS Resilience Hub](https://aws.amazon.com/resilience-hub/) 现在已把 [EKS](https://docs.aws.amazon.com/resilience-hub/latest/userguide/enabling-eks-in-arh.html) 列为受支持的资源。它提供了一个统一的地方，用于定义、验证并跟踪应用的韧性，帮助你避免因基础设施、软件或运维中断造成不必要的停机。

### 使用 Managed Node Group 或 Karpenter

Managed Node Group 和 Karpenter 都以各自的方式简化了节点升级。托管节点组自动化了节点供应与生命周期管理，也就是说你可以用一次操作创建、自动更新或终止节点。

Karpenter 会自动使用最新的兼容 EKS Optimized Amazon Machine Image（AMI）创建新节点。当 EKS 发布更新后的 EKS Optimized AMI，或你升级集群时，Karpenter 就会自动开始使用这些镜像。[它还会通过 Node Expiry 更新节点。](https://aws.github.io/aws-eks-best-practices/upgrades/#enable-node-expiry-for-karpenter-managed-nodes) 你可以[配置 Karpenter 使用自定义 AMI](https://karpenter.sh/docs/concepts/node-templates/)，但要注意，一旦这么做，kubelet 的版本就由你负责了。

### 为自管节点组自动化升级

自管节点组是在你账号中部署、并在 EKS 服务之外附加到集群的 Amazon Elastic Compute Cloud（EC2）实例。通常，这些节点组由某种自动化工具部署和管理，例如 [eksctl](https://eksctl.io/usage/nodegroup-upgrade/)、[kOps](https://kops.sigs.k8s.io/operations/updates_and_upgrades/) 和 [EKS Blueprints](https://aws-ia.github.io/terraform-aws-eks-blueprints/node-groups/#self-managed-node-groups)。升级自管节点组请参考对应工具的文档。

### 备份集群

不出所料，Kubernetes 新版本会给你的 Amazon EKS 集群带来显著变化。请记住，集群一旦升级就无法降级；而且你只能为 EKS 当前支持的 Kubernetes 版本创建新集群。如果你担心这一风险，可以考虑在升级前备份集群。

### 持续关注 K8s 版本动态

尽管你可能觉得自己只有精力关注当前在用的 Kubernetes 版本，但监控新版本发布、识别重大变更仍然很重要。例如，从 1.23 迁移到 1.24 最重要的变化是 kubelet 中移除了 Dockershim。Dockershim 算是 Kubernetes 与 Docker 之间的一个适配层，这段嵌在 kubelet 里的代码让 kubelet 能够与 docker daemon 通信（尽管 docker daemon 并不符合 Open Container Initiative（OCI）规范），它在 1.24 中被移除。这意味着 kubelet 现在通过容器运行时接口（CRI）直接与容器运行时通信，来在节点上启动和管理容器。从 1.24 版本起，EKS AMI 只提供 [containerd](https://containerd.io/) 作为运行时。为这类重大变化做准备，需要额外的时间与规划。

请通读你计划升级到的版本的所有已记录变更，注意其中要求的升级步骤。同时务必关注 Amazon EKS 托管集群特有的要求或流程（查阅 [Kubernetes changelog](https://github.com/kubernetes/kubernetes/tree/master/CHANGELOG)）。这样做能让升级过程更顺利，把潜在中断降到最低。

## Kubernetes 的重要变更

下面列出从 v1.24 开始一些最广为人知的变更（其中不少是破坏性的）。这不是完整列表，请务必参考你所升级版本的 release notes。

Kubernetes v1.24

- kubelet 中移除 Dockershim。Kubernetes 博客有一篇很棒的[说明](https://kubernetes.io/blog/2022/02/17/dockershim-faq/)，讲了是什么、怎么做、为什么。

Kubernetes v1.25

- 若干已弃用的 API 不再被提供。请参阅官方的 [Kubernetes Deprecated API Migration Guide](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-25)。

Kubernetes v1.26

- 若干已弃用的 API 不再被提供。请参阅官方的 [Kubernetes Deprecated API Migration Guide](https://kubernetes.io/docs/reference/using-api/deprecation-guide/#v1-26)。
- GlusterFS 的 in-tree 存储驱动已被移除。

Kubernetes v1.27

- AWS 的 in-tree 存储提供者（以及 EBS 存储插件）已被移除。你必须使用外部 CSI driver。

Kubernetes v1.28

- in-tree 的 CephFS volume 插件已弃用。请迁移到外部 driver。

Kubernetes v1.29

- 只有 Kubeadm 相关变更。

### Kubernetes v1.29 的主要变更

- ReadWriteOncePod 类型的 PersistentVolume 访问模式（[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage)）
- 面向 CSI driver 的节点卷扩容 Secret 支持（[SIG Storage](https://github.com/kubernetes/community/tree/master/sig-storage)）
- KMS v2 静态加密正式可用（[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)）
- 节点生命周期与污点管理解耦（[SIG Scheduling](https://github.com/kubernetes/community/tree/master/sig-scheduling)）
- 清理基于 Secret 的旧版 ServiceAccount token（[SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)）

### Kubernetes v1.30 的主要变更

- 动态资源分配的结构化参数（[KEP-4381](https://kep.k8s.io/4381)）
- 节点内存 swap 支持（[KEP-2400](https://kep.k8s.io/2400)）
- Pod 中支持 user namespace（[KEP-127](https://kep.k8s.io/127)）
- 结构化授权配置（[KEP-3221](https://kep.k8s.io/3221)）
- 基于容器资源的 Pod 自动扩缩（[KEP-1610](https://kep.k8s.io/1610)）
- 用于准入控制的 CEL（[KEP-3488](https://kep.k8s.io/3488)）

## 安全地升级 EKS 集群

希望本指南中的信息对你有用。持续升级 Kubernetes 需要调研与投入；你需要确保有时间用每个 minor 版本把各个环境都测一遍。如果照着这些步骤做，你应当有把握完成 EKS 集群升级。如果你在下一次 EKS 升级上需要帮助，欢迎[联系我们](https://www.fairwinds.com/eks-migration)。我们的团队具备 Kubernetes 专业能力，可以让升级变得轻松，同时让你的 Kubernetes 基础设施更高效，帮你省下时间与成本。

---

## 总结

- **升级的驱动因素不是"想用新特性"，而是支持周期**：标准支持 14 个月、扩展支持 12 个月，逾期会被自动升级。主动规划永远优于被动接受。
- **控制面与数据面是两条独立的时间线**：控制面由 AWS 按六步流程执行、可回滚到 endpoint 切换前；数据面（节点、Fargate Pod、add-on）由你负责，且**升级不可降级**。
- **升级前的工作量主要花在盘点 API 使用上**：Pluto、kubepug、eksup、GoNoGo、Nova 各自覆盖静态 manifest、运行中集群、Helm release、容器镜像四类检测面，组合使用比单靠一种更稳。
- **不要跳版本，也不要拖到最后**：一次只跨一个 minor 是硬约束，顺序升级意味着多版本跨越的停机风险叠加，此时应考虑蓝绿集群升级。
- **数据面可用性靠 PDB 与 topologySpreadConstraints 兜底**：把副本跨可用区、跨主机铺开，并在升级前确认 `minAvailable` 与 `maxSkew` 的实际效果，而不是假设它们生效。
- **一个容易被忽略的坑**：EKS 不会在控制面升级时自动升级 EKS Add-on，必须手动发起，且一次同样只能跨一个 minor。
