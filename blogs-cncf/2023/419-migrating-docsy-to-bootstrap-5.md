# 把 Docsy 迁移到 Bootstrap 5

> 原文标题：Migrating Docsy to Bootstrap 5
> 原文链接：https://www.cncf.io/blog/2023/06/05/migrating-docsy-to-bootstrap-5/
> 发布日期：2023-06-05
> 原文作者：Patrice Chalin

---

## 核心要点

- Bootstrap 4 于 **2023 年 1 月**到达 end of life；2022 年 12 月 Bootstrap 4 停止接收关键修复后，Docsy 宣布进入**功能冻结**，维护精力全部转向 Bootstrap 5 迁移。
- 三个最需要警惕的坑：`media-breakpoint-down()` 的断点参数需要**向上挪一档**、`.row` / `.col` 的样式变化是破坏性的、Sass 文件必须**先导入 functions**。
- Bootstrap 5 隐含假设 `.row` 的直接子元素应当是 `.col`，而 Bootstrap 4 既不显式也不强制；Docsy 的部分布局违反了它，footer 甚至改了两轮才对。
- Docsy 的取舍：与其维护一份 40 多个导入的清单，不如先 `@import "functions"`、再做变量覆盖、然后整体导入 Bootstrap，代价是 `_functions.scss` 被导入两次（无害）。
- 迁移采用的是**系统性对照**而非「升上去看哪里炸」：逐节走 Bootstrap 迁移指南，用 Docsy issue #470 跟踪每一项状态；首个 Bootstrap 5 版对应 5.2，RTL 与 5.3 的 color modes 顺延。

## 导读

这是一篇讲「怎么把一个大依赖跨大版本升上去」的复盘，对象是 Docsy（Hugo 的文档站主题）从 Bootstrap 4 到 Bootstrap 5.2 的迁移。文章没有堆功能清单，而是把迁移里真正让人意外的三处细节讲透：断点 mixin 的参数偏移、网格 `.row`/`.col` 的隐含契约、以及 Sass 变量覆盖与函数导入的顺序依赖。更值得看的是它的方法论——先用「升上去看炸哪儿」做烟雾测试，再逐节走官方迁移指南并建 issue 跟踪每项状态。做下游主题或站点的同学可以把它当成升级 Bootstrap 5 的检查表。

---

