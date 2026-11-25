# kustomize 简介：无需模板的 Kubernetes 配置定制

> 原文标题：Introducing kustomize; Template-free Configuration Customization for Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/05/29/introducing-kustomize-template-free-configuration-customization-for-kubernetes/
> 发布日期：2018-05-29

---

## 核心要点

- Google 发布 `kustomize`，作为 SIG-CLI 的子项目，用纯声明式方式定制 Kubernetes 配置，完全不引入模板语言。
- 定制的载体是 `kustomization.yaml`：工具读取它和它引用的资源文件，把**完整**的资源直接输出到 stdout。
- 复用模型是 base + overlay：base 声明各变体共享的资源与公共定制，overlay 只声明差异。
- 差异用 patch 表达（如只写 `replicas: 100` 的部分 Deployment 声明），而不是 `{参数名, 值}` 元组，因此可以脱离上下文单独校验。
- 所有产物都是普通 YAML，可以用 Kubernetes 生态既有的工具校验和处理，不需要为模板另造一套工具链。

## 导读

多环境部署 Kubernetes 应用时，最朴素的做法是复制一份 YAML 再各自改，代价是一旦上游改进就没法合并；换参数化模板，则等于在 Kubernetes API 之上再造一门语言，参数爆炸后反而看不出差异。kustomize 走的是第三条路：配置仍然是 Kubernetes API 对象的 YAML，定制通过 overlay 与 patch 叠加，差异只写在需要改的那几个字段上。这篇文章用 CMS + 数据库、开发/预发/生产多变体的例子，说明了 base/overlay 的目录结构与 `kustomize build` 的工作方式，也解释了为什么「patch 是带上下文的」比「模板参数」更好维护。

---

如果你在跑 Kubernetes 环境，那么很可能已经定制过 Kubernetes 配置——你复制了一些 API 对象的 YAML 文件，改到符合自己的需要。

