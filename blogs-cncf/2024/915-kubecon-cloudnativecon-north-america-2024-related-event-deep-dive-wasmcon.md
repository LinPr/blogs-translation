# KubeCon + CloudNativeCon North America 2024 关联活动深度解读：WasmCon

> 原文标题：KubeCon + CloudNativeCon North America 2024 related event deep dive: WasmCon
> 原文链接：https://www.cncf.io/blog/2024/09/03/kubecon-cloudnativecon-north-america-2024-related-event-deep-dive-wasmcon/
> 发布日期：2024-09-03

---

## 核心要点

- WasmCon 是一场**为期两天**、专注 WebAssembly 全栈议题的活动，**2024 年 11 月 11–12 日**在犹他州盐湖城举办。
- 这是 WasmCon **首次**与 KubeCon + CloudNativeCon North America 2024 同期举行，也是它**第二次**独立成会。
- 票务上属于 KubeCon + CloudNativeCon North America 2024 的 **All Access Pass** 覆盖范围，也可以单独注册。
- 今年新增内容包括 workshop、一个专讲「Practical Wasm」的分轨、一个名为「Powered by Wasm」的分轨，以及 **9 场**聚焦 Wasm 生态的专题演讲。
- 议程节奏：第一天以 workshop 开场（含一场「choose your own adventure」式的 Wasm 玩法），两天穿插 keynote，第二天结尾是 lightning talk。

## 导读

这是一篇活动预告，用途很明确：帮你在 KubeCon NA 2024 期间判断 WasmCon 值不值得占用两天。它回答了几个实际问题——WasmCon 和 KubeCon 的票怎么算、今年的分轨和往年有什么不同、两天分别是什么节奏、以及完全不懂 Wasm 的人该先补哪份材料。如果你正因为「Wasm 到底和 Kubernetes 有什么关系」而犹豫，文末列出的入门与开发者指南链接就是最低成本的判断依据。

---

2024 年 11 月 11–12 日
犹他州盐湖城

