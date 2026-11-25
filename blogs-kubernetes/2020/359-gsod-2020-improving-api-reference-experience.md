# GSoD 2020：改进 Kubernetes API 参考文档体验

> 原文标题：GSoD 2020: Improving the API Reference Experience
> 原文链接：https://kubernetes.io/blog/2020/12/04/gsod-2020-improving-api-reference-experience/
> 发布日期：2020-12-04
> 原文作者：Philippe Martin

---

## 核心要点

- Google Season of Docs（GSoD）2020 资助的项目，把 Kubernetes API Reference 从「一个巨大的 HTML 文件」改成按资源分页的静态站点，随 1.20 发布上线到 `kubernetes.io/docs/reference/`。
- 用 `swagger-ui` 展示的初版方案被放弃：Kubernetes 用户主要写 YAML manifest 再 `kubectl apply`，关心的是资源结构（schema）而不是「端点 + HTTP 动词」。
- 新生成器用 go-template 渲染页面，资源分类由 `toc.yaml` 配置、字段顺序由 `fields.yaml` 配置，文档作者不必改生成器代码。
- 页面级改进包括：同一资源的定义内联展示、必填字段标出并前置、`map` 类型显式标注、`apiVersion`/`kind` 显示真实值、页首给出使用该资源所需的 Go import。
- 遗留问题有两个：深层嵌套的资源内联后反而难读；自定义 shortcode 只能靠页面 URL 引用资源，不能按 group + name 引用。

## 导读

这是一篇 GSoD 结项报告，讲的是「Kubernetes 官方 API 参考文档为什么长成现在这个样子」。作者先交代自己被 CNCF 选中、为什么从试 `swagger-ui` 转向自研生成器，再列出新 API Reference 的具体特性与上线时间点。文中最有价值的部分不是功能清单，而是那个判断：API 文档的组织维度必须匹配用户的真实使用方式——Kubernetes 用户查的是「这个字段是什么类型、必填吗」，而不是「哪个端点接受哪个动词」。读完之后你会知道官方 API Reference 每一页的信息布局是怎么来的，以及它还缺什么。

---

> *编者按：从我三年半前加入 Kubernetes 文档工作起，把 API 参考做得更好就一直是我的目标。Philippe 做得非常出色。但比一份更好的 API 参考更重要的是，Philippe 在这个项目里体现了 Kubernetes 社区最好的一面：通过协作追求卓越，并且让这个过程本身也让社区变得更好。感谢 Google Season of Docs，让 Philippe 的工作成为可能。——Zach Corleissen*

## 引言

