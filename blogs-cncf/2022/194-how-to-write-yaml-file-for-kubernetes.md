# 如何为 Kubernetes 编写 YAML 文件？

> 原文标题：How to write YAML file for Kubernetes?
> 原文链接：https://www.cncf.io/blog/2022/03/03/how-to-write-yaml-file-for-kubernetes/
> 发布日期：2022-03-03
> 原文作者：Ben Hirschberg

---

## 核心要点

- 一个 Kubernetes 对象的 YAML 只有四个必填字段：`apiVersion`、`kind`、`metadata`、`spec`，四者的关系是「选 API 组 → 选对象类型 → 定身份 → 写期望状态」。
- `apiVersion` 决定了 `spec` 里能写哪些字段：`v1` 覆盖核心对象，`apps/v1` 提供 Deployment、ReplicaSet 等能力，同一个对象在不同 API 版本下的 spec 可能不同。
- YAML 与 JSON 在 Kubernetes 配置上可互换，但 YAML 更紧凑、可读性更好，还能把相关对象合并进一个文件，减少文件数量。
- 凭证不要写成 YAML 里的明文变量，应使用 `Secret` 对象（默认类型 `Opaque`，另有 `kubernetes.io/service-account-token`）配合密钥管理工具，Pod 通过 `metadata` 里的名字引用它。
- 硬编码的值会让「同一份 YAML 部署到多个区域」变成复制粘贴，解决办法是模板化：最基础的是占位符加 `sed`，更方便的是 Helm。

## 导读

这是一篇写给刚接触 Kubernetes 的人的入门文章，回答的是「这些缩进和字段到底在说什么」。作者按四个必填字段逐层拆解对象定义，再把话题推到工程实践：版本化、Secret 管理、模板化。文章不深，但把「声明式配置为什么可扩展」这件事讲清楚了——因为字段是结构化的，你才能复用、才能模板化、才能让工具去校验。读完你能独立写出一个合法 Pod YAML，并知道下一步该学什么（Helm、Secrets 管理），也能认出原文示例里那处缩进错误。

---

