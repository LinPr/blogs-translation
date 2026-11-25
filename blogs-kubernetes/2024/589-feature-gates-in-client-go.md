# 为 client-go 引入特性门控：更强的灵活性与控制力

> 原文标题：Introducing Feature Gates to Client-Go: Enhancing Flexibility and Control
> 原文链接：https://kubernetes.io/blog/2024/08/12/feature-gates-in-client-go/
> 发布日期：2024-08-12
> 原文作者：Ben Luddy (Red Hat), Lukasz Szaszkiewicz (Red Hat)

---

## 核心要点

- client-go 从 **v1.30** 起自带特性门控机制，让使用者不必重新编译二进制，就能按进程粒度开关 client-go 的新特性。
- 默认的覆盖方式是环境变量：`KUBE_FEATURE_<名称>=true|false`，其中 `KUBE_FEATURE_` 为固定前缀，变量名区分大小写。
- 默认 provider 可以被替换：实现 `Gates` 接口并在包初始化时调用 `ReplaceFeatureGates`，即可改为从命令行参数、远端配置服务或别的来源读取开关。
- Kubernetes 各组件正是这样做的——它们用一个 shim 把 client-go 的门控接到既有的 `--feature-gates` 参数、特性启用指标与启动日志上。
- 需要完整门控清单的集成方，可实现 `Registry` 接口并调用 `AddFeaturesToExistingFeatureGates`。
- 核心动机是缩小爆炸半径：过去某个特性的默认值一旦变更会立刻影响**所有** Kubernetes 组件，而现在可以先只对单个组件开启。

## 导读

client-go 从 v1.30 起有了自己的特性门控。它要解决的问题很具体：门控出现之前，client-go 里每个新特性的开启方式都各不相同——有的跟着版本自动生效，有的要在每个调用方里单独配置，个别用环境变量在运行时切换；想「先只在一个组件里试」根本做不到，只能一刀切地改默认值。默认方案是用 `KUBE_FEATURE_*` 环境变量按进程开关，需要更多控制时可以整体替换 provider。读完能弄清两件事：client-go 的门控如何工作，以及为什么 Kubernetes 各组件的 `--feature-gates` 现在也能管到客户端行为。

---

Kubernetes 组件使用一种叫做*特性门控*（feature gate）的开关来管理引入新特性的风险。特性门控机制正是让一个特性按 Alpha、Beta、GA 三个阶段渐进晋升的关键。

kube-controller-manager、kube-scheduler 这类 Kubernetes 组件，都使用 client-go 库来与 API 交互。同一个库也被整个 Kubernetes 生态用来构建控制器、工具、webhook 等等。现在 client-go 包含了自己的特性门控机制，让开发者和集群管理员对自己如何采纳客户端特性拥有更多控制权。

想进一步了解 Kubernetes 中的特性门控，请访问[特性门控](/docs/reference/command-line-tools-reference/feature-gates/)。

## 动机

在 client-go 还没有特性门控的时候，每个新特性都以自己的方式把「可用」与「启用」分开——如果它确实做了区分的话。有些特性通过升级到更新版本的 client-go 就生效了；有些则需要在每个使用它的程序里主动配置；还有少数可以通过环境变量在运行时配置。使用 kube-apiserver 暴露的、受门控保护的功能时，客户端有时还得准备一套回退机制，以便与那些因为版本过旧或配置原因不支持该功能的服务器保持兼容。而一旦这些回退机制被发现有问题，缓解办法只能是升级到修复后的 client-go 版本，或者回滚。

这些做法都无法很好地支持「在*部分*而非全部使用 client-go 的程序中默认启用某个特性」。新的特性无法先只对一个组件开启——默认值一改，立刻对所有 Kubernetes 组件生效，这显著放大了爆炸半径。

## client-go 中的特性门控

为了解决这些挑战，client-go 的重要特性将通过新的特性门控机制分阶段引入。它让开发者和用户能够以任何熟悉 Kubernetes 组件特性门控的人都不陌生的方式来启用或禁用特性。

开箱即用——只要你用的是较新版本的 client-go——就能获得几项好处。

对于使用基于 client-go 构建的软件的人：

- 早期采用者可以按进程粒度启用某个默认关闭的 client-go 特性。
- 行为有问题的特性可以在不重新构建二进制的情况下被禁用。
- 所有已知 client-go 特性门控的状态都会被记录到日志中，方便用户检查。

对于开发基于 client-go 的软件的人：

- 默认情况下，client-go 的特性门控覆盖值从环境变量读取。如果某个 client-go 特性被发现有 bug，用户无需等待新版本就能禁用它。
- 开发者可以在程序中替换掉默认的、基于环境变量的覆盖机制，以修改默认值、从其他来源读取覆盖值，或彻底禁用运行时覆盖。Kubernetes 各组件正是利用这种可定制性，把 client-go 的特性门控与既有的 `--feature-gates` 命令行参数、特性启用指标以及日志集成起来。

下图示意默认的覆盖链路：

