# 想为 OpenTelemetry 贡献代码？我是这样做的

> 原文标题：Thinking about contributing to OpenTelemetry? Here's how I did it.
> 原文链接：https://opentelemetry.io/blog/2023/contributing-to-otel/
> 发布日期：2023-10

---

## 核心要点

- 开源贡献是指为开源项目提供代码、文档、测试、反馈等各种形式的帮助
- Pull Request 是 GitHub 上提交代码变更的机制
- 虽然"把自己暴露在审查者面前"可能令人紧张，但这是开源协作的核心方式，也是学习和成长的绝佳机会

## 导读

开源贡献是指为开源项目提供代码、文档、测试、反馈等各种形式的帮助；Pull Request 是 GitHub 上提交代码变更的机制；虽然"把自己暴露在审查者面前"可能令人紧张，但这是开源协作的核心方式，也是学习和成长的绝佳机会。全文分 2 个小节展开。

---

![橙色天空下的水面日落，前景是长长的草](https://opentelemetry.io/blog/2023/contributing-to-otel/turks-sunset.jpg)

你是 [OpenTelemetry](/)（OTel）实践者吗？你是否曾想为 OpenTelemetry 做贡献，却不知从何开始？那么，朋友，你来对地方了！

我从自己亲身经历出发，想分享一些有价值的心得——关于我发现的、参与这个活跃且包容的开源社区的有效方式。

## 为开源做贡献可能很吓人！

坦白说吧。我们大多数人在日常的科技工作中（或者副业中？）都在使用开源项目。但 _为_ 这些开源项目做贡献呢？我不知道你怎么想，但对我来说，直到去年，为开源做贡献这件事就是 _可怕_！我的意思是，当你打开一个 [pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests)（PR）时，_[you are putting yourself out there][]_，去接受那些 GitHub 头像——也就是你要贡献的仓库的 approver 列表——的审视。天哪！

> 💡 **译注**：`approver` 不是「代码写得好」的头衔，而是仓库里一个**具体的权限位**：只有被列入某个目录 `APPROVERS` 文件的人，其 `/approve` 评论才能让 PR 通过必需的评审检查。所以新人看到的那排头像，本质上是「谁有权按这个按钮」的名单——这也解释了为什么 PR 常常由 Kubernetes 的 Prow 机器人（`/lgtm`、`/approve`）而不是人来标记状态。

但尽管打开一个 PR 的想法很吓人，当你的贡献被合并进代码库时也是 _非常令人满足_ 的！最重要的是，你的贡献可以帮助他人！！这有多酷？

## 为 OTel 做贡献的方式

好了。你现在是不是有点热血沸腾了？太好了。我们来看看为 OTel 做贡献的几种方式。

### 为 OTel 文档做贡献

你是 OTel 新手？对为开源项目贡献代码有点忐忑？别担心！为 OpenTelemetry（或任何开源项目）做贡献的最好、最简单的方式之一就是为文档做贡献！记住，新手并不是劣势。事实上，对文档而言它是优势：因为你没有深陷 OTel 世界，新人恰恰是评估 OTel 文档的完美人选！

每当我需要深入一个新的 OTel 概念时，我总是先转向文档寻求指引。有时它们有我需要的全部信息，有时没有。这通常意味着我得在文档之外再挖一些，比如寻找外部博客、请教技术朋友等。一旦我填补了那个知识空白，我会做两件事：

1. 我会写博客。示例见 [OTel Python Logging Auto-Instrumentation with the OTel Operator](https://medium.com/cloud-native-daily/lets-learn-about-otel-python-logging-auto-instrumentation-with-the-otel-operator-663247666570) 和 [Let’s Learn About the OTel Operator’s Target Allocator!](https://adri-v.medium.com/lets-learn-about-the-otel-operator-s-target-allocator-47a2b1f07562)。
2. 我会为 OTel 文档做贡献。示例见 [Include docs about Python logs auto-instrumentation](https://github.com/open-telemetry/opentelemetry.io/pull/3195)、[Add troubleshooting guidance to OTel Operator auto-instrumentation docs](https://github.com/open-telemetry/opentelemetry.io/pull/3098) 和 [Update Python auto-instrumentation docs](https://github.com/open-telemetry/opentelemetry.io/pull/2130)。

> ✨ **注：**✨ 第二点 _尤其_ 重要，因为让 OTel 文档成为“所有 OTel 事务的真理之源”的最佳方式，就是让像我们这样的人在发现空白时为文档做贡献。

了解更多关于[为 OTel 文档做贡献](https://opentelemetry.io/docs/contributing/)。

> ✨ **注：**✨ 如果你发现 OTel 文档的贡献指南令人困惑或有错误，改进它们也是一种很棒的贡献方式！😉

### 在 OTel 博客上写文章

为 OTel 做贡献的另一种好方式是在 [OpenTelemetry 博客](https://opentelemetry.io/blog)上写文章。如果你在 OpenTelemetry 中做了一些有趣的事情，或在组织内做过复杂的 OTel 实现，OpenTelemetry 博客是向广大社区分享的好方式。只要你的内容不是在推销产品，或要求读者付费才能复现你的工作，你的博客文章都受欢迎！

你可以看看我之前博客文章的一个示例：[Running the OpenTelemetry Demo App on HashiCorp Nomad](https://opentelemetry.io/blog/2022/otel-demo-app-nomad/)。

了解更多关于[向 OTel 博客投稿](https://opentelemetry.io/docs/contributing/blog/)。

### 加入 OTel 终端用户工作组

你刚开始使用 OTel，想与其他 OTel 实践者交流？你有想与更广大 OTel 社区分享的反馈？或者你是更资深的 OTel 实践者，想与社区分享你的故事或用例？那么 OTel 终端用户工作组（End User Working Group，EUWG）可能正是你要找的地方！这个小组由 OpenTelemetry 实践者组成，每月聚几次：

- 通过 [OTel End User Discussions](https://opentelemetry.io/community/end-user/discussion-group/) 分享反馈并提问
- 通过 [OTel Q&A](https://opentelemetry.io/community/end-user/interviews-feedback/) 分享 OpenTelemetry 采用故事
- 通过 [OTel in Practice (OTiP)](https://opentelemetry.io/community/end-user/otel-in-practice/) 分享 OpenTelemetry 特定领域的知识

顺便说一句，我也是 co-chair 之一。就这样…😉

了解更多关于 [OTel EUWG](https://opentelemetry.io/community/end-user/)。

### 为 OpenTelemetry Demo 做贡献

如果你想贡献代码，但还没准备好为核心 OTel 代码做贡献，那也许可以看看 [OTel Demo](https://opentelemetry.io/docs/demo/)。OTel Demo 是一个分布式在线望远镜商店应用，包含多种语言编写的服务，并使用 OpenTelemetry 进行插桩。这是学习用你选择的语言为代码插桩的好方式。

[根据 OTel Demo 文档](https://github.com/open-telemetry/opentelemetry-demo#welcome-to-the-opentelemetry-astronomy-shop-demo)，demo 的目的是：

- 提供一个现实的分布式系统示例，可用于演示 OpenTelemetry 插桩和可观测性。
- 为厂商、工具作者和其他人构建一个基础，以扩展和演示他们的 OpenTelemetry 集成。
- 为 OpenTelemetry 贡献者创建一个活的示例，用于测试新版本的 API、SDK 和其他组件或增强。

OTel Demo [刚迎来一周岁生日](https://opentelemetry.io/blog/2023/demo-birthday/)，自首次发布以来已走过了很长一段路。随着 OTel 演进，OTel Demo 也必须同步演进，以确保使用最新最好的 [OTel Collector](https://opentelemetry.io/docs/collector/) 和各语言插桩版本。简而言之，总有工作要做！

你可以看看我的一个贡献示例：[Integrate with existing metrics code](https://github.com/open-telemetry/opentelemetry-demo/pull/432)。

了解更多关于如何[为 OTel Demo 做贡献](https://github.com/open-telemetry/opentelemetry-demo/blob/59c9b2ca32be41e464fedc1eed6dcf4ad1503c3d/CONTRIBUTING.md?from_branch=main)。

### 加入一个特别兴趣小组

想再冒险一点？那为什么不加入其他 OTel [特别兴趣小组](https://en.wikipedia.org/wiki/Special_interest_group)（SIG）？加入 SIG 后，你可以为 SDK 开发、库的自动插桩、[OTel Collector](https://opentelemetry.io/docs/collector/) 和 [OTel Operator](https://opentelemetry.io/docs/platforms/kubernetes/operator/) 等做贡献。你甚至不需要是常规贡献者。有时贡献源于需求。比如你可能在 Collector 中发现了一个 bug。为什么不试着修一下？或者你和你团队迫切需要某个功能。为什么不试着实现它？

不过，在你开始写代码之前，应确保：

1. 在[相应的 GitHub 仓库](https://github.com/open-telemetry)提 issue
2. 与 [Slack](https://communityinviter.com/apps/cloud-native/cncf) 上的人确认这个功能是否需要/被期望
3. 参加 [SIG 会议](https://shorturl.at/beJ09)之一，分享你的具体兴趣和需求

我毫不幻想为 OTel 贡献代码是件轻而易举的事。远非如此。如果你最终要贡献代码，一种减轻独自承担压力/学习曲线的方式是：与一位愿意帮忙的 OTel 社区成员结对实现这类代码改动。我发现 OTel 里的人都非常乐于助人和欢迎。

你可以看看我的一个贡献示例：[Specify gRPC endpoint in otlp receiver config](https://github.com/open-telemetry/opentelemetry-helm-charts/pull/531)。

了解更多关于 [OTel SIGs](https://opentelemetry.io/community/#special-interest-groups)。

### 最后的想法

如我们所见，为 OpenTelemetry 做贡献的方式有很多——文档贡献、写博客、加入终端用户工作组、为 OTel Demo 贡献，或加入一个 SIG。

但等等…还有更多！你也可以在“官方”OpenTelemetry 渠道（即 GitHub 和 Slack）之外为 OpenTelemetry 做贡献。这包括做关于 OpenTelemetry 的演讲、上播客推广 OpenTelemetry、告诉你的朋友和家人关于 OpenTelemetry……等等！任何帮助都有用！

没有所谓的小贡献，因为每一点都积少成多，帮助让 OpenTelemetry 变得更棒。

作为最后的想法，我总是鼓励大家写博客分享 OTel 的发现。显然，我也这么做。但请同时通过直接为 OTel 文档和博客做贡献来分享这些发现，以确保我们有一个真理之源，让每个人——无论是 OTel 新手还是资深实践者——都能从中受益。

[you are putting yourself out there]:
  https://open.spotify.com/episode/5YrBEsXoJV3UjrHRrLRqBP?si=BpWISRD0SLytJF-vJ02sSA

---

## 总结

**关键结论**

- 开源贡献是指为开源项目提供代码、文档、测试、反馈等各种形式的帮助
- Pull Request 是 GitHub 上提交代码变更的机制
- 虽然"把自己暴露在审查者面前"可能令人紧张，但这是开源协作的核心方式，也是学习和成长的绝佳机会

**行文脉络**

- 为开源做贡献可能很吓人！
- 为 OTel 做贡献的方式

*（本段由正文结构与核心要点自动整理。）*
