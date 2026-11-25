# 5G 部署，借助 FluxCD 做到像 GitOps 一样简单

> 原文标题：5G deployment, as simple as GitOps thanks to FluxCD
> 原文链接：https://www.cncf.io/blog/2023/06/08/5g-deployment-as-simple-as-gitops-thanks-to-fluxcd/
> 发布日期：2023-06-08
> 原文作者：David Blaisonneau、Sylvain Desbureaux

---

## 核心要点

- Orange 在 Pikeo 项目中把 5G SA（Stand Alone）网络服务集成进 Kubernetes，用 **FluxCD** 做 GitOps 部署，替换掉原先「缺真正幂等性」的 Ansible 推送模型。
- 效果是数量级的变化：部署 / 升级 / 测试从 **3 小时以上**缩短到最长 **15 分钟**的 reconcile，通常 **5 分钟以内**；发布频率从每月几次变成每天多次。
- 因为每个国家的参数不同，Orange 用「俄罗斯套娃」式多仓结构 + Flux 的变量替换（`postBuild.substituteFrom`）把模板泛化成目录（catalog），一份模板可实例化多次。
- 用 tag 而非 branch 驱动部署，配合 semantic-release 与 renovate，让 40 多个组件的升级和回滚都可控。
- 平台自身的 bootstrap 也在向 GitOps 收拢：正在测试 Crossplane 与 Flux Terraform controller，Sylva 项目已用 FluxCD + Cluster API。

## 导读

这是一篇电信运营商的落地复盘，回答的是「5G 网络这种参数极多、每个国家都要定制的东西，能不能用 GitOps 管起来」。Orange 的答案是可以，而且收益主要不在「自动」而在「速度」：3 小时到 5 分钟。文章的价值有两层——技术层给了多仓套娃结构、变量替换 + ConfigMap 参数化、tag 驱动的可回滚发布三件套；工程层给出了 10 条 Git 硬规矩，这部分比工具选型更难复制。

---

## 背景

Orange 是一家全球性电信运营商，服务个人用户与企业客户。在欧洲，它有近 7000 万用户、移动网络上每月约 800Pb 的数据流量、4 万个站点，三年内月流量增长 2.3 倍。

随着时间推移，技术已成为改变游戏规则的因素，让企业得以重塑自我并在市场上形成差异化。我们也无法置身于这一趋势之外，Orange 的愿景是成为网络敏捷性、韧性与性能方面领先的电信标杆。我们目前正经历一场重大转型，目标是成为一家软件驱动的电信公司，充分释放自动化、AI 与数据的潜力，并以合适的运营模式提升能效与成本效率。软件已经开始改变我们的业务——它塑造了我们构建、部署与运营未来网络的方式。

