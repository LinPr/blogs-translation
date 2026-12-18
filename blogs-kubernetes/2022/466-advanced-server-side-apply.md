# Server-Side Apply 很好用，你应该用起来

> 原文标题：Server Side Apply Is Great And You Should Be Using It
> 原文链接：https://kubernetes.io/blog/2022/10/20/advanced-server-side-apply/
> 发布日期：2022-10-20
> 原文作者：Daniel Smith (Google)

---

## 核心要点

- Server-Side Apply（SSA）已 GA 数个版本，它把「字段归谁所有」这件事从客户端挪到 API Server，用 `metadata.managedFields` 记账，冲突因此变得可判定。
- 相比 `kubectl apply`，SSA 在两个人争抢同一字段时会**报冲突**而不是悄悄覆盖；配合 `--dry-run` 也不会退化成客户端 dry run。
- 相比手写 patch：SSA 的请求体就是一个普通对象，可省略不关心的字段，并且能用 `null` 删除自己拥有的字段，功能上可取代 strategic merge patch、JSON patch、JSON merge patch。
- 相比 GET-modify-PUT：N 个写入者并发时，后者最坏要 `0.5N²` 次 GET/PUT（10 个写入者约 50 次），SSA 只需 N 次 apply，且往往连 GET 都能省掉。
- 普通 controller 用 SSA 时**应当 force conflicts**；CI/CD 系统恰恰相反，必须把冲突当成信号回传给人类。
- 新 controller 推荐用「重建式」写法：每次从零构造期望的对象再 apply，让服务端算出 diff，比描述「怎么改」简单得多。

## 导读

`kubectl apply` 用了很多年，但它有一个一直没解决的问题：当两个 actor 想给同一个字段设不同的值时，谁赢取决于谁先写、谁后写，没人报错。SSA 把这个判定搬到服务端，顺带消灭了「读-改-写」的乐观并发重试风暴。这篇文章是 SIG API Machinery 维护者写的一篇「为什么你应该切过来」，重点不在 API 语法，而在**不同角色该怎么用**：用户、普通 controller、以及最容易踩坑的 CI/CD 系统。

---

