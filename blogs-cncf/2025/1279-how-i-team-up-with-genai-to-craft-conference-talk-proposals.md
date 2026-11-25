# 我如何与 GenAI 协作写会议演讲提案

> 原文标题：How I team up with GenAI to craft conference talk proposals
> 原文链接：https://www.cncf.io/blog/2025/08/22/how-i-team-up-with-genai-to-craft-conference-talk-proposals/
> 发布日期：2025-08-22
> 原文作者：Whitney Lee

---

## 核心要点

- GenAI 让「看起来还不错的提案」变得人人可得，于是评审的判别标准从「写得好不好」变成「**是不是明显由 AI 写的**」——一旦被识破，评审读到的信号是「这个人没在提案上花心思」。
- 作者在原有的四条好提案标准（清晰想法、具体细节、明确受众、明确收获）之外，追加了**「不像是 AI 写的」**和**「有人类情绪与个性」**两条。
- 常见的 AI 痕迹可枚举：大量破折号、反复的「from ___ to ___」句式、成对形容词、三段式清单、「In this talk, we'll…」、「Whether you're ___ or ___」。
- 作者的方法是**五步交互式协作**：Brainstorm Buddy → Shape the Story → Write the Abstract → Iterate → Review Like a Reviewer，把 GenAI 当作能帮你从自身经历里挖出选题的队友，而不是代笔。
- 文中给出三份可直接复用的 prompt：让 AI 一次只问一个问题来挖选题、把选题写成大纲、以及在明确禁用词表与会议风格的前提下产出摘要。
- 同一个选题经过这套流程后，从泛泛的「Validating Admission Policies 综述」变成了带现场演示、带真实取舍的「VAP 与 Kyverno：竞争对手还是战友？」。

## 导读

这篇文章要回答的是一个在 2025 年变得很实际的问题：当所有人都能用一行 prompt 生成一份看起来不错的演讲提案时，你凭什么被选中？作者 Whitney Lee 既是大量投过 CFP 的讲者，也当过议程委员会评审，她给出的答案不是「别用 AI」，而是「别让 AI 替你说话」。文章前半部分拆解 AI 稿的典型痕迹与评审的心理反应，后半部分给出她自己的五步协作流程和三份可直接抄走的 prompt，并用同一个选题的「前后两版摘要」做对照。读完你拿到的是一套可执行的方法，以及一个判断标准：这份提案里有没有只属于你的东西。

---

*TL;DR：GenAI 能帮你写会议摘要，但如果你不给它注入你自己的好奇心与人味，评审一眼就能看出来。这篇文章讲的是我与 GenAI 协作写摘要的个人流程，目的是保住我自己的声音与经验。这套流程是为技术演讲设计的，但同样适用于其他形式。*

我在很多会议上讲过，大的小的都有。做过主题演讲、分会场、工作坊。我在这个圈子里待得够久，写过很多会议演讲提案。我也做过议程委员会成员，评审过别人的提案。永远有改进空间，但我愿意认为自己知道什么是好的。

在我看来，一份好的演讲提案包含这些要素：
– 一个清晰、吸引人的想法（或者一个普通想法，但配一个有力的切入角度）
– 一些关于演讲的具体细节，比如具体例子或故事，或者演讲形式与涉及的工具
– 明确的受众
– 明确的收获

可以想见，GenAI 被广泛用于生成演讲提案这件事，同时改变了投稿方和评审方的游戏规则。作为投稿方，你可以只往 ChatGPT 里敲一行：

***帮我写一份关于 Validating Admission Policy 的 KubeCon + CloudNativeCon 演讲摘要***

然后它产出的东西，表面上看起来还挺不错！\*

***标题：*** *Enforcing What Matters: Building Safer Kubernetes with Validating Admission Policies*

**摘要：**
随着 Kubernetes 在各组织中的采用持续增长，在工作负载进入集群之前确保其满足安全、合规与运维标准，比以往任何时候都更重要。于是有了 Validating Admission Policies——一个强大的、内置的替代方案，用来取代第三方准入控制器和动态 webhook 方案。
在这场演讲中，我们将深入探讨 Kubernetes 中 Validating Admission Policies 的演进与能力，探索它如何提供一种声明式的、集群内的机制，在准入阶段执行规则。我们会覆盖实际用例，例如阻止特权容器、限制镜像仓库、强制执行标签约定——这一切都不需要管理外部 webhook 的额外开销。

