# 认识 Tanka：我们部署到 Kubernetes 的方式

> 原文标题：Introducing Tanka, Our Way of Deploying to Kubernetes
> 原文链接：https://grafana.com/blog/introducing-tanka-our-way-of-deploying-to-kubernetes/
> 发布日期：2020-01-10

---

## 核心要点

- YAML 的问题是设计来「表示数据」而非「生成数据」：只能复制粘贴、充满样板、没有抽象/变量/循环/条件。
- Helm 用字符串模板补参数，但模板引擎完全不懂 YAML 语法，可能产出非法文档；且不可扩展、抽象能力弱、资源藏在远端 Chart 里。
- Tanka 用 Jsonnet（JSON 的超集）生成 Kubernetes 资源，是 `ksonnet` 的从零重写，而非 fork。
- 相对 `ksonnet` 去掉了 `Components` / `Prototypes` / `Parts` / `Packages` / `Parameters` 这套概念，改用原生 Jsonnet 的 `import` 与深合并。
- 工具链分工明确：`jsonnet-bundler` 管依赖安装，`kubectl` 管与集群通信，Tanka 自己只负责 `show` / `diff` / `apply`。
- 环境（environment）与命名空间 + 集群绑定，防止把配置 apply 到错误的地方；最终产物就是 Jsonnet 转出的 YAML，管道给 `kubectl`。

## 导读

这篇是 Tanka 的发布公告，回答的是「Grafana Labs 为什么不用 Helm、改用 Jsonnet 生成 Kubernetes 配置」。作者先把 YAML 与 Helm 的短板逐条拆开——重复、样板、无抽象、字符串模板的脆弱性——再说明一个合格工具该满足什么，最后落到 Tanka 的设计取舍：不用 `Charts` 这类抽象、把依赖和 apply 交给现成工具。读完你能判断自己的团队是否值得从 Helm 迁移到 Jsonnet 路线，以及 Tanka 相比已停维护的 `ksonnet` 简化了什么。

---

