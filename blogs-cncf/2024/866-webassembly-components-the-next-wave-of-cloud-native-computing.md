# WebAssembly 组件：云原生计算的下一波浪潮

> 原文标题：WebAssembly components: the next wave of cloud native computing
> 原文链接：https://www.cncf.io/blog/2024/07/09/webassembly-components-the-next-wave-of-cloud-native-computing/
> 发布日期：2024-07-09

---

## 核心要点

- 核心 Wasm 提供了字节码格式与虚拟指令集架构，让任何语言都能编译到同一套标准，无需针对特定内核或 CPU 架构构建。
- 2024 年 1 月发布的 WASI 0.2 与 Component Model（组件模型）是真正的分水岭：有了共同模型与共同 API，生态工具才开始大规模落位。
- 组件在 Wasm 模块之上补了两件事：**互操作**（按严格定义的接口通信，接口由 WASI 与 WIT 描述）与**组合**（多个组件可编进同一个二进制，进程内调用是纳秒级，而跨网络是毫秒级）。
- 把组件当成「更高效的容器替代品」是误解；它带来的是新的编程与部署模型，而不只是更小的镜像。
- 已有落地：MachineMetrics 在工厂车间的边缘设备上直接用组件处理高频数据并实时上传云端——这类位置容器通常到不了，同时又保留了与 Kubernetes 的集成。
- OCI 已成为注册中心里打包组件的标准，wasmCloud 这类平台则已对接 Kubernetes、OpenTelemetry 与 Open Policy Agent，团队不必从零搭工具链。

## 导读

这篇文章用「范式转移」的框架解释了一件事：为什么 2024 年的 WebAssembly 组件和过去十年的 Wasm 不是同一件事。作者先把核心 Wasm 的定位讲清楚（可移植的字节码与虚拟 ISA），再说明组件模型在其上叠加的两个能力——按接口互操作、按二进制组合——以及这个差别为什么用「更小的容器」来理解会跑偏。随后是生态盘点：WASI 0.2 之后的工具、与 OCI/Kubernetes/OpenTelemetry 的对接、语言侧的支持。最后落在一个真实的边缘制造案例上。读完后你能分清「Wasm 模块」与「Wasm 组件」的边界，也知道这套东西今天能用在哪。

---

