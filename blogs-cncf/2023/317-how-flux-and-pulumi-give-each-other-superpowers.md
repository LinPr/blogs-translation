# Flux 与 Pulumi 如何互相赋予超能力

> 原文标题：How Flux and Pulumi give each other superpowers
> 原文链接：https://www.cncf.io/blog/2023/02/22/how-flux-and-pulumi-give-each-other-superpowers/
> 发布日期：2023-02-22

---

## 核心要点

- Pulumi Kubernetes operator 新增了对 Flux source 的支持：Pulumi 程序可以打包成 OCI 镜像推到镜像仓库，再由 operator 拉取执行。
- 用 Flux 做 source 的核心收益不只是「能放 OCI」，而是供应链安全——Flux 会逐个校验镜像上的 Cosign 签名，签名无效就拒绝更新 source。
- 反向也成立：Pulumi 程序可以写成 Kubernetes 自定义资源（`Program` + `Stack`），由 Flux 同步后交给 operator 执行，从而把 AWS/GCP/Azure 等非 K8s 资源也纳入 GitOps 闭环。
- 两种引导顺序都可行：用 Pulumi 的 Flux provider 装 Flux，或用一段 `GitRepository` + `Kustomization` 让 Flux 装 Pulumi operator（示例里锁的是 `1.11.x`）。
- 分工原则很清晰：需要跨云资源用 Pulumi 写程序，需要 KRM 风格的声明与同步用 Flux 的 Kustomize/Helm controller，两者可在同一个仓库里混用。

## 导读

这篇是 Flux 项目维护者写的一篇「组合技」说明：Pulumi 擅长用通用编程语言描述任意云资源，Flux 擅长把 Git 里的声明持续同步到集群，两者交集正好补上彼此的短板。文章没有停留在「我们也支持 OCI」这种功能通告，而是把供应链安全（Cosign 验签、workload identity 免凭据）和 KRM 统一管理这两条真正的收益讲透了，并给出两段可以直接抄的 YAML：一段把 EC2 实例和安全组写成 Pulumi `Program`，一段用 Flux 引导 Pulumi operator。读完之后，你大概能判断自己的平台该由谁来当「引导者」。

---