一个例子是 5G 的实施：我们每个国家都需要部署，且各自带有与国家特性和商业套餐相关的参数。两年前，我们决定通过 Pikeo 项目启动一套完整的 5G SA 云原生栈和一套新的运营模式。我们想评估 5G Stand Alone（SA）的自动化部署，并与 Hewlett Packard Enterprise 和 Casa Systems 合作，围绕「即服务」（例如 5GC as a service、Slice as a service）的概念试验若干用例，用于 5G 工作负载。我们把 5G 工作负载部署在 Orange 内部的 CaaS（由 SUSE/Rancher 提供，与 [Linux Foundation Europe 的 Sylva 项目](https://www.linuxfoundation.org/press/linux-foundation-europe-announces-project-sylva-to-create-open-source-telco-cloud-software-framework-to-complement-open-networking-momentum)方向一致）之上，底层是 Dell 裸金属服务器和 AWS 基础设施，均在专门的合作框架下进行（更多内容见 <https://newsroom.orange.com/orange-unveils-results-of-europes-first-experimental-end-to-end-5g-stand-alone-sa-network-pikeo/>）。在这个项目中，我们团队把 5G SA 网络服务集成进 Kubernetes 云原生基础设施，并采用了 GitOps。

下面就是我们怎么做的！

## 挑战

如前所述，Orange 的网络服务团队主要聚焦于集成：我们从网络功能厂商那里采购网络应用，再把它们绑定在一起，为客户提供完整的网络服务。每个国家都有独特需求，因此每次部署都必须定制。

在我们之前的部署模型中，团队用 Ansible 部署电信应用。它缺少真正的幂等性。推送模型、大规模部署下的维护复杂度，以及「类脚本」的做法，在当时是可接受的，因为我们没有真正可行的替代方案。

当 Weaveworks CEO Alexis Richardson 提出 [GitOps](https://www.weave.works/solutions/telco/) 时，我们看到了几个有前景的机会：充分利用 Git 并借助良好的开发实践、声明式模型、拉取（pull）模型、持续协调（continuous reconciliation），以及最后一点——安全上的收益。不过最终说服我们的是它带来的时间节省，无论开发环境还是生产环境的部署都是如此。相信我，这里的复杂度非常高，因此部署自动化对我们来说是真正的优先事项，也是真正的改变游戏规则之举。

我们使用 CNCF 项目 [FluxCD](https://fluxcd.io/)——它由 Weaveworks 创建并捐赠——因为它基于全部原生 Kubernetes API 提供了一套健壮且可扩展的方案。FluxCD 在管理 Kubernetes 资源时简单、高效且可演进。变量替换、helm value 多重覆盖、仓库合并这些好用的附加能力，对以统一方式（同时保留一定定制）部署应用非常有用。最后同样重要的是，它是一个受完整支持的 CNCF 项目，而近期的开源扩展，例如 Weaveworks 的 [Flamingo](https://www.weave.works/blog/flamingo-expand-argo-cd-with-flux) 或 [TF-Controller](https://www.weave.works/blog/extending-gitops-beyond-kubernetes-with-terraform)，正在逐步带来团队技能的整合，以及基于 GitOps 的、趋于一致的操作模型。

要创建 [5G StandAlone](https://dgtlinfra.com/5g-standalone-sa/) 服务，我们部署 CNF（Cloud native Network Functions，云原生网络功能）。CNF 是容器化部署，用来构建网络服务。它们通常分为两类：

- **控制面功能**：响应拓扑 / 用户变化，可以视作常规的 IT 应用（但有时使用非常规协议）
- **数据面功能**：路由 / 转换实际流量，通常在 IP 层或更低层工作（因此无法使用 Kubernetes 中用于网络、负载均衡器、ingress、service 等的经典对象）

随 [5G StandAlone](https://dgtlinfra.com/5g-standalone-sa/) 移动网络而来的新特性是：可以创建网络切片（slice）。它允许为特定客户（政务、警察、大型企业等）提供专属的空间与应用。这些切片必须被视作网络在时间维度上的延伸，取决于商业套餐，可以类比 Web 服务器里的 “VirtualHost” 特性。

因此我们需要一个方案，能把「通用但可定制」的 5G 服务部署到大量目标上，并允许它随时间扩展与特化。过去我们会选 Ansible，但现在有了更好的方案。

## 搭建与实现

第一步（每个平台一次）是用 Terraform 或 Ansible 部署底层基础设施（Kubernetes 集群、网络等）。这一步的最后,是触发 FluxCD 的 bootstrap。bootstrap 会安装 FluxCD、准备一些外部服务（例如 AWS route53 与 secret manager），并创建早期的 secret。此后所有部署都来自第一个 FluxCD application，它列出所有其他要启动的 FluxCD application。

下图示意这套「引导 → 自我管理」的部署链路：

{{< figure src="/images/posts/cncf/423-5g-deployment-as-simple-as-gitops-thanks-to-fluxcd/01-bootstrap.svg"
    caption="Terraform/Ansible 只负责一次性铺设基础设施并触发 bootstrap，之后 FluxCD 从 Git 持续 reconcile，逐层拉起 CNF 与切片配置。" >}}

我们部署各个应用与配置的方式采用了「俄罗斯套娃」模型：一个主 Git 仓库承载对各集群应用 / CNF 定义的描述，同时也承载对专用 git 配置仓库的描述：

下面是一个切片的例子：

```
apiVersion: kustomize.toolkit.fluxcd.io/v1beta2
kind: Kustomization
metadata:
  name: vendor-5g-slice-1-def922
  namespace: flux-system
spec:
  interval: 10m0s
  path: ./5gc-vendor-apps/slices_templates/0001/slices
  prune: true
  dependsOn:
    - name: vendor-5g-apps-network-attachment
  sourceRef:
    kind: GitRepository
    name: 5gc-vendor
  targetNamespace: vendor
  healthChecks:
    - apiVersion: vendorapp.vendor.io/v1alpha2
      kind: Slice
      name: slice-1-def922
      namespace: vendor
  postBuild:
    substituteFrom:
      - kind: ConfigMap
        name: slice-vars-1-def922
        optional: true
```

> 💡 **译注**：这段 Kustomization 里最值得看的是三个字段的组合。`dependsOn` 让切片配置必须等 network-attachment 就绪才应用，避免了「配置先到、网络还没铺好」的竞态；`healthChecks` 把 Flux 的 reconcile 语义从「YAML 已 apply」提升到「CRD 声明的对象真的健康」，只有上层真的 Ready 才继续；`postBuild.substituteFrom` 则是它能把同一份模板复用到不同国家的关键——参数都在 ConfigMap 里，模板本身不变。

## 一些值得分享的经验

### 快速协调终于成为现实

借助 GitOps 和 Kubernetes，我们把部署 / 升级 / 测试从 3 小时以上缩短到最长 15 分钟的 reconcile（通常不到 5 分钟）。开发者的反馈因此大幅改善，生产环境现在每天能发布多个版本，而过去是每月几个版本。

### 通过环境变量替换获得泛化能力

环境替换是创建通用模型（又称目录，catalog）的强大工具。

这些模型可以用特定的值多次实例化，值从 ConfigMap 中获取。

#### 通用的 Slice 模型

```
apiVersion: vendorapp.vendor/v1alpha2
kind: Slice
metadata:
  name: slice-${SST}-${SD}
spec:
  nsiID: '"${NSIID}"'
  subnets:
    - apiVersion: vendorapp.vendor/v1alpha2
      kind: SliceSubnet
      name: subnet-${SST}-${SD}-amf1
  policies:
    - snssais:
	- sst: ${SST}
        sd: "${SD}"
        dnns:
          - apiVersion: vendorapp.vendor/v1alpha2
            kind: DataNetwork
            name: ${DNN}
```

#### 某次具体部署的取值

```
apiVersion: v1
kind: ConfigMap
metadata:
  name: slice-vars-1-def922
data:
    info_slice_model: "0001"
    info_slice_type: "slices"
    SST: "1"
    SD: def922
    NSIID: "1"
    MCC: "922"
    DNN: orange
```

### 用 tag 与「持续」的版本更新实现无感的生产部署

我们希望尽可能推进持续部署；使用 tag 而不是 branch，可以在出问题时更容易回滚，尤其是在我们使用多级级联的 git 仓库时。同时，我们希望尽可能跟上所用各个组件（今天已超过 40 个）的最新版本。为此，我们用 [semantic release](https://gitlab.com/to-be-continuous/semantic-release) 为主分支上的每个新 commit 打 tag，用 [renovate](https://github.com/renovatebot/renovate) 发现组件的新版本：

下图示意从代码提交到生产 reconcile 的完整版本流：

{{< figure src="/images/posts/cncf/423-5g-deployment-as-simple-as-gitops-thanks-to-fluxcd/02-version-flow.svg"
    caption="commit 经 semantic-release 打 tag，renovate 发现组件新版本并提 MR，合并后 FluxCD 按 tag 拉取并 reconcile；回滚即把 tag 指回上一个版本。" >}}

### 用 Git 的方式做事

最后，随着网络工程师也正在成为软件工程师，Git 是这套方案真正的基石，因此我们必须以良好的实践来使用它，下面是我们强调的几条：

- 绝不要直接提交到主分支
- 所有改动都必须在 issue 中准备并描述
- 所有 Merge Request（MR）都应当关联到一个 issue
- 每个 commit 都应当签名
- 尚未准备好合并的 MR 必须以 “Draft” 为前缀
- MR 必须尽可能小，便于审查。大的改动请拆成多个 MR
- 绝不应把 secret 写入 Git 历史
- 每条提交信息或评论都必须明确
- 审查不是可选项：每个 MR 在合并到主分支前都必须经过审查。由审查者批准，然后合并。
- 必须尽早把 linter 加入 CI 链路

这些在其他很多行业里当然已是主流做法，但我们需要让它成为日常的基础工具，并从命令式转向声明式，像我们在 5G SA 部署中那样扩展自动化的覆盖范围。

## 下一步

既然组件的部署已经用 FluxCD 跑得不错，我们也希望把 GitOps 方法用到平台自身的 bootstrap 上。在 Pikeo 项目中，我们目前正在测试用 [Crossplane](https://www.crossplane.io/) 或 [Flux Terraform controller](https://github.com/weaveworks/tf-controller)，作为扩展 GitOps 范围、并复用基础设施其他部分已获得收益的手段。

此外，在 Orange Network Integration Factory 的工具区，Kubernetes 安装现在已改为使用 [Sylva 项目](https://gitlab.com/sylva-projects/sylva)——这是 Linux Foundation Europe 的一个项目，旨在发布一套云原生基础设施栈来承载电信与边缘用例。Sylva 项目用 FluxCD 和 Cluster API 做 Kubernetes 与基础设施的部署。正在进行的工作是把两套 bootstrap 流程合并成一套，所以我们还在持续学习、继续扩展自动化的潜力。

## 结语

我们学到了很多，也把下一代软件定义网络的自动化边界推到了让我们非常兴奋的程度——部署服务从「天」变成「小时」，现在甚至是「分钟」，而且完全自动化。这在我们电信行业是真正的改变游戏规则之举，它将带我们走向新的运营模式，韧性与可靠性正在被重新定义。

GitOps 方法也改变了我们与传统厂商的关系，尤其是在 5G 领域。整个电信行业都渴望利用云原生带来的自动化、运营与成本效率优势，因此都想进行云原生转型。前提是真正云原生的制品被发布到云原生仓库中，从而与 GitOps 100% 兼容。做到了这一点，我们就能与传统厂商一起重新思考新版本验证与部署的流程，并重新定义责任分配矩阵（Responsibility Assignment Matrix）。

## 总结

- **收益主要来自「协调速度」而非「省人力」**：3 小时 → 5 分钟的差别让每日多次发布成为可能，这才是开发者体验改善的来源。
- **多仓套娃 + 变量替换是应对「每国定制」的核心手法**：模板只写一次，差异全部收敛到 ConfigMap，`postBuild.substituteFrom` 让同一份模型可实例化 N 次。
- **`dependsOn` + `healthChecks` 让顺序与就绪成为声明式的一部分**，避免网络层未就绪时上层配置先落地这类竞态。
- **用 tag 而非 branch 是回滚能力的来源**，尤其在级联多仓场景下；semantic-release 与 renovate 分别负责「打点」和「追新」。
- **10 条 Git 规矩比工具更难复制**：只提交到分支、MR 关联 issue、必须签名、必须审查——这些是 GitOps 能成立的工程前提，不是可选项。
- **GitOps 的边界仍在扩张**：从组件部署到平台 bootstrap（Crossplane / TF-Controller / Sylva + Cluster API），目标是把「连基础设施都由 Git 决定」这一层补齐。
