# Docsy 2024 年度回顾：采用量增长与功能增强

> 原文标题：Docsy 2024 review: adoptions and enhancements
> 原文链接：https://www.cncf.io/blog/2025/01/07/docsy-2024-review-adoptions-and-enhancements/
> 发布日期：2025-01-07

---

## 核心要点

- Docsy 的使用量在 2024 年**增长 57%**，从 1.4K 个项目涨到 **2.2K 个**。
- 全年发布三份 release，每份都在保稳定之外至少带一个大功能：`0.9.0` 上 CI 测试与页脚定制，`0.10.0` 上暗色模式，`0.11.0` 上 RTL（从右到左）语言支持。
- **CI 测试**用 GitHub Actions 在 Linux 与 Windows 上跑，是 2024 年对稳定性贡献最大的开发侧改动。
- **暗色模式**由 Bootstrap 5.3 的 color themes 支撑，是发布前被点赞最多的功能需求；它同时标志着 2021 年启动的 Bootstrap 5 迁移收尾。
- **RTL 支持**通过 Bootstrap 采用的 RTLCSS 框架重新引入，替换了 Docsy 2023 年那份已废弃的自研方案；需求方包括 Kubernetes 与 OpenTelemetry 这两个 2024 年「速度最快」的 CNCF 项目。
- Kubernetes 网站正从 Docsy v0.2 大幅升级到最新版，`0.3.x`、`0.5.x` 分步推进以削减技术债。

## 导读

这是一份开源项目年度复盘，作者是 Docsy 项目指导委员会（Docsy Steering Committee）成员 Patrice Chalin。文章的价值在于它把一个「Hugo 文档主题」的 2024 年拆成了三条互相咬合的线索：稳定性（CI 测试）、可访问性与外观（暗色模式）、国际化（RTL），然后用量化数据说明这些工作换来了什么——57% 的采用增长。对正在维护文档站点的人来说，后半段的信息更有操作性：哪些大站正在迁移、卡在哪些版本、以及下一份 release 里社区投票最高的三个需求是什么。

---