[TL;DR](#tldr)

[Docsy](https://docsy.dev) 以及基于 Docsy 的项目站点（[包括 CNCF 上的那些](https://www.cncf.io/blog/2023/01/19/fast-and-effective-tools-for-cncf-and-open-source-project-websites/)）从诞生起就一直在愉快地使用 [Bootstrap CSS 框架](https://getbootstrap.com)。今年 1 月，Bootstrap 4（Docsy 过去几年使用的版本）到达了它的 [end of life](https://endoflife.date/bootstrap)。我们 Docsy 指导委员会当然很想用上 Bootstrap 5 的改进，但也担心迁移工作量之大，以及对下游项目的影响。正因如此，迁移被尽可能地往后拖。2022 年 12 月，当 Bootstrap 4 停止接收关键升级时，我们宣布 [Docsy 进入功能冻结](https://github.com/google/docsy/discussions/1308)，把维护精力集中到 Bootstrap 5 迁移上。

本文讲的是 Docsy 迁移到 [**Bootstrap 5.2**](https://blog.getbootstrap.com/2022/07/19/bootstrap-5-2-0/)\* 的过程：重点是最值得注意的几个步骤，尤其关注迁移中最出人意料的那些地方。我们希望这篇文章对正在升级到 Bootstrap 5 的其他人有用，特别是对下游的 Docsy 项目——不过我们计划另写一篇专门面向下游项目的文章。

## TL;DR

急着开始自己项目的 Bootstrap 迁移？除了仔细走一遍 [Bootstrap 迁移页面](https://getbootstrap.com/docs/5.2/migration/)，还要注意以下几点：

- `media-breakpoint-down()` mixin 的断点参数需要向上挪一档。
- 网格 `.row` 与 `.col` 的样式变化是破坏性的。
- Bootstrap Sass 文件的导入顺序：先导入 functions。

细节请继续往下读。

## 技术细节

如果你已经习惯于通过阅读 changelog、系统性地逐个走查 commit 来升级 Docsy（及其依赖），那么这一节总结了若干值得注意的变化。我在其中描述迁移中让我意外的技术细节——它们要么修复时特别需要小心，要么没有文档，要么在 Bootstrap [迁移页面](https://getbootstrap.com/docs/5.2/migration/)里解释得不够充分。

### `media-breakpoint-down()` mixin 的参数偏移

`media-breakpoint-down()` mixin 的[断点](https://getbootstrap.com/docs/5.2/layout/breakpoints)参数需要向上提升到下一个更高的断点。幸运的是，`media-breakpoint-up()` 不需要做类似改动。这个改动对基于 Docsy 的项目是必需的。如果你忘了做这个并不显然的破坏性布局变更，你项目的响应式布局很可能会以看起来很奇怪的方式开始出问题。

细节与示例参见：

- 迁移页面的 [Sass](https://getbootstrap.com/docs/5.2/migration/#sass) 章节
- [[BSv5] Adjust media-breakpoint-down() argument · Docsy PR #1367](https://github.com/google/docsy/pull/1367)

### 网格 `.row` 与 `.col` 的样式变化是破坏性的

本节讨论的主要问题，在写作时并没有记录在 Bootstrap 5 的[迁移页面](https://getbootstrap.com/docs/5.2/migration)上。

Bootstrap 5 里似乎有一个假设：`.row` 的直接子元素应当是 `.col`。我不知道这个假设有多严格。我在 Bootstrap 文档里找过这个假设的明确表述，但至今没找到——如果你知道有这样的表述，请告诉我们！

在 Bootstrap 4 里，这个假设既不明显也没被强制执行，因此 Docsy 的一些布局并没有遵守它。在[大多数情况](https://github.com/google/docsy/issues/1466)下，修复违规的做法就是把 `.row` 的子元素包进一个 `.col`，但 Docsy 的 footer 花了好几轮才改对。

我第一次调整 footer 是把 [`flex-shrink`](https://developer.mozilla.org/en-US/docs/Web/CSS/flex-shrink) 重置为默认值（PR [#1373](https://github.com/google/docsy/pull/1373)），但在更好地理解了如何恰当处理 row margin 之后（PR [#1523](https://github.com/google/docsy/pull/1523)），我发现那是多余的——如我[最近才了解到](https://github.com/google/docsy/pull/1502#issue-1678874640)的，row 带有负 margin，这一点要记住。

以下 Bootstrap 5 的 `.col` 样式变化影响了 Docsy 专有的样式更新，也可能影响基于 Docsy 的项目：

- `position` 从 [`relative`](https://github.com/twbs/bootstrap/pull/28517/files#diff-41667d8b9901aa9fa52483b538bb9026c287f2c663d2fdc01acffa06888cc087L13) 回到[默认值 `static`](https://developer.mozilla.org/en-US/docs/Web/CSS/position#values)
- `flex-shrink` 的[默认值 1](https://developer.mozilla.org/en-US/docs/Web/CSS/flex-shrink#values) 被覆盖、[设为 0](https://github.com/twbs/bootstrap/pull/28517/files#diff-41667d8b9901aa9fa52483b538bb9026c287f2c663d2fdc01acffa06888cc087R18)

参考资料：

- [[BSv5] Row/col formatting breaks Docsy components #1466](https://github.com/google/docsy/issues/1466)，其中特别是
  - [[BSv5] Footer fixes: reset flex-shrink, and more·](https://github.com/google/docsy/pull/1373) [Docsy PR](https://github.com/google/docsy/pull/1367)[#1373](https://github.com/google/docsy/pull/1373)
  - [[BSv5] Footer: drop flex-shrink tweak + other adjustments ·](https://github.com/google/docsy/pull/1523) [Docsy PR](https://github.com/google/docsy/pull/1367)[#1523](https://github.com/google/docsy/pull/1523)
- [Why are all col classes 'position: relative'? · Bootstrap v4 issue #25254](https://github.com/twbs/bootstrap/issues/25254)
- [Why flex-shrink 0 for all columns? · Bootstrap discussion #37951](https://github.com/orgs/twbs/discussions/37951)

### Bootstrap Sass 文件的导入顺序：functions 先来

项目可以一次性[导入](https://getbootstrap.com/docs/5.2/customize/sass/)全部 Bootstrap Sass 源码（使用 [bootstrap.scss](https://github.com/twbs/bootstrap/blob/v5.2.3/scss/bootstrap.scss)），也可以按需选择性地导入 [40 多个](https://github.com/twbs/bootstrap/blob/v5.2.3/scss/bootstrap.scss) Bootstrap 部件、布局和组件中它需要的那些。无论选择哪种导入策略，由于 Sass map 初始化的限制，Bootstrap 客户端项目都必须执行（强调是我加的）：

*……变量自定义……**在** @import 「functions」**之后**，但**在** @import 「variables」以及[ Bootstrap] 其余导入栈**之前**。*

细节参见迁移页面中的「[New \_maps.scss](https://getbootstrap.com/docs/5.2/migration/#new-_mapsscss)」，以及 Bootstrap Sass 定制文档中的 [Importing](https://getbootstrap.com/docs/5.2/customize/sass/)。

必须维护一份只有几十条的自定义导入清单（哪怕它相对稳定），感觉是一种我们应该尽量避免的维护开销。所以在 Docsy 的 main.scss 里，我们先 `@import "functions"`，然后做 Docsy 专有和项目专有的变量覆盖，之后再导入**完整的** Bootstrap SCSS 套件。这导致 [\_functions.scss](https://github.com/twbs/bootstrap/blob/v5.2.3/scss/_functions.scss) 被导入两次，但根据 [Sass @import 文档](https://sass-lang.com/documentation/at-rules/import)：

*如果同一个样式表被导入不止一次，它每次都会被重新求值。如果它只定义函数和 mixin，这通常不是什么大问题；但如果它包含样式规则，这些规则就会被多次编译成 CSS。*

[\_functions.scss](https://github.com/twbs/bootstrap/blob/v5.2.3/scss/_functions.scss) 只包含函数定义，所以我们应该没问题。相比把 [bootstrap.scss](https://github.com/twbs/bootstrap/blob/v5.2.3/scss/bootstrap.scss) 里 40 多条导入内联进来的替代方案，这似乎是一个很小的代价。

下图示意这条顺序约束：

{{< figure src="/images/posts/cncf/419-migrating-docsy-to-bootstrap-5/01-sass-import-order.svg"
    caption="Bootstrap 5 的 Sass 导入顺序：functions 必须最先就位，变量覆盖插在 functions 与 variables 之间，其余组件最后导入，否则 Sass map 初始化会失败。" >}}

参考资料：

- [[BSv5] Fix SCSS functions import issue … ·](https://github.com/google/docsy/pull/1388) [Docsy PR](https://github.com/google/docsy/pull/1367) [#1388](https://github.com/google/docsy/pull/1388)
- 迁移页面中的 [New \_maps.scss](https://getbootstrap.com/docs/5.2/migration/#new-_mapsscss)
- Bootstrap Sass 定制文档中的 [Importing](https://getbootstrap.com/docs/5.2/customize/sass/)

## 系统化、分步式的迁移

如果你扫过 Bootstrap 5 的[迁移页面](https://getbootstrap.com/docs/5.2/migration/)，就会看到迁移过程中要处理的变化*非常*多。为了确保一项都没漏，我们系统性地走了一遍迁移指南，并通过 [Docsy issue #470](https://github.com/google/docsy/issues/470) 跟踪每一项变化的状态。迁移页面里每个相关章节都体现在该 issue 的开头评论中：我们要么注明某个章节与 Docsy 无关，要么把该章节加进跟踪 issue，并列出包含对应 Docsy 专有改动的 PR。如果你好奇实际效果，可以看 [Upgrade to Bootstrap 5.2 · Docsy issue #470](https://github.com/google/docsy/issues/470)。

## Docsy 的首个 Bootstrap 5 版本

Docsy 的首个 Bootstrap 5 版本计划在 6 月初发布，因为迁移的大部分方面已经完成。有些更新被推迟了，其中最值得注意的是对从右到左（[RTL](https://getbootstrap.com/docs/5.2/migration/#rtl)）文本的支持。完整的事项列表见 [BSv5.2 upgrade followup · Docsy issue #1510](https://github.com/google/docsy/issues/1510)。

如前所述，这个首个版本将支持 [Bootstrap 5.2](https://blog.getbootstrap.com/2022/07/19/bootstrap-5-2-0/)。我们计划单独做一次迁移，把 Docsy 带到 [Bootstrap 5.3](https://blog.getbootstrap.com/2023/05/30/bootstrap-5-3-0/)，特别是为了用上新的 [color modes](https://blog.getbootstrap.com/2023/05/30/bootstrap-5-3-0/#custom-color-modes)。你可以通过 [Docsy issue #1528](https://github.com/google/docsy/issues/1528) 跟踪我们的进度。

## 迁移基于 Docsy 的项目

本节包含一些面向下游项目的初步、通用指导。我们计划另写一篇文章覆盖更多迁移细节。

### 走一遍 Bootstrap 迁移页面

每个项目使用的 Bootstrap 特性集合各不相同，所以对大多数项目来说，走一遍 Bootstrap 5.2 的[迁移页面](https://getbootstrap.com/docs/5.2/migration/)都是明智的。当然，一种策略就是直接升级、看看什么坏了或不再工作；但只做这件事而不做更系统的跟进，对除最平凡项目之外的所有项目来说都不是好主意——想想前面讨论过的、`media-breakpoint-down()` 参数漏改后有多难发现和恢复。

### Docsy 专有的改动

在迁移过程中，我们抓住机会做了一些早该做的 Docsy 清理。关于破坏性与非破坏性 Docsy 专有改动的细节，请查阅 [changelog](https://github.com/google/docsy/blob/main/CHANGELOG.md#070)。其中特别有一个非破坏性但重要的改动值得留意：[[BSv5] Docsy variables cleanup … #1462](https://github.com/google/docsy/pull/1462)。

## 试一试！

如果想快速、初步地了解升级对你项目的影响，简单地升级 Docsy 然后看什么坏了，往往很有信息量。Docsy 团队对 Bootstrap 5 就是这么做的。真正破坏 Docsy User Guide 构建的只有一个改动：[color-yiq() 函数被重命名](https://getbootstrap.com/docs/5.2/migration/#sass)。

在这样的烟雾测试之后，我们建议按上面描述的方式系统性走一遍 Bootstrap [迁移页面](https://getbootstrap.com/docs/5.2/migration/)，以及 Docsy 的 [changelog](https://github.com/google/docsy/blob/main/CHANGELOG.md#070)。我在 [opentelemetry.io](https://opentelemetry.io/) 上用了这套方法，它也是第一个用 Bootstrap 5 版 Docsy 预发布版升级的基于 Docsy 的项目。升级[相当顺利](https://github.com/open-telemetry/opentelemetry.io/issues/2419)。OTel 网站的主要痛点在于升级到 Bootstrap 5 的[表单（forms）](https://getbootstrap.com/docs/5.2/migration/#forms)；这是迁移中不适用于 Docsy 的一个方面，因为 Docsy 只用了最简单的表单。

关于 OTel 迁移的更多内容，以及通用的、针对具体项目的迁移建议，我们会在[后续博客文章](https://www.cncf.io/blog/2023/08/04/upgrading-to-docsy-0-7-bootstrap-5/)中分享。与此同时，希望这篇技术文章的某些部分对你自己的迁移有所帮助。

急于迁移的 [CNCF 项目](https://www.cncf.io/projects/)网站可以把问题发到 CNCF 的 [#techdocs Slack 频道](https://cloud-native.slack.com/archives/CUJ6W5TLM)，或者更好的是，在 Docsy 仓库里[发起一个讨论](https://github.com/google/docsy/discussions/new)，这样你的问题也能帮到非 CNCF 的项目。迁移愉快！

特别感谢 Docsy 指导委员会以及为本文早期草稿提供反馈的其他评审者，也感谢所有为迁移工作做出贡献的人。

### 脚注：

\*[*Bootstrap 5.3 已于 5 月 30 日 GA*](https://blog.getbootstrap.com/2023/05/30/bootstrap-5-3-0/)*。将另有一次迁移工作，把* [*Docsy 带到 Bootstrap 5.3*](https://github.com/google/docsy/issues/1528)。

> 💡 **译注**：为什么 Sass 的导入顺序会这么敏感？Bootstrap 5 把环形/工具类的取值以 Sass map 的形式在 `_variables.scss` 里定义，而这些 map 的初始化依赖 `_functions.scss` 里的函数（比如 `map-merge` 包装）。如果你在 functions 之前就覆盖 `$grid-breakpoints` 之类的变量，Sass 会在求值阶段拿到未定义的函数或空 map，编译直接失败——报错往往指向变量定义行而不是 import 行，所以「顺序错了」看起来像「变量写错了」。

## 总结

- **升级大版本要先接受「不了解全貌」这件事。** Docsy 被拖到 Bootstrap 4 停止关键修复才动手，说明迁移成本的估算本身就是迁移最大的阻力；提前做功能冻结是必要的止损。
- **官方迁移指南是清单，不是文档。** 它的价值在于「逐节勾选」，而不是「读一遍」；用 issue 把每一节映射到具体 PR，才能保证没有静默漏改。
- **最危险的改动是不可见的布局语义变化。** 断点 mixin 的参数偏移、`.row` 只应以 `.col` 为直接子元素这类假设，都不会报编译错误，只会在某些屏幕宽度下布局错位。
- **烟雾测试只能发现构建级错误。** 「升上去看什么炸」对最平凡的项目够用，但对有定制布局的项目，必须补上系统性走查。
- **为依赖顺序买单比维护清单便宜。** 重复导入 `_functions.scss` 的代价远低于手工维护 40 多条导入并持续跟随上游变化。
