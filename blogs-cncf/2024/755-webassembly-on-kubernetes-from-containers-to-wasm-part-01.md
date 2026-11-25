# Kubernetes 上的 WebAssembly：从容器到 Wasm（第一部分）

> 原文标题：WebAssembly on Kubernetes: from containers to Wasm (part 01)
> 原文链接：https://www.cncf.io/blog/2024/03/12/webassembly-on-kubernetes-from-containers-to-wasm-part-01/
> 发布日期：2024-03-12

---

## 核心要点

- Wasm 模块通常**毫秒级**启动，容器则是秒级，这一差距决定了 serverless 类负载的形态。
- 在一份精简过的 Linux 容器镜像里塞进 Wasm 运行时依然不划算：**Linux OS 仍占镜像体积的 80%**。
- 容器运行时分两层：高层（containerd、CRI-O）管镜像传输与解包，低层（runc、crun、youki）管进程隔离与启动。
- 想彻底摆脱低层运行时，走 containerd 的 `runwasi` 子项目：`containerd-wasm-shim` 直接调用 WasmEdge、Wasmtime。
- 在 Kubernetes 上跑 Wasm 需要两件事：节点装好 Wasm 运行时，以及用 `RuntimeClass` 把 Pod 调度到这些节点。
- `Kwasm` Operator 可以把「给节点加 Wasm 支持」自动化，不必手工安装运行时库。

## 导读

这篇文章回答的是一个很具体的问题：已经有一份 `.wasm` 字节码了，怎么让它在 Kubernetes 上跑起来？作者没有停在「Wasm 又快又小」的宣传语上，而是沿着容器技术栈往下一层层剥：先说明为什么把 Wasm 塞进 Linux 镜像只是权宜之计，再解释高层/低层运行时的分工，最后落到 `RuntimeClass` 与 `Kwasm` Operator 这两个 Kubernetes 侧的必要拼件。读完你能清楚判断自己的场景该走哪条路径，也能看懂 `containerd-wasm-shim` 这类项目到底在替谁干活。

---

*本文为 Seven Cheng 撰写的社区博客。*

