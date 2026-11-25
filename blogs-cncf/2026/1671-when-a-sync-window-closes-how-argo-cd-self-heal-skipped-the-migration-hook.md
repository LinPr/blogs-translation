# 当同步窗口关闭时：Argo CD 的自愈是如何跳过迁移 hook 的

> 原文标题：When a sync window closes: How Argo CD self-heal skipped the migration hook
> 原文链接：https://www.cncf.io/blog/2026/11/20/when-a-sync-window-closes-how-argo-cd-self-heal-skipped-the-migration-hook
> 发布日期：2026-11-20
> 原文作者：Afzal Ansari（CNCF Ambassador）

---

## 核心要点

- 现象：在 **deny** 同步窗口期间推了发布，窗口打开后 5 个区域的 Application 滚同一个 commit，**3 个跑了数据库迁移，2 个没跑**，新代码在 **36–44 分钟**里一直在跟一个它不认识的 schema 对话——而这两个 Application 在 UI 上都是 `Synced` + `Healthy`，last operation 写着「successfully synced (all tasks run)」。
- 根因不是运气：一次带 self-heal 的**局部同步（partial sync）**不会运行任何 hook。日志线索是这两个操作列出了 13 个具体资源，且 `self-heal attempt count` 为 1 —— 说明 Argo CD 执行的是「修漂移」，不是「部署发布」。
- 竞态点：窗口关闭时没有任何事件广播，**两种 refresh 谁先到谁决定结果**。level-2（定时器，约 2–3 分钟一次）拿 `targetRevision` 比对，会走完整同步 + hook；level-1（被管理对象变更触发）拿**已记录的 revision 与自身比对**，判定「无变化」，于是 self-heal 只同步那几个漂移资源，跳过 hook 且不写历史。
- 一句话概括这个 bug：在 level-1 路径上，「最后一次**比对过**的 revision」被误当成了「最后一次**同步过**的 revision」。
- 在 lab 里 **6 次复现 5 次**；缩短窗口、把 `Sync` hook 换成 `PreSync`、打开 `RunHooksOnPartialSync` 都不改变结果（partial sync 跳过全部 hook 类型，该选项对自动同步被忽略）。
- 推荐修法：**把迁移从 hook 变成期望状态的一部分** —— 去掉 hook 注解，给 Job 加 `argocd.argoproj.io/sync-wave: "-1"`，并让 Job 名字每次发布都变；这样无论是局部还是完整同步，都会把它当成「缺失资源」而创建，Argo CD 还会等这个 wave 健康后才继续。

## 导读

一个客户问了个听起来很简单的问题：Argo CD 说同步成功了，为什么迁移没跑？作者从「大概是他们的环境特殊」开始，最后用两天时间加一个小 lab 证明了这是个任何人在对的时间点都会踩中的竞态：同步窗口关闭那一刻，两种 refresh 在抢跑，先到的那种决定了这次「同步」到底是全新部署还是仅仅修个漂移。文章最有价值的部分不是这个 bug，而是由此得出的结构性结论：hook 只在特定类型的操作里运行，所以只要发布还可能从别的路径到达集群，把迁移写成 hook 就只是在赌时机。读完你能拿到一条可复现的失败路径、四个「看起来能修其实不能」的选项，以及一个把迁移纳入期望状态的修法。

---

## 那个让人不舒服的问题

几天前，一位客户问了我一个听起来很简单的问题：「Argo CD 说同步成功了，可我们的迁移为什么没跑？」他们在 **deny** 同步窗口生效期间推了一次发布。窗口打开后，五个区域的 Application 滚了同一个 commit。其中三个跑了数据库迁移，两个没跑，于是新代码在接下来的 36 到 44 分钟里，一直在跟一个它看不懂的 schema 对话。

我的第一反应是怀疑他们环境里某个特定的东西。我错了。我花了两天、一个用完就扔的 lab，再加上仔细读 Argo CD 的源码，才看清这不是运气不好。这是一个竞态，只要时机凑巧，任何人都可能输。

## 已同步、健康，但是错的

最让我不安的是，一切看起来都太正常了。出问题的那两个 Application 在新 commit 上是 `Synced` 且 `Healthy`，它们最后一次 operation 写着「successfully synced (all tasks run)」。如果你只看 UI，你会给这次发布签字。

环境本身也很普通：一个服务、五个区域、每个区域一个 Application，自动同步打开 prune 与 self-heal。生产位于营业时间之外的 deny 窗口之后，迁移以一个 Sync hook 的 Job 形式运行——这也正是我们很多人被教着去做的方式。

唯一的线索埋在 controller 日志里。那两个失败的 operation 列出了十三个具体资源，`self-heal attempt count` 为 1。换句话说，Argo CD 并没有部署一次发布，它只是修了漂移，而修漂移从不运行 hook。

## 一个可以故意弄坏的 lab

在能让失败按需发生之前，我不会相信任何解释，所以我搭了一个尽可能小的环境。

