# 我是如何开始给 Grafana 开源项目做贡献的

> 原文标题：How I started contributing to the Grafana open source project
> 原文链接：https://grafana.com/blog/how-i-started-contributing-to-the-grafana-open-source-project/
> 发布日期：2020-11-25

---

## 核心要点

- Grafana 仓库用 `effort/small`、`effort/medium`、`effort/large`、`effort/x-large` 四级工作量标签，新人靠 `effort/small` 就能筛出第一个能做完的 issue。
- 作者的第一份 PR 是给 grafana-ui 的 React 组件补文档；第二次是 Hacktoberfest 期间给数据库迁移表加一个索引。
- 选项目的判断标准可以量化：仓库是否活跃、维护者是否回复外部 issue、是否接受外部 PR、是否感谢贡献者。
- Grafana 用标签按领域（backend / frontend / alerting）、类型（bug / docs / discussion）、优先级多维分类，这是新人可自助导航的关键。
- 推荐的入门标签：`beginner friendly`、`good first issue`、`effort/small`、`effort/medium`、`help wanted`、`type/docs`。

## 导读

这篇回答的是一个很实际的问题：一个每天用 Grafana 画面板的工程师，怎么从「用户」变成「贡献者」。作者的路径不靠读源码入门，而是靠仓库的标签体系反向定位——先用 `effort/small` 把范围缩到「一个下午能做完」，再从文档这类低风险改动切入。读完你能拿到一套可复用的方法论：怎么判断一个开源项目值不值得投时间、怎么在两分钟内筛出第一个能合并的 PR，以及为什么「补文档」是新人最划算的第一步。

---

*Grafana Labs 是一家围绕开源项目的开源公司。我们相信开源，也相信回馈社区。这就是我们参与 [Hacktoberfest](https://github.com/topics/hacktoberfest) 的原因——鼓励开发者提交自己的第一个 GitHub pull request。这篇客座博客来自 Grafana 项目的一位新贡献者。*

我叫 [Karine](https://github.com/KarineValenca)，是一名软件工程师，所在的团队为客户提供监控解决方案。我日常工作中相当一部分时间是在 Grafana 里做 dashboard。从我刚开始用这个工具起，就一直被它的质量和易用性打动。当我发现它竟然还是开源工具时，更是吃了一惊。

我决定给 Grafana 做贡献，是因为我所在的公司发起了一项鼓励员工参与开源的倡议。这个倡议里有一点很有意思：它提供了一份清单，帮你判断一个开源项目是否值得投入——仓库活跃吗？社区友好吗？项目愿意接受新贡献者的 pull request 吗？它还鼓励你去为自己日常使用的开源项目做贡献。

我翻了一些自己日常在用的项目，但没有一个看起来适合贡献。有时候仓库很乱，很难找到需要帮忙的 issue；有时候维护者对外部贡献者并不友好，他们不回复用户开的 issue，也不接受外部贡献者的 PR；更糟的是，有时候他们连一句谢谢都不给贡献者。

前面说过，我日常工作就在用 Grafana，所以我想，去看看它的仓库、找找有没有我能做的事，应该是个好主意。当我打开仓库的 issue 列表时，它的组织程度让我印象很深：维护者在积极回复社区开的 issue；而且他们用了大量标签，按领域（backend、frontend、alerting 等）、类型（bug、docs、discussion 等）、优先级等等对 issue 分类。

有一类标签特别吸引了我的注意：工作量（effort）标签。一共四级——small、medium、large、x-large。正是这些标签帮我找到了第一个可以贡献的 issue。因为是第一次给 Grafana 贡献，我觉得找一个小工作量的 issue 比较合适。于是我按 `effort/small` 标签过滤，看了看有哪些可做的。我找到一个给 grafana-ui 里某些 React 组件补文档的 issue，挑了一个组件，研究它，然后写好了文档。我开了 pull request，几位维护者对提升文档质量提了建议；我按建议改了，然后他们合并了我的第一个 PR！

Hacktoberfest 期间，我决定再贡献一次。那是我第一次参加这个活动，非常兴奋。我同样靠标签找到了第二个 issue，只不过这次用的是 `beginner friendly` 和 `Hacktoberfest`。那个 issue 的要求是给数据库的迁移表加一个新索引。贡献流程是一样的：研究代码、写代码修掉问题，然后开 PR；维护者 review 并提了建议，我改完之后他们合并了。

如果你也有兴趣开始给 Grafana 做贡献，下面这些标签可以帮你找到第一个上手的 issue：

- `beginner friendly`
- `good first issue`
- `effort/small`
- `effort/medium`
- `help wanted`
- `type/docs`

其他项目可能也有类似的标签，你可以照着找。

给 Grafana 做贡献的体验非常好。社区很友好，他们愿意帮助新贡献者。我期待以后能贡献更多！

> 💡 **译注**：这套 `effort/*` 标签的价值不在于「分类」，而在于把「我该不该接这个 issue」变成一个可以两秒判断的问题。开源新人真正的门槛往往不是技术，而是**范围不确定性**——打开一个 issue 不知道底下埋着多少东西，于是干脆不开始。用工作量标签把范围锁死，等于替新人做了风险定价。同样的思路也可以反过来用在维护者一侧：如果仓库没有这类标签，新人就只能靠「猜」，而猜错的成本是开一个永远合不进去的 PR。作者列的六个标签里，`type/docs` 和 `effort/small` 是可以叠加的，文档类 + 小工作量几乎必然能合——这也是很多项目的文档永远缺人的结构性原因。

---

## 总结

- **入门靠筛选，不靠硬啃源码**：先用标签把搜索空间压到「一个下午能做完」，再从文档这类低风险改动起步。
- **仓库的标签体系就是新人导航**：`effort/*` 解决范围不确定性，`type/*` 解决「我能不能做」的问题，两者叠加才是可执行的入口。
- **选项目先看四个信号**：仓库活跃度、维护者是否回复外部 issue、是否接受外部 PR、是否感谢贡献者。四条里缺两条以上，投入产出比通常不划算。
- **第一次 PR 的目标是「被合并」而不是「写得漂亮」**：作者两次都是先提、再按 review 建议迭代，这个过程本身就是学习项目规范的最快方式。
- **Hacktoberfest 只是催化剂**：真正让作者留下来的是社区反馈的质量——维护者给了具体建议，而不只是一句 LGTM。