[WebAssembly](https://webassembly.org/)（Wasm）最初是为浏览器创造的，如今在服务端也越来越流行。在我看来，WebAssembly 之所以在云原生生态里走红，是因为它相对容器有几项优势：体积更小、速度更快、安全性更强、可移植性更好。

本文会简要介绍 WebAssembly 并解释它的优势；下一篇文章则会讨论如何用容器工具链执行 Wasm 模块，包括低层容器运行时、高层容器运行时，以及在 Kubernetes 上的做法。

## 什么是 WebAssembly？

WebAssembly 是一门通用字节码技术：用 Go、Rust、C/C++ 等语言写成的程序可以被编译成字节码，直接在浏览器与服务端执行。

WebAssembly 从设计之初就是为了解决 JavaScript 的性能问题。借助 WebAssembly，开发者可以把代码编译成低层二进制格式，由现代浏览器以接近原生的速度执行。

2019 年 3 月，Mozilla 发布了 *WebAssembly System Interface（WASI）*——一份 API 规范，定义了 WebAssembly 模块与宿主环境之间的标准接口。WASI 让 Wasm 模块可以安全地访问系统资源，包括网络、文件系统等。这极大地扩展了 WebAssembly 的潜力：它不只能跑在浏览器里，也能跑在服务器上。

> 💡 **译注**：为什么 WASI 是 Wasm 出圈的关键？因为「沙箱」这个词的另一面就是「什么也做不了」——纯 Wasm 模块没有文件、没有网络、没有时钟，只能做纯计算。WASI 的做法不是给模块开一堆 syscall 后门，而是定义一组能力式的（capability-based）导入函数：宿主显式把 `fd`、`path` 之类的能力传进来，模块才能用。这也是它比容器更安全的根本原因——不是隔离得更严，而是默认什么都拿不到。

## WebAssembly 的优势

相比传统容器，WebAssembly 有几项突出的好处：

- **快**：Wasm 模块通常在毫秒内完成启动，明显快于传统容器。这对需要快速启动的负载（例如 serverless 函数）至关重要。
- **轻**：与容器镜像相比，Wasm 模块通常占用更少空间，对 CPU 和内存的需求也更低。
- **安全**：Wasm 模块运行在严格的沙箱环境中，与底层宿主操作系统隔离，从而减少潜在的安全漏洞。
- **可移植**：Wasm 模块可以跨不同平台与 CPU 架构无缝运行，不必为不同 OS 与 CPU 的组合分别维护多份容器镜像。

下表是 WebAssembly 与容器的详细对比，可作参考：[WebAssembly vs Linux Container](https://wasmedge.org/wasm_linux_container/)。

{{< figure src="/images/posts/cncf/755-webassembly-on-kubernetes-from-containers-to-wasm-part-01/01-container-vs-wasm.svg"
    caption="容器与 Wasm 的取舍对照：启动速度、镜像体积、隔离模型、可移植性四项同时改善，代价是系统接口要靠 WASI 补齐、生态成熟度不及 OCI。" >}}

## 在 Linux 容器里运行 Wasm 模块

在容器生态里执行 Wasm 模块，一个简单办法是把 Wasm 字节码打进 Linux 容器镜像里。具体来说，容器内的 Linux OS 可以被裁剪到只剩支撑 Wasm 运行时所需的最小组件。由于 Wasm 模块装在标准容器里，它们能与任何现有容器生态无缝集成。

相比常规 Linux OS，精简后的 Linux OS 攻击面要小得多。但这种方法仍然需要启动一个 Linux 容器。尽管 Linux OS 被裁剪过，它仍然占据容器镜像体积的 80%。

## 在支持 Wasm 的容器运行时里运行 Wasm 模块

把 Wasm 模块嵌进 Linux 容器的好处是：既能与现有环境无缝集成，又能享受 Wasm 带来的性能提升。但与直接在支持 Wasm 的容器运行时里跑 Wasm 模块相比，这种方式在效率与安全性上都更差。

一般来说，容器运行时可以分为两个层级：高层运行时与低层运行时。

- **低层容器运行时（Low-level Container Runtime）**：指符合 OCI 规范的实现，能够接收一个可运行的文件系统（`rootfs`）和一个配置文件（`config.json`）来执行隔离进程。低层容器运行时直接管理与运行容器，例如 `runc`、`crun`、`youki`、`gVisor` 和 `Kata`。
- **高层容器运行时（High-level Container Runtime）**：负责容器镜像的传输与管理，解包镜像，再把它交给低层运行时去启动容器。高层容器运行时通过抽象低层运行时的复杂性来简化容器管理，让用户可以用同一个高层运行时管理多种低层运行时。`containerd` 与 `CRI-O` 是两个流行的高层容器运行时。

下图是这两层的分工，以及 Wasm 运行时在其中的落点。

{{< figure src="/images/posts/cncf/755-webassembly-on-kubernetes-from-containers-to-wasm-part-01/02-runtime-layers.svg"
    caption="容器运行时的两层分工：高层运行时负责镜像的拉取、解包与 config.json 生成，低层运行时只负责隔离并启动进程；Wasm 运行时要么被低层运行时内置，要么由 shim 直接接管。" >}}

我们可以在低层和高层容器运行时上都开启 Wasm 支持。

直接用低层容器运行时跑 Wasm 模块时，有几个现成选项，例如 `crun` 与 `youki`，它们内置了对 Wasm 的支持。

通过高层容器运行时跑 Wasm 模块时，`CRI-O` 与 `containerd` 都是好选择。具体有两条路径：

- 一条是高层运行时仍然依赖低层运行时，由它调用低层运行时来执行 Wasm 模块。
- 另一条是 containerd 有一个名为 *[runwasi](https://github.com/containerd/runwasi)* 的子项目。它使开发者可以构建 `containerd-wasm-shim`，直接与 WasmEdge、Wasmtime 这类 Wasm 运行时交互。这样 containerd 就不必依赖低层运行时，而是直接调用 Wasm 运行时来跑 Wasm 模块。这不仅缩短了调用路径，也提升了效率。

## 在 Kubernetes 上运行 Wasm 模块

WebAssembly 正在推动第三波云计算浪潮。作为容器编排领域事实上的标准，Kubernetes 也在持续演进，以利用 WebAssembly 带来的优势。

要在 Kubernetes 上运行 Wasm 负载，需要两个关键组件：

- **已引导 Wasm 运行时的工作节点。** 这可以通过把 containerd、CRI-O 这类高层容器运行时与 `crun`、`youki` 这类支持 Wasm 的低层运行时集成来实现。
- **映射到带 WebAssembly 运行时节点的 `RuntimeClass` 对象。** `RuntimeClass` 解决的是「一个 Kubernetes 集群里存在多种容器运行时」的问题：有些节点可能支持 Wasm 运行时，另一些只支持常规容器运行时。你可以用 `RuntimeClass` 把 Wasm 负载专门调度到带 Wasm 运行时的节点上。

下图说明 `RuntimeClass` 在调度中的位置。

{{< figure src="/images/posts/cncf/755-webassembly-on-kubernetes-from-containers-to-wasm-part-01/03-runtimeclass-scheduling.svg"
    caption="RuntimeClass 只声明 handler 名字与节点约束：Pod 通过 runtimeClassName 选中它，kubelet 再要求节点上注册了同名 handler，否则容器起不来。" >}}

要在 Kubernetes 节点上开启 Wasm 支持，可以用 `Kwasm` Operator 把这个过程自动化，而不必手工安装带 Wasm 运行时库的容器运行时。[Kwasm](https://kwasm.sh/) 是一个 Kubernetes Operator，能自动为你的 Kubernetes 节点添加 WebAssembly 支持。该 Operator 通过 *[kwasm-node-installer](https://github.com/KWasm/kwasm-node-installer)* 项目来修改底层 Kubernetes 节点。

> 💡 **译注**：为什么这里一定要靠 Operator？因为「让节点能跑 Wasm」本质上是宿主机层面的改动：装 Wasm 运行时二进制、往 containerd 的配置里注册新的 runtime handler、再重启 containerd。这三步都不属于 Kubernetes API 的管辖范围，滚动升级或节点替换后还会丢失。Operator 的价值就是把这段宿主机配置声明式化，让新加入的节点自动收敛到同一状态。

## 结论

WebAssembly 提供了一种快速、高效、安全的代码执行方式，而 Kubernetes 是强大的容器编排平台。「Cloud Native WebAssembly」指的是在服务器与云上使用 Wasm，并借助 Kubernetes 这类编排工具来部署与管理 Wasm 应用。把这两项技术结合起来，我们可以构建出灵活、高性能、可扩展且安全的云原生应用。这种融合为创新打开了令人兴奋的可能性：既能支撑更先进的 serverless 架构与边缘计算方案，又能保证跨不同环境的兼容性与可移植性。

## 致谢

本文包含来自 Kubernetes 项目的贡献与反馈，其版权归 © 2024 The Linux Foundation 所有。

---

## 总结

- **Wasm 的收益来自它替代了什么**：它替代的是「启动一个 Linux 进程」这件事，所以启动时间从秒级降到毫秒级、镜像从百 MB 降到 KB 级。
- **塞进 Linux 镜像是过渡方案**：虽然能与现有生态无缝集成，但 Linux OS 仍占镜像体积的 80%，攻击面也没有真正消失，只适合迁移期兜底。
- **两层运行时是理解一切的钥匙**：高层管镜像、低层管进程；`crun`/`youki` 是「低层内置 Wasm」，`runwasi` 的 `containerd-wasm-shim` 是「跳过低层直连 Wasm 运行时」，后者调用链更短。
- **Kubernetes 侧只缺两块拼图**：节点要有 Wasm 运行时，Pod 要通过 `RuntimeClass` 声明用哪个 handler。`Kwasm` Operator 负责前者，`RuntimeClass` 负责后者。
- **容易踩的坑**：`RuntimeClass` 里的 handler 名字必须与节点上注册的名字完全一致，否则 Pod 能调度却起不来；配置里常配 `nodeSelector`，避免被调度到没有 Wasm 运行时的节点。
- **一句话**：Wasm 不是容器的替代品，而是「进程启动器」这一层的另一种实现——而 Kubernetes 恰好已经抽象好了这一层的接口。
