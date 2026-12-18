# 与 Server-Side Apply 共存共生：Kluctl 的字段级冲突解决

> 原文标题：Live and let live with Kluctl and Server Side Apply
> 原文链接：https://kubernetes.io/blog/2022/11/04/live-and-let-live-with-kluctl-and-ssa/
> 发布日期：2022-11-04
> 原文作者：Alexander Block

---

## 核心要点

- Server-Side Apply（SSA）在冲突时返回 HTTP 409，响应体带机器可读的「哪个字段被哪个 field manager 占用」，这是 Kluctl 能做到**逐字段**决定覆盖还是放手的全部基础。
- `kubectl --server-side` 只有两个档位——完全不 force、报错退出，或全量 force、不留余地；这正是 Kluctl 放弃 shell 调用 `kubectl` 的直接原因。
- Kluctl 的判定规则：占用者是 `kubectl` / `k9s` 这类手工工具就当「临时改动」覆盖；其余情况只认三种显式授权：`--force-apply`、`kluctl.io/force-apply=true`、`kluctl.io/force-apply-field=<json path>`。
- 想在脚本里保住 `kubectl` 的改动，只要在 `kubectl` 侧指定 `--field-manager=<manager-name>`，Kluctl 的启发式规则就不会命中它。
- 文章给控制器作者的建议是反向的：非 CI/CD 类控制器要么只 patch `status` 子资源，要么只提交属于自己的字段，否则无谓冲突必然发生。
- 排查手段：`kubectl get --show-managed-fields -oyaml` 看 `managedFields`，就能发现自己的控制器偷偷占了哪些字段。

## 导读

Kluctl 的作者用两年时间把部署工具从「shell 调 `kubectl`」重写成「直接对 API server 打 SSA PATCH」，换来的不只是一个更快的 CLI，而是一套可以与 HPA、GitOps 控制器、乃至手工 `kubectl` 命令和平共处的部署模型。本文讲清三件事：client-side apply 为什么在架构上走不通、SSA 的 409 响应如何变成字段级的谈判筹码、以及什么情况下该覆盖别人的字段、什么情况下该放手。对写控制器的人，文末那段「反向建议」比前半篇更有用。

---