容器的出现标志着 21 世纪计算的一个拐点——一次范式转移（[按 Thomas Kuhn 的说法](https://en.wikipedia.org/wiki/Paradigm_shift)），整片云原生图景由此生长出来。到了 2024 年，WebAssembly 组件的到来代表着新的拐点，而下一次范式转移已经在进行中。

## 为什么组件天生适合云

WebAssembly（Wasm）已经存在大约十年了——这和 Linux 内核 namespace 的情况很像：在 Docker 登场之前它已经被用了十多年，而 Kubernetes 走到主流又花了 15 年。和 Linux namespace 一样，WebAssembly 的核心标准提供了一块坚实的、可以往上盖东西的地基。

对 Wasm 而言，这意味着我们有了字节码格式与虚拟指令集架构（ISA），能把任何语言的代码编译到一套共同标准上，而不需要针对特定内核或架构构建。过去十年里，Wasm 的灵活性不只在浏览器里得到验证，而是……几乎在其他所有地方都验证过了。今天，从 [Amazon Prime Video](https://www.amazon.science/blog/how-prime-video-updates-its-app-for-more-than-8-000-device-types) 到 [Google Earth](https://www.youtube.com/watch?v=ms5_0wOl79I)、到 [Adobe](https://www.cncf.io/blog/2022/11/17/better-together-a-kubernetes-and-wasm-case-study/)、再到[像 Orange 这样的电信运营商](https://www.cncf.io/blog/2024/01/05/bringing-webassembly-to-telecoms-with-cncf-wasmcloud/)，都在用 Wasm。

核心 Wasm 特别适合云。除了灵活，Wasm 二进制还小、有沙箱、效率高，因此在云环境里可以做到高得多的密度，以及更快的下载与启动。

WebAssembly **组件**把这一切又推进了一步。（或者按我们后面会看到的，是好几个大步。）组件是符合另一套规范——Component Model（组件模型）——的 WebAssembly 二进制。组件带来普通 Wasm 模块的全部好处（因为组件模型就构建在核心 WebAssembly 规范之上），同时还与其他组件**可互操作**、**可组合**：

- **互操作性**意味着组件之间可以通过严格定义的接口通信。其中有一套标准化的公共接口叫 [**WASI**](https://github.com/WebAssembly/WASI/)，由一组高层 API 组成（处于不同的提案与标准化阶段），覆盖 HTTP、CLI、blob 存储、键值存储等功能。开发者可以用自己熟悉的语言、自己熟悉的库；一旦把代码编译成 Wasm 组件，其他组件就能使用它暴露出的函数——不管写那些组件用的是什么语言、什么库。
- **可组合性**意味着多个组件可以合成一个组件。一个组件在某个接口上暴露（“export”）的函数，可以被另一个组件使用（“import”），这两个组件还能一起编译成单个二进制。对一个微服务来说——其实任何两个互相通信的部分都算——组合远比跨网络边界传数据高效：被组合起来之后，组件之间的调用发生在同一个进程内，是纳秒级；而网络请求是毫秒级。如果你需要动态链接组件，可以用 [wRPC（WIT over RPC）](https://github.com/wrpc/wrpc)这类开源传输协议，以分布式组件的方式达成组合效果。

一句话：如果说核心 WebAssembly 二进制是平表面的、基础性的积木块，那么组件就是带凸点的建筑砖——专为以新方式搭建复杂、互联的应用而设计。

继续阅读

- 把 K8s 的边界[扩展到多云、边缘及更远](https://www.cncf.io/blog/2024/07/01/how-webassembly-components-extend-the-frontiers-of-kubernetes-to-multi-cloud-edge-and-beyond/)
- 用 Dapr 和 Wasm [构建安全的 Web 应用](https://www.cncf.io/blog/2024/07/01/how-webassembly-components-extend-the-frontiers-of-kubernetes-to-multi-cloud-edge-and-beyond/)（课程）
- 如何在云原生生态中[构建与部署 Wasm 应用](https://www.cncf.io/blog/2024/03/28/webassembly-on-kubernetes-the-practice-guide-part-02/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

如果某个 WASI API 不覆盖你的场景，没问题——你可以在开放的 **WebAssembly Interface Type（WIT）** 接口描述语言里写自己的接口。开放标准让生态可以无限扩展。

下图示意这两层能力的关系——接口负责「能对上话」，组合负责「不必跨网络」：

{{< figure src="/images/posts/cncf/866-webassembly-components-the-next-wave-of-cloud-native-computing/01-components.svg"
    caption="组件模型的两项能力：上半部分是互操作——两个组件靠同一份 WIT 接口描述对接导入与导出；下半部分是组合——同一份组件代码，编进单个二进制时是纳秒级函数调用，拆开走 wRPC 时是毫秒级网络请求。" >}}

> 💡 **译注**：为什么「组合」这件事比「更小的镜像」重要得多？因为容器模型里每个服务都是一道进程边界，边界之间只能走网络——哪怕是同一台机器上的两个函数，也要经过序列化、协议栈、反序列化。组件模型把这个边界变成可选的：你可以在开发期把 N 个组件链接成一个二进制（调用是函数调用），也可以在部署期把它们拆开、用 wRPC 走网络。同一份代码，边界画在哪里由部署形态决定，而不是由构建方式锁死。这才是「新范式」的实质：它拆掉的是「进程边界 = 架构边界」这个容器时代被迫接受的等式。

WebAssembly 爱好者（比如我们）经常引用 Docker 创始人 Solomon Hykes 的这句话：

```
If WASM+WASI existed in 2008, we wouldn't have needed to create Docker.
```

我们很喜欢这句话！但如果引用它却不解释组件是怎么工作的，就有风险掩盖掉组件真正具有变革性的地方。把组件理解成「更高效的容器替代品」是个错误。是的，它们是云原生工作负载高效、可移植的交付机制——但组件同时也是一个全新的范式，解锁了全新的计算模型。

## 下一波浪潮已经到来

过去几年积累到了一个汇合点：关键拼图纷纷落位（更准确地说，是被生态里非常非常多的人硬拽到位的）。其中最重要的一块，是 2024 年 1 月 WASI 0.2 与 Component Model 的发布。有了共同的模型与共同的 API，社区一刻也没耽误，立刻开始构建和更新一大批开源工具，并在标准语言库里加入原生支持。仅举几例：

- [**Wasmtime**](https://github.com/bytecodealliance/wasmtime)：WebAssembly 组件的独立运行时
- [**`wasm-tools`**](https://github.com/bytecodealliance/wasm-tools)：与组件交互的多功能工具（读取 WIT 接口、组合等）
- [**wasmCloud**](https://wasmcloud.com/)：在任何地方构建和运行组件，包括边缘与分布式环境
- [**`wit-deps`**](https://github.com/bytecodealliance/wit-deps)：管理组件项目的 WIT 依赖
- [**WASI Virt**](https://github.com/bytecodealliance/wasi-virt)：用组合把某个组件虚拟化进另一个封装组件里

更好的是，组件正在越来越多地与常见云原生工具和标准集成：

- OCI 已成为[在注册中心里打包组件的标准](https://tag-runtime.cncf.io/wgs/wasm/deliverables/wasm-oci-artifact/)。
- 像 wasmCloud 这样的平台[与 Kubernetes 集成](https://wasmcloud.com/docs/kubernetes)，也对接 OpenTelemetry 和 Open Policy Agent。

团队不必从零开始才能在生产里跑组件，可以直接用现有的云原生工具。对完全刚接触组件的人来说，社区正在产出越来越多的资料，比如 [The Component Model Book](https://component-model.bytecodealliance.org/) 和 [WASI.dev](https://wasi.dev/)。

与此同时，组件开发体验在越来越多的语言里变得越来越顺手。在 JavaScript 生态里，[`jco`](https://github.com/bytecodealliance/jco) 让 JavaScript 开发者能写地道的代码并编译到 WebAssembly；Rust 用户则可以直接编译到 [`wasm32-wasip2` target](https://doc.rust-lang.org/nightly/rustc/platform-support/wasm32-wasip2.html)。

世界各地已经有团队在用组件解锁新的可能。在工厂车间的边缘设备这类资源受限的环境里，制造分析公司 [MachineMetrics](https://www.youtube.com/watch?v=fQdkNGZqYZA&list=PLj6h78yzYM2MQteKoXxICTWiUdZYEw6RI&index=6) 正在用组件直接在车间设备上处理高频数据，并实时把数据流到云端——跑在容器通常到不了的位置，同时保持与 Kubernetes 的集成。WASI 0.2 发布仅仅几个月之后，组件就已经在改变「什么能做」。

## 加速创新

开发者——乃至整个生态——并不会仅仅因为某项技术在理论上更高效或更安全就采用它。新的工作方式出现在某项技术让人变得更有效、更高产、更有创造力的时候。WebAssembly 组件正在做的正是这件事：拆掉语言之间的高墙，露出新的机会。

今天，距离 Wasm 的最初岁月已经大约十年。放在容器的时间线上，这正是我们抵达拐点的位置；Component Model 与 WASI 0.2 正在带来同一类范式转移。工具已经就位，开发者不仅能拿 WebAssembly 来构建东西，还能变得更高效、更有效、更有创造力。WASI 的公共接口让组件开发周期快得惊人，也让组件本身极其灵活。团队会把组件带到我们无法预测的地方，而从这里开始，下一波云原生计算只会变得更具变革性。

---

## 总结

- 需要区分三个层次：核心 Wasm（字节码 + 虚拟 ISA）、组件（符合 Component Model 的二进制）、WASI（组件间通信的标准接口集）。前两层解决「能跑在哪」，第三层解决「怎么互相调用」。
- 时间点很关键。Wasm 存在了十年，但直到 2024 年 1 月 WASI 0.2 与组件模型同时落地，生态才有了共同靶子——这也是本文敢说「拐点已到」的唯一硬理由。
- 互操作与组合是两个正交能力：前者让不同语言写的组件按 WIT 接口对接，后者让它们编进同一个二进制、把网络调用降级为函数调用。
- 「Wasm 会取代 Docker」是错误框架。组件不是更小的容器，而是让「边界画在哪」从构建期决策变成部署期决策。
- 今天可用的落地形态已经具体：OCI 打包、wasmCloud 对接 Kubernetes/OTel/OPA、`jco` 与 `wasm32-wasip2` 覆盖前后端主流语言，边缘侧有 MachineMetrics 这类生产案例。
- 一句话概括：组件把「可移植」从「能搬走」推进到「能拼装」——这才是它被称为下一波浪潮的原因。