参会者将学到：
– Validating Admission Policies 在底层如何工作
– validating 策略与 mutating 策略的区别
– 如何使用 Common Expression Language（CEL）编写与部署策略
– 策略测试与渐进式上线的实践
– 来自生产环境的真实场景与经验

无论你是想加固集群的平台工程师，还是想推动更好护栏的开发者，这场分享都会帮你从理论走到实践，采用一个更安全、更易管理的 Kubernetes 环境——只用 API server 开箱即用的能力。

但作为投稿方，你应该问自己：*如果字面上每个人都能这么轻松地做出一份好看的摘要，评审凭什么选我的？*

诚实的答案是：他们不会。而且他们将来也不会。

「*可是 Whitney！*」你可能会说，「*这完全命中了你的四条好提案标准！清晰的想法、清晰的细节、明确的受众、明确的收获！*」

你说得对。你说得太对了。所以你才**这么想投它**，对吧？但别投！！！

在 GenAI 时代，让我们在好提案的标准里再加一条：

– 一个清晰、吸引人的想法（或者一个普通想法，但配一个有力的切入角度）
– 一些关于演讲的具体细节，比如具体例子或故事，或者演讲形式与涉及的工具
– 明确的受众
– 明确的收获
– **不是一眼就能看出是 GenAI 写的**

作为一个看过几百份提案的人，我能远远地就看出一份提案是 GenAI 写的。你知道这告诉我什么吗？***这个人根本没在提案上花任何心思。*** 而如果他对提案都不花心思，我凭什么相信他被选中后会为演讲花心思？

但经验丰富的评审看到的这些 [AI 痕迹](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup/AI_catchphrases) 具体是什么？我们来过一遍。

## **一份不完整的 GenAI 痕迹清单**

*上面那份摘要里你能认出几条？*

– 大量使用破折号（em dash）
– 反复出现「from \_\_\_ to \_\_\_」结构
– 成对的形容词（人类通常只用一个）
– 「In this talk, we'll…」
– 泛泛的三段式清单
– 长而密的句子
– 项目符号列表
– 「Whether you're \_\_\_ or \_\_\_, this session will \_\_\_」

但比这些痕迹更重要的，是 GenAI 摘要散发出的*感觉*。比如，这份摘要太顺滑了，而且它没有任何迹象表明作者在技术上有实际经验。或者再想想，它也没有任何迹象表明作者有当*人类*的实际经验。

所以我们再把「什么是一份好提案」的标准修订一次，加上：

– 一个清晰、吸引人的想法（或者一个普通想法，但配一个有力的切入角度）
– 一些关于演讲的具体细节，比如具体例子或故事，或者演讲形式与涉及的工具
– 明确的受众
– 明确的收获
– **不是一眼就能看出是 GenAI 写的**
– **人类的情感和个性**

最后两条确实相似。但你可以手写一份毫无情感与个性的提案，这种事不需要 GenAI 帮忙。而人味就是一切，尤其是在 GenAI 已经混进来的现在。

我不是说写提案时要彻底放弃 GenAI。那不合理。GenAI 有时候真的很有用，而且我们都有自己的生活要过。能外包的我完全赞成外包！

要写一份会议演讲摘要，我走的流程是这样的。我以交互方式使用 GenAI，更像把它当成一个队友，帮我从自己的亲身经历和兴趣里把一个演讲/故事的想法梳理出来。

{{< figure src="/images/posts/cncf/1279-how-i-team-up-with-genai-to-craft-conference-talk-proposals/01-process.svg"
    caption="五步协作流程：前两步由人主导（挖选题、定取舍），中间两步由 GenAI 起草而人负责收敛，最后一步让 GenAI 站到评审的位置上挑毛病。" >}}

## **我的流程**

用这套流程，我把自己那个「Kubernetes Validating Admission Policies」的演讲想法，从一份完全合格（但没有灵魂）的 GenAI 草稿，改成了更接近我自己声音与兴趣的东西。下面的 prompt 都在。

### **第一步：头脑风暴搭子**

让你的 GenAI 工具向你提问，一起探索可能的演讲主题，选出一个，再讨论它为什么有意思。

### **第二步：把故事塑形**

把你选定的演讲想法做成演讲大纲。用这个过程确认你是否真的乐意讲这个题，并给出反馈和例子。另外——把这份大纲留下来！如果你的演讲被选中，这就是你搭建讲稿的一个很好的起点。

### **第三步：写摘要**

生成摘要！但先给 GenAI 上下文、指引和护栏。

### **第四步：迭代**

