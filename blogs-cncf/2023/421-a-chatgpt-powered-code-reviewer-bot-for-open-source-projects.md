# 一个由 ChatGPT 驱动的开源项目代码审查机器人

> 原文标题：A ChatGPT-powered code reviewer bot for open-source projects
> 原文链接：https://www.cncf.io/blog/2023/06/06/a-chatgpt-powered-code-reviewer-bot-for-open-source-projects/
> 发布日期：2023-06-06
> 原文作者：Miley Fu

---

## 核心要点

- CNCF WasmEdge 社区把 GitHub PR 代码审查做成了一个跑在 WasmEdge runtime 上的 serverless 函数，用 ChatGPT / GPT-4 生成审查意见，并已部署在 WasmEdge 仓库自动审查每个 PR。
- 采用该机器人的门槛极低：复用模板 + 填 OpenAI API key + 授权 GitHub，**5 分钟内**即可跑起来。
- 在一份给 `n` 判质的 PR 里，ChatGPT 指出了循环边界的实现问题，并能被追问出跳过已知质数倍数的优化版本。
- 机器人除了逐 commit / 逐文件审查，还能产出「这个 PR 改了什么」的技术摘要——维护者认为这对评审决策同样有价值。
- 默认模型是 GPT-3.5 Turbo，改用 GPT-4 只需改一行 `ChatModel::GPT4`；代价是更高的费用。

## 导读

代码审查是研发流程里最贵的一环：审查者最忙、最资深，而下面所有人都卡在等审查。这篇来自 WasmEdge 社区的实践文给出的答案不是「让 AI 取代评审者」，而是让 AI 承担 PR 的第一遍阅读——逐 commit 生成摘要、标出可疑实现。文章的干货在「How it works」和「Customize the bot」两节：它说清了触发链路、源码里改哪几行能换模型和换 prompt，以及一个容易被忽略的点——同一个 bot 源码可以复用给多个仓库。

---

代码审查是现代软件开发中至关重要的一环。在 GitHub 工作流里，代码审查从 Pull Request（PR）创建时开始，到 PR 被批准并合并、或者被拒绝时结束。审查者通常是资深开发者或架构师。他们帮助确保提交到仓库的代码正确、可维护、可扩展且安全。这对开源项目尤其重要，因为其中大量的代码贡献可能来自社区。

然而，PR 中的代码审查也往往是软件开发中最大的摩擦点。

- 资深开发者非常忙，也非常贵。他们能留给代码审查的时间是最少的。
- 但没有代码审查，开发流程就无法推进（例如合并 PR）。开发者经常在空等审查。对开源社区的开发者而言，审查不及时会打击他们继续贡献的意愿。
- 管理层常常要求资深开发者汇报和解释某个 PR 的关键改动与风险点，这进一步拖慢了流程。

*根据 LinearB 对 26,000 名开发者、超过 700,000 个 PR 的调查，审查一个 PR 平均需要 4 天以上。开发者每提交一个 PR，就会浪费两天的空等时间。这是巨大的生产力浪费。*

