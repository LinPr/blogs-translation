# Vendoring，或者说 go mod vendor：它到底是什么？

> 原文标题：Vendoring, or go mod vendor: What Is It?
> 原文链接：https://victoriametrics.com/blog/vendoring-go-mod-vendor/
> 发布日期：2024-07-16

---


## 核心要点

- 如果你不提供任何标志，那么当存在 vendor 目录且 Go 版本为 1.14 或更高时，默认就是 vendor，正如前面讨论的那样
- 如果你的主 module 根目录下存在 vendor 目录，且 go.mod 中的 Go 版本为 1.14 或更高，你无需做任何特殊操作来启用 vendoring
- 你可以在 X(@func25) 上给我发私信
- mod=mod：切回默认行为，完全忽略 vendor 目录
- 它会在你项目的主目录下创建一个名为 ./vendor 的特殊目录（默认如此）

## 导读

如果你不提供任何标志，那么当存在 vendor 目录且 Go 版本为 1.14 或更高时，默认就是 vendor，正如前面讨论的那样；如果你的主 module 根目录下存在 vendor 目录，且 go.mod 中的 Go 版本为 1.14 或更高，你无需做任何特殊操作来启用 vendoring；你可以在 X(@func25) 上给我发私信。全文分 11 个小节展开。

---

## Vendoring 流程

在 Go 里处理 module 时，编译器通常会从在线源或代码仓库拉取所需的 module，并把它们存放在本地缓存中。你大概能在 `$GOPATH/pkg/mod` 找到这个缓存。

但如果你想确认，可以运行 `go env GOMODCACHE` 看准确位置。

```
$ go env GOMODCACHE
/Users/phuong/go/pkg/mod
```

这个缓存只是你宿主机上的一块地方，Go 在这里保存所有已下载 module 的副本。因此，当你用 `go build` 构建项目、或用 `go test` 测试项目时，Go 会使用这些缓存副本来查找并加载所需的 package。

而 vendoring 是另一种策略：它把你项目所有依赖的副本直接保存在项目目录之中，而不是依赖外部缓存。

以下是一些使用 vendoring 的知名 Go 项目：

