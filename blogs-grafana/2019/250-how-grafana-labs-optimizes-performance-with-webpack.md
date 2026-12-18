# Grafana Labs 如何用 webpack 优化性能

> 原文标题：How Grafana Labs Optimizes Performance with webpack
> 原文链接：https://grafana.com/blog/how-grafana-labs-optimizes-performance-with-webpack/
> 发布日期：2019-08-27

---

## 核心要点

- 优化的第一步不是改配置而是量：作者用 Chrome DevTools 里的 Lighthouse 跑基线，确认最大瓶颈是下载资源体积，尤其是 JS 越大解析编译越慢。
- 用 webpack bundle analyzer 的交互式矩形树图看出 Grafana 只产出三个 bundle，其中 `vendor` 把所有外部依赖打成一个巨型文件。
- Chrome DevTools 的 coverage 面板给出关键数字：**4 MB、约三分之二的下载资源没有被使用**，这就是优化的靶心。
- 手段是 `dynamic import` 做代码分割：把体积大又用得少的 `brace` 与 `rst2html` 拆出去按需加载，再进一步按路由切分 Explore 与 dashboard 的代码。
- 效果体现在 First Contentful Paint、First Meaningful Paint、Speed Index 三项指标上，叠加 HTTP/2 后收益更大；后续还能靠裁剪 HTML/DOM 节点与清理冗余 CSS 继续提升。

## 导读

这篇讲的是一个团队怎么把「性能很重要但总被忽略」从口号变成流程：先有基线，再有靶心，最后才是改配置。作者没有停在「我调了几个 webpack 参数」，而是把三步串成了可复用的方法——Lighthouse 量指标、bundle analyzer 看结构、coverage 找浪费，然后才用 dynamic import 把三分之二的未使用资源砍掉。读完之后你会知道为什么「把所有依赖打进一个 vendor 文件」在 HTTP/2 时代依然可能是错的，以及按路由切代码时优先挑哪一类包下手。

---

性能是那种大多数人都会同意非常重要、却往往被忽视的东西。有鉴于此，我想分享一下我们最近审计 Grafana 产品性能的做法，以及我们是如何着手改进它的。

## 审计

谈到优化时，有一句话经常被反复转述：「如果你无法度量它，你就无法管理它。」这话确实有道理，所以在动任何改动之前，我需要先审计 Grafana，以便弄清楚 1）我们在性能上处于什么位置，2）哪些区域值得进一步排查。

