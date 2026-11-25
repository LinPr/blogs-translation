# 一个轻松构建性能测试的开源应用：Grafana k6 Studio 正式可用

> 原文标题：An open source app for easily building performance tests: Grafana k6 Studio is generally available
> 原文链接：https://grafana.com/blog/an-open-source-app-for-easily-building-performance-tests-grafana-k6-studio-is-generally-available/
> 发布日期：2025-03-21

---


## 核心要点

- 对于熟悉 k6 的开发者，k6 Studio 能优化写脚本所需的时间，并提供在 k6 CLI 之外校验与调试脚本的工具
- Grafana k6 Studio 提供了基于录制器的测试编写体验
- 从 HAR 文件生成并定制 k6 测试脚本，并用规则快速迭代脚本生成过程
- 通过可视化界面测试与调试 k6 脚本。检查脚本中任一请求的 request 与 response 细节
- 去年，为践行这一努力，我们推出了 Grafana k6 Studio 的实验版与公开预览版——这是一个开源桌面应用，帮你通过可视化界面快速、轻松地创建 k6 测试脚本

## 导读

在 Grafana Labs，我们持续致力于提供既提升生产力、又不牺牲易用性的方案。去年，为践行这一努力，我们推出了 **Grafana k6 Studio** 的实验版与公开预览版——这是一个开源桌面应用，帮你通过可视化界面快速、轻松地创建 k6 测试脚本。（全文分 3 个小节展开。）

---

今天，我们很高兴地宣布 k6 Studio v1.0 正式可用。

k6 Studio 回应了我们从用户那里反复听到的一个明确而一致的反馈：**编写测试很难**。手工写测试可能很慢、令人沮丧且容易出错，尤其是在你对被测系统没有完整可见性的时候。我们知道必须降低入门门槛，在不牺牲 Grafana k6 灵活性与能力的前提下，让测试创建更直观、更易上手。

下面我们仔细看看 k6 Studio 是什么、它如何工作，以及接下来的计划。你也可以看下面视频中的演示。

## k6 Studio 是什么？