[查看议程](https://events.linuxfoundation.org/wasmcon/program/schedule/)

[WasmCon](https://events.linuxfoundation.org/wasmcon/) 是一场为期两天、专注 WebAssembly 一切相关议题的活动。这是 WasmCon 首次与 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/?utm_source=google&utm_medium=paid-search&utm_campaign=kubecon-na-2024&utm_term=events-kubecon-na-2024-cncf&utm_content=kubecon-na_rsa&campaignid=21541954784&adgroupid=166431838780&creative=708046449585&matchtype=e&network=g&device=c&keyword=kubecon%20salt%20lake%20city&utm_term=kubecon%20salt%20lake%20city&utm_campaign=Events+-+KubeCon+NA+2024+-+CNCF&utm_source=google&utm_medium=ppc&hsa_acc=8666746580&hsa_cam=21541954784&hsa_grp=166431838780&hsa_ad=708046449585&hsa_src=g&hsa_tgt=kwd-2333651198523&hsa_kw=kubecon%20salt%20lake%20city&hsa_mt=e&hsa_net=adwords&hsa_ver=3&gad_source=1&gbraid=0AAAAAD2R-loDJ0rbyBwIXo4IANpIyn5cT&gclid=CjwKCAjw8rW2BhAgEiwAoRO5rGvDQtz25kfnH8bQp7Cux_useSkeYiipJzuGiIHgXbE0q0oK0nZ-sBoCdKQQAvD_BwE) 同期举办，也是它第二次独立成会。

从性能优化到安全再到集成，丰富的议程、workshop 与 keynote 为每个人准备了内容。你可以从行业顶尖专家、开发者和用户那里了解最佳实践与最新洞察，并在议程间隙获得无可比拟的社交与关系建立机会。

> 💡 **译注**：WasmCon 与 KubeCon 合并档期，反映的是 WebAssembly 在云原生栈里的定位变化——它最初是浏览器里的执行格式，如今更多被当作「比容器更轻、比函数更可移植」的运行时载体（典型代表是 runwasi、SpinKube 这类把 Wasm 接进 Kubernetes 调度体系的项目）。同期举办让两边的参会者可以低成本地互相串场，也解释了为什么 WasmCon 的议程里会出现「Powered by Wasm」这种偏落地应用的分轨：听众不再只是语言与运行时开发者，还有平台工程师。

WasmCon 包含在 KubeCon + CloudNativeCon North America 2024 的 All Access Pass 内，参会者也可以[单独注册](https://events.linuxfoundation.org/wasmcon/register/#register-now)。

**谁最适合参加 WasmCon？**

各类技术与业务角色都能从 WasmCon 获益，包括希望构建更快、更安全应用的 Web 开发者、技术开发者与工程师，想弄清如何把 Wasm 纳入自身路线图的软件架构师，以及正在评估其潜在商业价值的业务负责人与从业者。

**今年有什么新增与不同？**

今年 WasmCon 有一系列令人兴奋的新内容，包括 workshop、一个专门讲「Practical Wasm」的分轨，以及另一个名为「Powered by Wasm」的分轨。参会者还可以通过 **9 场**不同的演讲深入 Wasm 生态——这些演讲只聚焦这一个主题。

**两天分别是什么样？**

第一天以 workshop 开场，其中有一场号称让人精神一振的「choose your own adventure」式 Wasm 玩法。参会者应当预期有大量深度议程可选，同时在议程间隙与午餐时间有充足的社交时间。Keynote 会穿插在两天之中，而一向受欢迎的 lightning talk 将在第二天结束时为大会收尾。

**我该先做点功课吗？**

确认自己跟上了 Wasm 社区的最新进展，\*从来\*没有坏处。初学者可以从[这份很好的概览](https://webassembly.org)入手，开发者则可以看看[这份完整的指南](https://webassembly.org/getting-started/developers-guide/)。

**找到你的社区！**

需要更多信息？看看 [WasmCon 2023 的 YouTube 播放列表](https://www.youtube.com/playlist?list=PLbzoR-pLrL6pdO2yYg4jAQAW3zd15CYO0)。
现在就去[注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/?utm_source=google&utm_medium=paid-search&utm_campaign=kubecon-na-2024&utm_term=events-kubecon-na-2024-cncf&utm_content=kubecon-na_sl-register&campaignid=21541954784&adgroupid=166431838780&creative=708046449585&matchtype=e&network=g&device=c&keyword=kubecon%20salt%20lake%20city&utm_term=kubecon%20salt%20lake%20city&utm_campaign=Events+-+KubeCon+NA+2024+-+CNCF&utm_source=google&utm_medium=ppc&hsa_acc=8666746580&hsa_cam=21541954784&hsa_grp=166431838780&hsa_ad=708046449585&hsa_src=g&hsa_tgt=kwd-2333651198523&hsa_kw=kubecon%20salt%20lake%20city&hsa_mt=e&hsa_net=adwords&hsa_ver=3&gad_source=1&gbraid=0AAAAAD2R-lqGKITdeDz-3XxkThtTAt7JR&gclid=Cj0KCQjwz7C2BhDkARIsAA_SZKbxDDkObmTd6lfIuTgOE4pvQauROht6zYQCJfIOERMp8PDWeKumzPUaAoKIEALw_wcB) KubeCon + CloudNativeCon North America 2024 吧！

## 总结

- **票务先看清**：WasmCon 已被 KubeCon NA 2024 的 All Access Pass 覆盖，已在场内的人不必再单独买票；只有单纯想去 WasmCon 时才走单独注册。
- **两天的结构是「上午动手、下午听讲、结尾快速过」**：第一天 workshop 为主，keynote 分布两天，lightning talk 收尾。安排日程时把 workshop 放在体力最好的时段。
- **分轨名称透露了受众分层**：「Practical Wasm」面向要落地的人，「Powered by Wasm」面向看案例与商业价值的人，9 场生态演讲则面向需要判断技术走向的人。按自己的决策位置选轨，比按标题选更有效。
- **不熟悉 Wasm 也能去，但要先补两页材料**：官方的概览页与开发者指南足以支撑你听懂大部分议程，成本不超过半小时。
- 一句话概括：这是一场把 Wasm 从「浏览器技术」推向「云原生运行时选项」的落地型会议，且今年的门槛因为与 KubeCon 合并档期而显著降低。
