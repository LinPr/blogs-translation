# 文档正从 Jekyll 迁移到 Hugo

> 原文标题：Docs are Migrating from Jekyll to Hugo
> 原文链接：https://kubernetes.io/blog/2018/05/05/hugo-migration/
> 发布日期：2018-05-05

---

## 核心要点

- Kubernetes 网站（含全部文档与博客）的静态生成器从 Jekyll 换成 Hugo，官方给出的三个理由是：内置多语言、构建性能随规模线性扩展、Markdown 解析更严格。
- 迁移后会有一批「看起来是新的 bug、其实是解析器差异」的问题：左侧导航顺序错乱、教程页消失、链接失效等，官方已在 `kubernetes/website` 仓库打上 `Hugo` 标签单独跟踪。
- 选 Hugo 的决定性因素是**多语言支持是内置的**：此前为 Jekyll 找语言选择器插件未果，原型验证也证明那会欠下技术债。
- 站点规模是另一根稻草：当时站点已超过 250 个页面，Jekyll 的构建时间显著拖慢贡献者反馈循环。
- 这是一篇纯粹的迁移公告，没有 API 或配置变更；用户遇到渲染异常只需提 issue。

## 导读

Kubernetes 网站的静态站点生成器在 2018 年 5 月从 Jekyll 迁移到了 Hugo。这篇文章不是在讲 Hugo 有多好，而是在提前打招呼：迁移之后网站会短暂出现一批格式异常，原因不是内容坏了，而是 Hugo 的 Markdown 解析规则比 Jekyll 严格。文章交代了迁移的两个真实动因——多语言支持和技术债、以及页面规模到 250+ 之后的构建时间——并给出了报 bug 的入口。读完你会知道看到奇怪的页面时该找谁，以及为什么这个改动是值得的。

---

## 更换站点框架

在花了将近一年时间研究如何为 Kubernetes 文档启用多语言支持之后，我们决定把站点的静态生成器从 Jekyll 迁移到 [Hugo](https://gohugo.io/)。

Hugo 迁移对用户和贡献者意味着什么？

### 有些东西会坏掉

Hugo 的 Markdown 解析器[在严格程度上与 Jekyll 不同](https://gohugo.io/getting-started/configuration/#configure-blackfriday)。结果是，一些在 Jekyll 下渲染正常的 Markdown 格式，现在会产生意料之外的效果：[左侧导航顺序诡异](https://github.com/kubernetes/website/issues/8258)、[教程页面消失](https://github.com/kubernetes/website/issues/8247)、[链接失效](https://github.com/kubernetes/website/issues/8246)，等等。

如果你遇到任何站点异常或格式错乱，请[提交 issue](https://github.com/kubernetes/website/issues/new)。你可以查看[专门针对 Hugo 迁移](https://github.com/kubernetes/website/issues?q=is%3Aissue+is%3Aopen+Hugo+label%3A%22Needs+Docs+Review%22)的 issue 列表。

> 💡 **译注**：为什么换一个静态生成器会让「内容没改的页面」出错？因为 Markdown 本身没有唯一标准，Jekyll 的 kramdown 与 Hugo 的 Blackfriday 在缩进、列表嵌套、代码块标记、短代码（shortcode）上的处理并不一致。Kubernetes 文档里大量 YAML 示例嵌在列表项中，缩进差一格就可能被解析成代码块之外的内容，于是出现「导航顺序错乱」这类看起来毫不相干的症状。这也是为什么官方选择把 `Hugo` 标签单独拎出来跟踪——它们需要按解析规则逐条复查，而不是按内容错误处理。

### 多语言支持即将到来

我们最初的调研重点，是找一个能与 Jekyll 配合良好的语言选择器。找到的项目支持度都不够，而其中一个插件的原型让我们确信：走 Jekyll 方案会欠下技术债，把资源从文档质量上抽走。

我们在数月调研、并与其他开源翻译项目交流之后选择了 Hugo。（特别感谢 [Andreas Jaeger](https://twitter.com/jaegerandi?lang=da) 在 OpenStack 的经验。）Hugo 的[多语言支持](https://gohugo.io/content-management/multilingual/)是内置的，用起来很简单。

### 现在痛，以后省

Hugo 的另一个优势是[构建性能](https://gohugo.io/troubleshooting/build-performance/)在规模变大时依然表现良好。在 250 多个页面的体量下，Kubernetes 站点的构建时间在 Jekyll 上已经明显吃力。我们很期待移除「站点构建太慢」这道贡献门槛。

再次强调：如果你遇到任何损坏、缺失或异常的内容，请[提交 issue](https://github.com/kubernetes/website/issues/new) 告诉我们。

---

## 总结

- 迁移的是**构建工具**，不是内容模型：页面依旧用 Markdown 写，但渲染规则换了一套，所以「以前能过」不等于「现在能过」。
- 选型的权重排序很清楚：多语言内置 > 构建性能 > 生态熟悉度。前者决定能不能做本地化，后者决定贡献者愿不愿意提 PR。
- 250 页是 Jekyll 在这个仓库上的实践分水岭；站点越大，构建时间对「改一个字也要等几分钟」的贡献体验伤害越大。
- 短期内「页面出问题」是预期内的，处理方式是提 issue 并打 `Hugo` 标签，而不是回滚。
- 对读者而言这篇文章的实用信息只有一条：看到奇怪的渲染，去 `kubernetes/website` 报 issue。