不管这套流程多棒、你多厉害，GenAI 大概不会第一次就完全做对。要做好批评和迭代的准备。

### **第五步：像评审一样审阅**

提交之前，让 GenAI 扮演议程委员会成员。让它读你的摘要并给诚实的反馈：清楚吗？突出吗？会被选中吗？为什么？

***好，Whitney，别说了，把 prompt 给我吧！*** 听到了，朋友。来。

> 💡 **译注**：下面三份 prompt 保留了英文原文，因为它们是**要直接粘进 GenAI 工具里执行**的输入——翻译成中文会改变模型的行为，也会让「避免英文 AI 痕迹」这条约束失效。如果要用中文跑，建议把 prompt 本身译成中文，但把「避免 AI 痕迹」那一段里的英文特征词换成中文对应特征（例如「综上所述」「不仅仅是…更是…」「总而言之」这类模板句），否则模型会把英文字面特征当噪音忽略掉。

## **Prompt 1：头脑风暴搭子**

*用这份 prompt 通过对话探索原始的、个人的想法*

```
I want to come up with a compelling conference talk idea, but I'm not starting from a fully formed concept.

Ask me one question at a time to help surface something human, specific, and worth exploring in public.

This might come from:
- Something I've been working on
- A moment I learned something the hard way
- A pattern I've noticed
- A question I haven't answered yet
- A decision I'm wrestling with

Don't just ask what I know. Ask what I'm curious about, what I'm drawn to, or what I'd like to learn more about.
Follow up when something seems alive. Stay conversational.

Ask me if a live demo might help tell the story. Would it clarify something? Make it more engaging? Help the audience connect? If I say yes, explore what that demo might look like and how it would fit into the flow.

We're not building a talk outline yet. When we've landed on a promising angle or thread, write up a short, natural-language summary of what we surfaced. Then ask if I'm ready to move on to shaping the talk, or whether I want to add more details.
```

## **Prompt 2：把故事塑形**

*用这份 prompt 把一个想法变成演讲大纲，同时不丢掉声音与坦诚。（需要的话可以调整目标时长）*

```
Let's shape this idea into a talk outline—but I want to keep the voice, questions, and human moments we uncovered during the brainstorm.

That doesn't mean keeping everything. Focus on what supports the core idea. Clarity is more important than completeness.

Help me build a structure that:
- Reflects my point of view and lived experience
- Highlights emotional or technical tension
- Builds toward a moment of insight, reflection, or takeaway
- Stays focused enough for a 30-minute talk

Keep the voice personal, thoughtful, and exploratory. Don't sand off the edges to sound overly polished or generic.
```

## **Prompt 3：写摘要**

*用这份 prompt 生成一份不像 AI 写的、可直接投递的摘要。把你要投的会议名加进去。*

```
Write a talk proposal abstract based on the outline we've developed so far.

This is for <<Conference Name>>. Please look up the conference online to understand:
- The tone and style of accepted talks from recent years
- The CFP format, character limits, and content expectations
- The kind of audience this conference attracts

Write in third person, using the speaker's point of view (e.g., "This session explores..." is fine—but avoid first person like "I" or "we").

Aim for a tone that is grounded, curious, and human. It should feel like a thoughtful engineer exploring a real question—not like a marketing blurb or a how-to guide.

Avoid these common GenAI tells:
- Overused em dashes—use varied punctuation
- "From ___ to ___" constructions
- Paired adjectives like "clear, actionable insights"
- Generic three-part lists
- Robotic transitions like "we'll also look at..."

Instead:
- Start with a relatable tension, question, or moment
- Include specific, technical grounding—not just abstract vibes
- Convey a strong sense of what actionable takeaway(s) the audience will explore, gain, or reflect on

Rhetorical questions are welcome if they spark curiosity—but tie them to something concrete.
```

## **享受结果！**

这套流程把我那个「Validating Admission Policy」的演讲想法和摘要，从这样：

***标题：*** *Enforcing What Matters: Building Safer Kubernetes with Validating Admission Policies*

**摘要：**
随着 Kubernetes 在各组织中的采用持续增长，在工作负载进入集群之前确保其满足安全、合规与运维标准，比以往任何时候都更重要。于是有了 Validating Admission Policies——一个强大的、内置的替代方案，用来取代第三方准入控制器和动态 webhook 方案。
在这场演讲中，我们将深入探讨 Kubernetes 中 Validating Admission Policies 的演进与能力，探索它如何提供一种声明式的、集群内的机制，在准入阶段执行规则。我们会覆盖实际用例，例如阻止特权容器、限制镜像仓库、强制执行标签约定——这一切都不需要管理外部 webhook 的额外开销。