[YAML 很烂](#又一个放错位置的语言)！这篇博客会解释为什么现有工具几乎都没能缓解这份痛苦，以及我们 Grafana Labs 用新项目 Tanka 做了什么。

## TL;DR

1. YAML 和 Helm 都有[各自的短板](#模板来救场等等什么)，这让它们不适合我们的需求。
2. [Jsonnet](https://jsonnet.org) 是一门有趣的语言，能解决其中大部分问题。
3. [Grafana Labs](/?pg=introducing-tanka-our-way-of-deploying-to-kubernetes&plcmt=in-text) 创造了 [Tanka](https://tanka.dev)，用来把 Jsonnet 用在 Kubernetes 上（也是已停止维护的 `ksonnet` 项目的替代）。
4. 跟着[教程](https://tanka.dev/tutorial/overview)看看它怎么用。
5. 去 <https://github.com/grafana/tanka> 看看，然后回来告诉我们用得怎么样！

## 又一个放错位置的语言

其实——YAML 本身一点也不坏。它是表达软件配置最好的语言之一——比如数据库连接信息、TLS 参数之类。

但 Kubernetes 这种复杂工具需要强大的方案，而 YAML 不是，因为它的设计目标是表示数据，不是生成数据：

**1. 重复：** 如果同一份信息在多处需要（比如 `dev` 和 `prod` 环境），YAML 能提供的只有复制粘贴这些行。这会让你本应相同的资源之间出现讨厌的漂移。

**2. 样板：** 因为你要手写整个 API 对象，很快就会面对一堵 YAML 墙，根本没法快速看出哪些是真正重要的。

**3. 静态：** YAML 不是动态语言；它不懂抽象、变量、循环、条件，以及我们喜爱并赖以保持代码整洁可维护的那些编程语言特性。

## 模板来救场……等等，什么？

试图改善 YAML 处境的最知名项目是 [Helm](https://helm.sh/)。它的思路理论上极其简单：与其你复制 YAML 再改参数，不如让计算机来复制 YAML 并填入参数。

不幸的是，Helm 引入了新的痛点：

**1. 字符串模板：** Helm 在 YAML 文档里嵌入特殊语法，指示计算机如何插入参数。但 YAML 语法非常脆弱（依赖缩进之类），这会变成噩梦，因为[模板引擎对 YAML 语法连最基础的了解都没有](http://leebriggs.co.uk/blog/2019/02/07/why-are-we-templating-yaml.html)，完全可能产出语法非法的文档。

**2. 不可扩展：** Chart 的定制只能依赖作者已经开放的替换点。如果我想改一个 `PersistentVolumeClaim` 的存储请求量，而 Chart 作者忘了把它暴露成参数，我就必须 fork 整个 Chart。

**3. 抽象能力弱：** Helm 不允许你构建比字符串替换更高层的抽象。像「根据一个 `Deployment` 生成整个 `Service`」这样的辅助工具无法实现。

**4. 复杂：** 用户能看到的永远只有 `values.yml`。真正的资源在很远的地方（甚至不在本地文件系统上），而且是被模板语句搞乱的 YAML。想知道某个 `Deployment` 从哪来？你得去 GitHub 找到 Chart 的源码，翻开几个文件才能找到。

## 需要新工具吗？

一个能做到以下几点的工具，或许就是答案：

**1. 可复用：**

- 复用项目其他部分的代码，比如引用和 import，应该是可行的。
- 如果公共代码能（在 GitHub 上）共享并被其他项目使用，但只共享需要的部分，那就更好了。

**2. 简洁的语法：** 不应该要求人去记住那些本来就是写给计算机看的 API 对象。工具可以提供工具函数，替我们生成样板。

## Jsonnet 数据模板语言

幸运的是，存在一门叫 [Jsonnet](https://jsonnet.org) 的语言，提供了我们想要的大部分功能。Jsonnet 是 JSON 的超集，所以语法接近我们从 YAML 熟悉的写法。但更重要的是，这门语言支持抽象、算术、条件等等。

在 Jsonnet 里，创建一个 `Deployment` 可以简洁到这样：

```
import "k.libsonnet" +
{
  local deploy = $.apps.v1.deployment,
  local container = $.core.v1.container,
  grafana: deploy.new(
    name="grafana",
    replicas=1,
    containers=[
      container.new("grafana", "grafana/grafana")
    ]
  )
}
```

更多细节可以看[语言概览](https://tanka.dev/jsonnet/overview)。

现已停止维护的 [`ksonnet`](https://github.com/ksonnet/ksonnet) 项目开创了把 Jsonnet 用于 Kubernetes 的思路，也启发了我们把它推得更远。

> 💡 **译注**：Jsonnet 和 Helm 的根本差别在于「什么时候求值」。Helm 是文本替换：先把模板字符串拼出来，再交给 YAML 解析器，模板里任何一处缩进错误都会在解析阶段炸掉，而报错信息通常指向解析后的行列，跟模板行号对不上。Jsonnet 是先求值成数据结构（对象、数组），序列化才是最后一步，所以类型错误、缺字段在求值阶段就能报出来，且产物一定是合法 JSON/YAML。代价是团队要学一门语言、要接受「配置即代码」带来的 review 方式变化——配置的 diff 变成代码的 diff。

{{< figure src="/images/posts/grafana/324-introducing-tanka-our-way-of-deploying-to-kubernetes/01-pipeline.svg" caption="Tanka 的工作流：Jsonnet 求值成 JSON，再由 Tanka 转成 YAML 交给 kubectl；依赖由 jsonnet-bundler 拉取，环境绑定到具体集群的命名空间。" >}}

## 介绍 Tanka

我们很高兴介绍 [Tanka](https://tanka.dev)，我们用来管理 Kubernetes 的开源项目。

Tanka 和 `ksonnet` 非常相似；不过它不是 fork，而是从零重写。这让我们能专注于只提供重要的部分：主工作流（`show`、`diff`、`apply`）还在，环境（environments）仍然是一等公民。

`Components`、`Prototypes`、`Parts`、`Packages`、`Parameters` 这些概念上的开销不见了，取而代之的是朴素的 Jsonnet [`import`](https://tanka.dev/jsonnet/overview#imports) 与[深合并](https://tanka.dev/jsonnet/overview#merging)。此外，安装库的工作交给 [`jsonnet-bundler`](https://github.com/jsonnet-bundler/jsonnet-bundler)，而与集群通信则用久经考验的 `kubectl`。

## 亮点

**1. 丰富的抽象：** Jsonnet（因而 Tanka）允许在多个层次上做抽象。

- 通过使用**变量**以及对这些变量的**引用**。
- **[Import](https://tanka.dev/jsonnet/overview#imports)** 让代码可以分散在多个文件里。
- **[函数](https://tanka.dev/jsonnet/overview#functions)** 可以做额外计算，例如[为给定的](https://github.com/grafana/jsonnet-libs/blob/f8a06bd7de550bd73921526a040f0db465133059/ksonnet-util/kausal.libsonnet#L218-L235) [`Deployment`](https://github.com/grafana/jsonnet-libs/blob/f8a06bd7de550bd73921526a040f0db465133059/ksonnet-util/kausal.libsonnet#L218-L235) [创建一个](https://github.com/grafana/jsonnet-libs/blob/f8a06bd7de550bd73921526a040f0db465133059/ksonnet-util/kausal.libsonnet#L218-L235) [`Service`](https://github.com/grafana/jsonnet-libs/blob/f8a06bd7de550bd73921526a040f0db465133059/ksonnet-util/kausal.libsonnet#L218-L235)。

**2. 环境感知：** Tanka 里的配置与某个具体集群里的某个命名空间绑定，防止你把配置 apply 到错误的地方。

**3. 经过求值：** Jsonnet 编译器把 Jsonnet 转成 JSON 的方式是逐行求值，直到文件末尾。这保证了输出至少是合法 JSON，通常也就能顺带抓出逻辑错误。

**4. 对开发者友好：** Tanka 提供专门的库来创建 Kubernetes 对象（`Deployment`、`Container`、`Service` 等），这样你可以不再记 API，让计算机替你记。此外我们还能处理 selector 的 labels 等等！

**5. 非侵入式：** Tanka 不给你强加任何概念（比如 `Charts`）。你甚至可以从 Jsonnet 里 import 你现有的 `.yaml` 文件，然后就能跑。记住，Tanka 最终只是把 Jsonnet 转成 YAML，再管道给 `kubectl`。

## 光明的未来？

这取决于你！我们创造 Tanka 是为了解决自己的问题，但我们相信这些问题和你的很相似，因此每个人都能从这个项目受益。

想动手试试的话，就去[跟着教程](https://tanka.dev/tutorial/overview)详细了解它怎么用。

Tanka [在 GitHub 上开源](https://github.com/grafana/tanka)，我们欢迎所有贡献者。即使你不写代码，也可以试试这个工具，遇到问题回来反馈，让我们改进它。

我们正在积极开发新特性、修复和增强，[包括更好的打包支持](https://github.com/jsonnet-bundler/jsonnet-bundler/pull/63)、[已移除对象的垃圾回收](https://github.com/grafana/tanka/pull/131)、[Vault secrets](https://github.com/grafana/tanka/pull/105)，以及更多。

关注这个博客，会有更多分享 Tanka 技巧、诀窍和新特性的文章！

---

## 总结

- **要判断的是「生成配置」还是「表示配置」**：YAML 做好后者，做不好前者；一旦配置需要在 dev/prod 间重复、需要按条件裁剪，就该换生成式工具。
- **Helm 的软肋是文本层**：模板引擎不理解 YAML 结构，出错信息与模板行号错位；想要比字符串替换更高层的抽象（如由 `Deployment` 推导 `Service`），在 Helm 模型里没有位置。
- **Tanka 的边界很清晰**：不做包管理（交给 `jsonnet-bundler`）、不做集群交互（交给 `kubectl`）、不引入 `Charts` 概念，只做「Jsonnet → YAML → kubectl」这一段。
- **迁移成本在语言**：Jsonnet 是 JSON 超集，语法门槛不高，但团队要接受用代码 review 配置、用函数复用模板的工作方式；它也支持 `import` 现有 `.yaml`，可以渐进式接入。
- **注意 `ksonnet` 的教训**：Tanka 从零重写正是在摆脱 `ksonnet` 那套 `Components`/`Prototypes`/`Parameters` 的隐式约定——抽象层次越多，出问题时越难定位配置来自哪一行。