应用也是尽可能朴素：一个 Application，开着自动同步、prune 与 self-heal；一个 ConfigMap 和一个 Deployment 携带 release 字符串，这样每次发布都会让应用 `OutOfSync`；还有一个以 Sync hook 运行的迁移，带上它的 release 标签，方便我一眼看出上一次跑的是哪个：

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migration
  labels:
    release: "v11"
  annotations:
    argocd.argoproj.io/hook: Sync
    argocd.argoproj.io/hook-delete-policy: BeforeHookCreation
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: busybox:1.36
          command: ["sh", "-c", "echo migrating schema to v11; sleep 3"]
```

最后一块是项目上的 deny 窗口，四分钟长，从当前这一分钟开始，这样我能精确到秒地知道它什么时候关闭。

我的第一次尝试什么都没复现出来，而这反而成了那天最有价值的一轮。应用的周期性 refresh 和我的触发落在同一秒，它赢了这场竞态，做了一次完全正确的全量同步。于是我改了脚本：在窗口**生效期间**推 v11，并在关闭前 15 秒刷新一次应用，把它下一次周期性 refresh 推到几分钟之后。

应用在一秒内同步了 v11，UI 看起来一尘不染。

然后我打开了迁移 Job。它上面还写着 `release: v10`。

六次里我复现了五次。这个故障并不罕见，它只需要错误的那类事件先到达。

## 先到的那个 refresh 说了算

打开 debug 日志后，故事就摆在那里。Argo CD 刷新一个 Application 有两种完全不同的原因。level-2 refresh 来自 reconcile 定时器，大约每两到三分钟一次，把应用与 Git 做比对。level-1 refresh 来自被管理对象的变化，并且复用 controller 已经知道的东西。窗口关闭时没有任何广播；两种 refresh 中的任意一种，下一次跑起来时只会发现「现在允许同步了」，而**先到的那一种决定了接下来发生什么**。

在窗口期间，定时器驱动的 refresh 一直在比对新 commit，并把它记录进 `status.sync.revision`，而最后一次真正的同步仍停在旧 commit 上。此时一个 level-1 refresh 会把这条已记录的 revision 当作要比对的目标，在 *evaluateRevisionChanges* 里拿它跟自己比，得出「没有变化」的结论。既然没有变化，*alreadyAttemptedSync* 就只比对 Application 的 source，而 source 也没变，于是 controller 认定这个 revision 已经同步过了。self-heal 开着，这个判断就意味着「修漂移」：一次只同步那些 out-of-sync 资源的同步，也就是局部同步，而局部同步会跳过 hook，并且不写历史。

定时器驱动的 refresh 则是拿 *targetRevision* 去比，它发现最后同步的 revision 更旧，于是跑一次带 hook 的正常全量同步。这个 bug 一句话就能说完：**在 level-1 这条路径上，最后「比对过」的 revision 被误当成了最后「同步过」的 revision。**

下图是这两条路径的分岔：同一次窗口关闭，两条 refresh 走到完全不同的同步语义，最终决定了 hook 跑不跑。

{{< figure src="/images/posts/cncf/1671-when-a-sync-window-closes-how-argo-cd-self-heal-skipped-the-migration-hook/01-refresh-race.svg"
    caption="同步窗口关闭时的 refresh 竞态：level-2（定时器）比对 targetRevision 走全量同步并运行 hook；level-1（对象事件）拿已记录 revision 自比，判定无变化后走 self-heal 局部同步，hook 被跳过。" >}}

## hook 不是保证

人们很容易想在 hook 模型内部找一个快速修法：把迁移从 `Sync` hook 改成 `PreSync` hook；打开更新的 *RunHooksOnPartialSync* 选项；把窗口缩短。就我在代码里读到的内容而言，这些都不改变结果。局部同步会跳过所有 hook 类型，新选项对自动同步是被忽略的，而 self-heal 按定义就是自动的。这个竞态在每次窗口关闭时都会发生，无论窗口多长。这三条我没有实测，但代码留给怀疑的空间很小。

真正的教训比这个 bug 更大：**hook 只在特定类型的操作运行时运行。** 如果这次发布可以通过任何其他类型的操作到达集群，那 hook 就只是一个期望，不是保证。

> 💡 **译注**：为什么局部同步干脆不跑 hook？因为 Argo CD 的 hook 是挂在「一次 sync operation 的阶段」上的（`PreSync`/`Sync`/`PostSync`/`SyncFail`），它假设你会把整个应用视为一个整体来演进。self-heal 的语义完全不同：它只关心「哪些资源与 Git 不一致」，把差异 apply 回去，修完就结束，没有阶段概念，也不产生历史记录。所以问题不在 hook 失败，而在于这类操作**根本不在 hook 的语义范围内**——这也解释了为什么把 hook 换成 `PreSync`、把窗口缩短都没用：不是时机没调好，是执行的根本另一条代码路径。

## 让迁移成为期望状态的一部分

我现在推荐的修法是：不要再把迁移当作同步的副作用，而是把它变成被同步内容的一部分。去掉 hook 注解，给 Job 一个排在应用之前的 sync wave，并给它一个每次发布都会变的名字。

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: db-migration-v11            # change per release
  annotations:
    argocd.argoproj.io/sync-wave: "-1"
```