本文要讨论的是 CNCF WasmEdge 社区做的一个 GitHub PR 代码审查机器人。它运行在开源 [WasmEdge runtime](https://wasmedge.org/) 上，使用 ChatGPT / GPT4 执行代码审查任务。它已经部署在 WasmEdge 的各个仓库上，自动审查每个 PR。性子急的读者可以直接上手：**不到 5 分钟**就能在 GitHub 上创建并部署你自己的代码审查机器人。

## 真实案例

但 ChatGPT/4 真的聪明到能做代码审查吗？这不是资深开发者的活吗？不多说，直接看例子。下图展示的是一个提交到 WasmEdge 某个开源仓库的 PR。它添加了一个 `check_prime()` 函数，用来判断输入的数字是否为质数。实现看起来相当标准：从 2 循环到 `n` 的平方根，对每个整数试除。

**图 1：你能看出这段判断 `n` 是否为质数的代码有问题吗？ChatGPT 看出来了！**

机器人给出了[如下代码审查意见](https://github.com/second-state/wasmedge-quickjs/pull/82#issuecomment-1498299630)。我得说，这让我印象非常深刻！

**图 2：一份来自 ChatGPT 的代码审查。**

*如果你继续和它对话，还可以*[*让 ChatGPT/4 进一步优化这段代码*](https://github.com/second-state/chat-with-chatgpt/issues/250)*，得到一个跳过循环中已发现质数之倍数的方案。*

作为管理者 / 维护者，我发现[代码审查机器人写的技术摘要](https://github.com/WasmEdge/WasmEdge/pull/2394#issuecomment-1497819842)也非常有用。

**图 3：总结一个 pull request 里的代码改动。**

## 它是怎么工作的

代码审查机器人是一个用 Rust 写的 serverless 函数（也就是一个 flow function），很快也会支持 JavaScript！它被编译成 Wasm，运行在由 [flows.network](https://flows.network/) 托管的 WasmEdge runtime 里。

*flows.network 是一个 PaaS，提供 UI 与托管服务，用来运行 WasmEdge 函数并把它们连接到外部 API（例如 GitHub）。它有相当慷慨的免费额度。当然，如果你愿意，也可以自己运行 WasmEdge 云服务。*

当接入的 GitHub 仓库中创建了 PR，这个 flow function（也就是 🤖）就会被触发。flow function 收集 PR 里的 patch 和文件，请 ChatGPT/4 审查并总结，然后把结果作为评论发回 PR。

机器人会持续监控 PR 上的新 commit 与更新，并按需更新（覆盖）PR 中的那条审查评论。

机器人也可以被 PR 评论区里的一句「魔法短语」触发。例如，某位评审者希望机器人更新摘要，只要评论一句 “flows summarize” 即可。

下图示意一次 PR 事件触发的完整链路：

{{< figure src="/images/posts/cncf/421-a-chatgpt-powered-code-reviewer-bot-for-open-source-projects/01-pr-flow.svg"
    caption="PR 事件触发 flows.network 上的 WasmEdge flow function，函数拉取 patch 交给 ChatGPT/GPT-4 审查，再把结果写回 PR 评论；后续 commit 会覆盖同一条评论。" >}}

> 💡 **译注**：为什么这个 bot 要跑在 WasmEdge 里、而不是随便找台服务器？因为它的负载完全由 PR 事件驱动、且长尾——多数时候闲置，PR 密集时又要快速拉起。serverless 的按调用计费正好匹配这种形态，而 Wasm 的冷启动在毫秒级，比容器函数更快，这正是 flow function 选 Wasm 而不是容器的原因。

## 创建你自己的机器人

创建并部署你自己的代码审查机器人，只需下面 3 个简单步骤。整个过程不到 5 分钟！

*有两个机器人模板可选。一个是对 PR 里每个 commit 做总结（*[*用它创建机器人*](https://flows.network/flow/createByTemplate/summarize-github-pull-requests)*）。*[*另一个*](https://github.com/flows-network/github-pr-review)*是审查 PR 里每个被改动的文件（*[*用它创建机器人*](https://flows.network/flow/createByTemplate/code-review-github-pull-requests)*）。下面展示的是前者的步骤。*

**图 4：从模板创建机器人**

1. [**在 flows.network 中加载代码审查机器人模板**](https://flows.network/flow/createByTemplate/Summarize-Pull-Request)**。** 模板里包含机器人自身的源码。我们会把源码克隆到你自己的 GitHub 账号下，以便你之后修改和自定义。点击 Create and Deploy。
2. **把你的 OpenAI API key 交给机器人。** 如果你之前保存过 API key，可以跳过这一步，直接复用。
3. **授权机器人访问 GitHub。** `github_owner` 和 `github_repo` 指向机器人将要审查 PR 的目标 GitHub 仓库。点击 Authorize，授予机器人在 GitHub 中所需的权限。

下图展示了上面的第 2 步和第 3 步。

使用 GitHub 提供的 OAuth UI，授权机器人访问 `WasmEdge/wasmedge-db-examples` 这个 GitHub 仓库。

就这样。在 `github_owner/github_repo` 仓库上新建一个 Pull Request，看机器人施展魔法！

## 自定义机器人

在上面的流程里，你首先从模板[把机器人源码克隆](https://github.com/flows-network/github-pr-summary)到了自己的 GitHub 账号（例如 `your_id/summarize-github-pull-requests` 仓库）。机器人随后基于这份源码创建。你可以通过修改自己账号下的机器人源码，来自定义或改变机器人的行为。

*你必须把机器人源码的改动 push 到 GitHub，flows.network 才能拾取这些改动并重新构建你的机器人（也就是 flow function）。*

下面是几个可以自定义机器人的简单改动。只要修改你自己克隆仓库里的 `src/github-pr-summary.rs` 源文件即可。记得把改动 push 到 GitHub，好让 flows.network 拾取。

1. **换一个模型。** 机器人默认使用 GPT 3.5 模型。如果你能访问更先进的 GPT-4 模型，把下面源码里的 `GPT35Turbo` 改成 `GPT4`。GPT-4 给出的代码审查更好，但费用也更高。

```
static MODEL : ChatModel = ChatModel::GPT35Turbo;  
// static MODEL : ChatModel = ChatModel::GPT4;
```

2. **设计 ChatGPT 的 prompt。** 例如，你可以让 ChatGPT 扮演一位有经验的 Java 开发者，去审查 Java 源文件。通过自定义 prompt，可以让机器人聚焦代码的某个方面（例如聚焦安全问题或性能）。你也可以要求机器人给出特定类型的审查意见，比如为建议的改动提供代码片段，或者用要点列安全问题。下面的代码就是模板里的 prompt。有很多 prompt 库可以借鉴灵感。

```
let chat_id = format!("PR#{pull_number}");  
    let system = &format!("You are an experienced software developer. You will act as a reviewer for a GitHub Pull Request titled \"{}\".", title);  
    let mut reviews: Vec<String> = Vec::new();  
    let mut reviews_text = String::new();  
    for (_i, commit) in commits.iter().enumerate() {  
        let commit_hash = &commit[5..45];  
        let co = ChatOptions {  
            model: MODEL,  
            restart: true,  
            system_prompt: Some(system),  
            retry_times: 3,  
        };  
        let question = "The following is a GitHub patch. Please summarize the key changes and identify potential problems. Start with the most important findings.\n\n".to_string() + truncate(commit, CHAR_SOFT_LIMIT);
```

3. **让机器人更友好。** 你可以修改下面源码里以 “Hello, I am a code review bot on flows.network” 开头的那句话，来改变机器人 PR 评论的内容与风格。例如，给社区成员加一句定制化的问候。

```
let mut resp = String::new();  
    resp.push_str("Hello, I am a [code review bot](https://github.com/flows-network/github-pr-summary/) on [flows.network](https://flows.network/). Here are my reviews of code commits in this PR.\n\n------\n\n");  
    if reviews.len() > 1 {  
        let co = ChatOptions {  
            model: MODEL,  
            restart: true,  
            system_prompt: Some(system),  
            retry_times: 3,  
        };
```

4. **自定义审查策略。** 默认情况下，机器人会审查 pull request 里每个被改动的文件和每个 commit。你可以改源码，让它只审查某些文件，或者只审查特定开发者的改动。

## 在多个仓库上使用同一个机器人

一旦机器人在某个仓库上跑通，你大概会希望每个仓库都有代码审查。你当然可以为每个仓库都从模板部署一个独立的机器人。但那意味着每个机器人都有自己的源码要维护，会越来越难管。你可以用同一份机器人源码创建多个机器人！在 flows.network 里，我们把每个机器人称作一个 “flow”。

首先，点击 “Create a flow”，为该 flow 导入你的机器人源码。你的机器人源码位于从模板克隆出来的那个 GitHub 仓库里。注意不要把它和你想部署机器人去做 PR 审查的目标仓库搞混！

接着，在 “advanced” 区域添加 `github_owner` 和 `github_repo` 设置，指向机器人将要审查 PR 的目标 GitHub 仓库。

下图展示了「从你从模板克隆出来的既有机器人源码仓库创建一个新机器人（flow）」的步骤。

最后，你需要依次授权该机器人（flow）访问你的 OpenAI API key 以及要部署到的目标 GitHub 仓库。

## 下一步

AI 辅助的代码审查是一个快速演进的领域。[CNCF 的 WasmEdge](https://github.com/WasmEdge/WasmEdge) 为代码审查机器人这类应用提供了高效的 runtime。社区正在试验许多改进机器人模板的新想法。下面是近期值得期待的一些改进！

- 支持更多在编码任务上训练过的 LLM，例如 Claude、PaLM 等。
- 支持微调过的模型，例如在 CVE 数据库上训练过的 Llama 模型。
- 与 issue 跟踪、项目管理等其他研发管理工具集成。
- 支持 GitHub 之外的代码托管服务。

今天就让你的开源软件仓库的代码质量与开发者生产力提升起来！

## 总结

- **它做的是「第一遍阅读」，不是最终裁决**：机器人逐 commit 给摘要、标可疑点，把资深开发者从最耗时的通读里解放出来，但合并决定仍由人做。
- **技术选型服从负载形态**：PR 事件驱动、长尾稀疏的调用特征，正好匹配 WasmEdge + serverless 的按调用计费与毫秒级冷启动。
- **可定制性集中在两处**：`MODEL` 常量决定成本与质量，`system_prompt` 决定审查视角（安全 / 性能 / 语言专长），都不需要改架构。
- **一个源码可服务多个仓库**：把「flow 的源码仓库」和「被审查的目标仓库」解耦，是它比「每仓库一个 bot」更易维护的关键。
- **能力边界要清醒**：文中提到的都是审查质量与体验的改进（更多模型、更多托管平台），没有任何「AI 自动合并」的承诺——这在 2023 年的实践中是合理的边界。
