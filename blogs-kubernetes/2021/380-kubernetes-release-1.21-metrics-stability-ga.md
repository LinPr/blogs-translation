# Kubernetes 1.21：Metrics 稳定性框架正式 GA

> 原文标题：Kubernetes 1.21: Metrics Stability hits GA
> 原文链接：https://kubernetes.io/blog/2021/04/23/kubernetes-release-1.21-metrics-stability-ga/
> 发布日期：2021-04-23
> 原文作者：Han Kang（Google）、Elana Hashman（Red Hat）

---

## 核心要点

- Kubernetes 1.21 让 metrics 稳定性框架毕业至 GA，并随之交付了第一批官方支持、带兼容性承诺的 stable metrics。
- stable metric 承诺三件事不会被改动：名称不删不改、类型不变、label 集合不增不减；label 的**取值**增删仍然允许。
- 默认所有 metric 都是 alpha 级别，没有任何稳定性保证；必须在实例化时显式设置 `StabilityLevel: kubemetrics.STABLE` 才会进入 stable。
- 弃用流程按版本推进：stable（自动注册）→ deprecated（描述前缀加上 `(Deprecated from x.y)`，注册时打 warning 日志）→ hidden（`deprecatedVersion == 当前版本 - 4` 时不再自动注册）。
- hidden metric 可以被显式重新打开一个版本，为集群运维方留出迁移窗口。
- 想在已有 stable metric 上增删 label，唯一合规做法是新建一个 metric 并把旧的标记为弃用。

## 导读

监控系统对控制面 metric 的稳定性有着不成文的依赖：仪表盘、告警、SLO 计算都写死了指标名与 label，一旦某个 patch 版本悄悄改了名字，值班的人才会发现图断了。这篇文章交代 Kubernetes 1.21 里 metrics 稳定性框架的 GA，说明 stable、deprecated、hidden 三个状态各自的承诺与转换条件，也给出组件 owner 把 metric 标记为 stable 的具体写法。读完你能判断自己依赖的指标处在哪个稳定性级别，以及在必须改动时正确的做法是什么。

---

Kubernetes 1.21 标志着 metrics 稳定性框架毕业，随之而来的是第一批官方支持的 stable metrics。stable metrics 不仅带来可支持性保证，metrics 稳定性框架还提供了「逃生舱」——当你遇到有问题的 metric 时可以用它们来应对。