[Google Season of Docs](https://developers.google.com/season-of-docs) 项目把开源组织和技术写作者聚到一起，围绕某个具体的文档项目紧密协作。

我被 CNCF 选中参与 Kubernetes 文档工作，具体任务是把 API Reference 文档做得更易用。

我是一名软件开发者，对文档系统有浓厚兴趣。90 年代末，我开始把 Linux-HOWTO 文档翻译成法文。一件事接着一件事，我逐渐了解了各种文档系统。最终我写了一篇 Linux-HOWTO，帮文档作者学习当时写文档所用的语言 LinuxDoc/SGML。

不久之后，Linux 文档界改用 DocBook 语言。我帮一些作者把他们的文档改写成这种格式，例如 *Advanced Bash-Scripting Guide*。我还参与过 GNU `makeinfo` 程序，为它加上 DocBook 输出，从而可以把 *GNU Info* 文档转换成 DocBook 格式。

## 背景

[Kubernetes 网站](https://kubernetes.io/docs/home/)用 Hugo 构建，源文档以 Markdown 格式写在 [website 仓库](https://github.com/kubernetes/website)里，使用 [Docsy Hugo 主题](https://www.docsy.dev/about/)。

现有的 API 参考文档，是一个由 Kubernetes OpenAPI 规范生成的大 HTML 文件。

就我而言，我想让 API Reference 更易用已经有一段时间了，具体方向是：

- 为每个 Kubernetes 资源构建独立、自成一体的页面
- 让格式适配手机阅读
- 复用网站已有的资产和主题，来构建、集成和展示参考页面
- 让搜索引擎能够索引页面内容

大约一年前，我开始改造那个生成当前唯一 HTML 页面的生成器，给它加上 DocBook 输出，这样 API Reference 就可以先产出 DocBook 格式，再转成 PDF 或 DocBook 处理器支持的其他格式。最初的成果是[一些 API Reference 的电子书文件](https://github.com/feloy/kubernetes-resources-reference/releases)，以及一本自动编排的纸质书。

后来我决定给这个生成器再加一种输出，用来生成 Markdown 文件，并搭出[一个带 API Reference 的网站](https://web.archive.org/web/20201022201911/https://www.k8sref.io/docs/workloads/)。

当 CNCF 为 Google Season of Docs 提出一个 API Reference 相关项目时，我提交了申请，双方正好匹配上。

## 项目

### swagger-ui

提出这个项目的 CNCF 成员最初的想法，是试用 [`swagger-ui` 工具](https://swagger.io/tools/swagger-ui/)，看看能不能用这个标准工具来给 Kubernetes API Reference 做文档。

由于 Kubernetes API 比许多其他 API 大得多，必须写一个工具把完整的 API Reference 按 API Group 切开，然后在文档网站里插入若干 `swagger-ui` 组件，每个 API Group 一个。

一般来说，开发者使用 API 的方式是：用特定的 HTTP 动词调用端点，带上特定的参数，然后等待响应。`swagger-ui` 界面就是为这种用法构建的：界面显示一列端点及其对应的动词，并为每个端点显示参数和响应格式。

Kubernetes API 的使用方式大多数时候不一样：用户编写包含资源定义（YAML 格式）的 manifest 文件，然后用 `kubectl` CLI 把这些 manifest *apply* 到集群。在这种情况下，最重要的信息是作为参数和响应使用的结构（也就是 Kubernetes 资源）的描述。

正因为这种特殊性，我们意识到很难把 `swagger-ui` 界面改造成满足 Kubernetes API 用户需求的样子，于是放弃了这个方向。

{{< figure src="/images/posts/kubernetes/359-gsod-2020-improving-api-reference-experience/01-two-approaches.svg"
    caption="两种 API Reference 组织方式：swagger-ui 以端点为中心，而 Kubernetes 用户的心智入口是资源与字段，最终采用按资源生成静态页面的方案。" >}}

> 💡 **译注**：放弃 `swagger-ui` 不是因为它不好，而是因为它在错误的维度上做索引。`swagger-ui` 的第一维是「端点 + 动词」，适合 REST 风格的直接调用；而 Kubernetes 的 OpenAPI 规范里，端点信息（`/api/v1/namespaces/{namespace}/pods`）几乎是常量，真正需要反复查的是每个资源对象的字段树。再加上 Kubernetes API 的 schema 体量大到必须按 API Group 切分才能加载得动，这个组合让「按资源一页」的方案在信息密度和使用频率上都更划算。

### Markdown 页面

项目的第二阶段，是把我此前做 k8sref.io 网站的工作改造后并入官方文档网站。

主要改动有以下几点：

- 用 go-template 来表示输出页面，这样非开发者也能调整生成的页面，而不必去改生成器代码
- 新建一个自定义 [shortcode](https://gohugo.io/content-management/shortcodes/)，方便在网站内部链接到 API reference 的特定页面
- 改进 API reference 各章节之间的导航
- 把生成器代码加入存放各类 reference 生成器的那个 Kubernetes GitHub 仓库

所有讨论和工作都在 website 的 [pull request #23294](https://github.com/kubernetes/website/pull/23294) 里。

把生成器代码并入 Kubernetes 项目，发生在 [kubernetes-sigs/reference-docs#179](https://github.com/kubernetes-sigs/reference-docs/pull/179)。

以下是即将进入官方文档网站的新 API Reference 的特性：

- 资源被分成若干类别：Workloads、Services、Config & Storage、Authentication、Authorization、Policies、Extend、Cluster。这个结构可以通过一个简单的 [`toc.yaml` 文件](https://github.com/kubernetes-sigs/reference-docs/blob/master/gen-resourcesdocs/config/v1.20/toc.yaml)配置
- 每个页面在第一层就展示与之关联的资源；例如：Pod、PodSpec、PodStatus、PodList
- 大多数资源页面会把相关定义内联展示；例外是那些被多个资源共用、或者复杂到不适合内联的定义。在旧方案里，你必须跟着超链接才能读到每一处额外细节
- 一些被广泛使用的定义，例如 `ObjectMeta`，有专门的页面说明
- 必填字段会被标出，并排在前面
- 借助 [`fields.yaml` 文件](https://github.com/kubernetes-sigs/reference-docs/blob/master/gen-resourcesdocs/config/v1.20/fields.yaml)，资源的字段可以被分类和排序
- `map` 类型的字段会被标明。例如 `Pod` 的 `.spec.nodeSelector` 显示为 `map[string]string` 而不是 `object`，这里用的是 `x-kubernetes-list-type` 的值
- patch 策略会被标明
- `apiVersion` 和 `kind` 显示具体取值，而不是 `string` 类型
- 在参考页面顶部，会显示从 Go 程序中使用这些资源所需的 Go import

这项工作目前暂停，等待 1.20 发布。等发布完成、工作合并之后，API reference 将可以在 <https://kubernetes.io/docs/reference/> 访问。

### 后续工作

还有几点需要改进，尤其是：

- 有些 Kubernetes 资源嵌套很深，把这些资源的定义内联进来，反而让它们难以理解
- 创建出来的 `shortcode` 用页面 URL 来引用某个资源页面。如果文档作者能用资源的 group 和 name 来引用，会方便得多

## 致谢

我要感谢我的导师 [Zach Corleissen](https://github.com/zacharysarah)，以及在整季中指导我的几位 lead writer：[Karen Bradshaw](https://github.com/kbhawkey)、[Celeste Horgan](https://github.com/celestehorgan)、[Tim Bannister](https://github.com/sftim) 和 [Qiming Teng](https://github.com/tengqm)。他们一直非常鼓励我，给了我大量极好的建议。

---

## 总结

- **判断标准是用户的查询入口**：Kubernetes 用户 90% 的时间在查「某个字段的类型、是否必填、能不能省略」，而不是查端点，所以文档的组织维度必须是资源而非 URL 路径。这一条比任何前端技术选型都更决定最终形态。
- **生成器要可配置，不要可编程**：分类走 `toc.yaml`、字段顺序走 `fields.yaml`、页面骨架走 go-template，文档作者改 YAML 就能调整产出，不需要动 Go 代码。这是把维护成本从工程师转移给文档团队的关键设计。
- **内联优于跳转，但有边界**：把 PodSpec 等常用定义直接铺在资源页里，免去读者在超链接间来回跳；代价是深层嵌套资源（例如带多层 spec 的 CRD 风格对象）内联后会变成一大坨难读的结构，这也是作者列出的第一条遗留问题。
- **类型信息本身就是文档**：把 `map[string]string` 与 `object` 区分开、把 `apiVersion` 从 `string` 还原成真实取值，都是在消除「读者还得再去读一遍 OpenAPI 规范」的额外成本。
- **上线时机依赖发布节奏**：工作本身在 2020 年底已完成主体，但要等 1.20 发布窗口才能合并，说明文档基础设施的交付同样被 Kubernetes 的发布列车约束。