[k6 Studio](https://grafana.com/docs/k6-studio/?pg=blog&plcmt=body-txt) 是一个开源应用，让包括 QA 工程师与软件开发人员在内的广泛用户，通过可视化界面更快、更轻松地创建性能测试。

无论你是在测试自己开发的网站，还是在测试一个没有源码访问权的黑盒服务，k6 Studio 都能让你在几分钟内生成一个性能测试。你不需要精通 JavaScript 或我们的[脚本 API](https://grafana.com/docs/k6/latest/javascript-api/?pg=blog&plcmt=body-txt)，就能写出强大、可用于生产的脚本。对于熟悉 k6 的开发者，k6 Studio 能优化写脚本所需的时间，并提供在 k6 CLI 之外校验与调试脚本的工具。

更具体地说，k6 Studio 让你可以：

- 从浏览器交互中录制用户流程，并生成 [HAR 文件](https://grafana.com/docs/k6/latest/using-k6/test-authoring/create-tests-from-recordings/using-the-har-converter/?pg=an-open-source-app-for-easily-building-performance-tests-grafana-k6-studio-is-generally-available&plcmt=in-text)。
- 从 HAR 文件生成并定制 k6 测试脚本，并用规则快速迭代脚本生成过程。
- 通过可视化界面测试与调试 k6 脚本。检查脚本中任一请求的 request 与 response 细节。

k6 Studio 旨在帮你为 [Grafana k6](https://grafana.com/docs/k6/latest/?pg=blog&plcmt=body-txt)——这个开源、现代的性能测试工具——编写测试脚本。你在 k6 Studio 中写的脚本，也可以用来在 [Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/testing/k6/?pg=blog&plcmt=body-txt)——由 k6 OSS 驱动的全托管性能测试平台——中创建测试，以及在 [Grafana Cloud Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=blog&plcmt=body-txt) 中运行 [k6 scripted check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6/?pg=blog&plcmt=body-txt)。

> #### *k6 Studio 的灵感火花*
>
> *去年早些时候，Grafana k6 团队举办了一次线下聚会，我们给自己出了个难题：站到性能测试工程师的立场上。我们被交给一个从未见过的系统，并被要求按给定场景写测试。*
>
> *团队成员采取了完全不同的路径，从手工写脚本到使用 AI。但我们发现了一个重要的共同点：在大多数情况下，我们自己写这个测试都花了 10 分钟以上。我们知道很多用户在编写测试时也面临类似挑战。*
>
> *在同一次练习中，我们随后用了 k6 Studio 的[早期原型](https://github.com/Llandy3d/kroco6)，不到两分钟就生成了一个完整可用的测试脚本——完全不用写代码。从那以后，我们就着手推进[实验版发布](https://grafana.com/blog/2024/09/24/observabilitycon-2024-announcements/?pg=an-open-source-app-for-easily-building-performance-tests-grafana-k6-studio-is-generally-available&plcmt=in-text#enhanced-monitoring-and-testing-capabilities-in-grafana-cloud)。*

## k6 Studio 如何工作

k6 Studio 应用由[三个组件](https://grafana.com/docs/k6-studio/components/?pg=blog&plcmt=body-txt)构成：**Recorder**、**Generator** 与 **Validator**。我们逐个来看。

### Recorder：录制用户流程

编写测试可能是个艰难的过程，尤其是在被测系统的内部机制未知时。Grafana k6 Studio 提供了基于录制器的测试编写体验。使用 Recorder 组件，你可以捕获浏览器中的交互，并检查录制下来的 HTTP 请求与响应。

![](https://grafana.com/media/blog/2025/03/k6-studio-ga/k6-studio-ga-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### Generator：配置测试逻辑

录制完用户流程后，Generator 组件让你把录制内容转换成 k6 测试脚本。

它让你定义测试选项，例如负载模型（load profile）；添加测试数据，例如变量与数据文件；最重要的是，用测试规则（test rules）微调你的测试。这些都可以在不碰代码的情况下完成（如果你不想写代码的话）。

生成测试脚本时，[test rules](https://grafana.com/docs/k6-studio/components/generator/?pg=blog&plcmt=body-txt/#rules) 会被应用到录制内容上，用于关联响应数据、参数化请求数据并校验响应。这些规则反映了你在得到可用测试脚本之前需要完成的常见任务。

以[关联规则（correlation rule）](https://grafana.com/docs/k6-studio/components/generator/?pg=blog&plcmt=body-txt/#correlation-rule)为例。它让你从一个或多个响应中抽取值，并用它替换其它请求中的数据——例如，你可以从响应中抽取 [CSRF](https://developer.mozilla.org/en-US/docs/Web/Security/Practical_implementation_guides/CSRF_prevention) token，并在后续请求中使用它。

![](https://grafana.com/media/blog/2025/03/k6-studio-ga/k6-studio-ga-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

[参数化规则（parameterization rule）](https://grafana.com/docs/k6-studio/components/generator/?pg=blog&plcmt=body-txt/#parameterization-rule)代表了性能测试中最常见的任务之一，它让你把请求中的某个值参数化为来自变量的文本或其它值。也许你有一份这样的测试数据清单：

- 邮箱地址
- 产品 SKU
- 信用卡号（当然是假的）
- 每个时区的邮编
- "johnathan" 的所有可能拼法
- 全套 unicode emoji
- 用来判断水星是否逆行的星座预测

借助 k6 Studio，你可以轻松导入 CSV 或 JSON 数据文件并在测试中使用它们！只需导入文件、创建参数化规则，然后开始测试。

### Validator：校验脚本

过去，调试脚本意味着运行它并检查日志中的错误。k6 Studio 中的 Validator 组件通过让用户逐个详细检查每个请求与响应，简化了这一过程。

这提供了紧密的反馈回路，让你在开发过程中随时修改并快速校验脚本。

![](https://grafana.com/media/blog/2025/03/k6-studio-ga/k6-studio-ga-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 运行性能测试

在 k6 Studio 中创建好测试脚本后，下一步就是运行它！

你有三个选项：

**1. 用 k6 CLI 在本地触发测试**：如果你的测试要进入 CI 流水线，或者你要把测试保存进版本控制，这是个好选择。

**2. 从 k6 Studio 直接触发 Grafana Cloud k6 测试并立即开始**：如果你在为黑五这类高流量事件做准备，或者在做一次性的测试场景，你可以在 k6 Studio 里一键直接在 Grafana Cloud k6 中触发测试。

![](https://grafana.com/media/blog/2025/03/k6-studio-ga/k6-studio-ga-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

**3. 用录制的脚本在 Grafana Cloud Synthetic Monitoring 中创建 check**：这个选项比前两个更手动一些，但你可以用 k6 Studio 录制的脚本在 Grafana Cloud Synthetic Monitoring 中创建 scripted check，以监控交易与用户旅程。

## 接下来

首先，要大力感谢团队到目前为止在 k6 Studio 上所做的出色工作。我们希望这个开源应用能显著简化并精简测试创建过程，即使对刚接触性能测试的人也是如此。

我们期待你的反馈，并相信它对于塑造 k6 Studio 的未来至关重要。请在[社区论坛](https://community.grafana.com/c/grafana-k6/k6-studio/87?pg=an-open-source-app-for-easily-building-performance-tests-grafana-k6-studio-is-generally-available&plcmt=in-text)、[GitHub](https://github.com/grafana/k6-studio/issues) 或 [Slack](https://app.slack.com/client/T05675Y01/) 上告诉我们！你也可以在我们的[技术文档](https://grafana.com/docs/k6-studio/introduction/?pg=blog&plcmt=body-txt)中进一步了解 k6 Studio 应用。

最后，展望未来，我们计划在 k6 Studio 中支持编写[浏览器测试](https://grafana.com/docs/k6/latest/using-k6-browser/running-browser-tests/?pg=an-open-source-app-for-easily-building-performance-tests-grafana-k6-studio-is-generally-available&plcmt=in-text)，让你能更轻松地编写测试以模拟用户与 Web 应用的交互，确保最佳终端用户体验。我们还希望未来让 k6 Studio 与 Grafana Cloud Synthetic Monitoring 之间现有的集成更加无缝，让你可以在 k6 Studio 应用内就启动 check 创建流程。

请保持关注，告诉我们你的想法，以及一如既往：测试愉快！

下图示意 k6 Studio 的三个组件与三种运行出口：

```
   浏览器                              k6 Studio（桌面应用）
 ┌──────────┐   录制交互    ┌───────────┐   ┌────────────┐   ┌────────────┐
 │ 用户操作 │──────────────▶│ Recorder  │──▶│ Generator  │──▶│ Validator  │
 └──────────┘               │ 生成 HAR  │   │ 规则/参数化│   │ 逐请求调试 │
                            └───────────┘   └─────┬──────┘   └────────────┘
                                                  │ 生成 script.js
                                                  ▼
                     ┌────────────────────────────┼────────────────────────────┐
                     ▼                            ▼                            ▼
              ┌─────────────┐            ┌──────────────────┐        ┌────────────────────┐
              │ 本地 k6 CLI │            │ Grafana Cloud k6 │        │ Synthetic Monitoring│
              │ CI / 版本控制│           │ 一键立即压测     │        │ scripted check      │
              └─────────────┘            └──────────────────┘        └────────────────────┘
```

三个组件对应一个很朴素的循环：录制真实流量 → 声明式地表达"哪些值要动态化" → 逐请求对照验证。这比直接手写脚本省掉的，主要是"凭猜测对齐参数"的那部分时间。

> 💡 **译注**：HAR（HTTP Archive）是浏览器开发者工具导出的标准归档格式，内含一次会话里所有请求与响应的完整记录（URL、header、body、时序）。k6 Studio 的巧思在于把 HAR 当作中间表示：录制、生成、校验三个阶段都围绕同一份 HAR 展开，因此天然可以"重放"和"增量修改"，而不像从零手写脚本那样只能靠想象补全。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 Grafana k6 与性能测试最简便的方式。我们提供慷慨的永久免费套餐，以及适配各种用例的付费方案。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app&redirectPath=synthetic-monitoring)**！***

---

## 总结

**关键结论**

- 对于熟悉 k6 的开发者，k6 Studio 能优化写脚本所需的时间，并提供在 k6 CLI 之外校验与调试脚本的工具
- Grafana k6 Studio 提供了基于录制器的测试编写体验
- 从 HAR 文件生成并定制 k6 测试脚本，并用规则快速迭代脚本生成过程

**行文脉络**

- k6 Studio 是什么？
- k6 Studio 如何工作
- 接下来

*（本段由正文结构与核心要点自动整理。）*