[Pulumi](https://pulumi.com/) 是一个「基础设施即代码」（Infrastructure as Code）工具，让你用 JavaScript、Python、Java、Go、.NET 语言或 YAML 把基础设施写成程序。而 [Pulumi Kubernetes operator](https://github.com/pulumi/pulumi-kubernetes-operator) 用 Kubernetes 来驱动 Pulumi，于是你可以通过往 git 推提交来维护基础设施，剩下的交给自动化。

最近，我们给这个 operator 加上了[使用 Flux source](https://www.pulumi.com/docs/guides/continuous-delivery/pulumi-kubernetes-operator/#using-a-flux-source) 的支持。这对 operator 是个很好的补充，但这并不是 Flux 与 Pulumi 协作的唯一方式。

下面我来谈谈 Flux 和 Pulumi 可以怎样组合，以及它们各自赋予对方什么超能力。

## 给 Pulumi 加上 OCI 支持与供应链安全

Pulumi operator 对 Flux source 的支持，让你有更多方式把 Pulumi 程序交给 operator。最值得注意的是，你现在可以把程序打包成 OCI 镜像推到镜像仓库，再给 operator 使用。如果你有部署流水线需要先生成 Kubernetes YAML（比如从 [Cue](https://cuelang.org/) 生成）或其他数据、再喂给程序，这种方式会很有吸引力。在 AWS、GCP、Azure 这类平台上它同样方便，因为这些平台都提供带缓存、安全扫描等实用运维能力的 OCI 仓库。

但我认为使用 Flux 更好的理由是它能校验 source。如果你在 Pulumi stack 里使用 Flux source，就能更好地保护供应链。例如使用 OCI 仓库作为 source 时，[Flux 会替你校验每个镜像上的 Cosign 签名](https://fluxcd.io/flux/components/source/ocirepositories/#verification)，签名无效的 source 会被拒绝更新。

Flux source 还有一个更隐蔽的安全收益：基于上下文的授权。例如在 AWS 上，Flux controller 可以利用 [workload identity](https://fluxcd.io/flux/cheatsheets/oci-artifacts/#contextual-authorization) 获得访问 ECR 容器仓库（里面存着你的 source）的权限，这样你就不必显式管理凭据。

> 💡 **译注**：这两点为什么重要——传统 GitOps 的信任链止步于「git 仓库谁能写」，一旦 source 换成一个可变的 OCI tag，就必须回答「这个镜像到底是谁构建的」。Cosign 验签把「谁构建」变成可验证的密码学断言，而 workload identity 则把「Flux 用什么身份拉私有仓库」从静态 Secret 换成短期令牌，省掉了长期凭据泄漏的风险。二者合起来，才让「程序本身也是制品」这件事在安全上站得住。

## 用 Pulumi 扩展 Flux 的触达范围

有了 Pulumi，你不再局限于 Kubernetes 资源——你可以在 provider 里定义任意资源，比如 AWS、GCP、Azure 以及[众多平台与服务](https://pulumi.com/registry/)中的资源。你可以[用 YAML 写 Pulumi 程序](https://www.pulumi.com/docs/intro/languages/yaml/)，也可以[把 YAML 程序声明为 Kubernetes 自定义资源](https://www.pulumi.com/docs/guides/continuous-delivery/pulumi-kubernetes-operator/#using-a-program-object)，让整条链路都能被面向 [Kubernetes Resource Model（KRM）](https://github.com/kubernetes/design-proposals-archive/blob/main/architecture/resource-management.md) 的工具处理，包括 Flux。

例如，下面是用 Pulumi 创建 AWS EC2 实例和安全组的 Kubernetes YAML：

```yaml
---
# This is a program for creating the EC2 instance and security group
apiVersion: pulumi.com/v1
kind: Program
metadata:
  name: ec2-instance
program:
    resources:
      group:
        type: aws:ec2:SecurityGroup
        properties:
          description: Enable HTTP access
          ingress:
            - protocol: tcp
              fromPort: 80
              toPort: 80
              cidrBlocks: ["0.0.0.0/0"]
      server:
        type: aws:ec2:Instance
        properties:
          ami: ami-6869aa05
          instanceType: t2.micro
          vpcSecurityGroupIds: ${group.name}
    outputs:
      publicIp: ${server.publicIp}
      publicDns: ${server.publicDns}
---
# This stack tells the operator how to run the program
apiVersion: pulumi.com/v1
kind: Stack
metadata:
  name: dev-ec2-instance
spec:
  stack: squaremo/ec2-instance/dev
  programRef:
    name: ec2-instance
  destroyOnFinalize: true
  config:
    aws:region: us-east-1
```

你可以把这些内容作为文件提交到 git，让 Flux 同步它们。之后 Pulumi operator 会接手，按声明创建基础设施，并把 Stack 对象标记为 ready。在 Flux 看来，这些只是普通的 Kubernetes 资源——但现在你可以把整套基础设施都纳入掌控了！

下图是这条「Git → Flux → Pulumi → 云资源」的链路：

{{< figure src="/images/posts/cncf/317-how-flux-and-pulumi-give-each-other-superpowers/01-flux-pulumi-chain.svg"
    caption="Flux 只负责把 git 里的 KRM 对象同步到集群，Program/Stack 是普通 CR；真正创建 EC2 与安全组的是 Pulumi operator。" >}}

## 用 Flux 简化 Pulumi 的 Kubernetes 体验

Pulumi 让种类繁多的基础设施变得[「只要写程序」](https://www.pulumi.com/what-is/what-is-infrastructure-as-code/)就能访问。具体到 Kubernetes 场景，很多人会觉得面向 KRM 的工具和 YAML 文件更好用。Flux 的 Kustomize 与 Helm controller 与它的 source controller 协同工作，但令人高兴的是，它们也能与 Pulumi operator 和谐共存，你可以随自己方便混搭。

例如，你可能会发现把所有的 Pulumi Program 与 Stack YAML 写成目录里的文件交给 Flux 同步更顺手，而不是在 Pulumi 代码里创建它们（或者——太可怕了——手工 apply）。

## 用 Flux 和 Pulumi operator 起步

如果你已经投入了 Pulumi，那么用 **Pulumi 来引导 Flux** 是合理的选择。你可以在自己的 Pulumi 程序里使用 [Flux provider for Pulumi](https://www.pulumi.com/registry/packages/flux/)，从而获得经过校验的 source 和毫不费力的 YAML 同步能力。

反过来也一样——如果你从 Flux 起步、想用 Pulumi 扩展触达范围，可以用 **Flux 来引导 Pulumi operator**，方式是同步 operator 的 GitHub 仓库里的部署清单：

```yaml
---
apiVersion: source.toolkit.fluxcd.io/v1beta2
kind: GitRepository
metadata:
  name: pulumi-operator
  namespace: flux-system
spec:
  interval: 5m0s
  ref:
    semver: "1.11.x"
  url: https://github.com/pulumi/pulumi-kubernetes-operator
---
apiVersion: kustomize.toolkit.fluxcd.io/v1beta2
kind: Kustomization
metadata:
  name: deploy-pulumi-operator
  namespace: flux-system
spec:
  interval: 5m0s
  path: ./deploy/yaml
  prune: true
  sourceRef:
    kind: GitRepository
    name: pulumi-operator
```

想进一步了解用 Pulumi 能做成什么，可以访问 [Pulumi 的「Get Started」入口](https://www.pulumi.com/docs/get-started/)。

---

## 总结

- **分工而非替代。** Flux 管「把声明同步到集群」，Pulumi 管「用通用语言描述任意云资源」；把 Pulumi 程序降级为 KRM 对象后，Flux 就能接管它的分发。
- **OCI + 验签是这次集成最实的收益。** 程序可以走标准镜像仓库流程，同时由 Flux 强制 Cosign 签名校验，签不过就不更新。
- **两种引导顺序都成立。** Pulumi 里用 Flux provider 装 Flux，或用 Flux 同步 operator 清单装 Pulumi；选哪个取决于你现有的起点和团队熟悉的工具。
- **注意 `semver: "1.11.x"` 这类版本约束。** 用 Flux 引导 operator 时要显式锁版本，否则上游清单变更会直接作用到生产集群。
- **边界情况。** 混用时排查问题需要跨两层：Flux 只报告 KRM 对象是否同步成功，资源创建的失败细节要看 Pulumi Stack 的状态。
