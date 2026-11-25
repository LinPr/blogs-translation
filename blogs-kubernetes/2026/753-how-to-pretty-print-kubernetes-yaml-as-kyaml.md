# 如何把 Kubernetes YAML 格式化成 KYAML，以及为什么要这么做

> 原文标题：How to Pretty-Print Your Kubernetes YAML as KYAML and Why You'd Want To
> 原文链接：https://kubernetes.io/blog/2026/08/11/how-to-pretty-print-kubernetes-yaml-as-kyaml/
> 发布日期：2026-08-11
> 原文作者：Kashish Verma

---

## 核心要点

- KYAML 不是新语言，而是标准 YAML 的一个严格子集（方言）：凡是合法的 KYAML 都是合法的 YAML，现有解析器一行代码都不用改。
- 它把 YAML 里「可以自由选」的地方全部定死：值一律双引号、map 一律 `{}`、list 一律 `[]`、结构不再依赖缩进，因此 `country: NO` 不会再被当成布尔 `false`（Norway Bug）。
- 文件以一个 `---` 开头、紧接 `{`，以便一眼区分于纯 JSON；同时允许注释和尾逗号，这两点 JSON 做不到。
- 目前有三条产出路径：`kubectl -o kyaml`（1.34 Alpha，1.35+ Beta 默认开启门控但仍需 `-o kyaml`）、`sigs.k8s.io/yaml` 的 `yamlfmt`、以及 Google `yamlfmt` v0.21.0 起的 `kyaml` formatter。
- 没有任何计划把 KYAML 设为默认输出格式；想默认就用它，得靠 `kuberc` 配置 `--command get --option output=kyaml`。
- 采纳 KYAML 不需要迁移：任何版本的 `kubectl` 都能读 KYAML 输入，因为说到底它就是 YAML——这更像换一个更不容易出错的手写习惯。

## 导读

YAML 里那些「方便」的自由度，在写 Kubernetes 清单这件事上是纯负债：缩进错了语法依然合法但对象变了，不加引号的值会被悄悄转成别的类型，Helm 模板在外层操作缩进更是雪上加霜。KYAML 的思路不是发明新格式，而是把团队约定固化成语法上可校验的子集。这篇文章讲清 KYAML 到底改了什么、为什么这些改动能消灭那几类经典事故，并给出三条把它接进日常流程的具体做法。

---

YAML 多年来一直是编写 Kubernetes 清单的标准方式。你遇到的每个示例、教程和配置文件都是用 YAML 写的。问题不在于 YAML 是个糟糕的格式，而在于 YAML 给了你太多选择，而这些选择对编写 Kubernetes 清单来说并不都同样好。有些特性让文件更难读，有些容易被误用，还有些会导致令人意外的行为。

