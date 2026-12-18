# 把 OpenAI 集成进 Grafana 数据源的经验教训

> 原文标题：Lessons learned from integrating OpenAI into a Grafana data source
> 原文链接：https://grafana.com/blog/lessons-learned-from-integrating-openai-into-a-grafana-data-source/
> 发布日期：2023-07-26

---


## 核心要点

- ChatGPT 是 OpenAI 发布的产品，基于 GPT-3（现在是 GPT-4）系列模型，但它使用基于人类反馈的强化学习（RLHF）进行训练
- RLHF + GPT-3 与 GPT-4 的这种组合，把 ChatGPT 的表现推到了远超以往 LLM 产品的水准
- GitHub 在 2021 年推出了 Copilot AI 助手，并在此后持续改进它
- 拥有 GitHub 的微软把这个想法推进到下一步：Microsoft 365 Copilot
- 用户必须先在 ADX 的配置里提供自己的 OpenAI API key，才能使用这项功能

## 导读

得益于一连串的发布与产品推出，例如 [Stable Diffusion](https://github.com/Stability-AI/stablediffusion)、[Midjourney](https://www.midjourney.com/home/)、OpenAI 的 [DALL-E](https://openai.com/dall-e-2) 与 [ChatGPT](https://openai.com/blog/chatgpt)，人们对生成式 AI 与大语言模型（LLM）的兴趣呈爆发式增长。特别是 ChatGPT 的到来是一个标志性时刻，对开发者尤其如此。有史以来第一次，一个 LLM 随手可用、而且好到连非技术用户也能用它来生成文案、改写邮件、几秒钟内生成代码。（全文分 2 个小节展开。）

---

LLM 的版图令人兴奋，但它也在不断变化。在 Grafana Labs，我们一直关注它如何契合一家开源公司的语境——既包括它如何帮助我们的工程师，也包括它如何被纳入我们已有的项目与产品。

在合作伙伴数据源团队，我们看到了查询编辑器的一个潜在增强点。于是我们开始实验，这些实验带来了一些有趣的发现，我们想在这里分享。不过先退一步：LLM 到底是什么来着？

## 我们采用 OpenAI 的语境与背景

LLM（大语言模型）是一个生成文本（语言）的模型。在最基础的层面上，LLM 生成的是在一个短语或句子中统计意义上最可能的**下一个 token**（*token* 大致相当于一个词）。关于该主题的深入介绍，可以看 Jay Alammar 的[这篇](https://jalammar.github.io/how-gpt3-works-visualizations-animations/)以及 Stephen Wolfram 的[这篇](https://writings.stephenwolfram.com/2023/02/what-is-chatgpt-doing-and-why-does-it-work/)。ChatGPT 是 OpenAI 发布的产品，基于 GPT-3（现在是 GPT-4）系列模型，但它使用[基于人类反馈的强化学习](https://openai.com/research/learning-from-human-preferences)（RLHF）进行训练。RLHF + GPT-3 与 GPT-4 的这种组合，把 ChatGPT 的表现推到了远超以往 LLM 产品的水准。

### 概率性以及对 LLM 的影响

如果你在使用或接触 LLM，务必记住这些系统**不是确定性的（deterministic）**——也就是说，给定相同的输入，它们不会产生相同的输出。

这里有个刻意的例子：如果你让 ChatGPT 计算圆周率到第十位小数，你可能得到正确答案，也可能得不到，但你大概不会每次都得到**同一个**答案。它是概率性的。

下面是通过 [Simon Wilison](https://simonwillison.net/) 那款出色的 [llm](https://github.com/simonw/llm) 工具与 ChatGPT 的一次真实交互，我连着两次让 ChatGPT 计算圆周率到第十位小数：

第一次回答很详尽：

> To calculate pi to the 10th decimal place, you can use various methods. One common method is to use the Machin-like formula:
>
> π/4 = 4 \* arctan(1/5) - arctan(1/239)
>
> By evaluating this formula up to a high precision, we can approximate pi to the desired accuracy. Here's the approximation using Python programming language:
>
> ```python
>
> import math
>
> # Calculate pi using Machin-like formula
>
> pi = 4 \* (4 \* math.atan(1/5) - math.atan(1/239))
>
> # Print pi to 10 decimal places
>
> formatted\_pi = "{:.10f}".format(pi)
>
> print(formatted\_pi)
>
> ```
>
> The output will be:
>
> 3.1415926535
>
> Therefore, pi approximated to the 10th decimal place is 3.1415926535.

第二次回答只是问题的答案：

> Pi (π) to the 10th digit is approximately:
>
> 3.1415926535

相同的 prompt，不同的答案。这种差异其实是说得通的，因为这些模型在预测下一个 token。而预测本身就内含着「第二次预测可能不同」的可能性。

一个很近的例子是 [Mozilla Developer Network（MDN）](https://developer.mozilla.org/)添加 AI 解释按钮后引发的[反弹](https://github.com/mdn/yari/issues/9208)。MDN 是 HTML、CSS 与 JS 文档的**那个**地方。问题的核心在于，来自 LLM 的表述被当作事实呈现，既没有事实校验，甚至连「结果准确性」的免责声明都没有。这就是一个「假定结果永远正确」导致糟糕产品体验的案例。

> 💡 **译注**：文中把 LLM 的**非确定性**当作一个工程约束而非缺陷来对待，这个视角决定了后面所有设计。可以把它和传统数据源对比：
>
> | 方面 | 传统查询（KQL/SQL） | LLM 生成查询 |
> |------|--------------------|--------------|
> | 输入相同 → 输出 | 必然相同 | 可能不同 |
> | 失败模式 | 语法错误、报错、空结果 | **语法正确但语义错误**——最危险的一种 |
> | 可验证性 | 执行一次就知道对不对 | 执行成功也不代表是你要的 |
> | 责任归属 | 人写的，人负责 | 模糊，容易被当成「系统说的」 |
>
> 把「非确定性」这条记牢，就能理解为什么作者说「assuming the worst」是关键：既然无法保证每次都对，那么**架构上就必须假设它有时会错**，剩下的问题就只是「错了以后用户是否能低成本地纠正」。MDN 那次翻车的本质不是 LLM 答错了（这无法避免），而是产品没有为用户保留「怀疑并纠正」的位置。

## LLM 适合放在哪里、怎么放？

如我们目前所见，我们手上是一个可能对、也可能错的系统——但当它正确时，效果惊人地好。那么，这样一个系统如何融入像 Grafana 数据源这样传统的、确定性的系统？一个可能的落点是查询编辑器。

从根本上说，[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=blog&plcmt=body-txt)让用户可以从外部系统查询数据，并把查询结果展示在 Grafana 中。为了探索如何把 LLM 集成进这类插件，我们从 [Azure Data Explorer](https://grafana.com/grafana/plugins/grafana-azure-data-explorer-datasource/?pg=blog&plcmt=body-txt)（ADX）数据源起步，它的查询编辑器支持 [Kusto 查询语言](https://learn.microsoft.com/en-us/azure/data-explorer/kusto/query/)（KQL）。

### Copilot 模式

我们不能信任 LLM 每次都生成正确的 KQL 查询，那么如何让 LLM 可以出错、却又不弄坏查询编辑器？我们可以利用我们称之为「Copilot 模式」的做法。GitHub 在 [2021 年](https://github.blog/2021-06-29-introducing-github-copilot-ai-pair-programmer/)推出了 [Copilot](https://github.com/features/copilot) AI 助手，并在此后持续改进它。拥有 GitHub 的微软把这个想法推进到下一步：Microsoft 365 Copilot。在我们看来，其中一个突破点是 GitHub Copilot **内联（inline）**生成代码——这意味着如果生成的代码因为某些原因不正确，用户可以轻松编辑或删除它。

简而言之，Copilot 模式把**用户**置于最终权威的位置——而不是 LLM。这个简单的对齐意味着 LLM 的失败并不真正造成代价或破坏什么；用户删掉它继续干活即可。就像 Web 领域的[「渐进增强」（progressive enhancement）](https://developer.mozilla.org/en-US/docs/Glossary/Progressive_Enhancement)意味着即便网络条件恶劣或设备受限也要努力交付内容一样，与 LLM 合作时「做最坏假设」是保证良好用户体验的关键。

下图对比了两种集成姿态的差别：

```
  ✗ 把 LLM 当作权威
  ┌──────────┐   自然语言    ┌──────────┐   直接执行   ┌──────────┐
  │  用户    │──────────────▶│   LLM    │─────────────▶│  数据源  │
  └──────────┘               └──────────┘              └──────────┘
                              出错＝用户看到的错误结果
                              用户没有「拦截」的机会
                              → MDN 式的反弹


  ✓ Copilot 模式：用户是最终权威
  ┌──────────┐   自然语言    ┌──────────┐   生成的 KQL
  │  用户    │──────────────▶│   LLM    │──────────────┐
  └──────────┘               └──────────┘              │
       ▲                                               ▼
       │                                     ┌──────────────────┐
       │      ① 审阅 / 编辑 / 删除           │  查询编辑器（可写）│
       └─────────────────────────────────────┤  下方文本框       │
                                             └────────┬─────────┘
                                                      │ ② 用户确认后执行
                                                      ▼
                                             ┌──────────────────┐
                                             │     数据源       │
                                             └──────────────────┘

  关键差异：LLM 的输出落在「可编辑的草稿区」，
            而不是「已生效的查询」。错的成本≈一次删除。
```

### ADX 与 OpenAI

我们把 OpenAI 集成进 ADX 的查询编辑器：在我们传统查询编辑器上方加了一个 prompt 输入框：

用户可以自然语言描述他想查什么，我们拿 OpenAI 的响应并插入到下方的查询编辑器中，这样用户就能检查生成的查询、确认无误后再运行它。

### 效果取决于 prompt

与 LLM 协作主要是基于 prompt 的。这意味着你「提示」（或者说查询）LLM，模型回答你。借鉴前面提到的 Simon Wilison 的 llm 工具，我们精心构造了一段 [prompt](https://github.com/grafana/azure-data-explorer-datasource/blob/64c1b532636cae4a122567005384dbe0d074bac7/src/components/QueryEditor/OpenAIEditor.tsx#L48) 放在用户自然语言查询之前，指示 ChatGPT 以某种方式行动，即：

- 精通 KQL
- 只返回正确的 KQL 代码片段，不要任何解释

后一点很重要，因为 ChatGPT 默认倾向于非常「乐于助人」。这在聊天界面里很棒，但在查询编辑器界面里没多大帮助，因为它会返回逐行的详细解释，以及像代码外面加反引号这样的多余字符。结果通常足够好，值得做这个集成。ChatGPT 仍可能返回胡话或非 KQL 的答案，但那些都很容易删掉重试。

我们对这项新能力上线的效果非常满意。从技术角度看，与 OpenAI 集成相当直接、令人愉快。围绕改善 UX 与增加功能还有更多工作要做，敬请期待！

### 我们接下来打算如何扩展 LLM 的使用

目前，用户必须先在 ADX 的[配置](https://github.com/grafana/azure-data-explorer-datasource/blob/64c1b532636cae4a122567005384dbe0d074bac7/src/components/ConfigEditor/OpenAIConfig.tsx#L41)里提供自己的 [OpenAI API key](https://platform.openai.com/account/api-keys)，才能使用这项功能。我们把这看作一个优点，因为这意味着用户可以使用自己组织或个人名下的 OpenAI 账户，而不是让每个查询都经过 Grafana 的 OpenAI 账户。

你可以在 [ADX 的 GitHub 仓库](https://github.com/grafana/azure-data-explorer-datasource/issues/584)上看到我们为 OpenAI 集成规划的下几个功能或想法。我尤其好奇一个用于理解 KQL 的「解释」功能，以及通过把 schema 随 prompt 一起发过去来获得更好的结果。我们还计划在未来几个月扩展到其他数据源。

我们也很欢迎反馈——如果你有在 ADX 中利用 LLM 的其他想法，[开一个 GitHub 讨论帖](https://github.com/grafana/azure-data-explorer-datasource/discussions/new/choose)吧！

---

## 总结

**关键结论**

- ChatGPT 是 OpenAI 发布的产品，基于 GPT-3（现在是 GPT-4）系列模型，但它使用基于人类反馈的强化学习（RLHF）进行训练
- RLHF + GPT-3 与 GPT-4 的这种组合，把 ChatGPT 的表现推到了远超以往 LLM 产品的水准
- GitHub 在 2021 年推出了 Copilot AI 助手，并在此后持续改进它

**行文脉络**

- 我们采用 OpenAI 的语境与背景
- LLM 适合放在哪里、怎么放？

*（本段由正文结构与核心要点自动整理。）*
