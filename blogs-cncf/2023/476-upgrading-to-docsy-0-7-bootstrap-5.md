# 升级到 Docsy 0.7 与 Bootstrap 5

> 原文标题：Upgrading to Docsy 0.7 & Bootstrap 5
> 原文链接：https://www.cncf.io/blog/2023/08/04/upgrading-to-docsy-0-7-bootstrap-5/
> 发布日期：2023-08-04
> 原文作者：Patrice Chalin（CNCF 与 Docsy 指导委员会）

---

## 核心要点

- Docsy 0.7.0 于 2023 年 6 月发布，是耗时六个月、围绕迁移到 Bootstrap 5.2 的一次大版本升级（[#470](https://github.com/google/docsy/issues/470)）。
- 升级路径是两段式的：**先把项目补到 Docsy 0.6**，把与 Bootstrap 5 无关的历史问题清干净，再跳到最新的 0.7.x。
- 破坏性改动分三档：工具类重命名（`ml-1`/`pr-2` 这类）可以用正则批量改；Bootstrap JavaScript 插件要改 `data-bs-` 前缀；mixin 参数位移、`.row`/`.col` 样式变更、Sass 导入顺序则需要逐个处理。
- 两个真实案例：opentelemetry.io 主要卡在 Registry 表单与 `.media` 类，docsy-example 主要卡在多语言落地页的 `blocks/section`。
- 如果项目**没有覆盖**任何 Docsy 布局文件，升级基本是平滑的；一旦覆盖过布局，就必须逐文件比对改动。

## 导读

这是一篇操作性很强的升级指南，作者 Patrice Chalin 既是 CNCF 的人，也是 Docsy 指导委员会成员，并且亲自推动过 opentelemetry.io 的迁移，所以文中给出的排错顺序来自实际踩坑。文章结构很直白：先讲通用升级策略（先升到 0.6、再对照 Bootstrap 5.2 迁移页逐项处理），然后列出几类破坏性改动及对应的正则和改法，最后用 opentelemetry.io 与 docsy-example 两个案例说明“具体会卡在哪”。如果你维护一个基于 Docsy 的站点，可以直接把它当成 checklist 用。

---

2023 年 6 月，Docsy 发布 [0.7.0](https://github.com/google/docsy/releases/tag/v0.7.0)，迎来了一个重要里程碑。这次大版本升级是[六个月细致工作（#470）](https://github.com/google/docsy/issues/470)的成果，全部围绕迁移到 Bootstrap 5.2 展开。关于其中的亮点与动机，参见[迁移 Docsy 到 Bootstrap 5.2](https://www.cncf.io/blog/2023/06/05/migrating-docsy-to-bootstrap-5/)。

本文旨在帮助正在升级到 Docsy 0.7 / Bootstrap 5 的人，内容基于我个人升级 Docsy 0.7 的经验，尤其是与 Bootstrap 相关的部分。文章从面向 Docsy 项目的通用建议讲起。每个项目的迁移体验都会不同，但希望这篇文章以及文中两个案例研究能让你的升级过程更轻松、更快速。

既然你点开了这篇文章，多半就是要升级自己的 Docsy 项目了——那我们直接开始。

## 升级你的项目

正如[上一篇文章](https://www.cncf.io/blog/2023/06/05/migrating-docsy-to-bootstrap-5/)提到的，每个项目用到的是 Bootstrap 与 Docsy 功能集中各自的一部分，所以**你的升级过程大概率是独一无二的**。本节给出一些通用建议。

下图是这个两段式升级路径的示意：

{{< figure src="/images/posts/cncf/476-upgrading-to-docsy-0-7-bootstrap-5/01-upgrade-path.svg"
    caption="先把项目补齐到 Docsy 0.6 作为稳定基线，把与 Bootstrap 5 无关的历史问题清完；大部分需要人工判断的改动才集中在 0.7.x 这一步。" >}}

### 升级 Docsy

如果还没做，请先把项目一路升到 Docsy 0.6。Docsy 每个版本都会带来自己的一套升级挑战，规模和工作量取决于你的项目、它用到的特性，以及你的 Docsy 版本已经多久没升过了。你要先把所有 0.7 之前的升级问题处理掉，这样才能专心对付 Bootstrap 5 的问题。做完之后，再升级到最新的 Docsy 0.7.x 版本。

### 处理 Bootstrap 变更

我建议你先过一遍 Bootstrap 5.2 的[迁移页面](https://getbootstrap.com/docs/5.2/migration/)，对 Bootstrap 5 相对 4 的改动范围有个直观认识。找出那些影响你项目所用 Bootstrap 特性的破坏性变更，逐个处理。下面我提几个破坏性变更，本节末尾再说明其余的怎么办。

有些 Bootstrap 变更会以很明显的方式破坏网站的布局或功能。**工具类重命名**就是这种情况，比如 `ml-1` 和 `pr-2`（见[迁移文档](https://getbootstrap.com/docs/5.2/migration/#utilities)）。在项目的自定义布局或文档页内联 HTML 上做基于正则的查找替换，是应对这类问题的好办法。我用过的正则大致是：

- 外边距与内边距：`\b([mp])[lr](-([0-5]|auto))\b`
- 左右方向类：`\b((float|border|rounded|text)-)(left|right)\b`

如果你的项目用了 Bootstrap 的 [JavaScript 插件](https://getbootstrap.com/docs/5.2/migration/#javascript)，比如 dropdown、popover、tooltip，那么在你调整 data 属性名之前它们会直接失效——这些属性现在用 `data-bs` 前缀做了“命名空间化”。例如要用 `data-bs-toggle` 而不是 `data-toggle`。

还有些 Bootstrap 破坏性变更需要更多工作量，比如上一篇文章 [TL;DR](https://www.cncf.io/blog/2023/06/05/migrating-docsy-to-bootstrap-5/) 里提到的这几项：

- [mixin `media-breakpoint-down()` 的参数位移](https://www.docsy.dev/blog/2023/bootstrap-5-migration/#mixin-media-breakpoint-down-argument-shift)
- [网格 `.row` 与 `.col` 的样式改动](https://www.docsy.dev/blog/2023/bootstrap-5-migration/#grid-row-and-col-style-changes-are-breaking)
- [Bootstrap Sass 文件的导入顺序：functions 必须最先](https://www.docsy.dev/blog/2023/bootstrap-5-migration/#import-ordering-of-bootstrap-sass-files-functions-first)

Docsy 的博客布局曾使用 `.media` 类，而这个类已[从 Bootstrap 5 中移除](https://getbootstrap.com/docs/5.2/migration/#grid-updates)。这一项加上 [`.row` 与 `.col` 的样式改动](https://www.docsy.dev/blog/2023/bootstrap-5-migration/#grid-row-and-col-style-changes-are-breaking)，需要对博客布局做若干轮迭代修改，比如 [PR #1566](https://github.com/google/docsy/pull/1566)。如果你的项目自定义了博客布局，就需要仔细走一遍这些更新；否则这些更新会自动带进你的项目，无需额外改动。

> 💡 **译注**：为什么 `.row` / `.col` 的改动在这里被列为“破坏性”？Bootstrap 5 把网格从 float/flex 混用改成了纯 flex，`.col` 的宽度计算和 gutter 实现方式都换了（`padding` 改 `margin` + `--bs-gutter-x`）。Docsy 的博客布局依赖了旧的宽度语义，所以会出现列宽偏移或换行错位——这类问题不会报错，只会“看起来不对”，比类名改错更难发现。

如果遇到本文没提到的、影响你项目的 Bootstrap 5 破坏性变更，Docsy [issue #470 · Upgrade to Bootstrap 5.2](https://github.com/google/docsy/issues/470) 的开头评论可能有用：里面列了 50 个任务，每个对应一个独立的迁移问题，并附有说明或交叉引用的 PR，展示该问题是如何解决的。

### 处理 Docsy 自身的变更

顺带值得提一下 Docsy 0.7 中一些与 Bootstrap 无关的主要改动，比如：

- `blocks/section` 的 `type` 参数的默认值与可接受值发生了变化（[#1472](https://github.com/google/docsy/issues/1472)）
- 不再支持 Hugo 0.54.x 之前以百分号作定界符调用短代码的写法（[#939](https://github.com/google/docsy/issues/939)）
- 要求 Hugo 版本 0.110.0 或更高（[Hugo release](https://github.com/gohugoio/hugo/releases)）

完整变更列表见 [0.7.0 的 CHANGELOG](https://github.com/google/docsy/blob/main/CHANGELOG.md#070)。

## 案例研究

我们用两个项目来说明 Docsy 的升级过程：OpenTelemetry 项目和 Docsy 示例模板仓库。

### opentelemetry.io

[多个 CNCF 项目](https://www.cncf.io/blog/2023/01/19/fast-and-effective-tools-for-cncf-and-open-source-project-websites/)使用 Docsy 主题，其中包括 [opentelemetry.io](https://opentelemetry.io/)，我把它当作 Docsy 预发布版本的测试站点。如前所述，我先把 Docsy 从 0.4 升到 0.6（[opentelemetry.io issue #2419](https://github.com/open-telemetry/opentelemetry.io/issues/2419)）。

升级到 Docsy 0.7 的过程[相对顺利](https://github.com/open-telemetry/opentelemetry.io/issues?q=label%3Adocsy+is%3Aclosed+closed%3A%3E2023-03-03)。除了处理工具类重命名、data 属性命名空间化这类“显而易见”的改动之外，OTel 网站还需要这些项目专属的改动：

- [表单的破坏性变更](https://getbootstrap.com/docs/5.2/migration/#forms)要求对 [Registry](https://opentelemetry.io/ecosystem/registry/) 表单做大幅重写
- OTel 网站没有覆盖博客布局，但它在 registry 条目上用了已被移除的 `.media` 类，改用 flex 样式替代

就这些。上述两项具体是怎么解决的，见 OTel [PR #2490](https://github.com/open-telemetry/opentelemetry.io/pull/2490)。

### docsy-example

[docsy-example](https://github.com/google/docsy-example) 仓库是一个 [GitHub template](https://gitprotect.io/blog/how-to-use-github-repository-templates/)，我们建议想[用 Docsy 搭新网站](https://www.docsy.dev/docs/get-started/docsy-as-module/example-site-as-template/)的用户把它作为起点。这个示例站点支持[多语言](https://www.docsy.dev/docs/language/)，这一点影响了所需的升级内容。

示例站点的升级比 OTel 网站还要简单。关键改动（[PR #221](https://github.com/google/docsy-example/pull/221)）基本集中在各语言的落地页：

- 工具类重命名，比如把 `.ml-*` 和 `.mr-*` 改成 `.ms-*` 和 `.me-*`
- [blocks/section](https://www.docsy.dev/docs/adding-content/shortcodes/#blockssection) 的改动（[PR #1472](https://github.com/google/docsy/pull/1472)）：
  - 各语言落地页需要从 `.html` 改名为 `.md`，这样才能用 blocks 短代码渲染 markdown 内容
  - 对本质是行的 `blocks/section` 元素改用 `type="row"`（同样来自 [PR #220](https://github.com/google/docsy-example/pull/220)）

就这些。

## 接下来

如果你的项目没有覆盖任何 Docsy 布局，升级过程应该相对直接。反过来，审阅布局文件的改动始终值得特别留意。

希望本文分享的技巧能让你的 Docsy 0.7 之旅更顺畅一些。也欢迎你在 [0.7.0 的讨论帖](https://github.com/google/docsy/discussions/1555)或任意[后续 0.7.x 版本的公告](https://github.com/google/docsy/discussions/categories/announcement?discussions_q%3Dis%253Aopen%2Bcategory%253AAnnouncement)下留言分享经验。祝你升级顺利！

特别感谢 [Erin McKean](https://github.com/emckean) 对本文提出的细致且有价值的反馈，也感谢所有为 Docsy 0.7.x 版本与 Docsy 示例做出贡献的人。

---

## 总结

- **升级顺序比技巧更重要**：先升到 0.6，把所有历史问题清干净，再处理 Bootstrap 5。混在一起做，出问题时你无法判断是哪个版本引入的。
- **改动可以按成本分三类**：工具类重命名和 `data-*` → `data-bs-*` 用正则批量搞定；`.media` 这类被删除的类要换实现；mixin 参数、网格样式、Sass 导入顺序需要读懂原理再改。
- **是否覆盖布局决定了工作量**：只用 Docsy 默认布局的项目，很多改动会随主题自动带进来；覆盖过布局的项目必须逐文件 diff，尤其是博客布局。
- **升级前先确认 Hugo 版本**：Docsy 0.7 要求 Hugo 0.110.0 以上，这个前置条件没满足就别急着动代码。
- **正则替换后要回归验证**：`\b([mp])[lr](-([0-5]|auto))\b` 这类正则会命中字符串里的偶然匹配，改完需要实际渲染页面确认布局没有偏移。