- [Kubernetes](https://github.com/kubernetes/kubernetes)：你可能知道它是容器编排的标准。
- [VictoriaMetrics](https://github.com/VictoriaMetrics/VictoriaMetrics)：一个极快、可扩展的监控方案与 time series database。
- [Moby](https://github.com/moby/moby)：由 Docker 打造，真正推动了软件容器化。
- [Slim](https://github.com/slimtoolkit/slim)（前身是 DockerSlim）：一个方便的工具，用于检查、瘦身与调试容器。
- [Delve](https://github.com/go-delve/delve)：Go 编程语言的调试器。

## 如何做 Vendoring？

这里的主角是 `go mod vendor` 命令。它会在你项目的主目录下创建一个名为 `./vendor` 的特殊目录（默认如此）。

需要知道的是：你的 `./vendor` 目录不包含任何测试文件（`*_test.go`）、依赖项测试文件所使用的 package，也不包含其他依赖项的 vendor 目录。

基本上，它只关注你项目自身代码及其直接测试所严格需要的东西。

```
/my-project
|-- go.mod
|-- go.sum
|-- main.go
|-- vendor/ 
    |-- modules.txt
    |-- github.com/ 
    |   |-- project1/
    |   |   |-- module1/
    |   |   |   |-- file1.go
    |   |   |   |-- file2.go
    |   |   |-- module2/
    |   |       |-- file3.go
    |   |       |-- file4.go
    |-- golang.org/
        |-- x/
            |-- module3/
                |-- file5.go
                |-- file6.go
```

如果你留意，它还会生成一个名为 `vendor/modules.txt` 的文件。

该文件列出了所有被复制进 vendor 目录的 package，并指明了这些 module 的版本。

这份清单记录了每个 package 使用的是哪个版本，这对于保持一致、确保项目每次都以相同方式构建很重要：

```
# cloud.google.com/go v0.112.1
## explicit; go 1.19
cloud.google.com/go/internal/detect
cloud.google.com/go/internal/optional
cloud.google.com/go/internal/pubsub
# cloud.google.com/go/compute v1.25.1
## explicit; go 1.19
cloud.google.com/go/compute/internal
# cloud.google.com/go/compute/metadata v0.2.3
## explicit; go 1.19
cloud.google.com/go/compute/metadata
```

启用 vendoring 后，`vendor/modules.txt` 就成了「正在使用哪些 module 版本」的信息来源。像 `go list -m` 或 `go version -m` 这类汇报 module 版本的命令，会依赖该文件来提供准确数据。

*「那 go.mod 呢？这不就有两个事实来源了？」*

正是如此，而且它们必须保持同步。

启用 vendoring 时，`go list -m` 仍会输出 go.mod 中列出的 module 信息。它会借助 `vendor/modules.txt` 来确认 vendor 目录中的版本与 go.mod 中声明的一致。

所以，如果版本之间存在不一致，Go 命令会告诉你：

```
go: inconsistent vendoring in /my-project:
        github.com/Azure/azure-sdk-for-go/sdk/internal@v1.9.1: is explicitly required in go.mod, but not marked as explicit in vendor/modules.txt
        github.com/Azure/azure-sdk-for-go/sdk/internal@v1.9.0: is marked as explicit in vendor/modules.txt, but not explicitly required in go.mod

        To ignore the vendor directory, use -mod=readonly or -mod=mod.
        To sync the vendor directory, run:
                go mod vendor
```

或者某个 module 出现在 go.mod 中、却不在 `vendor/modules.txt` 中：

```
go: inconsistent vendoring in /my-project:
        github.com/user/project@v1.9.1: is explicitly required in go.mod, but not marked as explicit in vendor/modules.txt

        To ignore the vendor directory, use -mod=readonly or -mod=mod.
        To sync the vendor directory, run:
                go mod vendor
```

这两种情况下，你都可以运行 `go mod vendor` 来更新 vendor 目录，使其与 go.mod 重新同步。

有些命令（例如 `go build` 和 `go test`）会使用 vendor 目录中的 package。但有些命令不会，例如：

- `go mod download` 仍会从互联网下载 module 到 module cache。
- `go mod tidy` 仍会把依赖下载到 module cache，并更新 go.mod 与 go.sum。之后你可能需要运行 `go mod vendor` 来更新 vendor 目录。

如果你的主 module 根目录下存在 vendor 目录，且 go.mod 中的 Go 版本为 1.14 或更高，你无需做任何特殊操作来启用 vendoring。Go 会自动识别 vendor 目录，并用它来提供项目依赖。

如果你想禁用 vendoring，改用 module cache 或网络来获取依赖，可以用 `-mod` 标志的几种取值：

- `-mod=readonly`：使用 go.mod，但不能更新它。如果 `go build`、`go generate`、`go run` 等出问题会报错，但不阻止 `go get` 或 `go mod`。
- `-mod=mod`：切回默认行为，完全忽略 vendor 目录。
- `-mod=vendor`：强制 Go 使用 vendor 目录，即使项目里存在 go.mod 文件。

如果你不提供任何标志，那么当存在 vendor 目录且 Go 版本为 1.14 或更高时，默认就是 vendor，正如前面讨论的那样。

## Vendor 是如何工作的？

运行 `go mod vendor` 命令时，Go 源码中的 [RunVendor()](https://github.com/golang/go/blob/bf97e724b50303e721d62b59cca726a679d492ce/src/cmd/go/internal/modcmd/vendor.go#L76) 函数是让一切发生的主引擎。好奇的话可以去看看，不过我们现在就拆解一下。

**阶段 1：抓取（Fetching）**

Go 会配置选项，以加载构建与测试主 module 所需的全部 package。它还会解析缺失的 import，并在设置了 `-e` 标志时允许出现错误。

为了找到 package 的真实源码，它先使用 module cache。如果这些 package 尚未下载，则从 module proxy 或源仓库抓取。

接下来，它确定在哪里创建 vendor 目录。

默认是项目根目录下名为 `vendor` 的目录。但如果用 `-o` 标志，你可以指定其他位置。随后 Go 会清空该目录中已有的内容，以便从头开始。

这就是我们不应该在 vendor 目录中放置或修改任何东西的原因。

**阶段 2：填充（Populating）**

接着，Go 遍历所有已加载的 package，并按它们所属的 module 进行分组。它还会记录哪些 module 被显式列在 go.mod 中，并收集每个 module 的 Go 版本指令信息。

这些信息对之后生成详细的 `modules.txt` 很重要。

```
# github.com/VictoriaMetrics/easyproto v0.1.4
## explicit; go 1.18
github.com/VictoriaMetrics/easyproto
# github.com/VictoriaMetrics/fastcache v1.12.2
## explicit; go 1.13
github.com/VictoriaMetrics/fastcache
# github.com/VictoriaMetrics/metrics v1.34.1
## explicit; go 1.17
github.com/VictoriaMetrics/metrics
```

在继续之前，该函数会**排序** module，以便以一致的顺序处理它们，让构建更具可复现性。

现在，module 与 package 都已组织并排序完毕，Go 开始把每个 package 的源文件复制到 vendor 目录。

它会跳过测试文件与被显式忽略的文件，确保只包含必要的文件。在复制文件的同时，该函数会创建 `modules.txt`。

下面把我们刚讨论的内容画成整体图景，这也是本文的缩略图：

```
                         go.mod / go.sum
                                │
                                ▼
                  ┌───────────────────────────┐
                  │   阶段 1：Fetching         │
                  │  解析 import、定位源码      │
                  │  先查 module cache，       │
                  │  未命中则走 proxy / repo    │
                  └─────────────┬─────────────┘
                                │  定位并清空 vendor 目录
                                ▼
                  ┌───────────────────────────┐
                  │   阶段 2：Populating       │
                  │  按 module 分组 → 排序      │
                  │  复制 .go 源码（跳过测试）   │
                  │  写出 modules.txt          │
                  └─────────────┬─────────────┘
                                ▼
                  ┌───────────────────────────┐
                  │   ./vendor/modules.txt     │
                  │  # module version          │
                  │  ## explicit; go 1.xx      │
                  │  package 列表               │
                  └───────────────────────────┘
                                │
              构建时与 go.mod 交叉校验 ◀──┘
              不一致 → inconsistent vendoring
```

### 我应该提交 vendor 目录吗？

当你有了 `./vendor` 目录，它就在你眼前保存着项目用到的所有外部 module。

你可以在 `./vendor` 目录里随意折腾、调整并测试代码，直到它能与你的项目完美配合。等一切符合预期后，你还可以把改动发送给该依赖的原始作者。

*「这是否意味着我可以修改 vendor 目录里的代码？」*

当然可以。但这并不是个好主意，因为如我们在 [Vendor 是如何工作的](#vendor-是如何工作的)中所说，更新 vendor 时你的改动会被抹掉。

缺点呢？

你的项目不与其他项目共享同一份缓存，因此不同项目里可能出现同一个 module 的多份副本。对你本地机器来说，这有点低效。

*「那提交 vendor 目录呢？」*

这对 CI/CD 构建肯定很方便，因为你不必担心网络可用性或外部依赖。

当某个依赖发生变更时，它会记录进我们的 git 提交历史。对大多数人来说这很少是必需的，但对于依赖极小依赖集的项目，追踪变更确实是件好事。

但如果你依赖很多依赖项，我建议还是按常规方式使用 module。

VictoriaMetrics 确实使用了 vendoring，我们的 CTO [Aliaksandr Valialkin](https://x.com/valyala) 分享了他的想法：

*「有没有办法让我做改动、又不让改动被替换掉？我仍然想更新依赖，但想保留我的修改。」*

有，有一个简单的变通办法，而且这个方案不适用于 vendoring。

你可以借助 git submodule 结合 [go.mod](https://blog.devtrovert.com/p/go-ep12-gomod-file-boring-stuff-made) 里的 `replace` 指令，修改从远端仓库获取的 module 并拉取最新版本，同时不替换你的改动。

*「那么总结一下，我到底该用 vendoring 还是提交 vendor 目录？」*

作为一名「有经验」的作者，我会说：视情况而定。

如果你不想操心网络、不需要每次在 CI/CD 上构建都 `go mod download`，或者你想把所有依赖集中在一处并追踪哪个依赖刚更新过，那么 vendoring 是个好选择。

你甚至可以修改 vendor 里的代码，我个人挺喜欢这点，因为我经常用自己 fork 的版本。

当然，如果你不太在意这些细枝末节、想减小仓库体积、想避免多个项目重复同一份依赖，那你可以一直依赖 module cache。Go 的默认行为已经相当不错了。

## 保持联系

嗨，我是 Phuong Le，VictoriaMetrics 的一名软件工程师。上面的写作风格侧重于清晰与简洁，以易于理解的方式解释概念，即使它并不总是与学术上的严谨完全对齐。

如果你发现任何过时内容，或有任何问题，欢迎随时联系我。你可以在 [X(@func25)](https://twitter.com/func25) 上给我发私信。

相关文章：

- [Golang Defer: From Basic To Traps](https://victoriametrics.com/blog/defer-in-go/)
- [How Go Arrays Work and Get Tricky with For-Range](https://victoriametrics.com/blog/go-array/)
- [Go Sync Mutex: Normal & Starvation Mode](https://victoriametrics.com/blog/go-sync-mutex/)
- [Go Maps Explained: How Key-Value Pairs Are Actually Stored](https://victoriametrics.com/blog/go-map/)

> 💡 **译注**：`vendor/modules.txt` 中每个 module 条目以单 `#` 开头（module 路径 + 版本），紧随其后的 `## explicit; go 1.xx` 表示该 module 被 go.mod 显式 require；再往下的行是该 module 中实际被复制进 vendor 的 package 路径。正因如此，「`## explicit` 标记与 go.mod 的 require 列表对不上」才会触发 `inconsistent vendoring`——校验的是标记，而不是 package 内容本身。

## 我们是谁

如果你想监控你的服务、追踪指标、了解一切运行状况，可以看看 [VictoriaMetrics](https://docs.victoriametrics.com/)。它是一种快速、**开源**且节省成本的观察基础设施的方式。

而我们是 Gophers，一群热爱研究、实验并分享 Go 及其生态知识的爱好者。

- [go](https://victoriametrics.com/blog/tags/go/)
- [golang](https://victoriametrics.com/blog/tags/golang/)
- [go mod](https://victoriametrics.com/blog/tags/go-mod/)
- [vendor](https://victoriametrics.com/blog/tags/vendor/)
- [vendoring](https://victoriametrics.com/blog/tags/vendoring/)

---

## 总结

**关键结论**

- 如果你不提供任何标志，那么当存在 vendor 目录且 Go 版本为 1.14 或更高时，默认就是 vendor，正如前面讨论的那样
- 如果你的主 module 根目录下存在 vendor 目录，且 go.mod 中的 Go 版本为 1.14 或更高，你无需做任何特殊操作来启用 vendoring
- 你可以在 X(@func25) 上给我发私信

**行文脉络**

- Vendoring 流程
- 如何做 Vendoring？
- explicit; go 1.19
- explicit; go 1.19
- explicit; go 1.19
- Vendor 是如何工作的？
- explicit; go 1.18
- explicit; go 1.13

*（本段由正文结构与核心要点自动整理。）*