幸运的是，Google 的 [Lighthouse](https://developers.google.com/web/tools/lighthouse/) 套件让你可以直接在 Chrome 开发者工具里审计站点。它用起来极其简单，并提供了一批非常有用的指标来评估页面性能——比如 first contentful paint、first meaningful paint、time to interactivity 等等。这些指标给了我们一个具体的改进目标。而且 Lighthouse 还会给出可以采取哪些步骤来提升性能的建议。

从审计结果看，最大的瓶颈很明显是下载资源的体积。尤其是 JavaScript，JS 文件越大，解析和编译需要的时间就越长，这很合理。

## 解决方案

看起来调整 Grafana 开源 JavaScript 模块打包器 [webpack](https://webpack.js.org/) 的配置，会是一个改善性能的好办法。为了帮忙，我用了一个非常好用的工具 [webpack bundle analyzer](https://github.com/webpack-contrib/webpack-bundle-analyzer/)，它能让你用交互式矩形树图来研究产出的 bundle。

下面是任何优化之前、webpack bundle analyzer 给出的产物结构（原为截图，此处从略）：

从输出可以看出会产出三个 bundle：1. 一个「vendor」bundle，包含 Grafana 所有外部依赖；2. 一个主 bundle，包含（几乎）所有 Grafana 内部代码；3. 一个用 webpack 的 dynamic import 特性产出的、包含部分 Explore 相关代码的 bundle。

把所有外部依赖放进一个大文件的问题在于：在任何一个时刻，大部分资源其实都用不到。

换句话说：我们在没有任何实际理由的情况下，下载了*大量*数据。

Chrome 开发者工具有一个很方便的「coverage」功能，能让我们精确找出有多少内容没被用上。

我们可以在底部看到，有 4 MB、也就是下载资源的三分之二，没有被使用。

有几种办法可以改善这一点。其中之一是 [dynamic import](https://webpack.js.org/guides/code-splitting/)，这是 webpack 的一个特性，允许我们把某些资源从 bundle 里拆出来，在真正需要它们之前一刻才「懒加载」。

我们已经对 [Explore](https://grafana.com/docs/features/explore/?pg=how-grafana-labs-optimizes-performance-with-webpack&plcmt=in-text) 这么做了。理想情况下[懒加载](https://grafana.com/blog/2019/07/08/a-closer-look-at-lazy-loading-grafana-dashboards/?pg=how-grafana-labs-optimizes-performance-with-webpack&plcmt=in-text)应该用在每个包上，但一个好的起点是先把这项技术用在体积大、使用频率低的包上。

对 Grafana Labs 来说，符合这个描述的两个候选是 [brace](https://github.com/thlorenz/brace) 和 [rst2html](https://github.com/thoward/rst2html)。使用 dynamic import 之后，webpack 会分别为这两个包各产出一个 bundle，但只有当应用真正需要它们时才会去下载。这很好，因为这意味着我们不再下载用不到的资源，同时在这个过程中省下了空间和带宽。

dynamic import 的另一个绝佳用例是基于路由的代码分割。与其一次性加载 Explore 和 dashboard 的资源，我们可以用基于路由的代码分割，只下载与当前在 Grafana 里做的那件事相关的资源。

我们也可以把这种做法用到 Grafana 的[内置数据源](https://grafana.com/docs/features/datasources/?pg=how-grafana-labs-optimizes-performance-with-webpack&plcmt=in-text)上，这样只会加载当前正在使用的那个数据源所对应的插件代码。

下图是这三层优化手段叠加后的效果：从「一个大 vendor 包」逐层收缩到「按需加载」。

![优化路径自上而下逐层收窄：先按「大而无用」挑出候选包做 dynamic import，再把入口按路由切开，最后把数据源插件也纳入按需加载，于是首屏只需要下载当前场景真正用到的那一小块。](/images/posts/grafana/250-how-grafana-labs-optimizes-performance-with-webpack/01-layers.svg)

这些改动之后，coverage 面板里未被使用的比例明显下降（原为截图，此处从略）。同时，bundle analyzer 里的产物从三个大块变成了多个按需加载的小块，首屏需要下载的字节数随之减少。

> 💡 **译注**：这里最容易误读的一点是「拆得越碎越好」。dynamic import 把代码切成多个 chunk，意味着浏览器要多发几个请求；在 HTTP/1.1 下每个域名同时只开 6 个连接，切得太碎反而会被队头阻塞拖慢，所以作者特意提到 HTTP/2 能让收益「更大」——多路复用把额外请求的代价降到了几乎为零。真正决定要不要拆的判据不是包的大小，而是「使用频率 × 体积」：`brace`（Brace 编辑器）和 `rst2html` 都属于体积大、只在少数页面用到的类型，拆出去稳赚；而每个页面都要用的核心库拆出去只会多出几次往返。

## 结果与下一步

肯定还有改进空间，但作为起点已经不错了！

可以看到，几个关键性能指标，如 [First Contentful Paint](https://developers.google.com/web/tools/lighthouse/audits/first-contentful-paint)、[First Meaningful Paint](https://developers.google.com/web/tools/lighthouse/audits/first-meaningful-paint) 和 [Speed Index](https://developers.google.com/web/tools/lighthouse/audits/speed-index)，在我们的改动之后都有显著改善。用上 HTTP/2 之后，这些性能指标还能进一步提升。

Dashboard 与 Explore 两处的性能对比图显示，三条指标曲线在改动后同时下移（原为截图，此处从略）。

按照这个[有用的 GitHub 仓库](https://github.com/GoogleChromeLabs/webpack-libs-optimizations)的建议，我们还做了一些其他小改动，它解释了如何优化常见依赖，比如 moment、lodash 和 react。

顺着这些改进往下走，一个不错的下一步是精简 HTML 的体积，尤其是我们那些使用频率较高的 React 组件——因为 DOM 节点越少，需要渲染的东西就越少。此外，整理 CSS、消除重复和未被使用的样式，也可能带来一些性能收益。

## 总结

- 顺序很重要：先有 Lighthouse 的基线指标，才知道该改什么；跳过度量直接改 webpack 配置，大概率是在优化「感觉上的问题」。
- 判断是否值得拆包的公式是「体积 × 使用频率」，不是单纯看大小；`brace`、`rst2html` 这类冷门大户是理想候选，核心公共库则不是。
- HTTP/2 是这套方案的前置条件之一：代码分割会增加请求数，HTTP/1.1 的连接数限制会吃掉收益，这也是作者强调 HTTP/2 后指标「更好」的原因。
- 文中 4 MB、三分之二未使用这些数字来自当时的 Grafana 版本与构建产物，只能当作方法示例，不能直接套到今天的版本上。
- 拆包只是第一层；真正的长尾收益在 HTML/DOM 复杂度与 CSS 冗余上，这两块往往比 JS 更难改，也更少人愿意碰。