这篇博文受此前一篇关于 [Advanced Server Side Apply](https://kubernetes.io/blog/2022/10/20/advanced-server-side-apply/) 的 Kubernetes 博文启发而写。那篇文章的作者列出了应用与控制器切换到 server-side apply（下文简写为 SSA）后的多项收益，其中关于 [CI/CD 系统](https://kubernetes.io/blog/2022/10/20/advanced-server-side-apply/#ci-cd-systems) 的那一章尤其促使我写一篇回应，把自己的思考与经验写下来。

这些思考与经验来自我过去两年开发 [Kluctl](https://kluctl.io) 的过程。我把 Kluctl 描述为「把由多个较小部分（Helm/Kustomize/…）组成的大型 Kubernetes 部署，以可管理、统一的方式粘合起来所缺失的那层胶水」。

要初步了解 Kluctl，建议访问 [kluctl.io](https://kluctl.io) 网站，读一读文档与教程，例如[微服务 demo 教程](https://kluctl.io/docs/tutorials/microservices-demo/1-basic-project-setup/)。另一种方式是观看 Rawkode Academy YouTube 频道的 [Hands-on Introduction to kluctl](https://www.youtube.com/watch?v=9LoYLjDjOdg)，那是一段动手演示。

此外，[podtato-head](https://github.com/podtato-head/podtato-head) demo 项目也有一个 [Kluctl 交付场景](https://github.com/podtato-head/podtato-head-delivery/tree/main/kluctl)。

## 各行其道（live and let live）

Kluctl 遵循的核心哲学之一是 ["live and let live"](https://kluctl.io/docs/philosophy/#live-and-let-live)：它会尽最大努力与集群内外运行的其他工具或控制器协同工作。Kluctl 不会覆盖任何它已经失去所有权的字段，除非你明确要求它这么做。

如果没有 SSA，这一点根本无法实现（或者至少难上几个数量级）。Server-side apply 让 Kluctl 能够检测出某个字段的所有权何时丢失——比如另一个控制器或 operator 把该字段改成了别的值。随后 Kluctl 就可以基于这些判断，逐字段决定重试前是否需要用 force 覆盖。

## SSA 之前的岁月

Kluctl 最早的几个版本是通过 shell 调用 `kubectl` 实现的，因此隐含地依赖 client-side apply。那时 SSA 还是 alpha，bug 不少。说实话，我那时甚至不知道有这么个东西。

client-side apply 的工作方式有几个严重缺陷。最明显的一个（只要时间够久，你一定会自己撞上）是它依赖往对象上写一个 annotation（`kubectl.kubernetes.io/last-applied-configuration`），于是「annotation 值过大」的所有限制和问题都随之而来。一个典型例子是 [CRD 大到](https://github.com/prometheus-operator/prometheus-operator/issues/4439) annotation 的值已经装不下。

另一个缺陷只要看名字就能看出来（**client**-side apply）。所谓 **client** 侧，意味着每个客户端都得自己实现 apply 逻辑；而当时只有 `kubectl` 内部实现得比较完整，很难在控制器里复刻。这就把 `kubectl`（无论是可执行文件还是 Go 包的形式）变成了所有想复用这套 apply 逻辑的控制器的新依赖。

然而即便有人在控制器里跑起了 client-side apply，得到的方案对内部行为也毫无控制力。举个例子：当外部改动发生时，你没有办法逐个字段决定哪些要覆盖、哪些要放手。

## 发现 SSA

我一直不满意上面这套方案，后来不知怎么就撞上了 [server-side apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/)——当时它还在 beta。用 `kubectl apply --server-side` 试了一下，立刻发现 SSA 的真正威力没法靠 shell 调用 `kubectl` 来发挥。

`kubectl` 里 SSA 的实现不允许对冲突解决做足够细的控制，它只能在「什么都不 force，直接报错退出」和「全部 force，毫不留情」之间切换。

但 API 文档说得很清楚：SSA 能够做到字段级的冲突解决，办法就是选择把哪些字段放进提交的对象、把哪些字段省掉。

## 告别 kubectl

这意味着 Kluctl 必须首先摆脱 shell 调用 `kubectl`。只有先做完这件事，我才能把 SSA 强大的冲突解决能力真正实现出来。

为此，我首先通过 Kubernetes client 库实现了对目标集群的访问。这还带来一个不错的副作用：Kluctl 的运行速度大幅提升。同时它也提升了 Kluctl 的安全性与易用性——运行中的 Kluctl 命令不会再因为外部修改 kubeconfig 而被干扰。

## 实现 SSA

切换到 Kubernetes client 库之后，用上 SSA 就变得简单了。Kluctl 现在只需把每个 manifest 作为 `PATCH` 请求的一部分发给 API server，这个请求本身就表明 Kluctl 想执行一次 SSA 操作。API server 随后返回 OK（HTTP 状态码 200），或者返回 Conflict（HTTP 状态码 409）。

如果是 Conflict，响应体里包含关于冲突的机器可读细节。Kluctl 用这些细节判断哪些字段存在冲突、以及哪些 actor（field manager）占用了冲突字段。

> 💡 **译注**：为什么「字段所有权」这件事非做成服务端语义不可？因为冲突的判断依据必须是**所有人都看得见、且所有人都改不了**的那份记录。client-side apply 把「我上次提交了什么」存在对象自己的 annotation 里，那是一份可以被任何人改写的自述；而 SSA 把所有权记在服务端的 `managedFields` 里，由 API server 在合并时自行维护。只有后者才能回答「这个字段现在到底算谁的」——这正是 Kluctl 敢放手的前提：放手不等于不管，而是知道该问谁。

接下来，Kluctl 对每个字段判定：忽略这个冲突，还是强制覆盖。只要有字段需要强制覆盖，Kluctl 就会省略那些被忽略的字段、并在 API 调用上带上 `force` 标志，重试这次 apply。

如果某个冲突被忽略，Kluctl 会向用户发出警告，好让用户做出恰当反应（或者永远忽略下去……）。

下图就是一个 manifest 从提交到最终落地的完整回路：

![SSA 冲突处理回路：409 响应把「哪些字段被谁占了」交给 Kluctl，Kluctl 逐字段判定后只对允许覆盖的字段带 force 重试。](/images/posts/kubernetes/467-live-and-let-live-with-kluctl-and-ssa/01-ssa-conflict-flow.svg)

基本就是这些。要用好 SSA，需要做的就这么多。非常感谢 Kubernetes 的开发者们让它成为可能！

## 冲突解决

Kluctl 用几条简单规则判断冲突应当忽略还是强制覆盖。

它先把字段的 actor（field manager）与一份已知字符串列表比对，这些字符串来自经常被用来做手工修改的工具，例如 `kubectl` 和 `k9s`。用这些工具做的改动会被视为「临时」的，由 Kluctl 覆盖。

如果你把 Kluctl 和 `kubectl` 一起用，又不想让 `kubectl` 的改动被覆盖（比如在脚本里），可以在 `kubectl` 命令行上指定 `--field-manager=<manager-name>`，这样 Kluctl 不会套用它的特殊启发式规则。

如果 Kluctl 不认识这个 field manager，它会检查该字段是否被要求强制覆盖。强制覆盖可以通过几种方式提出：

1. 给 Kluctl 传 `--force-apply`。这会让所有字段在冲突时都被强制覆盖。
2. 在对象上加 [`kluctl.io/force-apply=true`](https://kluctl.io/docs/kluctl/deployments/annotations/all-resources/#kluctlioforce-apply) annotation。这会让该对象的所有字段在冲突时都被强制覆盖。
3. 在对象上加 [`kluctl.io/force-apply-field=my.json.path`](https://kluctl.io/docs/kluctl/deployments/annotations/all-resources/#kluctlioforce-apply-field) annotation。这只会让匹配该 JSON path 的字段在冲突时被强制覆盖。

当某个其他 actor 已知会错误地占用字段时（例如 ECK operator 就会这样占用 `nodeSets` 字段），就需要把字段标记为强制覆盖，这样可以确保 Kluctl 总是把这些字段覆盖回原值或新值。

未来 Kluctl 会提供更细的冲突解决控制。例如 CLI 将支持字段级的强制覆盖控制。

## DevOps 与控制器

那么 Kluctl 里的 SSA 是怎么带来「live and let live」的？

它让经典流水线（如 GitHub Actions 或 GitLab CI）、控制器（如 HPA 控制器或 GitOps 风格的控制器）、乃至在本地机器上跑部署的管理员，可以共存。

无论你在基础设施自动化的旅途上走到哪一步，Kluctl 都有位置。从在自己 PC 上用脚本跑部署，到流水线本身也用代码定义的完全自动化 CI/CD，Kluctl 的目标是补足适合你的那套工作流。

即使一切都完全自动化了，必要时你也可以用管理员权限介入，跑一条 `kubectl` 命令改掉某个字段，并让 Kluctl 不去覆盖它。你只需换到一个不会被 Kluctl 覆盖的 field manager（例如 `admin-override`）。

## 几点结论

Server-side apply 是个很棒的特性，对 Kubernetes 中控制器与工具的未来至关重要。参与其中的控制器只会越来越多，恰当的合作方式必不可少。

我认为与 CI/CD 相关的控制器和工具应当利用 SSA 来做正确的冲突解决。我也认为其他控制器（例如 Flux 和 ArgoCD）会从同样类型的字段级冲突解决控制中受益。

甚至可能是个好主意：大家坐到一起，为 CI/CD 相关工具的冲突解决控制制定一套标准化的 annotation。

另一方面，非 CI/CD 相关的控制器应当确保自己在修改对象时不制造无谓的冲突。按照 [server-side apply 文档](https://kubernetes.io/docs/reference/using-api/server-side-apply/#using-server-side-apply-in-a-controller) 的建议，控制器应当始终执行强制覆盖。遵循这条建议时，控制器就必须真的保证提交的对象里只包含与自己相关的字段，否则无谓冲突必然发生。

在很多情况下，控制器只应修改它所管理对象的 status 子资源。此时控制器应当只 patch status 子资源，而不碰实际的对象。照此执行，冲突就不可能发生。

如果你是这样一款控制器的开发者，又不确定自己是否遵守了上述要求，最简单的办法是取一个由你的控制器管理的对象，看看它的 `managedFields`（`kubectl get` 需要加 `--show-managed-fields -oyaml`），确认有没有字段被意外占用。

---

## 总结

- **SSA 的谈判筹码是 409 响应**：它把冲突从「一次失败的写入」变成一份结构化清单（哪个字段、被哪个 field manager 占用），工具才可能逐字段做决策，而不是整份对象一刀切。
- **client-side apply 的问题不在功能，在位置**：逻辑在客户端，就意味着每个客户端都要重造一遍，还得把 `kubectl` 拖成依赖；把「我提交过什么」写进 annotation，则直接继承了对象尺寸的上限。
- **覆盖要有依据，放手要有记录**：Kluctl 只对手工工具（`kubectl`、`k9s`）做启发式覆盖，其余一律要求显式授权（`--force-apply`、两份 annotation），并且对被忽略的冲突打 warning。
- **协作是双向的**：部署工具该学 SSA，控制器也该约束自己——只 patch `status`，或只提交属于自己的字段，并对自己做 force-apply，这样冲突才无从产生。
- **适用边界**：这套「不覆盖失去所有权的字段」的前提是集群里的其他 actor 也走 SSA。若某个 operator 用非 SSA 的写入方式改字段，字段所有权不会转移，Kluctl 的检测也就失去了依据。
