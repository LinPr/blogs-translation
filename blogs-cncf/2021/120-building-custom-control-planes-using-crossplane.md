# 用 Crossplane 构建自定义控制平面

> 原文标题：Building custom control planes using Crossplane
> 原文链接：https://www.cncf.io/blog/2021/04/13/building-custom-control-planes-using-crossplane/
> 发布日期：2021-04-13
> 原文作者：Sahil Lakhwani

---

## 核心要点

- Crossplane 此时已经发布 v1.0，除了把云厂商 API 包成 Kubernetes 资源，还提供了不写代码就能定义并发布自有 CRD 的机制。
- 一次 `kubectl apply` 一个 `RDSInstance`（managed resource）就会真的创建一台 AWS RDS，连接凭据被写回 `crossplane-system` 里的 Secret。
- 抽象分四层：XRD（定义新 kind）→ XR（集群级复合资源）→ Composition（声明由哪些 base 资源组成）→ 托管资源（RDSInstance 等）。
- 对上暴露给业务方的是命名空间级的 XRC（Claim），本文示例里 `CompositePostgreSQLInstance` 的 Claim 只需要填一个字段 `storageGB`。
- 同一个 claim 可以挂多个 Composition，靠 `compositionSelector.matchLabels`（如 `provider: aws`、`vpc: default`）选择落地到 AWS 还是 GCP。
- XRD + Composition 可以打包成 Configuration，推到 OCI registry 后用 `kubectl crossplane install configuration` 分发。

## 导读

这篇文章回答的是「Crossplane 在 v1.0 之后除了管云资源，还能干什么」——答案是：它变成了一个用来搭控制平面的框架。作者从最基础的安装和托管资源讲起，一路推到 XRD / Composition / Claim 三层抽象，最后给出基础设施团队如何用这些抽象，让业务方在「碰不到 VPC 细节」的前提下自助创建数据库。读完你能拿到一套完整的 YAML 骨架，知道每一层由谁写、谁用、谁负责 reconcile，也能判断自己团队该把哪些参数放进 spec 暴露出去。文中的示例取自 Crossplane 官方文档，可直接跑。

---