{{< figure src="/images/posts/kubernetes/589-feature-gates-in-client-go/01-gate-override-flow.svg"
    caption="client-go 特性门控的默认链路：环境变量在启动时被默认 provider 读入，程序内部通过 features.Enabled() 查询，从而在不同进程里表现出不同的行为。" >}}

## 覆盖 client-go 特性门控

**注意**：这里描述的是在运行时覆盖 client-go 特性门控的默认方式。它可以被特定程序的开发者禁用或定制。在 Kubernetes 组件中，client-go 的特性门控覆盖由 `--feature-gates` 参数控制。

client-go 的特性可以通过设置带 `KUBE_FEATURE` 前缀的环境变量来启用或禁用。例如，要启用一个名为 `MyFeature` 的特性，可以这样设置环境变量：

```
 KUBE_FEATURE_MyFeature=true
```

要禁用该特性，把环境变量设为 `false`：

```
 KUBE_FEATURE_MyFeature=false
```

**注意**：在某些操作系统上环境变量区分大小写。因此 `KUBE_FEATURE_MyFeature` 和 `KUBE_FEATURE_MYFEATURE` 会被视为两个不同的变量。

> 💡 **译注**：为什么默认方案选环境变量而不是配置文件或命令行参数？因为 client-go 是**库**而不是程序——库没有权力定义命令行参数（那是调用方的命名空间），也不该假设调用方有配置文件。环境变量是唯一「调用方无需改一行代码就能获得」的注入通道，这也正是它作为默认值、却又能被整体替换的原因。反过来说，如果你在写一个二进制，最好在启动时把它转成显式的 `--feature-gates`，否则用户很难从 `--help` 里发现有哪些开关。

## 定制 client-go 特性门控

对 Kubernetes 生态中的许多程序来说，默认的、基于环境变量的特性门控覆盖机制已经够用，且不需要任何特殊集成。需要不同行为的程序，可以把它替换成自己的特性门控 provider。这让程序能够做一些诸如：强制禁用一个已知表现不佳的特性、直接从远端配置服务读取特性门控，或通过命令行选项接受特性门控覆盖值。

Kubernetes 各组件把 client-go 的默认特性门控 provider 替换成了一个指向既有 Kubernetes 特性门控 provider 的 shim。从任何实际角度看，client-go 的特性门控都被与其他 Kubernetes 特性门控同等对待：它们被接到 `--feature-gates` 命令行参数、纳入特性启用指标，并在启动时写入日志。

要替换默认的特性门控 provider，实现 `Gates` 接口并在包初始化时调用 `ReplaceFeatureGates`，如下面这个简单示例所示：

```
import (
 "k8s.io/client-go/features"
)

type AlwaysEnabledGates struct{}

func (AlwaysEnabledGates) Enabled(features.Feature) bool {
 return true
}

func init() {
 features.ReplaceFeatureGates(AlwaysEnabledGates{})
}
```

需要完整 client-go 特性清单的实现，可以通过实现 `Registry` 接口并调用 `AddFeaturesToExistingFeatureGates` 来获得。完整示例请参考 [Kubernetes 中的用法](https://github.com/kubernetes/kubernetes/blob/64ba17c605a41700f7f4c4e27dca3684b593b2b9/pkg/features/kube_features.go#L990-L997)。

## 小结

随着 client-go v1.30 引入特性门控，上线一个新的 client-go 特性变得更安全、更容易。用户和开发者可以自己控制采纳 client-go 特性的节奏。而对横跨 Kubernetes API 两侧边界的特性来说，贡献者们有了统一的晋升机制，工作流程也因此更顺畅。

特别感谢 [@sttts](https://github.com/sttts) 和 [@deads2k](https://github.com/deads2k) 在塑造这一特性过程中的帮助。

---

## 总结

- **门控对象是「库里的行为」，不是 API 版本**：client-go 的门控开关的是客户端内部实现（比如某种重试策略、序列化路径），服务端能力是否可用仍由服务端的特性门控决定，两者需要分别确认。
- **默认方案刻意做得「零集成」**：`KUBE_FEATURE_*` 环境变量让任何二进制都能立刻获得开关能力；如果你在写生产工具，建议在 `init()` 之外把它映射到自己的命令行参数，让开关可发现、可审计。
- **替换 provider 是一把双刃剑**：`ReplaceFeatureGates` 允许你强制禁用某个特性，但也意味着你将失去「用户能自己关掉它」这条逃生通道；替换时最好保留一个从环境变量或参数读取的路径。
- **Kubernetes 组件走的是 shim 路线**：client-go 门控被并入 `--feature-gates`、特性指标与启动日志，所以对集群管理员来说，管客户端特性与管理服务端特性是同一套操作习惯。
- **排障时先看启动日志**：所有已知 client-go 特性门控的状态都会被记录下来，怀疑「行为不一致」时，先比对两个进程的这份日志，比猜测代码路径快得多。
- 一句话概括：client-go 终于有了和服务端同构的特性门控，让「先在一个组件里试」从不可能变成了默认能力。
