# 我让一个策略引擎以为自己跑在生产环境里

> 原文标题：I made a policy engine think it was in production
> 原文链接：https://www.cncf.io/blog/2026/07/22/i-made-a-policy-engine-think-it-was-in-production/
> 发布日期：2026-07-22

---

## 核心要点

- 问题：Kyverno 的 `GlobalContextEntry` 会在评估时查询集群里的实时资源；CI/CD 里没有 API server，CLI 无处可查，导致测试 panic、规则被静默跳过、策略报告与生产实际结果无关。
- 错误解法：把 YAML 反序列化成 `map[string]interface{}` 直接塞进 CEL 全局上下文——访问 `object.metadata.namespace` 立刻抛 `no such overload`；更糟的是改引擎核心会让离线行为偏离生产行为。
- 正解：不去改引擎，而是让测试数据长得像引擎一直看到的样子。`resolveResourcesMockData` 用 `runtime.RawExtension` 解码每个清单，转成 unstructured map，再包成 `[]interface{}` 切片——这正是 informer cache 在生产中返回的结构。
- 关键实现落在两个 PR：[#15948](https://github.com/kyverno/kyverno/pull/15948) 给 `kyverno-test.yaml` 引入 `apiCallResponses` 与 `globalContextEntries` 字段及 HTTP mock 基础设施，[#16123](https://github.com/kyverno/kyverno/pull/16123) 为 `GlobalContextEntryValue` 扩展 `resources` 与 `resourceFiles` 字段。
- 影响已超出个人项目：有团队自 Kyverno v1.17 起被这个缺陷阻塞离线测试，公开请求 backport 到 v1.18，因为他们 CI/CD 管道直接依赖它。

## 导读

这是一篇 LFX 导师项目的复盘，讲的是如何让 Kyverno CLI 在没有集群的情况下，正确评估依赖 `GlobalContextEntry` 的策略。作者先花四周修掉一系列 panic 和静默失败，然后才动真正的难题——而他第一次尝试的方向完全错了，错在"改引擎"，而这恰恰会毁掉离线测试的意义。真正的突破口是去读 Kubernetes informer cache 返回的数据形状，然后在 CLI 侧做一层形状对齐。文章后半段列出了十二周里落地的全部 PR，最后给新手一段关于"如何向资深维护者提问"的建议。对任何在做"离线复现生产行为"工具的人都值得一读。

---

Kyverno 是一个 Kubernetes 原生的策略引擎，在工作负载进入集群之前对资源做校验、变更与生成，用代码形式强制执行安全与合规规则，且不需要另学一门策略语言。在生产环境跑 Kyverno 策略的企业团队面临一个具体而痛苦的问题：他们的策略引用了 `GlobalContextEntry`——在评估时，引擎会去查集群里的实时 Kubernetes 资源来做决策。在真实集群里，这运作得完美。但在 CI/CD 里，没有活的 API server，CLI 无从解析这些查询。测试 panic，规则被静默跳过，策略报告呈现的结果与生产环境实际会发生的事毫无关系。这不是一个理论上的缺口。这是 2026 年初 Kyverno CLI 有文档记载的、公开的状态。而补上这个缺口，就是我作为 2026 年春季 LFX Mentee 接到的课题。

> 💡 **译注**：`GlobalContextEntry` 存在的理由是"跨资源决策"——比如"只有当这个 Namespace 上带有 `env=prod` 标签时，才允许创建这个 Deployment"。这类判断无法只看被审查对象本身，必须查别的资源。代价是策略评估从纯函数变成了依赖外部世界状态的查询，因此离线环境必须能伪造那份状态，否则测出来的结果毫无意义。

## 第一周：代码库赢了

我是一名计算机工程专业的本科应届生。当我被 [Unified CLI 项目（#15264）](https://github.com/kyverno/kyverno/issues/15264)选中、由 Shuting Zhao 和 Frank Jogeleit 指导时，我在纸面上已经足够理解这个问题了。我不理解的是第一次打开 `policy_processor.go` 时的感受——几千行 Go 代码在处理 dynamic client、REST mapper、CEL 求值引擎和 fake discovery client——然后意识到，这每一个系统都牵涉到我要解决的问题。我的第一反应是立刻求助。但我没有那样做，而是把整个第一周只用来读 CLI 的测试夹具（test fixture）。如果我还理解不了引擎，至少可以先理解引擎被期望产出什么。这招有效。它也教给我整个导师项目里最重要的一课：当你向资深维护者求助时，不要问"这是怎么工作的？"，要问"我追到了 `resolveResource()`——`MutatingPolicy` 离线时的 RESTMapping 失败是不是就发生在这里？"要让对方能在六十秒内解除你的阻塞。这种纪律才会让别人认真对待你。

## 清理地基

在构建任何新架构之前，必须先让现有 CLI 不再崩溃。在最初的四周里，我处理了一系列 bug，从硬 panic 到静默失败都有。当通配的 `mutateExisting` 规则对 fake dynamic client 触发 `.List()` 调用时，CLI 会以 `panic: coding error: you must register resource to list kind` 崩掉——那个 client 的 scheme 缺少 `*List` GVK 的注册。现代 CEL 策略类型（`ValidatingPolicy`、`MutatingPolicy`、`GeneratingPolicy`）的测试结果会被静默吞掉，因为引擎把按规则名匹配的逻辑套用到了这些设计上就没有具名规则的策略类型上。而 `MutatingPolicy`、`GeneratingPolicy` 和 `DeletingPolicy` 加入引擎时，周边 CLI 的管道从未跟着 `ValidatingPolicy` 的资源查找行为同步更新——结果在一个 PR 里表现为六个相互纠缠的 bug。这些都不是光鲜的活儿，但都是必要的。你无法在一个会不可预测地 panic、又会静默丢弃结果的引擎上，建起可靠的离线基础设施。架构开始之前，地基必须先扎实。

**那条错误的路（以及它为什么重要）**

当我终于转向核心问题——让 `kubernetesResource` 支撑的 `GlobalContextEntry` 对象能在离线环境工作——我的第一反应完全错了。我以为这是一个数据传递问题。用户提供一个 YAML 文件来 mock 一个 Deployment，我把它反序列化成标准的 `map[string]interface{}` 传进 CEL 引擎的全局上下文。很简单。它当场就炸了。任何策略表达式试图访问 `object.metadata.namespace` 或遍历资源结构时，CEL 引擎就抛 `no such overload`。我花了好几个小时和编译器搏斗，尝试不同的类型转换，考虑是否要为 CLI 路径专门写自定义 CEL 宏。我深陷进"逼引擎接受我的数据形状"这个兔子洞。整个方向都是错的——而且更重要的是，它是危险的。为了让 CLI 测试文件能用而去改动核心策略引擎，会让离线行为与生产行为产生分歧。离线测试的意义就在于它应当与集群里跑的东西*完全相同*。引擎里的任何特例处理都会彻底破坏这个保证。

## 伪装

我不再看 CLI，转而去看 Kubernetes informer cache。当 Kyverno 在真实集群中解析 `kubernetesResource` 查询时，cache 返回的并不是单个 JSON 对象。它始终返回一个 unstructured 对象的切片——`[]interface{}`，其中每个元素是一个 `map[string]interface{}`，对应 `unstructured.Unstructured.Object`。这才是 CEL 引擎和 JMESPath 投影被构造成所期待的形状。这才是它们在生产中一直收到的形状。而我喂给引擎的是单个对象，它失败是因为它期待的是一个可迭代的列表。

突破口在于意识到：我根本不该碰策略引擎。与其强迫引擎理解我的测试文件，不如让我的测试文件长得和引擎一直看到的东西一模一样。我写了 `resolveResourcesMockData`：一个完全存在于 CLI 里的翻译层。当用户在 `kyverno-test.yaml` 里声明 mock 资源时，这个函数用 `runtime.RawExtension` 解码每个清单，强制成 unstructured map，然后把结果包进一个 `[]interface{}` 切片。等 mock 数据抵达 CEL 编译器或 JMESPath 投影时，它的形状与一个活的 Kubernetes informer cache 返回的结构完全一致。

策略引擎完全不知道自己跑在离线环境。它收到自己一直期待的形状，完全按照在生产环境中的方式评估策略，产出用户可以信任的结果。CLI 不是在模拟离线测试——它是在那个"区别不再重要"的精确层次上，把离线测试数据伪装成了活的集群数据。

{{< figure src="/images/posts/cncf/1546-i-made-a-policy-engine-think-it-was-in-production/01-mock-shape.svg"
    caption="离线 mock 的形状对齐：CLI 侧的 resolveResourcesMockData 把用户 YAML 变成 informer cache 一贯返回的 []interface{} 切片，引擎由此无法区分离线与生产。" >}}

这一改动落在两个 PR 上：[#15948](https://github.com/kyverno/kyverno/pull/15948) 为 `kyverno-test.yaml` 引入 `apiCallResponses` 与 `globalContextEntries` 字段，以及 HTTP mock 基础设施；[#16123](https://github.com/kyverno/kyverno/pull/16123) 扩展 `GlobalContextEntryValue`，专门为 Kubernetes 资源支撑的条目加上 `resources` 与 `resourceFiles` 字段——至此端到端补齐了离线 mock 层。

**当这项工作变得真实**

导师项目进行到中途时，一位社区成员在 [PR #15846](https://github.com/kyverno/kyverno/pull/15846) 下发了公开评论——那个 PR 构建了使跨资源离线评估成为可能的内存 fake dynamic client。他解释说，这个问题自 Kyverno v1.17 起就一直在阻塞他团队的离线测试，并询问能否把修复 backport 到 v1.18，因为他们的 CI/CD 管道正积极依赖它。那条评论重新定义了一切。他的团队已经绕过这个缺口好几个发布周期了，而我的 PR 正是他们在等的。这项工作从导师项目跨进了生产依赖，而这个区别才是开源里真正重要的区别。

**我还交付了什么**

上面的架构故事是这个导师项目的中心，但它并非孤立发生。以下是十二周里其余的全部贡献：

### 地基修复

- 修复 fake dynamic client scheme 缺少 `*List` GVK 注册导致的 CLI 硬 panic —— [#15746](https://github.com/kyverno/kyverno/pull/15746)
- 修复测试清单中指定了规则名时、无规则（ruleless）CEL 策略类型的测试结果被静默吞掉的问题 —— [#15757](https://github.com/kyverno/kyverno/pull/15757)
- 修复 `MutatingPolicy`、`GeneratingPolicy` 与 `DeletingPolicy` 的六个相互纠缠的资源查找 bug，包括 `DeletingPolicy` 的 CEL 编译器里缺少 `DynamicTypeResolver` —— [#15784](https://github.com/kyverno/kyverno/pull/15784)

### 新的离线能力

- 为 `kyverno apply` 构建内存 fake dynamic client，使跨资源离线评估成为可能，包含 LIST 风格的 API 路径 —— [#15846](https://github.com/kyverno/kyverno/pull/15846)
- 给 `TestResultData` 增加复数的 `generatedResources` 字段，使无规则 GeneratingPolicy 测试可以验证多个资源 —— [#16034](https://github.com/kyverno/kyverno/pull/16034)
- 为 `kyverno apply` 增加 `CleanupPolicy` 与 `ClusterCleanupPolicy` 支持，使 dry-run 策略报告无需触碰 Kubernetes 的 delete API —— [#15732](https://github.com/kyverno/kyverno/pull/15732)

### 新的 CLI 标志与策略类型支持

- 为 `kyverno apply` 增加 `--http-payload` 与 `--envoy-payload` 标志，使 HTTP 与 Envoy 授权策略可以离线测试 —— [#15645](https://github.com/kyverno/kyverno/pull/15645)
- 增加处理器级单元测试，为 HTTP 与 Envoy 授权评估路径达到 100% 补丁覆盖率 —— [#15721](https://github.com/kyverno/kyverno/pull/15721)
- 给 CLI 测试清单增加 `jsonPayloads` 数组字段，消除多 payload 场景的测试文件重复，且完全向后兼容 —— [#15584](https://github.com/kyverno/kyverno/pull/15584)

### 文档

- 在 Kyverno 官网上记录了离线 mock 与跨资源测试能力 —— [website#1979](https://github.com/kyverno/website/pull/1979)

## 我会对刚入门的人说什么

别试图理解整个仓库。你不可能在第一个月就完全搞懂一个生产级的 CNCF 代码库，而在写下第一行代码之前非要搞懂，只会让你瘫痪。找一个坏掉的东西——一个 panic、一个静默失败、一个缺失的标志——然后成为那个具体函数的领域专家。这种深度会迅速复利，并为你赢得承担更大问题的信任。如果项目真的让你感兴趣、也符合你当前的技能，就去申请 LFX。这个项目能起作用的前提是：你不把它当成学习练习，而是当成有真实利害关系的真实工程工作——因为它确实就是。

感谢我的导师们、Kyverno 社区和 Linux Foundation 给我这个难得的机会。

**参与进来**

- [Kyverno 文档](https://kyverno.io/docs/)
- [Kyverno Slack 社区](https://kyverno.io/community/#slack-channel)
- [Kyverno 每周社区会议](https://kyverno.io/community/#community-meetings)
- [LFX Mentorship 项目](https://mentorship.lfx.linuxfoundation.org/)
- [CNCF Slack](https://slack.cncf.io/)

---

## 总结

- **离线测试的全部价值在于"行为等同"**：任何为了让测试通过而在引擎里加的特例，都会让离线结论失去意义。适配层必须待在被测系统之外——这是本文最重要的一条设计原则，它比任何具体 PR 都更可迁移。
- **先问数据形状，再问代码逻辑**：作者卡了几个小时在 CEL 类型转换上，真正的答案却是一行 `[]interface{}`。当框架报 `no such overload` 这类错误时，先确认你给的输入结构是否与框架在生产中收到的完全一致。
- **修地基的四周不是浪费**：panic 与静默失败会污染后续所有结论。一个会不可预测崩溃的引擎上做架构设计，等于在流沙上盖楼。
- **提问方式决定被解除阻塞的速度**：把问题定位到具体函数（`resolveResource()`），给出的成本是一句话；问"这是怎么工作的"，成本是一小时。这是可复制的沟通技巧，不依赖天赋。
- **开源工作的价值分水岭是"别人依赖你"**：从导师项目到生产依赖的转折点，不是 PR 数量，而是有人因为你的修复才敢升级版本。