现在迁移就是一个普通的管理资源。一次新发布带来一个尚不存在的 Job，于是任何同步——无论局部还是完整——都会把它视为缺失并 apply 它，而 Argo CD 会等这个 wave 健康之后才去动下一个。在我的 lab 里，wave 版本走了完全一样的那条坏掉的 self-heal 路径，迁移仍然完成了，而且比新的 ConfigMap 和 Deployment 被 apply 早一秒。上一个发布留下的 Job 顺路被 prune 掉了。

下图是这个修法的执行顺序：迁移不再是 hook，而是参与 wave 排序的普通资源。

{{< figure src="/images/posts/cncf/1671-when-a-sync-window-closes-how-argo-cd-self-heal-skipped-the-migration-hook/02-sync-wave.svg"
    caption="把迁移变成期望状态：Job 以 sync-wave -1 排在应用资源之前，任何同步路径都会创建它，Argo CD 等该 wave 健康后才进入下一波。" >}}

有几个细节值得做对。每个发布用唯一的名字，比如在 Helm 模板里用镜像 tag，因为 Job 的 pod template 是不可变的。保持 prune 开启，让旧 Job 被清理掉。不要设置 *ttlSecondsAfterFinished*，否则 Kubernetes 会删掉这个 Job，self-heal 会看到一个缺失资源，你的迁移就会再跑一次。迁移本身无论如何要保持幂等。另外，在依赖这个做法之前，先在 staging 里跑一次故意失败的迁移——那是唯一一个我没测的场景。

## 或者让定时器来决定

如果这周没法改所有 chart，还有一个更笨的办法：把跑迁移的那些应用上的 self-heal 关掉。

```yaml
syncPolicy:
  automated:
    prune: true
    selfHeal: false
```

我让两个应用走同一个窗口做对比。两者都做出了同样错误的「没有变化」判断。开着 self-heal 的那个部署了 *v11* 但没带迁移；关掉 self-heal 的那个打了日志「Skipping auto-sync: most recent sync already to […]」，然后就这么等着。大约两分钟后，它的定时器 refresh 与真正的 last sync 做了比对，跑了一次带 hook 的全量同步，v11 的迁移完成了。

没有人工同步，也没有「代码与 schema 不匹配」的窗口，因为应用在等待期间整体停留在了旧版本上。代价是漂移纠正：现在任何人手工改一个资源，它都会一直保持 *OutOfSync*，直到下一次有 commit。

## 相信同步，而不是相信时机

同步窗口、self-heal、hook，单独看每一个都合理。合在一起，它们留下了一个缺口，这个缺口在每次窗口关闭时打开，而你是否掉进去，取决于哪个事件先到达 controller。我不认为一次正确的发布应该以赢下一场竞速为前提。

所以我不再让 hook 成为运行迁移的唯一方式。如果 schema 变更是期望状态的一部分，那么每一条同步这次发布的路径，也就都会同步这个迁移。我们不需要相信时机，我们需要相信我们放进 Git 的东西。

## 参考资料

- [Argo CD 文档：Sync Windows](https://argo-cd.readthedocs.io/en/stable/user-guide/sync_windows/)
- [Argo CD 文档：Resource Hooks](https://argo-cd.readthedocs.io/en/stable/user-guide/resource_hooks/)
- [Argo CD 文档：Sync Phases and Waves](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/)

---

## 总结

- **`Synced` + `Healthy` 不等于「发布执行过」。** 它只说明当前状态与 Git 一致；如果那次操作是 self-heal 的局部同步，hook 没跑、历史没写，UI 上看不出任何异常。审发布时要看 `self-heal attempt count` 和 operation 详情里的资源数量（本例是 13 个具体资源），而不只看同步状态。
- **触发点是窗口关闭那一刻的 refresh 竞速，不是窗口长度。** level-2（定时器，2–3 分钟一次）与 level-1（对象事件）谁先到谁定结果；level-1 会把「最后比对过的 revision」当成「最后同步过的 revision」，于是判定无需同步。
- **四个看似可行的修法都不成立：** 换 `PreSync`、开 `RunHooksOnPartialSync`、缩短窗口、依赖 hook 的 `hook-delete-policy`。局部同步跳过所有 hook 类型；该选项对自动同步被忽略。
- **结构性修法：** 迁移做成带 `sync-wave: "-1"` 的普通资源 + 每次发布唯一命名。因为「缺失资源」对任何同步路径都可见，它不依赖操作类型，也不依赖时机。
- **必须一起遵守的约束：** Job 名每次变（pod template 不可变）、保持 prune、不要设 `ttlSecondsAfterFinished`（否则 self-heal 会反复重跑迁移）、迁移保持幂等。关掉 self-heal 是可行的兜底，代价是失去漂移纠正。
- **适用边界：** 这是 Argo CD `automated` 同步 + self-heal + sync window 三者叠加时的语义缝隙，手动同步或未启用 self-heal 的 Application 不受影响；结论来自作者读源码与 lab 复现（6 次中 5 次），生产迁移上线前仍建议在 staging 验证一次「迁移故意失败」的路径。