stable metric 列表见[这里](https://github.com/kubernetes/kubernetes/blob/master/test/instrumentation/testdata/stable-metrics-list.yaml)

### 什么是 stable metrics，为什么需要它？

从消费方的角度看，stable metric 是指能够跨多个 Kubernetes 版本被可靠消费、不存在摄取失败风险的指标。

metrics 稳定性一直是社区关心的问题。集群监控基础设施常常假设某些控制面 metric 是稳定的，因此我们引入了一套把 metric 当作正式 API 来做版本管理的机制，围绕一套正式的 metrics 弃用流程给出稳定性保证。

### metrics 有哪些稳定性级别？

目前 metric 可以有两个稳定性级别之一：alpha 或 stable。

*Alpha metrics* 没有任何稳定性保证，因此随时可能被修改或删除。目前，所有 Kubernetes metric 都隐式属于这一类别。

*Stable metrics* 则可以保证不变，唯一的例外是该 metric 可能被标记为在未来的 Kubernetes 版本中弃用。所谓「不变」，指的是三件事：

1. metric 本身不会被删除或重命名
2. metric 的类型不会被修改
3. 该 metric 上不能增加或删除 label

从摄取角度看，为**已经存在**的 label 增加或删除可能取值是向后兼容的，但增删 label 本身不是。因此，为已有 label 增删取值是允许的。stable metric 也可以被标记为在未来的 Kubernetes 版本中弃用，因为这一点记录在元数据字段里，并不会真正改变 metric 本身。

不允许对 stable metric 增删 label。若要在已有的 stable metric 上增删 label，只能引入一个新的 metric 并把那个 stable 的标记为弃用；否则就违反了兼容性约定。

#### metrics 是如何被弃用的？

弃用策略只影响 stable metric（不影响 alpha metric）的稳定性保证，但弃用信息可以选择性地标注在 alpha metric 上，帮助组件 owner 告知用户未来的意图、协助制定迁移计划。

一个进入弃用流程的 stable metric 意味着它最终会被删除。metrics 的弃用生命周期大致如下（每个阶段代表一个 Kubernetes 版本）：

*Deprecated metrics* 拥有与其 stable 对应物相同的稳定性保证。如果一个 stable metric 被弃用，那么这个「已弃用的 stable metric」同样保证不变。弃用一个 stable metric 时，需要指定未来从哪个 Kubernetes 版本起该 metric 被视为已弃用。

已弃用的 metric 会在描述文本前加上弃用提示字符串 `(Deprecated from x.y)`，并在注册 metric 时输出一条 warning 日志——这与 Kubernetes 官方的弃用策略精神一致。

与 stable metric 一样，deprecated metric 仍会被自动注册到 metrics endpoint。到了后续某个版本（即该 metric 的 `deprecatedVersion` 等于*当前 Kubernetes 版本 - 4*时），deprecated metric 会变成一个 *hidden* metric。*Hidden metrics* 不会被自动注册，因此默认对最终用户隐藏。这些 hidden metric 在进入隐藏状态之后，可以被显式地重新启用一个版本，从而为集群运维方提供一条迁移路径。

> 💡 **译注**：为什么是「- 4」这个数字？因为隐藏（而不是直接删除）才是真正的破坏点。留出四个版本的余量、再给一个版本的显式恢复窗口，等于让运维方有大约半年时间从仪表盘和告警里把这些指标摘掉；直接删除则会让 `kubectl top`、HPA、各类 exporter 在同一次升级中静默失效。

#### 作为 Kubernetes 组件的 owner，我该如何添加 stable metrics？

在实例化 metric 时，可以通过设置元数据字段 `StabilityLevel` 为 `"Stable"` 来指定稳定性。如果没有显式设置 `StabilityLevel`，metric 默认为 `"Alpha"` 稳定性。注意，那些字段在运行时才确定的 metric 不能被标记为 Stable。Stable metric 会在 pre-commit 阶段的静态分析中被检测出来，并且必须经过 sig-instrumentation 审核。

```
var metricDefinition = kubemetrics.CounterOpts{
    Name: "some_metric",
    Help: "some description",
    StabilityLevel: kubemetrics.STABLE,
}
```

更多关于设置 metric 稳定性与弃用的示例，见 [Metrics Stability KEP](http://bit.ly/metrics-stability)。

### 如何参与？

这个项目与 Kubernetes 的所有部分一样，是来自不同背景的众多贡献者共同努力的成果。
我们要向 Kubernetes 社区中所有帮助审阅该项目设计与实现的贡献者致以诚挚感谢，包括但不限于以下各位：

- Han Kang (logicalhan)
- Frederic Branczyk (brancz)
- Marek Siarkowicz (serathius)
- Elana Hashman (ehashman)
- Solly Ross (DirectXMan12)
- Stefan Schimanski (sttts)
- David Ashpole (dashpole)
- Yuchen Zhou (yoyinzyc)
- Yu Yi (erain)

如果你有兴趣参与 instrumentation 或 Kubernetes metrics 系统任何部分的设计与开发，欢迎加入 [Kubernetes Instrumentation Special Interest Group（SIG）](https://github.com/kubernetes/community/tree/master/sig-instrumentation)。我们正在快速成长，始终欢迎新的贡献者。

---

## 总结

- **这是一份面向指标消费方的合同，不是面向指标生产方的规范。** 承诺的三件事（名称、类型、label 集合）全部是从「仪表盘会不会断」的角度定义的，不涉及指标的语义是否正确。
- **默认不保证，必须显式声明。** 不加 `StabilityLevel` 的 metric 一律是 alpha，随时可改；反过来，标了 STABLE 就等于把自己锁进静态检查与 sig-instrumentation 审核流程里。
- **label 的取值可以变，label 本身不行。** 这是最容易误读的一条：给已有的 `verb` label 增加一个新取值是兼容的，把 `verb` 拆成 `verb` + `subresource` 就不是——后者只能新建 metric。
- **「弃用」不改变可用性，只改变可见性。** deprecated 阶段 metric 照常注册、照常被抓取，唯一的信号是描述前缀与注册时的 warning 日志；真正需要动作的是 hidden 阶段。
- **hidden 是可恢复的，但要抓紧。** 显式重新启用只有当前这一个版本的窗口期，错过就只能等下一个大版本或改用替代指标。
- **落地建议：** 在自己的组件里 grep 一下 `StabilityLevel`，确认哪些是指标消费方正在依赖的关键指标；对未标记的指标，不要在 SLO 与告警里硬编码。
