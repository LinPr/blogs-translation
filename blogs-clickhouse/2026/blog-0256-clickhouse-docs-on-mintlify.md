# ClickHouse 文档改版上线

> 原文标题：ClickHouse docs relaunch
> 原文链接：https://clickhouse.com/blog/clickhouse-docs-on-mintlify
> 发布日期：2026-07-28

---

## 核心要点

- `clickhouse.com/docs` 从 **Docusaurus** 迁移到 **Mintlify**，理由是如今**超过一半**的开发者文档流量来自 coding agent，而非纯人类访问。
- 站点会**自动识别 agent 请求并返回 markdown 而非 HTML**，省 token、处理更快；同时提供一键配置 docs **MCP server** 的命令。
- 导航被压平：核心数据库文档按目标拆成 **Get started / Concepts / Guides / Reference**；Cloud、ClickStack、Managed Postgres 归入 **Solutions**；集成文档拆为 **ClickPipes / Language Clients / connectors**。
- **API playground 内置**：Cloud 与 ClickStack 的 OpenAPI 文档可在站内直接点「Try it」发请求，不必跳到第三方平台。
- 文档仓库**合并回主仓库** `ClickHouse/ClickHouse`，靠自动化 AI 审查发现文档与代码漂移；文档贡献者也会出现在 `system.contributors` 里。
- **ClickHouse 26.6** 起新增 `system.documentation` 系统表，客户端里可直接用 `help <topic>` 或 `\h <topic>` 读参考文档；本地化同时从 **5 种**扩到 **9 种**（新增巴西葡萄牙语、西班牙语、法语、阿拉伯语）。

## 导读

这是一篇文档平台迁移公告：ClickHouse 把 docs 从 Docusaurus 换到 Mintlify，但真正的动因不是界面审美，而是「文档的第一读者从人变成了 agent」。文章围绕这个判断展开——导航重排、agent 请求返回 markdown、内置 MCP server、API playground 内嵌、仓库合并以防文档漂移，最后连数据库本身也把参考文档装进了客户端。读完你能看清一个 2026 年的文档站需要满足哪些非人类读者的要求，以及 `26.6` 里那个 `system.documentation` 表的用法。

---

在 ClickHouse，我们相信开发者文档本身就是一款产品，我们也一直在寻找办法，为我们的客户和开源社区改进它。