但这种做法有代价：很难回到源材料，把上游后来做的改进合并进来。今天 Google 宣布 [**kustomize**](https://github.com/kubernetes-sigs/kustomize)，一个作为 [SIG-CLI](https://github.com/kubernetes/community/tree/master/sig-cli) [子项目](https://github.com/kubernetes/enhancements/blob/master/keps/sig-cli/2377-Kustomize/README.md) 贡献的命令行工具。它提供了一种全新的、纯粹的**声明式**配置定制方式，并且遵循、利用了大家熟悉的、经过精心设计的 Kubernetes API。

来看一个常见场景。你在互联网上某处找到了某人给内容管理系统写的 Kubernetes 配置，它是一组包含 Kubernetes API 对象 YAML 描述的文件。接着，在公司的某个角落你找到了一个为这套 CMS 做后端支撑的数据库配置——你偏好这个数据库，因为你很熟悉它。

你想把两者用在一起。进一步，你还想定制这些文件，让属于自己的资源实例带上一个标签，以便和同一集群里做同样事情的同事区分开。你还想给 CPU、内存和副本数设置合适的值。

此外，你还需要整套配置的**多个变体**：一个小的变体（就计算资源而言）用于测试与实验，一个大的变体用于对外服务生产用户。同样地，其他团队也会想要他们自己的变体。

这就引出一连串问题。你是把配置复制到多个位置、然后各自独立编辑吗？如果有几十个开发团队、每个团队都需要这套技术栈略微不同的变体，怎么办？他们共享的那部分配置，你如何维护和升级？使用 **kustomize** 的工作流为这些问题提供了答案。

## 定制即复用

Kubernetes 配置不是代码（作为 API 对象的 YAML 描述，更严格地说它们是数据），但配置的生命周期与代码的生命周期有许多相似之处。

你应该把配置放进版本控制。配置的**所有者**不一定是配置的**使用者**。配置可能作为更大整体的一部分被使用。使用者会想把配置**复用**到不同目的上。

与代码复用一样，配置复用的一种做法是把配置整个复制下来、再定制这份副本。和代码一样，一旦切断了与源材料的联系，就很难再从源材料的持续改进中受益。在团队多、环境多、各自持有不同变体的情况下，这种做法的后果是：一次本该简单的升级会变得无从下手。

另一种复用做法是把源材料表达成参数化模板。由工具处理模板——执行其中的内嵌脚本、把参数替换成期望的值——生成配置。复用来自用不同的值集套同一个模板。这里的挑战在于：模板和值文件不是 Kubernetes API 资源的描述，它们必然是包在 Kubernetes API 外面的新东西、一门新语言。它们确实可以很强大，但也带来了学习成本和工具成本。不同团队想要的改动各不相同——于是几乎每一个能写进 YAML 文件的字段都会变成一个需要赋值的参数。结果是值集变得很大，因为所有（没有可信默认值的）参数都必须被显式指定以便替换。这就违背了复用的目标之一——让变体之间的差异保持在很小的规模、在不需要完整资源声明的情况下也容易看懂。

## 配置定制的新选项

对比一下 **kustomize**：工具的行为由写在一个名为 `kustomization.yaml` 的文件里的声明式描述决定。

**kustomize** 程序读取该文件以及它引用的 Kubernetes API 资源文件，然后把完整的资源输出到标准输出。这份文本输出可以继续交给其他工具处理，也可以直接流给 **kubectl** 应用到集群。

举例来说，如果当前工作目录下有一个 `kustomization.yaml`，内容为

```
   commonLabels:
     app: hello
   resources:
   - deployment.yaml
   - configMap.yaml
   - service.yaml
```

以及它提到的三个资源文件，那么运行

```
kustomize build
```

会输出一段 YAML 流，其中包含给定的三个资源，并且给每个资源都加上了公共标签 `app: hello`。

类似地，你可以用 *commonAnnotations* 字段给所有资源加注释，用 *namePrefix* 字段给所有资源名加公共前缀。这种简单却常见的定制只是开始。

更常见的用例是：你需要一组公共资源的多个变体，例如 *development*、*staging* 和 *production* 三个变体。

为此，**kustomize** 支持 *overlay* 与 *base* 的概念。两者都用 kustomization 文件表示。base 声明各变体共享的东西（既有资源，也有对这些资源的公共定制），overlay 则声明差异。

下面这个文件系统布局，用来管理某个集群应用的 *staging* 与 *production* 变体：

```
   someapp/
   ├── base/
   │   ├── kustomization.yaml
   │   ├── deployment.yaml
   │   ├── configMap.yaml
   │   └── service.yaml
   └── overlays/
      ├── production/
      │   └── kustomization.yaml
      │   ├── replica_count.yaml
      └── staging/
          ├── kustomization.yaml
          └── cpu_count.yaml
```

文件 `someapp/base/kustomization.yaml` 指定了公共资源，以及对这些资源的公共定制（例如它们都会获得某个标签、名字前缀和注释）。

`someapp/overlays/production/kustomization.yaml` 的内容可以是

```
   commonLabels:
    env: production
   bases:
   - ../../base
   patches:
   - replica_count.yaml
```

这个 kustomization 指定了一个 *patch* 文件 `replica_count.yaml`，其内容可以是：

```
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: the-deployment
   spec:
     replicas: 100
```

patch 是一个部分资源声明，这里是对 `someapp/base/deployment.yaml` 中 deployment 的 patch，只修改 *replicas* 数量以应对生产流量。

作为一个部分 deployment 描述，patch 有清晰的上下文和目的，即使脱离其余配置单独阅读也能被校验。它不只是一个脱离上下文的 *{参数名, 值}* 元组。

要为 production 变体生成资源，运行

```
kustomize build someapp/overlays/production
```

结果会以完整资源的形式打印到 stdout，可以直接应用到集群。staging 环境由一条类似的命令定义。

下图示意 base/overlay 的组织方式与构建路径：

{{< figure src="/images/posts/kubernetes/215-introducing-kustomize-template-free-configuration-customization-for-kubernetes/01-base-overlay.svg"
    caption="base 定义共享资源与公共定制，overlay 只叠加差异 patch；kustomize build 把两者合成完整 YAML 输出，交给 kubectl 应用。" >}}

> 💡 **译注**：为什么 patch 比模板参数更好维护？关键在于「上下文」。模板里的 `replicas: {{ .replicas }}` 只说明「这里要一个数」，读者无从判断这个数属于哪个对象、哪个字段、取值范围是什么；而 patch 本身就是一段合法的 Deployment 片段，`kind: Deployment`、`name: the-deployment`、`spec.replicas` 都在，因此它既可以单独做 schema 校验，也能在 code review 时被直接读懂。kustomize 把「差异」变成了可验证的数据，而不是散布在值文件里的匿名变量。

## 小结

有了 **kustomize**，你可以只用 Kubernetes API 资源文件来管理任意数量的、各自定制的 Kubernetes 配置。**kustomize** 使用的每一个产物都是普通 YAML，可以当作普通 YAML 来校验和处理。kustomize 倡导 fork/modify/rebase 的[工作流](https://github.com/kubernetes-sigs/kustomize/blob/1dd448e65c81aab9d09308b695691175ca6459cd/docs/workflows.md)。

想上手的话，可以试试 [hello world](https://github.com/kubernetes-sigs/kustomize/blob/master/examples/helloWorld) 示例。想参与讨论和反馈，请加入[邮件列表](https://groups.google.com/forum/#!forum/kustomize)或[提交 issue](https://github.com/kubernetes-sigs/kustomize/issues/new)。欢迎 pull request。

---

## 总结

- kustomize 解决的是「同一份配置的多个变体如何共同演进」：base 持有共享部分，overlay 只写差异，上游改进可以通过 rebase 回流，而不是靠人工比对副本。
- 它刻意不引入模板语言：定制产物仍然是合法的 Kubernetes API 资源，因此 `kubectl`、schema 校验、既有 YAML 工具全部继续可用。
- 选择点在于差异的**表达形式**。`{参数名, 值}` 与具体字段失去联系，patch 则保留 `kind`/`name`/`spec` 上下文，可独立校验、可读性更好。
- `kustomize build` 只做一件事：把目录树合成完整资源打到 stdout，因此它天然能嵌进任何 CI 流水线，也可以 `| kubectl apply -f -`。
- 适用边界是没有跨对象逻辑编排的场景；需要条件分支、循环、外部查询时，仍要借助 Helm 或更完整的模板化工具。