[Server-side apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/)（SSA）现在已经 [GA 了好几个版本](https://kubernetes.io/blog/2021/08/06/server-side-apply-ga/)，而我在不少对话里都在建议处于各种处境的人或团队使用它。所以我想把这些理由写下来。

## SSA 显而易见（以及不那么显而易见）的好处

下面是从各种做法切到 Server-side apply 能得到的改进与便利！

- 相对于客户端 apply（也就是普通 `kubectl apply`）：
  - 当你和另一个 actor 不小心争抢同一个字段的值时，系统会给你报冲突！
  - 与 `--dry-run` 组合使用时，不会有「本想做服务端 dry run、结果做成了客户端 dry run」的风险。
- 相对于手写 patch：
  - SSA 的 patch 格式写起来极其自然，没有奇怪的语法。它就是一个普通对象，但你可以（也应该）省略任何你不在意的字段。
  - 旧的 patch 格式（「strategic merge patch」）是临时凑出来的，至今仍有一些 bug；JSON-patch 和 JSON merge-patch 处理不了 Kubernetes API 中常见的一些情形，也就是「列表元素需要按 `name` 或其他标识字段递归合并」这类情况。
  - 现在还有很好的 [Go 语言库支持](https://kubernetes.io/blog/2021/08/06/server-side-apply-ga/#using-server-side-apply-in-a-controller)，可以用代码构造 apply 调用！
  - 你可以用 SSA 把不属于自己「拥有」的字段显式设为 `null` 来删除它，这让它成为所有旧 patch 格式的功能完备替代品。
- 相对于 shell 出去调 kubectl：
  - 你可以在任何语言里直接调用 **apply** API，而不必 shell 出去调 kubectl！
  - 如上所述，[Go 库现在有专门的机制](https://kubernetes.io/blog/2021/08/06/server-side-apply-ga/#server-side-apply-support-in-client-go)让这件事变简单。
- 相对于 GET-modify-PUT：
  - （这一条更复杂，如果你从没写过 controller，可以跳过！）
  - 要正确使用 GET-modify-PUT，你必须在「有人在你 GET 和 PUT 之间以任何方式修改了对象」时处理写失败并重试。这种情况被称为「乐观并发失败」。
  - SSA 把这件事卸给了服务端——你只在真正冲突时才需要重试，而你能遇到的冲突都是有意义的，比如你确实想从系统中的另一个 actor 手里拿走某个字段。
  - 换种说法：如果 10 个 actor 同时做一轮 GET-modify-PUT，会有 9 个遇到乐观并发失败并重试，然后 8 个，依此类推，最坏情况下总共约 50 次 GET-PUT 尝试（N 个 actor 同时修改时约为 `0.5N²` 次 GET 和 PUT 调用）。如果这些 actor 改用 SSA，而改动并不真正争抢具体字段，那么所有改动可以以任意顺序写入。此外，SSA 改动往往根本不需要 GET。也就是说 N 个 actor 只需要 N 次 **apply** 请求，这是巨大的改进！

![两种写法在并发下的代价差异：GET-modify-PUT 需要每个客户端自己做冲突重试，SSA 把字段归属记账放在服务端，N 个写入者只需 N 次 apply。](/images/posts/kubernetes/466-advanced-server-side-apply/01-gmp-vs-ssa.svg)

## 我该怎么用 SSA？

### 用户

用 `kubectl apply --server-side`！我们（SIG API Machinery）希望很快把它变成默认行为，并彻底去掉「客户端」apply！

### Controller 作者

这里主要有两类，但对两类而言，**使用 SSA 时你大概都应该 *force conflicts***。原因在于：当系统中其他实体对某个字段的期望与你的 controller 不同时，你的 controller 大概也不知道该怎么办。（不过请看下面关于 CI/CD 的讨论！）

> 💡 **译注**：`force conflicts` 不是「覆盖别人的值」这么简单。SSA 的冲突判定是三方比对：你的 apply 配置里有这个字段、另一个 manager 也拥有这个字段、而两者期望的值不同。加 `--force-conflicts` 相当于说「把这个字段的管理权抢过来」，之后该 manager 的名字会写进 `metadata.managedFields`，原来的 owner 再想改就得反过来抢。所以作者说「controller 大概应该 force」是有前提的：controller 只负责它自己创建的对象里的那几个字段，抢过来是正当的；反例就是 CI/CD——它可能写任何对象的任何字段，抢完还会让真正的 owner（比如 HPA）静默失效。

#### 使用 GET-modify-PUT 或 PATCH 的 controller

这类 controller 会 GET 一个对象（可能来自 [**watch**](https://kubernetes.io/docs/reference/using-api/api-concepts/#efficient-detection-of-changes)），修改它，然后 PUT 回去写入自己的改动。有时它会构造自定义 PATCH，但语义相同。大多数现有 controller（尤其是 in-tree 的那些）都是这样工作的。

如果你的 controller 已经很完美，很好！你不需要改。但如果你确实想改，可以利用新客户端库的 *extract* 工作流——也就是 **get** 现有对象，提取出自己已有的期望，做出修改，然后重新 **apply**。对很多此前在计算「尽可能小的 API 变更」的 controller 来说，这只是对现有实现的一处小改动。

这个工作流避免了「不小心试图拥有对象里每一个字段」的失败模式——如果你只是 GET 对象、改一改、然后 **apply**，就会发生这种情况。（注意，服务端会发现你干了这件事并拒绝你的改动！）

#### 重建式 controller

这类 controller 在 SSA 之前基本做不出来。它的思路是：（每当有变化等）从零开始，按 controller 期望的样子重建对象的字段，然后把改动 **apply** 到服务端，让服务端自己算出结果。我现在建议新 controller 一开始就这么写——描述「你希望对象长什么样」比描述「你希望它怎么变」要省事得多。

客户端库默认就支持这种工作方式。

唯一的缺点是，即使对象其实已经符合 controller 的期望，你可能仍会向 API server 发送不必要的 **apply** 请求。偶尔发生无所谓，但对吞吐量极高的 controller 来说，这可能给集群带来性能问题——具体说是给 API server。空操作（no-op）的写不会写入存储（etcd），也不会广播给任何 watcher，所以其实没那么严重。如果你仍然担心，目前可以用上一节讲的方法，或者暂时就这么做，等客户端侧出现抑制零变更 apply 的机制。

为了绕开这个缺点，为什么不 GET 对象、只在需要时才发 **apply** 呢？意外的是，这帮助不大——对 API server 来说，一次空操作 **apply** 并不比多一次 GET 多多少工作；而一次真的产生变更的 **apply**，比「先 GET 再 apply」更便宜。更糟的是，由于这是分布式系统，你的 GET 和 **apply** 之间可能发生变化，让你的计算失效。你可以把这种优化用在从缓存取到的对象上——那它确实能减轻系统负载（代价是需要变更时会有延迟，因为缓存略微滞后）。

![一次 SSA 请求在 API Server 中的处理位置：客户端只声明字段意图，服务端按 managedFields 记账后决定合并落盘还是报冲突，这也是重建式 controller 敢「每次都全量 describe 一遍」的前提。](/images/posts/kubernetes/466-advanced-server-side-apply/02-ssa-request-path.svg)

#### CI/CD 系统

持续集成（CI）和/或持续部署（CD）系统是一类特殊的 controller：它做的事情类似从源码管理（如 Git 仓库）读取 manifest，然后自动推入集群。CI/CD 流程可能先生成模板化的 manifest，跑一些测试，再部署变更。通常用户是把变更推入源码管理的人，但也不一定总是这样。

这类系统有些会与集群持续对账（reconcile），有些只在变更被推入源码管理时才动作。下面的考虑对两者都重要，但对持续对账的那一类更重要。

CI/CD 系统字面上就是 controller，但就 **apply** 而言，它们更像用户；与其他 controller 不同，它们需要注意冲突。理由：

- 抽象地说，CI/CD 系统可以改任何东西，这意味着它可能与**任何** controller 冲突。「controller 应该 force conflicts」这个建议的前提是：controller 只改有限数量的东西，你可以比较确定它们不会为这些东西和其他 controller 打架；对 CI/CD controller 来说显然不是这样。
- 具体例子：设想 CI/CD 系统希望某个 Deployment 的 `.spec.replicas` 为 3，因为这是签入源码的值；但同一个 Deployment 上还有一个 HorizontalPodAutoscaler（HPA）。HPA 算出目标规模，决定应该有 10 个副本。谁该赢？我刚说过大多数 controller——包括 HPA——应该忽略冲突。HPA 不知道自己是否被错误启用，也没有方便的方式向用户报错。
- CI/CD 系统遇到冲突的另一个常见原因，大概是它试图覆盖系统管理员 / SRE / 值班开发放上去的热修复（手工 patch）。你几乎肯定不希望自动覆盖那个。
- 当然，有时 SRE 是误改，或者某个开发做了未授权的改动——这些你确实希望发现并覆盖；但 CI/CD 系统分辨不出后两种情况。

希望这些能让你相信 CI/CD 系统需要错误路径——一种把这些冲突错误回传给人类的方式；事实上它们本就该有，持续集成系统当然需要能报告测试失败。不过也许我还可以说说**人**可以怎么处理这些错误：

- 拒绝热修复：CI/CD 系统的（人类）管理员观察到这个错误，手工 force-apply 相关 manifest。之后 CI/CD 系统就能成功 apply 该 manifest，并成为共同所有者。

  可选做法：管理员随后 apply 一个空白 manifest（只含对象类型 / namespace / name），放弃自己成为 manager 的那些字段。如果省略这一步，管理员有一定概率最终拥有某些字段，并在未来造成不想要的冲突。

  **注**：为什么是管理员？我的假设是：平时向 CI/CD 系统或它的源码管理推送的开发者，可能没有直接向集群推送的权限。
- 接受热修复：该改动的作者看到冲突，修改自己的改动以接受生产上运行的值。
- 先接受再拒绝：与「接受」相同，但在该 manifest 被 apply、CI/CD 队列重新拥有一切（因而没有冲突）之后，重新 apply 原本的 manifest。
- 我也可以设想 CI/CD 系统允许你以某种方式把某个 manifest 标记为「force conflicts」——如果确有需求，我们可以考虑做一个更标准化的方式。一个更严格的版本能让你精确声明打算强制哪些冲突，那需要 API server 的支持；在支持之前，你可以做一个只包含那部分字段的第二个 manifest。
- 未来工作：可以设想一个特别先进的 CI/CD 系统，能解析 `metadata.managedFields` 数据，看清它在与谁、为什么字段冲突，再决定是否忽略冲突。实际上这些信息也会出现在任何冲突错误里，只是格式可能不太便于机器解析。我们（SIG API Machinery）原本基本没指望有人会走这条路——所以我们很想了解大家是否真的想要 / 需要这条路所隐含的特性，比如在 **apply** 时请求覆盖某些冲突但不覆盖另一些。

  如果这听起来像是你想为自己的 controller 采用的做法，来找 SIG API Machinery 聊聊！

祝 **apply** 愉快！

---

## 总结

- **SSA 的本质**：不是新语法，而是把字段所有权变成服务端可计算的状态。冲突之所以有意义，是因为它能告诉你「谁在哪个字段上不同意你」。
- **迁移成本低**：对用户只是加 `--server-side`；对 controller，若原本在做「算最小 diff」的工作，可以改成 extract → 修改 → apply，改动很小。
- **重建式更适合新代码**：从零构造期望对象，让服务端算差异。代价是可能产生 no-op apply，但那类写入不落 etcd、不触发 watch，影响有限。
- **角色决定冲突策略**：普通 controller 应当 force conflicts（它无权替别人裁决）；CI/CD 必须处理冲突，因为它可能碰任何字段，且需要向人暴露「有人做了热修复」这一事实。
- **易踩的坑**：直接 GET 再 apply 会试图占有所有字段，服务端会拒绝；从缓存做「先比较再 apply」才有优化意义，否则可能读到过期状态。