*作者：[Patrice Chalin](https://github.com/chalin)（[CNCF](https://www.cncf.io/)），代表 [Docsy 指导委员会](https://www.docsy.dev/blog/2022/hello/#introducing-the-psc)*

回望 2024 年，看到我们在 [2024 年优先级](https://www.docsy.dev/blog/2023/priorities-for-2024/)里列出的目标上稳步推进，是件令人兴奋的事。这一年我们聚焦于三点：增强稳定性、改进国际化、以及交付人们期待已久的功能，比如暗色模式和持续集成（CI）测试。

> Docsy 的使用量在 2024 年**增长了 57%**，从 1.4K 个项目涨到 2.2K 个！[1](https://www.docsy.dev/blog/2024/year-in-review/#fn:1)

下面展开 2024 年的开发亮点，并顺便展望一下前方还有什么。

## Release 亮点

这一年我们发布了三份 release，每一份都以稳定性为重点，同时至少引入一项重大的功能增强。要点如下：

- **[0.9.0](https://www.docsy.dev/blog/2024/0.9.0/)** 带来了*期待已久*的：
  - **CI 测试**，通过 GitHub Actions 在 Linux 和 Windows 上运行，以保证质量与可靠性。
  - **页脚定制** —— 这是 Docsy [挂得最久的 issue（#2）](https://github.com/google/docsy/issues/2)！—— 此外还改进了仓库链接、增强了可访问性与外观。
- **[0.10.0](https://www.docsy.dev/blog/2024/0.10.0/)：**
  - 通过升级到 Bootstrap 5.3 启用了[配色主题与**暗色模式**](https://www.docsy.dev/blog/2024/0.10.0/#color-themes-and-dark-mode-support)，这标志着 2021 年启动的 [Bootstrap 5 迁移](https://github.com/google/docsy/issues/470)完成。同时为兼容暗色模式调整了 shortcode 与样式。
  - 处理了核心升级到 Hugo 0.123.0 带来的破坏性变更。
- **[0.11.0](https://github.com/google/docsy/releases/tag/v0.11.0)：**
  - 通过重新引入**从右到左（RTL）语言支持**（借助 Bootstrap 的 RTL 能力）增强了国际化。

## 重大功能增强

除了对 Docsy 稳定性有重要贡献的 CI 测试之外，2024 年还引入了以下面向用户的主要增强。

### 暗色模式支持

[暗色模式](https://www.docsy.dev/blog/2024/0.10.0/#color-themes-and-dark-mode-support)是它在 v0.10.0 首次亮相之前**获赞最多**的 Docsy 增强需求。该功能由 Bootstrap 5.3 的配色主题驱动，内置了亮色/暗色切换的菜单选择器，接入成本很低。

我们还计划在 [Docsy 示例站](https://github.com/google/docsy-example)里[启用暗色模式](https://github.com/google/docsy-example/issues/285)，让采用变得更简单。暗色模式已经被一些知名项目采用，例如 OpenTelemetry（[opentelemetry.io#4023](https://github.com/open-telemetry/opentelemetry.io/issues/4023)）。

### 从右到左（RTL）语言支持

[RTL 语言支持（#1933）](https://github.com/google/docsy/pull/1933)通过 Bootstrap 所使用的成熟且经过充分验证的 [RTLCSS](https://rtlcss.com/) 框架重新引入，替换了 Docsy 从 2023 年起那份已废弃的自研 RTL 方案。

这项增强回应了长期存在的多语言文档需求。值得注意的是，提出 RTL 需求的都是基于 Docsy 的大型站点，其中包括 [CNCF](https://www.cncf.io/) 2024 年[速度最快](https://www.cncf.io/blog/2024/07/11/as-we-reach-mid-year-2024-a-look-at-cncf-linux-foundation-and-top-30-open-source-project-velocity/)的两个项目：

- [Kubernetes](https://kubernetes.io/)：[从右到左语言支持 #22730](https://github.com/kubernetes/website/issues/22730)
  - [网站本地化为阿拉伯语（ar）#22726](https://github.com/kubernetes/website/issues/22726)
  - [网站本地化为波斯语（fa）#22727](https://github.com/kubernetes/website/issues/22727)
- [OpenTelemetry](https://opentelemetry.io/)：
  - [增加波斯语版本的网站页面 #4990](https://github.com/open-telemetry/opentelemetry.io/issues/4990)

## 采用情况与 Docsy Starter

2024 年最令人振奋的进展之一，是 Docsy 采用量的持续增长。GitHub 分析显示使用量**增长 57%**，截至本文写作时已达 **2.2K 个项目**。

CNCF 项目中的采用量相比我们的 [2023 年报告](https://www.cncf.io/blog/2023/01/19/fast-and-effective-tools-for-cncf-and-open-source-project-websites/)也有所增长。这一年，[Linux Foundation 导师计划学员](https://www.cncf.io/blog/2024/09/27/congratulations-to-45-cncf-term-1-2024-lfx-program-mentees/) [Sandra Dindi](https://mentorship.lfx.linuxfoundation.org/project/e35f28f9-f333-47a8-a76a-119567cf10ca) 和 [Dariksha Ansari](https://mentorship.lfx.linuxfoundation.org/project/34314eb1-0fc3-4802-ab04-2265418c2e48) 使用 [CNCF Docsy starter](https://github.com/chalin/docsy-starter) 把以下站点迁移到了 Docsy：

- **[The Update Framework](https://theupdateframework.io/)**（[theupdateframework.io#105](https://github.com/theupdateframework/theupdateframework.io/pull/105)）
- **[in-toto](https://in-toto.io/)**（[in-toto.io#76](https://github.com/in-toto/in-toto.io/issues/76)）

此外，[Kubernetes 网站](https://github.com/kubernetes/website)正在从 v0.2 做一次幅度不小的 Docsy 升级，以对齐最新版本、削减技术债：

- [对齐上游 Docsy kubernetes.io#41171](https://github.com/kubernetes/website/issues/41171)
- [逐步把 Docsy 更新到最新版 kubernetes.io#44002](https://github.com/kubernetes/website/issues/44002)

升级进展顺利，[0.3.x 升级](https://github.com/kubernetes/website/pull/48721)与 [0.5.x 升级](https://github.com/kubernetes/website/issues/48807)里记录的持续工作可以佐证。

> 💡 **译注**：为什么一个「文档主题」的版本升级值得写进年度复盘？因为 Docsy 是 Hugo 主题，站点是把它当 vendored 依赖整份拷进自己仓库的（Kubernetes 网站就是如此），主题里的 shortcode、layout、Bootstrap 版本全部暴露给下游。于是每一次上游版本跃迁都意味着下游要跟着改模板、改样式、验证渲染——这也是 Kubernetes 要从 v0.2 一级一级往上升，而不是直接跳到最新版的原因：跨太多版本一起改，出问题无法二分定位。

## 接下来是什么？

展望未来，我们很期待继续支持各项目的 Docsy 升级与采用工作，例如 [gRPC（grpc.io#1389）](https://github.com/grpc/grpc.io/issues/1389)与 [Jaeger（jaegertracing#746）](https://github.com/jaegertracing/documentation/issues/746)。

关于暂定在 2025 年第一份 release 中推出的功能，见 [Release 0.12.0 筹备 #2108](https://github.com/google/docsy/issues/2108)。目前获赞最多的增强需求是：[2](https://www.docsy.dev/blog/2024/year-in-review/#fn:2)

- [右侧目录（TOC）的导航指示 #349](https://github.com/google/docsy/issues/349)
- [仓库 / 页面元信息链接的修复与改进 #1841](https://github.com/google/docsy/issues/1841)，尤其是针对 [GitLab](https://github.com/google/docsy/issues/375) 的部分
- [去掉 jQuery #1436](https://github.com/google/docsy/issues/1436)

感谢所有让 2024 年对 Docsy 而言意义非凡的贡献者与用户。祝你 2024 年收尾愉快、2025 年开局顺利！让我们继续一起打磨出色的文档。

---

1. 基于写作时 GitHub 分析的 [Docsy 依赖者统计](https://github.com/google/docsy/network/dependents)。[↩︎](https://www.docsy.dev/blog/2024/year-in-review/#fnref:1)
2. 记得去[为你最想要的功能投票](https://github.com/google/docsy/issues)。[↩︎](https://www.docsy.dev/blog/2024/year-in-review/#fnref:2)

---

## 总结

- **采用量是这份复盘的硬指标**：1.4K → 2.2K 个项目、57% 增长，说明「稳定性 + 国际化 + 外观」这三条路线选对了方向。
- **三份 release 各有明确主题**：0.9.0 补工程基建（CI）与积累最久的需求（页脚定制），0.10.0 交付呼声最高的暗色模式并收尾 Bootstrap 5 迁移，0.11.0 补国际化短板（RTL）。
- **CI 测试是最不显眼但收益最长的改动**：Linux + Windows 双平台跑 GitHub Actions，才让后续两份 release 敢动 Bootstrap 与 Hugo 这类核心依赖。
- **RTL 走的是「换实现」而非「补丁」路线**：弃用自研方案、改用 RTLCSS，代价是一次重写，收益是后续跟随 Bootstrap 演进不再需要单独维护一套 RTL 逻辑。
- **大站的迁移是分步走的**：Kubernetes 从 v0.2 经 0.3.x、0.5.x 逐级上升，与「一次跳到底」相比更容易定位回归。
- 一句话概括：Docsy 在 2024 年把「能用的主题」推进成了「有 CI、有暗色模式、有多语言支持的可持续项目」。