有意思的地方在于：Kubernetes 实际上并不需要其中大部分特性，它只依赖 YAML 的一个很小的子集。由此引出一个简单的问题：既然 Kubernetes 只需要 YAML 的一小部分，为什么不把这一部分*标准化*，把其余的都避开？于是 [SIG CLI](https://github.com/kubernetes/community/tree/main/sig-cli) 没有引入新的配置语言，而是引入了 **KYAML**——一种更严格、更一致的 YAML 写法。

## 什么是 KYAML？

***KYAML 是标准 YAML 的一个严格子集（或称「方言」），设计目标是让现有生态无需任何改动即可解析它，这一点在 [KEP 5295](https://www.kubernetes.dev/resources/keps/5295/) 中提出。*** 它不引入新格式，也不引入新解析器。它只是收窄了你写 YAML 时可做的选择，于是所有人最终做出的选择都一样。

与其把它想成一门新语言，不如把它想成一套约定好的风格。***凡是合法的 KYAML 都是合法的 YAML。***

## KYAML 解决了什么

标准 YAML 有几个众所周知的陷阱，而 JSON 也并非没有自己的问题。

**对空白敏感。** 缩进在 YAML 中决定结构，这意味着一个缩进错误的文件可能语法依然合法，但表达的对象与预期不同。用 Helm 这类模板工具时尤其痛苦，因为你是在 YAML 上下文之外操作缩进。

**静默的类型转换。** YAML 中字符串加引号是可选的，听起来很方便，直到它不方便为止。一些看起来像字符串的值会在没有任何警告的情况下被转换成其他类型。最经典的例子是 [「Norway Bug」](https://hitchdev.com/strictyaml/why/implicit-typing-removed/)。

```
country: NO
```

在标准 YAML 中，`NO` 会被解析成布尔值 `false`，而不是字符串 `"NO"`，这已经让不少人栽过跟头。

**JSON 也不是答案。** 它不支持注释，对尾逗号很严格，并且要求每个键都加引号——这几点都让它不是好的配置编写体验。

***KYAML 通过让结构和类型都显式化来解决上述所有问题：***

- 结构不依赖空白
- 字符串值一律加引号，因此没有静默类型转换
- map 和 struct 一律用 `{}`
- list 一律用 `[]`
- 允许注释和尾逗号，与 JSON 不同
- 包含一个 `---` 头部，用于一眼区别于 JSON，因为两者都以 `{` 开头

YAML 把这种写法称为 **flow style**，与大多数人使用的传统 **block style** 相对。KYAML 介于 JSON 与 YAML 之间：比默认 YAML 更显式，比 JSON 更友好。

下面是同一个 Pod 清单用两种格式写成的对比。

### 标准 YAML

```
apiVersion: v1
kind: Pod
metadata:
  name: my-pod
  labels:
    app: demo
spec:
  containers:
    - name: nginx
      image: nginx:1.20
```

### KYAML

```
---
{
  apiVersion: "v1",
  kind: "Pod",
  metadata: {
    name: "my-pod",
    labels: {
      app: "demo",
    },
  },
  spec: {
    containers: [{
      name: "nginx",
      image: "nginx:1.20",
    }],
  },
}
```

注意双引号的字符串值、每个映射外层的花括号、列表外层的方括号，以及尾逗号。这些额外语法让文档结构变得显式，而不再依赖缩进。

> 💡 **译注**：为什么 KYAML 一定要以 `---` 开头？因为 KYAML 和 JSON 都以 `{` 开头，而 YAML 的文档分隔符 `---` 后面跟一个 `{` 是唯一能让两者在字符层面立刻区分开的组合。反过来说，`---` 也不是装饰：在 block style 里它同样表示「新文档开始」，因此这个头部对现有解析器完全无害，只是给人（和语法高亮）一个提示。这也解释了为什么 KYAML 的「子集」属性成立——它用的每一个构造（flow mapping、flow sequence、双引号标量、尾逗号）都是 YAML 1.2 里本来就有的。

## 如何把 YAML 格式化成 KYAML

有几种方式可以得到 KYAML 输出。

### 方式一：kubectl -o kyaml

自 Kubernetes 1.34 起，`kubectl` 原生支持 KYAML 作为输出格式。

```
# Kubernetes 1.35+ (beta; feature enabled by default, still requires -o kyaml CLI param)
kubectl get deployment my-app -o kyaml

# Kubernetes 1.34 (alpha, opt-in)
export KUBECTL_KYAML=true
kubectl get deployment my-app -o kyaml
```

把输出保存到文件：

```
kubectl get deployment my-app -o kyaml > my-app.yaml
```

目前没有把 KYAML 设为默认输出格式的计划。如果你希望默认使用 KYAML，可以用 `kuberc` 配置你偏好的默认值。更多细节见 [kuberc 文档](https://kubernetes.io/docs/reference/kubectl/kuberc/)。

```
# Kubernetes 1.36+
kubectl kuberc set --section defaults --command get --option output=kyaml

# Kubernetes 1.33–1.35 (alpha prefix still required)
kubectl alpha kuberc set --section defaults --command get --option output=kyaml
```

### 方式二：Kubernetes 的 yamlfmt

[sigs.k8s.io/yaml](https://github.com/kubernetes-sigs/yaml) 附带一个 `yamlfmt` 工具，可以把文件转换成 KYAML。

通过 Go 安装：

```
go install sigs.k8s.io/yaml/yamlfmt@latest
```

对文件运行它会将 KYAML 版本打印到 **stdout**。它也接受目录参数，此时会转换并打印该目录下的每一个文件。
*所以如果你想让转换结果落到文件里，需要自己重定向输出。*

```
yamlfmt -o=kyaml my-deployment.yaml
```

它也可以只给你看 diff，而不是完整的转换结果：

```
yamlfmt -o=kyaml -d my-deployment.yaml
```

### 方式三：Google 的 yamlfmt

对于转换既有文件，Google 的 `yamlfmt` 从 v0.21.0 起新增了专用的 [`kyaml` formatter](https://github.com/google/yamlfmt/blob/main/docs/config-file.md#kyaml-formatter)。

通过 Go 安装，或从 [releases 页面](https://github.com/google/yamlfmt/releases)下载二进制：

```
go install github.com/google/yamlfmt/cmd/yamlfmt@latest
```

它同时提供 [pre-commit hook](https://github.com/google/yamlfmt/blob/main/docs/pre-commit.md) 与 [Docker 镜像](https://github.com/google/yamlfmt#basic-usage) 两种形式，便于接进 CI 流水线。

在项目根目录添加 `.yamlfmt` 配置：

```
formatter:
  type: kyaml
```

先预览输出，不修改文件：

```
yamlfmt -dry my-deployment.yaml
```

然后真正应用：

```
yamlfmt my-deployment.yaml
```

转换整个目录：

```
yamlfmt ./k8s/
```

`kyaml` formatter 不需要额外配置，也不与默认 formatter 共享选项，混用会报错。

关于可用的模式与标志，见[命令用法文档](https://github.com/google/yamlfmt/blob/main/docs/command-usage.md)。

下图是这三条路径的关系：

{{< figure src="/images/posts/kubernetes/753-how-to-pretty-print-kubernetes-yaml-as-kyaml/01-three-paths.svg"
    caption="三条产出 KYAML 的路径：kubectl 走内置输出格式（需 -o kyaml，默认值靠 kuberc 配），Kubernetes 的 yamlfmt 只打印到 stdout 需自己重定向，Google 的 yamlfmt 支持原地改写、目录与 pre-commit / Docker 集成。" >}}

## KYAML 值得采用吗？

每个合法的 KYAML 文件都是合法的 YAML 文件。所以无论你用 KYAML 写什么，你现有的工具、你的 `kubectl`、你的 CI 流水线，都不需要改动。你甚至可以把 KYAML 作为输入传给任何版本的 `kubectl`，不只是 1.34+，因为说到底它只是 YAML。

KYAML 并非严格必需。你可以继续写 block style 的 YAML，一切照样能工作。但选择它是一种*有意识的决定*，目的是让你的配置更不容易出错、更一致——尤其是在一个团队或一个较大的仓库里。

*它算不上一次迁移，更像养成一个更好的习惯。*

---

## 总结

- **KYAML 的定位是约束而非新格式**：所有合法 KYAML 都是合法 YAML，因此不存在「迁移」这一步；收益全部来自「写的时候少做选择」，而不是运行时的新能力。
- **它精确打击三类事故**：缩进错误导致结构变化、隐式类型转换（`NO` → `false`）、以及模板工具在 YAML 之外操作缩进；代价是文件更「啰嗦」，括号和引号显著变多。
- **输出路径按场景选**：临时看一眼用 `kubectl -o kyaml`，把已有文件批量转过去用 Google `yamlfmt`（`-dry` 预览、可原地写、能进 CI），只想看 diff 用 `sigs.k8s.io/yaml` 的 `yamlfmt -d`。
- **注意默认值这件事的边界**：`kubectl` 不会把 KYAML 设为默认输出，1.35+ 的门控只是允许 `-o kyaml`，想要默认必须显式配 `kuberc`。
- **工具链摩擦点是 formatter 互斥**：Google `yamlfmt` 的 `kyaml` formatter 不与默认 formatter 共享选项，混用直接报错——如果仓库里已有 `.yamlfmt` 配置，切换前先确认没有依赖旧选项。