今天，我们宣布 [clickhouse.com/docs](https://clickhouse.com/docs) 在 [Mintlify](https://www.mintlify.com/) 上全新改版——Mintlify 是一个智能知识平台，每月服务数千万开发者，为 Anthropic、Microsoft、Coinbase、Perplexity 等公司提供帮助中心、支持中心与开发者文档站点，现在也包括 ClickHouse。

## 我们为什么要迁移平台？ {#why-have-we-migrated-platforms}

仅在过去一年里，开发者文档领域就发生了巨大的变化。如今，超过一半的开发者文档流量来自 coding agent，而不只是人类。这一转变意味着，对一个文档站点应该做什么，要求也随之改变。我们此前使用的平台 Docusaurus 多年来一直服务得很好，但它是为一个纯粹的人类受众设计的——那是在 "Agents" 接管我们终端之前很久的事了。

我们与 Mintlify 合作搭建新的文档站点，因为这个平台从底层设计时就同时考虑了人类与 agent。迁移到新平台让我们能为你提供更高质量的开发者文档体验、更快地迭代，并把精力集中在我们真正在意的事情上——确保为你提供尽可能好的文档体验。

## 有哪些变化？ {#whats-changed}

### 更好的搜索体验与 agent 可访问性

当你进入新文档站，会看到新的落地页与焕然一新的 UI。把搜索和 Ask AI 放在正中央是一个有意识的决定，为的是拥抱正在变化的访问方式，帮你更快找到答案。现在你可以跨文档、博客甚至 GitHub issue 搜索，或者用 Ask AI 获得更精炼的回答。

如果你想让自己的 agent 直接指向文档以拿到最新答案，我们在落地页上提供了说明和一键命令，用来配置 docs MCP server。它内置的工具可以搜索整个站点、用 shell 风格命令读取并导航站点的虚拟文件系统，并且能在 agent 发现某个页面错误、过时、令人困惑或不完整时向我们的团队反馈。

用 Claude Code 配置 docs MCP server，只需在终端里运行下面这条命令：

```bash
claude mcp add --transport http clickhouse-docs https://clickhouse.com/mcp --scope user
```

站点现在会自动检测请求是否来自 agent，并向 agent 返回 markdown 而不是 HTML，以便更快、用更少 token 地处理内容。

> 💡 **译注**：为什么「返回 markdown 而不是 HTML」值得单独提一句？因为 HTML 页面里大部分字节是导航、脚本、样式与埋点，正文占比可能不到一成。agent 抓一个 HTML 页面要把它整体塞进上下文窗口，既贵又容易在模板噪声里丢掉关键段落。服务端按 User-Agent 分流，让机器直接拿到结构化的 markdown，等于把「解析网页」这一步从每个 agent 的上下文里省掉——这也是 2025 年后文档站普遍开始做 `llms.txt` 与 markdown 端点的原因。

### 更简单的信息架构

我们过去收到的常见反馈是：文档不好导航，因为顶部导航里有针对不同产品界面和用户目标的多级下拉菜单。在新站点里，我们简化了导航，把开源版 ClickHouse 与 ClickHouse Cloud 共通的核心数据库功能文档，和 Cloud 专属的产品文档拆开了。

你会发现核心数据库文档按照「你想达成什么」来组织：

- [**Get started**](https://clickhouse.com/docs/get-started)：这一节包含新的快速上手探索区、迁移指南、安装说明，以及可用于探索的样例数据集。
- [**Concepts**](https://clickhouse.com/docs/concepts)：在这里你会找到基础概念、核心产品功能概览，以及帮你充分发挥 ClickHouse 能力的最佳实践。
- [**Guides**](https://clickhouse.com/docs/guides/clickhouse)：这里有长篇内容，帮你达成某个具体目标，或把 ClickHouse 应用到特定用例。
- [**Reference**](https://clickhouse.com/docs/reference/home)：这一节是函数、设置、数据类型、格式、表引擎等的参考文档。

Cloud、ClickStack、Managed Postgres 等具体 ClickHouse 解决方案的文档，现在放在 "Solutions" 标签下，并遵循类似的组织方式；我们同时把集成文档拆成三个独立板块：ClickPipes、Language Clients 与 connectors。

以清晰的用户目标来组织不同产品界面的文档，让我们能为你提供更一致的文档体验。

### API playground

用过我们 API 文档的人会记得，过去会被导向另一个平台。现在不再如此：你可以直接在文档里访问由 OpenAPI spec 生成的 [Cloud](https://clickhouse.com/docs/products/cloud/api-reference/organization/get-list-of-available-organizations) 与 [ClickStack](https://clickhouse.com/docs/clickstack/api-reference) 文档。点击 API explorer 里的 "Try it" 按钮，填入你的凭据，站点会安全地展示你的 ClickHouse 服务返回的响应，让你无需离开浏览器就能快速探索我们的 API。

### 易用性改进——为你，也为我们

Mintlify 平台带来了若干易用性改进，既为你，也为我们。每个页面都有选项可以把页面复制为 markdown、直接查看页面的 markdown，以及一个快速配置 MCP server 的链接。我们还提供了把页面下载为 .pdf 的选项，方便想离线阅读的读者。

我们的文档上早就有反馈控件，但新平台在跟踪与处理反馈的方式上带来了体验提升。现在我们可以对每条反馈分类处置、添加自己的评论，并跟踪各自的状态。

作为一家全球分布式、远程优先的公司，我们是 Slack 的重度用户；新增的 Slack agent 可以在 Slack 里直接更新文档，配合 Notion 风格的可视化编辑器，能帮我们更快地把文档更新交付给你。我们也很期待使用 Mintlify 的[自动化](https://www.mintlify.com/docs/automations)功能，对文档做自动化的内容维护。

### 用一个仓库服务社区

活跃的社区成员知道，我们的文档历来分散在两个仓库：`ClickHouse/ClickHouse`（参考文档）与 `ClickHouse/clickhouse-docs`（指南、教程、产品文档）。现在我们已经把文档移回[核心开发仓库](https://github.com/ClickHouse/ClickHouse/tree/master/docs)。

当 agent 把文档当作事实来源时，让文档跟上代码变更就比以往任何时候都更重要。

这次迁移让我们能把文档与代码、以及写这些代码的工程师和社区贡献者放在一起——从而更容易通过自动化 AI 审查发现文档漂移。它也让我们能在一个地方服务社区，你在文档上提 issue 时不必再额外切换一次上下文。并且，这意味着对文档的贡献现在也会像代码贡献一样，把你的名字写进 `system.contributors`。

文档是开源软件中极受重视、却常被忽略的一环，也是给 ClickHouse 做第一次贡献的好领域。我们期待看到更多首次贡献者通过一个虽小但同样被珍视的文档 PR 走进开源世界。

### 扩展的本地化支持

我们的文档目前提供英文、日文、韩文、简体中文与俄文版本。随着新站点上线，我们把本地化支持扩展到巴西葡萄牙语、西班牙语、法语与阿拉伯语。虽然我们尽力确保这些语言的 LLM 翻译达到较高质量，但我们也欢迎社区中这些语言的母语者贡献改进，让准确性进一步提高。

### 内嵌文档

**由 Alexey Milovidov 撰写**

ClickHouse 26.6 发布为那些最习惯终端的人带来了一项重要的易用性改进：你现在可以直接在客户端里搜索并阅读参考文档。输入 `help <topic>` 或 `\h <topic>` 即可即时查看文档。文档也可以通过 [ClickHouse Reference](https://play.clickhouse.com/docs?user=play) 访问，或在你自己的服务器上访问 `/docs`。

这得益于一张新的系统表：`system.documentation`。像 `system.functions` 与 `system.settings` 这样的表过去就已经内嵌了文档，但仍有一些领域没有覆盖。我们为表引擎、数据库引擎、格式、聚合函数组合器、字典布局、字典来源、数据跳过索引类型与磁盘类型新增了系统表——每一张都包含各自对应的文档。

在 [26.6 发布电话会议](https://www.youtube.com/live/-NmqMH9y4EY?si=ZAIEQmVVAOlii257&t=596)里看 Alexey 演示这个功能。

> 💡 **译注**：为什么把文档塞进 `system.documentation` 是个结构性的改动？因为文档一旦成为服务器端的系统表，它就和 `system.functions`、`system.settings` 一样，**跟着二进制版本走**：你连的哪个版本，读到的就是那个版本真实的参数与默认值，不会出现「文档写的是 26.6、你跑的是 25.3」这种漂移。对 agent 来说这一点更关键——它不需要抓网页，一条 `SELECT` 或一句 `help` 就能拿到当前实例的权威说明，也顺手绕开了 HTML 渲染与 token 浪费的问题。

## 我们很想听听你的想法 {#wed-love-to-hear-your-thoughts}

我们很想听听你对新站点的想法与反馈。你可以通过每个文档页底部的反馈表单（点赞/点踩按钮）、页面底部的 "raise an issue" 按钮，或者直接通过我们的[社区 Slack](https://clickhouse.com/slack) 联系文档团队。你的反馈对帮助我们打造更好的文档体验有极大帮助。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1421-get-started-today-sign-up&utm_blogctaid=1421)

---

## 总结

- **迁移的第一驱动力是读者结构变化**：超过一半流量来自 agent，Docusaurus 的纯人类假设不再成立，这才是选 Mintlify 的理由，界面只是表象。
- **对 agent 友好是三件套**：请求分流返回 markdown、内置 MCP server、页面可复制/下载 markdown——三者共同把「机器读文档」的成本压下来。
- **信息架构按目标而非按产品切**：Get started / Concepts / Guides / Reference 四段，Solutions 收纳 Cloud、ClickStack、Managed Postgres，集成拆为 ClickPipes、Language Clients、connectors。
- **仓库合并是防漂移的手段**：文档与代码同仓，才可能用自动化 AI 审查发现不一致，并让文档贡献者进入 `system.contributors`。
- **`system.documentation` 是这批改动里最「数据库原生」的一项**：26.6 起 `help <topic>`、`\h <topic>`、`/docs` 都能读到与实例版本严格对应的参考文档。
- **本地化扩到 9 种语言**，但新增语种仍以 LLM 翻译起步，官方明确欢迎母语者贡献修正。