尽管 [Kubernetes](https://www.armosec.io/glossary/kubernetes/) 越来越流行，它的学习曲线依然陡峭，这使采用这项技术变得困难。那些跨不过最初这道坎的人，往往就被留在了快节奏的软件开发领域之外。

本文介绍用于 Kubernetes 对象配置的 YAML 文件。YAML 提供了一种以声明式方式配置 Kubernetes 应用的手段，而这些声明式文件让你能有效地扩展和管理应用。如果不理解 Kubernetes 对象配置的基础，就很容易掉进「应用在跑，但你其实不知道它为什么这么跑」的陷阱。

需要注意的是，YAML 和 JSON 在 Kubernetes 配置上可以互换使用。然而，尽管 YAML 在某些情况下被认为更难写，它却紧凑得多。考虑到大型应用要管理的 YAML 文件数量，这是巨大的优势。

总体而言，YAML 更友好，其紧凑的特性让你可以[把相关的 Kubernetes 对象放在一起](https://github.com/kubernetes/examples/blob/master/guestbook/all-in-one/guestbook-all-in-one.yaml)，减少所需文件的数量。这是因为 YAML 的设计目标是提升可读性并提供更完整的信息模型。可以简单地把它看作 JSON 的演进。

## Kubernetes 中的 YAML

要开始为 Kubernetes 使用 YAML，我们先过一遍 YAML 的基本结构类型，见下表：

|  |  |  |
| --- | --- | --- |
| Key/Field-Value Pair | List | Map |
| app: redis role: replica tier: backend | containers:    – name: webserver1 – name: database-server – name: rss-reader | containers:    – name: webserver1       image: nginx:1.6       ports:         – containerPort:80    – name: database-server       image: mysql-3.2       ports:         – containerPort:3306    – name: rss-reader       image: rss-php-nginx:2.8       ports:         – containerPort:86 |

为 Kubernetes 编写 YAML 文件时，有四个必填字段必须出现：APIVersion、Kind、Metadata 和 Specifications。

{{< figure src="/images/posts/cncf/194-how-to-write-yaml-file-for-kubernetes/01-four-required-fields.svg"
    caption="四个必填字段的关系：apiVersion 决定可用的 API 组与版本，kind 决定对象类型，metadata 定义对象身份，spec 才描述期望状态；后者的合法字段由前两者共同约束。" >}}

### apiVersion

该字段指明用哪个 API 来创建所定义的 Kubernetes 对象。Kubernetes 提供多种 API，让你能创建不同的 Kubernetes 对象。例如 *apiVersion: v1* 包含许多核心对象。

*apiVersion: v1* 通常被视为 Kubernetes 的第一个稳定版本。另一个常用的 APIVersion 是 *apps/v1*，它承接了 *v1* 中的对象，并提供 Deployment 和 ReplicaSet 这类关键功能。

因此，在我们的 YAML 文件里，定义 APIVersion 可以写成：

```
apiVersion: v1
```

### kind

*kind* 让你指定要定义哪种类型的 Kubernetes 对象。你在这个字段中指定的对象，会与你之前指定的 *apiVersion* 相关联，因为正是 APIVersion 字段让你能访问不同类型的对象及其具体定义。可定义的对象类型包括 pod、service 和 DaemonSet。

所以，要定义一个 pod 对象，在指定 apiVersion 之后，我们会这样指定 kind 字段：

```
apiVersion: v1
kind: pod
```

### metadata

在指定了要定义的对象类型之后，*metadata* 字段提供该对象的独特属性。这可能包括 *name*、*uuid* 和 *namespace* 字段。为这些字段指定的值给对象提供了上下文，其他对象可以引用它们。所以，这个字段让我们能指定对象的标识属性。

例如，如果我们在构建一个 spring 应用，我们的 pod 可以有以下 name 值：

```
apiVersion: v1
kind: Pod

metadata:
    name: spring-pod
```

### spec

spec 字段让我们定义对所构建对象的期望。它由定义该对象运行方式的所有键值对组成。和对象本身一样，对象的规格取决于此前指定的 apiVersion。因此，不同的 APIVersion 可能包含同一个对象，但可定义的 spec 很可能不同。

继续我们构建 spring 应用 pod 对象的例子，spec 字段可能像下面这样：

```
apiVersion: v1
kind: Pod

metadata:
    name: spring-pod

    containers:
    – image: armo/springapp:example

spec:
      name: spring-app

      ports:
      – containerPort: 80

        protocol: TCP
```

在上面的最终示例文件里，我们使用 API v1 创建了一个 Pod 对象，命名为 spring-pod。按规格，我们将使用的端口是 80，使用的镜像是 armo/springapp:example。

下图对比了同样的配置在 JSON 与 YAML 中的样子。可以看到，YAML 简洁、可读得多。

图 1：JSON 与 YAML 对比

> 💡 **译注**：上面这段示例的缩进在原文里就是错的——`containers` 被写进了 `metadata` 下面，而 `spec` 里反而出现了属于容器的 `name` 与 `ports`。这不是排版事故而是理解偏差的典型症状：`metadata` 只放身份（name/namespace/labels），`spec` 才放期望状态（containers/ports/image）。正确的结构是 `spec.containers[]` 里包含 `- name`、`image`、`ports`。判断依据很简单：用 `kubectl apply --dry-run=server -f x.yaml` 跑一遍，缩进错位会立刻被 API Server 拒掉；更早一步可以用 `kubectl explain pod.spec.containers` 查字段该挂在哪一层。

# 管理 YAML 文件的策略

现在我们已经写好了 Kubernetes YAML 文件，接下来看一些进一步加速构建 Kubernetes 应用的策略。

### YAML 版本化

如前所述，使用 YAML 字段让你能以声明式方式管理 Kubernetes 应用。这些 YAML 文件可以存放在一个公共目录里，用 *kubectl apply -f <directory>* 一次性应用。

这相当简单。然而，随着应用演进、Kubernetes 对象定义发生变更，你就必须考虑当前部署的是哪个版本、哪次变更。这是因为没有版本化，你可能无法回滚到之前的镜像，而那些镜像可能比当前的新镜像更稳定。

处理 YAML 版本化有几种方式，复杂度和管理难度各异。可以只是在 YAML 里打简单的 tag，配合手动执行 kubectl 命令；也可以引入 [Helm](https://helm.sh/) 这类专门工具。逐一详述超出本文范围，但值得强调：版本化是一项重要的实践。

### 管理 Secret

在应用的生命周期中，你可能需要使用机密数据来支撑其功能，包括密码、用户信息，甚至信用卡信息。

在定义 Kubernetes 对象时，你可以把这些数据作为变量直接放进 YAML 文件。但这可能导致严重的安全疏漏，也增加了数据落入错误之手的可能性。因此，建议使用 Kubernetes 提供的 [Secret 对象](https://kubernetes.io/docs/concepts/configuration/secret/)以及[密钥管理工具](https://www.armosec.io/blog/revealing-the-secrets-of-kubernetes-secrets/)。

使用 Secret 对象时，Pod 必须引用该 Secret。这就是我们用 metadata 字段的地方：Pod 会使用 Secret 的 name 字段，而 Secret 对象的名称必须是一个合法的 [DNS 子域名](https://kubernetes.io/docs/concepts/overview/working-with-objects/names#dns-subdomain-names)。

下面是一个定义好的 Secret 对象示例：

```
apiVersion: v1
kind: Secret
metadata:
  name: mysecret
type: Opaque
data:
  username: YWRtaW4=
  password: MWYyZDFlMmU2N2Rm
```

务必注意 [Secret 类型](https://kubernetes.io/docs/concepts/configuration/secret/#service-account-token-secrets)。上面的例子里，我们把 Secrets 的类型指定为 Opaque。这是 Secret 对象的默认类型。另一种 Secret 类型是 kubernetes.io/service-account-token，用于存储服务账号标识令牌。

关于[如何在 Kubernetes 中管理 secret](https://www.armosec.io/blog/revealing-the-secrets-of-kubernetes-secrets/) 的更多详细信息，可以在 ARMO 的资源中找到。

> 💡 **译注**：`data` 下的 `YWRtaW4=` 是 base64，不是加密——`echo YWRtaW4= | base64 -d` 直接得到 `admin`。Secret 对象默认只是「不明文写在 YAML 里」，任何能 `kubectl get secret` 的人都能解出来。真正的隔离来自 RBAC 与 etcd 加密（EncryptionConfiguration），生产上还应考虑 External Secrets、Sealed Secrets 这类方案，让密钥根本不进 Git。

### YAML 模板化

YAML 模板化的目标是通过在 Kubernetes 应用之间复用 YAML 文件，减少我们需要编写和管理的文件数量。例如，考虑下面这个 pod 定义：

```
apiVersion: v1
kind: Pod
metadata:
  name: spring-pod
spec:
  containers:
  – image: armo/springapp:example
    name: spring-app
    env:
    – name: eu-west-1
      value: postgres://db_url:5432
```

这个 pod 将位于 eu-west-1 区域。然而，如果我们要为美国客户部署到 us-west-1，由于用的是硬编码值，就得写一个新的 YAML 文件。

这个问题的解法是 YAML 模板化，它让我们能用不同的值复用同一个 YAML 文件。YAML 模板化有几种做法，但最基础的方法是查找替换——我们在 YAML 文件里用占位符替代具体值。

所以，沿用原来的例子，我们会在 env 字段下使用占位符：

```
apiVersion: v1
kind: Pod
metadata:
  name: spring-pod
spec:
  containers:
  – image: armo/springapp:example
    name: spring-app
    env:
    – name: ENV
      value: %DEPLOYMENT_ENV%
```

借助 bash 里的 sed，我们可以在 YAML 文件被处理之前查找并替换这些值。然而这是最基础、最不方便的做法，因为你需要手工硬编码占位符。

更方便的做法是借助 [Helm](https://helm.sh/docs/chart_template_guide/) 这类工具来构建和管理模板。

# 结语

得益于 YAML 的结构方式和设计目标，它是 Kubernetes 配置的最佳方案。更高的可读性和简洁的结构，让你能扩展 Kubernetes 配置而不至于迷失在成堆的配置文件里。

此外，理解了如何以声明式方式构建 Kubernetes 应用，我们也就理解了应用「怎么跑」以及「为什么这么跑」的机理。思考 YAML 模板化这类进阶能力，有助于简化定义和构建 Kubernetes 应用的过程。

---

## 总结

- **四字段是骨架，缩进是语义。** `apiVersion` 与 `kind` 决定了 `spec` 的合法字段集，`metadata` 只负责身份；把 `containers` 挂到 `metadata` 下是初学者最常见的错误，`kubectl explain` 与 `--dry-run=server` 是两个最快的自检手段。
- **YAML 优于 JSON 的实质是「可合并与可读」。** Kubernetes 两种都接受，但 YAML 让你把 Deployment、Service、ConfigMap 收进一个文件，也让人能在 diff 里看出改了什么——这对 GitOps 流程是刚需。
- **Secret 的默认保证比多数人以为的弱。** `data` 只是 base64，真正的防护是 RBAC + etcd 加密；把 Secret 直接提交进仓库等于把密码公开。
- **模板化要尽早决定，但不必一开始就上 Helm。** 单环境时占位符加 `sed` 够用；一旦出现环境矩阵（多区域、多集群），硬编码的复制粘贴成本会指数上升，这时才值得引入 Helm 的 values 分层。
- **本文的边界：** 讲的是「单个对象的写法」和三条实践建议，没有涉及 Kustomize、CRD、admission 校验等更靠后的主题；示例里的缩进错误也提醒读者，入门材料本身需要被验证。