参会者将学到：
– Validating Admission Policies 在底层如何工作
– validating 策略与 mutating 策略的区别
– 如何使用 Common Expression Language（CEL）编写与部署策略
– 策略测试与渐进式上线的实践
– 来自生产环境的真实场景与经验

无论你是想加固集群的平台工程师，还是想推动更好护栏的开发者，这场分享都会帮你从理论走到实践，采用一个更安全、更易管理的 Kubernetes 环境——只用 API server 开箱即用的能力。

变成了这样\*\*：

***标题：*** *Kubernetes Validating Admission Policies and Kyverno: Competitors or Comrades?*

**摘要：**
在 Kubernetes 里执行策略，往往始于一个简单的问题：我们需要执行什么，为什么？对很多人来说，答案从 Kubernetes 原生的 Validating Admission Policies（VAP）开始——一个轻量、声明式的做法，直觉上干净又利落。但当平台团队规模上来之后，问题会变成：这够用吗？

这场分享正是通过一个真实场景的镜头来探讨这个问题。讲者目前正在搭建一个概念验证平台，一开始用 VAP 实现基础策略。然而随着平台需求增长，策略的复杂度也跟着涨。于是他开始探索 Kyverno——一个专门为 Kubernetes 设计的策略引擎，想弄清它的能力，以及它是否提供了 VAP 没有的优势。

通过现场演示，观众会看到同一份策略先用 VAP 实现，再用 Kyverno 实现。这场分享会呈现两者在开发者体验、可观测性以及策略执行方式上的差异。通过并排对比，讲者希望给出「各自何时适用」的洞见，而不为任何一方站台。

参会者会带着对 VAP 与 Kyverno 之间取舍的更清晰理解离开，从而能在自己的 Kubernetes 环境里对策略执行方式做出有依据的决定。

{{< figure src="/images/posts/cncf/1279-how-i-team-up-with-genai-to-craft-conference-talk-proposals/02-compare.svg"
    caption="同一份提案的两个版本：左侧命中全部四条形式标准，却能被一眼认出是机器产物；右侧多了真实取舍、现场演示与立场，才构成评审愿意给出时段的那类提案。" >}}

## **提交之前**

在摘要上继续迭代，把它变成你自己的东西。你多半还要和字数限制搏斗，因为 GenAI 在这件事上很糟。迭代时，别忘了「像评审一样审阅」——让 GenAI 扮演议程委员会成员，告诉你它会不会接受你的演讲，以及为什么。

## **告诉我你的想法！**

如果你试了这套流程，告诉我你怎么想！如果你有改进建议，我洗耳恭听！让我们用 GenAI 让每个人都更像人，而不是更像机器。我坚定地相信我们能做成这件事。

### 参考文献

*\*我发小誓：我只让 ChatGPT「**帮我写一份关于 Validating Admission Policy 的 KubeCon + CloudNativeCon 演讲摘要**」跑了这一次，并复制粘贴了这唯一一次的结果。*

*\*\*这是 Prompt 3 的第一次输出，没有我任何额外的润色或迭代。标题是我后来加的，标题本身又经过了一轮 GenAI 辅助的迭代。*

---

## 总结

- **问题不是「用不用 AI」，而是「AI 有没有替你说话」**：评审对 AI 稿的反应不是嫌弃文风，而是据此推断投入程度，这直接影响录用判断。
- **痕迹清单的本质是「均匀」**：破折号、成对形容词、三段式清单的共同点是过度对称；人类写作的痕迹恰恰来自不对称——某一段特别细，另一段干脆跳过。
- **五步流程的分工很明确**：前两步（挖选题、塑形）由人提供素材与取舍，中间两步（起草、收敛）可以让 AI 出力，最后一步用 AI 做对抗性审阅。
- **prompt 里最有效的部分是否定清单**：与其说「写得人性一点」，不如逐条列出不要什么——这也是 Prompt 1 和 3 里最值得抄走的设计。
- **对照版摘要的差别不在技术含量**：前后两版覆盖的技术点几乎相同，真正的差别是后者带来了一个具体处境（正在搭 PoC、遇到复杂度增长）、一场现场演示和一个明确立场（不站台）。
- **这套方法有边界**：它优化的是「提案能否被选中」，不保证演讲本身的质量；且文中所有判据都是英语语境下的，中文提案需要换一套特征词。
