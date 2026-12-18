# Grafana 新可视化的抢先预览

> 原文标题：Sneak Preview of New Visualizations Coming to Grafana
> 原文链接：https://grafana.com/blog/sneak-preview-of-new-visualizations-coming-to-grafana/
> 发布日期：2019-04-12

---

## 核心要点

- Grafana 团队花了半年多时间重做面板与组件架构，第一批成果是新的单值类可视化 Bar Gauge，与 Singlestat、Gauge 同属一族。
- Bar Gauge 有三种显示模式：基础条形（可横向堆叠）、复古 LED 格（阈值边界在未点亮的格子上就能看出）、渐变（阈值颜色之间平滑过渡）。
- 阈值统一用 6.0 为新 Gauge 面板引入的 threshold editor 定义，颜色与阈值数量都不受限。
- 加上一行 CSS transition 就能让自动刷新的 dashboard 在状态切换时有过渡动画。
- Bar Gauge 将在 v6.2 以 beta 形式发布；现在可用 nightly build，在 `[panels]` 里设 `enable_alpha = true`（或环境变量 `GF_PANELS_ENABLE_ALPHA=true`）试用。

## 导读

这是 Torkel Ödegaard 的一篇产品预览，讲的是 Grafana 面板架构重做后的第一个新可视化：Bar Gauge。文章回答的问题很具体——为什么在已经有 Singlestat 和圆形 Gauge 的情况下还要再造一个单值图？答案是空间利用率：圆形表盘在小方块里还行，一旦需要拉伸或堆叠就浪费空间，而直条可以横向铺满、可以并排堆叠。读完你能知道三种显示模式各自解决什么、阈值从哪来，以及后续还会有什么改动（Singlestat 重做、Table 虚拟化、多图堆叠、非时序数据支持）。

---

过去半年多（甚至更久），我们一直在开发一套新的面板与组件架构，现在它终于开始结出果实，带来了新的可视化和新能力。

## 认识 Bar Gauge

我们不常引入全新的数据可视化方式，所以很高兴向你介绍单值类可视化家族（Singlestat、Gauge）的新成员：Bar Gauge。

用传统的圆形 Gauge 时，从远处看并不总能轻松分辨档位。当你只有一小块正方形区域时它没问题，但当你想要一个能高效拉伸或堆叠的东西时，它对空间的利用就不太好了。这让我开始琢磨直条形的 gauge。

### Bar Gauge 基础款

这个可视化一开始很简单：看起来很像柱状图。有最小值和最大值，每根条的颜色取决于定义的阈值以及分配给阈值的颜色。

![同一个面板容器里两种单值可视化的差别：圆形 Gauge 受限于正方形区域，Bar Gauge 能沿长边铺满，并可以按 series 横向堆叠。](/images/posts/grafana/170-sneak-preview-of-new-visualizations-coming-to-grafana/01-compare.svg)

*（截图：Bar Gauge 基础款，纵向排列）*

而且与 graph 面板不同，你可以把这些条横向堆叠。

*（截图：Bar Gauge 基础款，横向堆叠）*

### Bar Gauge 复古 LED 款

但我想要一个在视觉上更有趣的模式。我开始回想那些带离散 LED 单元的老式音响频谱显示。

*（截图：Bar Gauge 的 LED 模式）*

我着手在可视化里模仿那种效果，做出一个个小格，达到某个阈值就点亮。这种 gauge 的好处是，你能在未点亮的格子上看到阈值边界。你可以很容易看出它离 warning 还有多远、是不是快变红了。而且它看起来真的很酷！这个显示模式的几个例子见下图。

*（截图：LED 模式下不同阈值的对照）*

### Bar Gauge 渐变款

接下来，我把阈值变成了渐变。不是单一颜色，你可以从一个预定义的 "OK" 颜色开始，为不同阈值加上不同颜色。可以从绿到黄到橙到红，也可以反过来，或者任意组合。它非常灵活，阈值数量不限。我觉得这个效果相当不错。

*（截图：渐变模式）*

## 阈值编辑器

这些可视化用到的所有阈值，都是通过我们在 6.0 中为新 Gauge 面板引入的新阈值编辑器定义的。

*（截图：threshold editor）*

## 动画

加上 CSS transition 动画只是改一行的事，但它让这块 dashboard 好看多了。所以如果你有一个自动刷新的 dashboard，就能看到不同状态之间的动画过渡。

*（原文此处为一段视频：Your browser does not support the video tag.）*

## 正在路上的其他可视化

最近我在 Twitter 上分享了 Bar Gauge 的预览，反响……很正面。

[pic.twitter.com/JwZTVogRNy](http://pic.twitter.com/JwZTVogRNy)

— santak (@santak) 2019 年 3 月 15 日

我们很高兴又能开始在 Grafana 里开发新的核心可视化了。感觉这个方向已经好几年没有实质更新了。（因为确实如此！）

- 我们计划也更新 Singlestat 面板，让它的选项 UI 与新的 Bar Gauge、Gauge 面板保持一致。
- 新的 Gauge、Bar Gauge 和 Singlestat 面板将能够按每条 series、表格、列或行，进行纵向或横向重复。
- Table 面板会重写，采用虚拟化渲染（不用分页也更快）并加入新特性。
- 某种形式的多图可视化（许多图堆叠在一起）即将到来。
- 我们正在改进对非时序数据的支持。

## 试用并反馈

新的 Bar Gauge 面板将在下一个 Grafana 版本（v6.2）中以 beta 形式发布，但你现在就可以下载最新的 [nightly build](https://grafana.com/grafana/download/nightly) 试用。然后在你的[配置 / 环境变量设置](https://grafana.com/docs/installation/configuration/)里启用 alpha 面板。

```
[panels]
enable_alpha = true
```

也可以通过环境变量设置 `GF_PANELS_ENABLE_ALPHA=true`。

请在 GitHub 上[提交 bug 或反馈](https://github.com/grafana/grafana/issues/new/choose)。

下次见，祝画图愉快！Torkel Ödegaard

> 💡 **译注**：为什么新可视化要先藏在 `enable_alpha` 后面？因为 Grafana 的面板插件一旦发布就进入兼容性承诺：dashboard 的 JSON 里会写入面板类型和选项字段，后续改名或改语义会让老 dashboard 打不开或者渲染异常。把 alpha 面板做成一个开关，既能让愿意尝鲜的用户提前验证，又能把"选项 schema 还没定型"这件事显式告知对方。到 v6.2 转 beta 时，Bar Gauge 的选项已经基本稳定，但按惯例仍可能调整，所以升级前备份 dashboard JSON 是个好习惯。

## 总结

- 这次改动的实质是组件架构重做，Bar Gauge 只是第一个可见成果；同一套新架构后面还要承接 Singlestat 重做、Table 虚拟化与多图堆叠。
- 三种模式对应三种使用场景：基础款看当前值和阈值区间，LED 款靠"未点亮格子"预判离下一档还有多远，渐变款适合阈值多、想表达连续过渡的场景。
- 阈值只来自一处——6.0 引入的 threshold editor，因此同一块 dashboard 上 Gauge 与 Bar Gauge 的阈值语义一致，不用学两套。
- 横向可堆叠是关键差异。它把"每个实例一个小方块"的布局换成"一条实例一行的长条"，在多实例横向对比里空间利用率明显更好。
- v6.2 才 beta，现在只能用 nightly 加 `enable_alpha`；这意味着选项 schema 仍可能变，别把 alpha 面板放进生产 dashboard 就别无备份。