大约一年前我们[写过 Crossplane](https://www.infracloud.io/blogs/cluster-provisioning-using-crossplane/)。那篇文章解释了 Crossplane 如何让你用 Kubernetes API 来准备和管理基础设施。此后 Crossplane 持续演进并已经到达 v1.0！祝贺 Crossplane 社区！

除了作为云厂商的接口，Crossplane 现在有了不写代码就能创建并发布自有自定义资源的机制。它提供了以 CRD 的形式、在云厂商 API 之上用声明式方式定义你自己的基础设施资源的能力。本文我们来看如何用 Crossplane 在云厂商之上创建自己的控制平面。

## 基础设施准备

先看看 Crossplane 是怎么让我们准备云资源的。

**安装**

下面的命令用 Helm 3 把 Crossplane 装进一个 Kubernetes 集群：

```
$ kubectl create namespace crossplane-system

$ helm repo add crossplane-stable https://charts.crossplane.io/stable
$ helm repo update

$ helm install crossplane --namespace crossplane-system crossplane-stable/crossplane
```

Crossplane CLI 是一个用来管理 Crossplane 包的 kubectl 插件。安装方式：

`curl -sL https://raw.githubusercontent.com/crossplane/crossplane/release-1.0/install.sh | sh`

**与云厂商协作**

Crossplane 里的「provider」是一组 CRD 及其 controller，用来创建一个指向云厂商 API（事实上可以是任何 API）的接口。这里用 AWS 做演示。

安装 provider：

`kubectl crossplane install provider crossplane/provider-aws:v0.16.0`

用 AWS 凭据创建 provider secret。下面这步用的是 AWS CLI 凭据里的 default profile。

```
$ AWS_PROFILE=default && echo -e "[default]\naws_access_key_id = $(aws configure get aws_access_key_id --profile $AWS_PROFILE)\naws_secret_access_key = $(aws configure get aws_secret_access_key --profile $AWS_PROFILE)" > creds.conf

$ kubectl create secret generic aws-creds -n crossplane-system --from-file=key=./creds.conf
```

再用一个 ProviderConfig 给 AWS provider 配置凭据：

```
$ cat > providerconfig.yaml <<EOF
apiVersion: aws.crossplane.io/v1beta1
kind: ProviderConfig
metadata:
  name: default
spec:
  credentials:
    source: Secret
    secretRef:
      namespace: crossplane-system
      name: aws-creds
      key: key
EOF

$ kubectl apply -f providerconfig.yaml
```

下面是一个 AWS RDS 实例在 Crossplane 里的表示，称为「managed resource」（托管资源）。Crossplane 的托管资源是对某个云厂商资源——事实上是任何 API——的表示。

```
$ cat > rds.yaml <<EOF
apiVersion: database.aws.crossplane.io/v1beta1
kind: RDSInstance
metadata:
  name: rdspostgresql
spec:
  forProvider:
    region: us-east-1
    dbInstanceClass: db.t2.small
    masterUsername: masteruser
    allocatedStorage: 20
    engine: postgres
    engineVersion: "9.6"
    skipFinalSnapshotBeforeDeletion: true
  writeConnectionSecretToRef:
    namespace: crossplane-system
    name: aws-rdspostgresql-conn
EOF

$ kubectl apply -f rds.yaml
```

这会创建一台 RDS 实例，以及一个存有该实例凭据的 Kubernetes Secret。

## 基础设施组合

托管资源对管理云资源很好用，但每次都要管一大堆资源很快就会失控。比如一个应用开发者可能并不关心 RDS 实例是怎么被创建和管理的、防火墙规则和数据库配置长什么样，他关心的可能只是一个数据库以及访问它的凭据。反过来，一个基础设施运维也不希望把全部 RDS 配置都暴露给开发者，而只想放出几个必要参数。

Crossplane 提供了组合托管资源的机制，用户可以声明式地创建自己的抽象。

**Composite Resources（复合资源）**：*Composite Resource（XR）* 是一个由托管资源组成的自定义资源，让你把基础设施细节抽象掉。*CompositeResourceDefinition（XRD）* 定义一种新的复合资源。XRD 是集群作用域的。要创建命名空间级的 XR，对应的 XRD 可以选择性地提供一个 *Composite Resource Claim（XRC）*。

**Composition（组合）**：一个 Composition 指明一个 XR 将由哪些资源组成，也就是「创建 XR 时会发生什么」。一个 XR 可以有多个 Composition。例如对于 `CompositeDatabase` 这个 XR，你可以有一个 Composition 创建 AWS RDS 实例、一个安全组和一个 MySQL 数据库；另一个 Composition 则可以定义 GCP CloudSQL 实例和一个 PostgreSQL 数据库。

**Configuration（配置包）**：一个 Configuration 是一组 XRD 与 Composition 的包，可以用 Crossplane CLI 发布到 OCI 镜像仓库，并通过创建一个声明式的 Configuration 资源安装进 Crossplane 集群。

下图示意这些 Crossplane 资源在一个 Kubernetes 集群里可能是什么样子。XRD 是集群作用域的，并有 Composition 来满足它。这些 XRD 各自提供一个 XRC，XRC 是命名空间作用域的。提供 XRC 是可选的，目的是让用户能在自己的命名空间里创建 XR。XRD 也在集群作用域引用一个托管资源，以便 XRC 可以使用它。

{{< figure src="/images/posts/cncf/120-building-custom-control-planes-using-crossplane/01-abstraction-layers.svg" caption="Crossplane 的分层：业务方在命名空间写 Claim，集群级 XR 由 XRD 定义，Composition 把 XR 的字段 patch 进 provider 提供的托管资源，最终落到云厂商 API。" >}}

我们用一个快速示例来更好地理解这些概念。我们会为 PostgreSQL 数据库创建一个 `CompositePostgreSQLInstance` XRD，再写一个满足该 XRD 的 Composition，然后看看怎么使用随之创建的 XRC。

你也可以直接用 Crossplane CLI 安装一个配置包：

`kubectl crossplane install configuration registry.upbound.io/xp/getting-started-with-aws:v1.0.0`

否则，你可以按下面的说明自己定义 XRD 与 Composition。（*示例取自 Crossplane 官方文档*）

XRD 定义如下。注意 `claimNames` 下提供了一个 claim。spec 里唯一可配置的字段是 `storageGB`。

```
// xrd.yaml
apiVersion: apiextensions.crossplane.io/v1
kind: CompositeResourceDefinition
metadata:
  name: compositepostgresqlinstances.database.example.org
spec:
  group: database.example.org
  names:
    kind: CompositePostgreSQLInstance
    plural: compositepostgresqlinstances
  claimNames:
    kind: PostgreSQLInstance
    plural: postgresqlinstances
  connectionSecretKeys:
    - username
    - password
    - endpoint
    - port
  versions:
  - name: v1alpha1
    served: true
    referenceable: true
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            properties:
              parameters:
                type: object
                properties:
                  storageGB:
                    type: integer
                required:
                  - storageGB
            required:
              - parameters
```

下面的 Composition 定义了创建一台 AWS RDS 实例。注意它用 `compositeTypeRef` 字段引用了那个 XRD。`resources` 定义了一组 `base` 资源，这些资源会在这个 Composition 被使用时创建。在它之下，`patches` 字段用来从 XRD 取属性值。

```
// composition.yaml
apiVersion: apiextensions.crossplane.io/v1
kind: Composition
metadata:
  name: compositepostgresqlinstances.aws.database.example.org
  labels:
    provider: aws
    guide: quickstart
    vpc: default
spec:
  writeConnectionSecretsToNamespace: crossplane-system
  compositeTypeRef:
    apiVersion: database.example.org/v1alpha1
    kind: CompositePostgreSQLInstance
  resources:
    - base:
        apiVersion: database.aws.crossplane.io/v1beta1
        kind: RDSInstance
        spec:
          forProvider:
            region: us-east-1
            dbInstanceClass: db.t2.small
            masterUsername: masteruser
            engine: postgres
            engineVersion: "9.6"
            skipFinalSnapshotBeforeDeletion: true
            publiclyAccessible: true
          writeConnectionSecretToRef:
            namespace: crossplane-system
      patches:
        - fromFieldPath: "metadata.uid"
          toFieldPath: "spec.writeConnectionSecretToRef.name"
          transforms:
            - type: string
              string:
                fmt: "%s-postgresql"
        - fromFieldPath: "spec.parameters.storageGB"
          toFieldPath: "spec.forProvider.allocatedStorage"
      connectionDetails:
        - fromConnectionSecretKey: username
        - fromConnectionSecretKey: password
        - fromConnectionSecretKey: endpoint
        - fromConnectionSecretKey: port
```

安装这两个 manifest：

```
$ kubectl apply -f xrd.yaml && kubectl apply -f composition.yaml
```

现在你能看到一个新的 XRC 被创建出来：`postgresqlinstances.database.example.org`。用它来创建一台 AWS RDS 实例。

```
// xr.yaml
apiVersion: database.example.org/v1alpha1
kind: PostgreSQLInstance
metadata:
  name: my-db
  namespace: default
spec:
  parameters:
    storageGB: 20
  compositionSelector:
    matchLabels:
      provider: aws
      vpc: default
  writeConnectionSecretToRef:
    name: db-conn
```

`$ kubectl apply -f xr.yaml`

这会创建一台 RDS PostgreSQL 实例。同理，你可以为 GCP CloudSQL 准备另一个 Composition，并修改上面 manifest 里的 `compositionSelector` 字段来创建对应的 XR。

> 💡 **译注**：为什么要有 XRC（Claim）这一层，而不是直接让用户创建 XR？根因是权限与命名空间。XR 是集群作用域的，创建它等于在集群级写入对象，通常只有平台团队有权限；而业务团队按惯例只能在各自的 namespace 里操作。Claim 就是「命名空间级的申请单」：用户在 `default` 里建 Claim，Crossplane 在集群级替他建出对应的 XR，再把连接信息回填成同 namespace 的 Secret。同时也解释了一个细节——XRD 里的 `connectionSecretKeys` 和 Composition 里的 `connectionDetails` 必须对得上，否则 Claim 拿不到 `username` / `password` 这些字段。

## 创建控制平面

如我们所见，Crossplane 帮助你在云资源、事实上是任何 API 之上构建自定义资源。用 XRD、Composition 和 XRC 来构建带有必要抽象与约束的控制平面，这是非常好的做法。

下图展示了一个例子：基础设施运维如何让别人创建他们自己的数据库实例，而这些实例挂在他们并不掌控的 VPC 上。

这幅图里，一个 VPC 位于集群作用域。同在集群级的还有两个数据库 XRD，各自提供一个 claim。其他用户于是可以用命名空间作用域的 XRC 创建自己的数据库 XR，同时仍然引用那个 VPC。集群作用域上可以有多个配置不同的 XRD，让用户从中挑选；也可以有面向不同云厂商、用于满足这些 XRD 的不同 Composition。

这样定义好的资源定义可以被打包并作为 configuration 分发。你可以进一步阅读 Crossplane CLI 如何帮你做到这点。

## 结语

Crossplane 让你用 Kubernetes API 准备基础设施。更进一步，它让你在任何 API 之上构建自定义抽象与约束。这使它成为构建单一控制平面以管理多云的一个出色工具。

*希望这篇文章能给你使用 Crossplane 的一个良好起点。我们一直很乐意与做云原生技术的同行交流，可以通过 [Twitter](https://twitter.com/infracloudio) 与 [LinkedIn](https://www.linkedin.com/company/infracloudio) 联系我们。*

---

## 总结

- Crossplane 的价值不在「能用 YAML 建 RDS」，而在它把自己实现成了一个可编程的控制平面框架：XRD 定义新的 API 形状，Composition 定义实现方式，Claim 定义自助入口。
- 判断该暴露什么参数的准则是「业务方真的需要做决定吗」：本文的示例只放出 `storageGB`，region、实例规格、引擎版本全部在 Composition 里写死，运维仍然握有变更权。
- Composition 的 `patches` 是这套机制的关键连接点：`metadata.uid` 用作 Secret 名后缀保证唯一，`spec.parameters.storageGB` 映射到 `allocatedStorage`，抽象与具体实现就在这一处对齐。
- 一 XR 多 Composition 是「多云可移植」的真实含义——它不是自动迁移，而是同一份 Claim 通过 `compositionSelector` 的 label 匹配到不同厂商的实现。
- 容易踩的坑：XRC 是命名空间级的而 XR/XRD 是集群级的，权限模型要按这个边界设计；provider 的凭据通过 Secret + ProviderConfig 传递，Secret 要放在 provider 能读到的 namespace。
- 这套做法的边界在于 reconcile 的语义：你在 Claim 里声明期望状态，实际资源的漂移由 controller 持续收敛，所以「手工去控制台改一下」会被覆盖回来——这既是优点也是运维习惯需要改变的地方。
