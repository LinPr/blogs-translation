# 走进 Wasm 全景图（英文版与中文版同步发布）

> 原文标题：Introducing the Wasm landscape (in English and Chinese)
> 原文链接：https://www.cncf.io/blog/2023/09/06/introducing-the-wasm-landscape/
> 发布日期：2023-09-06
> 原文作者：Chris Aniszczyk、Vivian Hu、Michael Yuan

---

## 核心要点

- CNCF 与 Wasm 社区联合发布了[首版 Wasm 全景图](https://landscape.cncf.io/wasm)，赶在 WasmCon 之前上线，包含 **11 个类别、120 个项目或产品**，对应总经济价值 **594 亿美元**。
- 全景图分为两大区域：**Dev（应用开发）**——语言、运行时、应用框架、边缘/裸金属、AI 推理、嵌入式函数、工具；**Ops（应用部署）**——编排与管理、托管平台、去中心化平台、调试与可观测性、制品仓库。
- 编程语言被分成 **4 类**：可直接编译为 Wasm 的编译型语言（C/C++/Zig/Rust）、需要托管运行时的托管型语言（Kotlin/Dart/Go/Java）、脚本语言（JS/Ruby/PHP/Python）、以及原生「编译到 Wasm」的新语言（Moonbit/Grain）。
- 在 Kubernetes 上跑 Wasm 容器有两条路径：在栈底换 **OCI runtime**（crun/youki），或挂 **containerd-shim**（runwasi）；两者都能让 Linux 容器与 Wasm 容器同集群并存。
- 调试与可观测性是全景图里目前最薄弱的一块——只有 WASI logging 与 Modsurfer 两个条目，作者预期它会随生产部署增长。
- 全景图靠社区 PR 维护，任何项目都可以按示例 PR 提交名称、logo、网站、GitHub 仓库与 Crunchbase 信息。

## 导读

Wasm 早年是浏览器里跑 C/C++ 的安全沙箱，如今在服务端成了容器之外的另一条运行时路线：更轻、更快、语言无关、跨平台。这篇文章是 CNCF 官方对「Wasm 生态到底长什么样」的一次系统盘点——不是为了排名，而是为了给开发者一张地图，让人知道写一个 Wasm 应用要经过哪些层、部署到生产又要接哪些工具。它按「开发」与「部署」两段展开，逐类给出代表项目与一句话定位，中间夹着两条 Kubernetes 集成路径的对比。读完之后，你对 Wasm 的理解会从「一种字节码」变成「一条从源码到生产的完整供应链」。

---

> 「容器已成为新常态，而 WebAssembly 是未来。」
>
> —— CNCF 2022 年度调查的关键发现。

WebAssembly（Wasm）最初是作为在浏览器里运行编译后 C/C++ 代码的安全沙箱而创建的，如今它在服务端正获得越来越多的关注与动能。在云端，Wasm 为各类用户提交的工作负载提供了一个轻量、快速、安全、语言无关且跨平台的应用运行时。它正在迅速成为云原生技术栈的关键组成部分。

随着 Wasm 被越来越多的云原生项目、产品和服务采用，CNCF 与 Wasm 社区合作创建了 Wasm 全景图，帮助大家更好地理解 Wasm 生态的范围。正如最初的云原生全景图（Cloud Native Landscape）帮助勾勒出云原生技术周边的庞大生态，我们认为随着 Wasm 生态的演进与成长，它同样需要这样一张图。

[首版 Wasm 全景图](https://landscape.cncf.io/wasm)赶在 WasmCon 大会前发布，包含 11 个类别、120 个项目或产品，代表 594 亿美元的总经济价值。全景图被划分为两大区域：Dev（应用开发）与 Ops（应用部署）。

## 应用开发

Wasm 应用开发需要有自己的编程语言生态以及相关工具链，例如编译器、框架、库、工具和运行时。

### 编程语言

开发者创建应用时，第一步就是选一门编程语言！Wasm 的一个特点是它能运行用多种不同语言编写的应用。但这并不意味着所有语言都是平等的。

事实上，Wasm 全景图里的编程语言有 4 类。

#### 编译型语言

第一类「一等公民」是可以直接编译为 Wasm 字节码、并在 Wasm 运行时中无依赖运行的语言。[C](https://www.open-std.org/jtc1/sc22/wg14/)、[C++](https://github.com/cplusplus/draft)、[Zig](http://github.com/ziglang/zig) 和 [Rust](http://rust-lang.org/) 属于这一组。它们产出最快、最小的 Wasm 应用。

以 Rust 为例。装好 Rust 语言之后，你只需要添加 `wasm32-wasi` target。

#### 托管型语言

托管型语言（managed languages）依然是编译型语言，但编译器的输出需要一个「托管运行时」才能正常运行。托管运行时最常见的任务是垃圾回收（GC）。

对于 [Kotlin](http://kotlinlang.org/) 和 [Dart](http://dart.dev/) 这类语言，Wasm GC 特性就够了。WasmEdge、Wasmtime 和 v8 等主流 Wasm 运行时最近都加入了 Wasm GC 支持。

对于 [Go](http://go.dev/)，编译器会把必要的运行时二进制嵌入编译产出的 Wasm 字节码中。这会让 Wasm 应用的体积变大，但仍然提供了不错的开发者体验。

对于更复杂的托管型语言，例如 Java 和 [.Net](http://github.com/dotnet/runtime)（比如 C#），我们需要把它们的托管运行时（例如 JVM）与字节码应用一起编译进 Wasm 并一起运行。这通常是一种很重（heavyweight）的做法。

#### 脚本语言

JavaScript、Ruby、PHP 和 Python 这类脚本语言也能跑在 Wasm 上。这里的做法是把脚本语言的解释器（通常用 C 编写）编译成 Wasm，然后这个基于 Wasm 的解释器程序就能执行脚本了。

例如，VMware Labs 的 [WebAssembly Language Runtimes 项目](http://wasmlabs.dev/projects/wasm-language-runtimes)已经把 Python 和 PHP 解释器移植到了 Wasm。

[WasmEdge QuickJS](https://github.com/second-state/wasmedge-quickjs) 项目提供了一个 JavaScript 解释器，以及一个在 JavaScript 中支持 node.js API 的 Wasm 库。

（参考：[WasmEdge QuickJS 文档](https://wasmedge.org/docs/develop/javascript/intro)）

#### 「编译到 Wasm」的语言

最后一类（但同样重要）是为 Wasm 目标做过优化的新一代编译型语言。它们仍处于非常早期的阶段，但如果做得好，有潜力成为 Wasm 全景图里真正的一等公民。

Moonbit 和 [Grain](http://grain-lang.org/) 是这一类里的两个领先示例。它们按 Go 和 Rust 里的现代语言特性来设计，并针对高效的 Wasm 编译与执行做了优化。

[Moonbit](http://moonbitlang.com/) 虽然还很早期，但已经配了一整套工具，从动态代码补全一直到在线 IDE。

下图把「语言 → 字节码 → 运行时」这条链路串起来，四类语言的差异本质上都体现在第一段：

{{< figure src="/images/posts/cncf/511-introducing-the-wasm-landscape/01-dev-pipeline.svg"
    caption="四类语言走的是同一条落地路径：源码先降到 .wasm 字节码，再由运行时在沙箱中执行；差异只在于第一段用编译器、用托管运行时，还是用编译成 Wasm 的解释器。" >}}

### 运行时

源码编译成 Wasm 字节码之后，你还需要一个 Wasm 运行时来执行它。Wasm 运行时提供了我们通常与 Wasm 联系在一起的全部特性与好处，例如沙箱安全、安全性、速度以及跨平台可移植性。它们位于全景图的中心。

> 💡 **译注**：为什么运行时是这张图的中心？因为 Wasm 本身只是一份字节码规范，它**不定义**文件怎么读、网络怎么发、时钟怎么拿——这些「宿主能力」全靠运行时通过 WASI 这类接口注入。同一份 `.wasm` 在 WasmEdge、Wasmtime、V8 里表现可能不同，差别不在字节码，而在运行时愿意暴露哪些能力、以及沙箱默认拒绝什么。选型时真正要比的往往是这些能力，而不是纸面的执行速度。

在这张云原生 Wasm 全景图里，我们聚焦于服务端流行的 Wasm 运行时，包括 [WasmEdge](https://github.com/WasmEdge/WasmEdge)（CNCF sandbox）、[Wasmtime/lucet](https://wasmtime.dev/)、[WAMR](http://github.com/bytecodealliance/wasm-micro-runtime)、[WAVM](https://github.com/WAVM/WAVM)、[Wasmer](https://wasmer.io/)、[wasm3](https://github.com/wasm3/wasm3)、[Lunatic](https://github.com/lunatic-solutions/lunatic)、[wazero](https://github.com/tetratelabs/wazero) 和 [V8](https://v8.dev/)。

- WasmEdge（CNCF sandbox）是一个轻量、高性能、可扩展的 WebAssembly 运行时，面向云原生、边缘与去中心化应用。
- Wasmtime 是一个独立的、只做 wasm 的优化运行时，面向 WebAssembly 与 WASI。
- WebAssembly Micro Runtime（WAMR）是一个轻量级独立 WebAssembly（Wasm）运行时，占用小、性能高、特性高度可配置，适用场景从嵌入式、IoT、边缘一直延伸到可信执行环境（TEE）、智能合约、云原生等。
- WAVM 是一个 WebAssembly 虚拟机，设计用于非浏览器应用。
- Wasm3 是一个快速的 WebAssembly 解释器，也是最通用的 WASM 运行时。
- Lunatic 是一个受 Erlang 启发的 WebAssembly 运行时。
- wazero 是一个用 Go 编写的、符合 WebAssembly 规范的解释器。
- Wasmer 是一个 WebAssembly 运行时，让轻量级容器可以在任何地方运行。
- V8 是 Google 开源的高性能 JavaScript 与 WebAssembly 执行引擎。

### 应用框架

Wasm 运行时类似于操作系统。库与框架为应用开发者提供所需的高层、易用组件。

WasmEdge 运行时的独特之处在于它支持超出 Wasm 标准的高级 POSIX API，这使得许多流行的 Rust 与 JS 应用框架（例如 tokio、hyper、reqwest、warp、node.js）以及 MySQL / Postgres / Redis / Kafka / ElasticSearch 客户端库都能跑在 WasmEdge 里。而对其他所有 Wasm 运行时来说，应用框架就必须负责提供 HTTP / HTTPS 网络访问与数据库访问这类基础能力。

在全景图的这一部分，我们覆盖了 [Spin](https://www.fermyon.com/spin)、[WasmCloud](https://wasmcloud.com/)（CNCF sandbox）、[SpiderLightning](https://github.com/deislabs/spiderlightning)、[WasmEdge plug-ins](https://wasmedge.org/docs/start/wasmedge/extensions/plugins)、[Dapr SDK for WasmEdge](https://github.com/second-state/dapr-sdk-wasmedge)、[Homestar](https://github.com/ipvm-wg/homestar)、[Ambient](https://www.ambient.run/)、[WASIX](https://wasix.org/)、[Extism](https://github.com/extism/extism)、[Timecraft](https://github.com/stealthrocket/timecraft)、[vscode-wasm](https://code.visualstudio.com/blogs/2023/06/05/vscode-wasm-wasi) 以及 [WasmEx](https://github.com/tessi/wasmex)。

- Spin 是一个流行的应用框架与组件库，用于构建 WebAssembly 微服务与 Web 应用。它与 wasmtime 运行时配合使用。
- WasmCloud 允许使用 WebAssembly actor 与 capability provider 进行简单、安全的分布式应用开发。
- SpiderLightning 是一组 [WIT](https://github.com/WebAssembly/component-model/blob/main/design/mvp/WIT.md) 接口，用于抽象分布式应用能力，另有一个运行时 CLI 用来运行使用这些能力的 Wasm 应用。
- 虽然 WasmEdge 支持流行的 Rust 应用框架以实现 HTTP 与数据库访问，它还可以通过插件进一步补充能力，覆盖从 TLS 网络、zlib、OpenCV、ffmpeg、PyTorch、Tensorflow 到大语言模型（LLM）推理的各类框架与库。
- Dapr SDK for WasmEdge 是一个用 Rust 写的实验性 Dapr SDK。它让基于 WasmEdge 的微服务可以通过 Dapr sidecar 访问 100 多个企业服务。
- Homestar 是 IPVM 的 Rust 实现与运行时。
- Ambient 是一个用于构建高性能多人游戏与 3D 应用的运行时，由 WebAssembly、Rust 和 WebGPU 驱动。
- WASIX 是 WASI 的超集。
- Extism 是通用的插件系统，由 WebAssembly 驱动。
- Timecraft 是一个软件运行时，执行 WebAssembly 模块时具备沙箱、任务编排与时间旅行（time travel）能力。
- vscode-wasm 是一个 WASI 实现，它把 VS Code 的扩展宿主（extension host）当作实现 API。
- Wasmex 是面向 Elixir 的快速、安全的 WebAssembly 与 WASI 运行时。

### 边缘 / 裸金属

Wasm 的一个关键特性是跨平台可移植性，也就是同一份字节码应用能在不同操作系统与不同 CPU 架构上执行。在 JVM 时代，操作系统仅限于类 Unix 系统（例如 Linux）、Windows 和 MacOS；而 Wasm 还能跑在边缘计算与 IoT 常用的非传统系统上。

Docker 与 Linux 容器从来都不是跨平台的。例如，容器镜像必须与宿主 CPU 匹配。

- [Genode](https://github.com/genodelabs/genode) 是一个自由开源的软件操作系统框架，由微内核抽象层与一组用户空间组件构成。
- [SeL4 RTOS](https://sel4.systems/) 是一个高保障、高性能的操作系统微内核，在不牺牲性能的前提下做了全面的形式化验证。
- Flatcar Container Linux 是一个轻量、精简的 Linux 发行版，专为容器设计，也是 Wasm 运行时的理想宿主。
- [Unikraft](https://unikraft.org/) 是一个快速、安全、开源的 Unikernel 开发套件。

### AI 推理

随着 AI 工作负载在云数据中心获得关注，Wasm 正越来越多地被用作那套笨重、复杂又缓慢的 Python 技术栈的替代方案。WASI NN 规范定义了 Wasm 运行时应当如何与原生 AI/ML 库（例如 PyTorch 和 TensorFlow）交互，从而用 Rust 这类高性能语言完成 AI 推理。

Wasmtime、WasmEdge 和 WAMR 都属于支持 WASI NN 的 Wasm 运行时。

例如，WasmEdge 运行时支持 [OpenVINO](https://wasmedge.org/docs/develop/rust/wasinn/openvino)、[Pytorch](https://wasmedge.org/docs/develop/rust/wasinn/pytorch)、Tensorflow、[TensorFlow Lite](https://wasmedge.org/docs/develop/rust/wasinn/tensorflow_lite) 以及 [MMGL/Llama2](https://github.com/karpathy/llama2.c) 作为推理后端，也支持 [OpenCV](http://opencv.org/) 和 [ffmpeg](http://ffmpeg.org/) 作为前处理或后处理器。它支持 mediapipe、document AI、llama2 等多种模型。

### 嵌入式函数

Wasm 可以在软件产品里安全地执行用户自定义或社区贡献的代码，作为嵌入式函数（也就是插件）。

在 Wasm 全景图的这一部分，我们展示的是那些选择并集成了 Wasm 作为插件机制的软件产品。最长的类别是数据库与数据流应用——Wasm 在那里被用来执行用户自定义函数（UDF）。

[Libsql](https://libsql.org/)、[OpenGauss](https://opengauss.org/en/)、[Singlestore](https://www.singlestore.com/) 等数据库，以及 [Open Policy Agent](https://www.openpolicyagent.org/)、[InfinyOn](https://infinyon.com/)、[YoMo](https://github.com/yomorun/yomo)、[eKuiper](https://ekuiper.org/)、[Redpanda](https://redpanda.com/) 等消息队列，都在用 Wasm 执行 UDF。[Envoy](https://www.envoyproxy.io/)、[Istio](http://github.com/istio/istio)、[APISIX](https://apisix.apache.org/)、[KubeWarden](https://www.kubewarden.io/)、[NGINX](https://www.nginx.com/) 等流量代理在用 Wasm 在数据平面执行自定义逻辑。[OpenFunction](http://openfunction.dev/) 和 [Knative](http://knative.dev/) 这类 FaaS 平台则允许把 Wasm 函数嵌入 Kubernetes Pod。

- Libsql 是 SQLite 的开源、开放贡献分支，目标是把 SQLite 带到服务端。
- OpenGauss 是一个企业级开源关系型数据库，高性能、高安全、高可靠。
- SingleStore 是为数据密集型应用提供支撑的分布式 SQL 数据库。
- Open Policy Agent 是一个开源的通用策略引擎。
- InfinyOn 是可组合的统一数据流平台。
- YoMo 是一个开源流式 serverless 框架，用于构建低延迟的地理分布式系统。
- eKuiper 是一个边缘轻量级 IoT 数据分析 / 流处理软件。
- Redpanda 是一个简单、强大、成本高效的流数据平台，兼容 Kafka® API，同时消除了 Kafka 的复杂性。
- Envoy 是一个开源边缘与服务代理，为云原生应用而设计。
- Istio 是一个开源服务网格，以透明方式叠加在现有分布式应用之上。
- Apache APISIX 是一个动态、实时、高性能的 API 网关。
- Kubewarden 是 Kubernetes 的策略引擎，使命是简化 policy-as-code 的采用。
- Nginx 是一个 Web 服务器，也可以用作反向代理、负载均衡器、邮件代理和 HTTP 缓存。
- OpenFunction 是一个云原生开源 FaaS（Function as a Service）平台。

### 工具

最后，开发者依赖工具把语言、框架、库和运行时拼装成能跑的应用。工具链的成熟度是整个开发者生态成熟度的极好代理指标。在 Wasm 全景图里，我们覆盖了构建 Wasm 应用所用的重要工具。

- [cargo](https://github.com/rust-lang/cargo)：从 Rust 源码构建 Wasm 应用，提供现代的依赖管理工具与源码仓库。
- [LLVM](https://llvm.org/)：理论上，任何有 LLVM 后端的语言都能编译到 Wasm。
- [Binaryen](https://github.com/WebAssembly/binaryen)：WebAssembly 的编译器与工具链基础设施库。
- [Emscripten](https://emscripten.org/)：使用 [LLVM](https://en.wikipedia.org/wiki/LLVM) 和 [Binaryen](https://github.com/WebAssembly/binaryen/) 把 C 和 C++ 编译成 [WebAssembly](https://webassembly.org/)。
- [wasm-pack](https://rustwasm.github.io/wasm-pack/)：把 Rust 编译成可与 JavaScript 交互的 Wasm，可用于浏览器或 Node.js。
- [wasm-bindgen](https://github.com/rustwasm/wasm-bindgen)：促进 Wasm 模块与 JavaScript 之间的高层交互。
- [Wabt](https://github.com/WebAssembly/wabt)：一套 WebAssembly 工具，包括 wat2wasm、wasm2wat、wasm2c 等。
- [Witc](https://github.com/second-state/witc)：一个为 `*.wit` 文件生成代码的编译器。
- [Wit bindgen](https://github.com/bytecodealliance/wit-bindgen)：为 [WIT](https://github.com/WebAssembly/component-model/blob/main/design/mvp/WIT.md) 与[组件模型](https://github.com/WebAssembly/component-model)生成 guest 语言绑定的生成器。
- [Asyncify](https://web.dev/asyncify/)：一个 JavaScript 包装器，配合 Binaryen 的 Asyncify 特性使用。

## 应用部署

Wasm 应用写完之后，下一步就是在生产里部署并扩展它。云原生全景图里有大量用于管理应用部署的工具、框架和服务，其中许多已经集成了 Wasm 支持。

### 编排与管理

Wasm 容器可以由 Docker、containerd、Kubernetes 等现有容器工具无缝管理。把 Wasm 应用当作「容器」来管有两条路径，两条路径都能让你构建出同时运行 Linux 容器与 Wasm 容器的 Kubernetes 集群。

路径一是在容器管理栈的底部使用 OCI runtime，例如 crun 和 [youki](http://github.com/containers/youki)。crun 会根据镜像的 target OS/CPU 平台判断这个 OCI 镜像是 wasm 还是 Linux。如果镜像的目标是 wasi/wasm，crun 就跳过 Linux 容器的初始化流程，直接用 WasmEdge 运行它。基于 [crun](https://wasmedge.org/docs/develop/deploy/oci-runtime/crun)，我们可以让整个 [Kubernetes](https://kubernetes.io/) 栈跑起 Wasm 镜像，包括 [CRI-O](https://cri-o.io/)（CNCF 项目）、[containerd（CNCF 项目）](https://containerd.io/)、[Podman](https://podman.io/)、[kind](https://kind.sigs.k8s.io/)、[K8s](https://kubernetes.io/)（CNCF 项目）、[OpenYurt](https://openyurt.io/)（CNCF 项目）、[SuperEdge](https://superedge.io/)（CNCF 项目）、[KubeEdge](https://kubeedge.io/)（CNCF 项目）。

路径二是使用 containerd-shim，例如 [runwasi](https://github.com/containerd/runwasi)，在 containerd 里运行 Wasm 应用。containerd 收到镜像时会检查镜像的目标平台：如果镜像是 wasi/wasm，就路由给 runwasi 执行；如果镜像是 x86 或 arm，就路由给 runc。

{{< figure src="/images/posts/cncf/511-introducing-the-wasm-landscape/02-k8s-two-paths.svg"
    caption="两条集成路径的差别在于替换的层次：路径一在栈底替换 OCI runtime（crun 按镜像平台分流到 WasmEdge），路径二在 containerd 之下挂 shim（按 target platform 分流到 runwasi 或 runc）。" >}}

在 Kubernetes 之上，我们还收录了几个帮助管理生产 Wasm 工作负载的新兴工具。

[Kuasar](https://kuasar.io/) 是另一个容器运行时，支持多种沙箱类型，包括 microVM、Linux 容器、应用内核以及 WebAssembly 运行时。

[Kwasm](https://kwasm.sh/) 是一个 Kubernetes Operator，为你的 Kubernetes 节点加上 WebAssembly 支持。它可与基于 Ubuntu/Debian、使用 Containerd 的本地及托管云 K8s 发行版配合工作。

[container2wasm](https://github.com/ktock/container2wasm) 是一个容器到 wasm 镜像的转换器，让容器可以跑在 WASM 上。

### 托管平台

如果你不想自己折腾服务器和 Kubernetes 集群，托管平台是把 Wasm 应用作为服务部署并扩展的好选择。

- [Flows.network](https://flows.network/) 是一个 serverless Wasm 平台，面向 AI 原生的工作流自动化。
- [Fermyon Cloud](https://www.fermyon.com/cloud) 用于部署和管理用 Spin 框架编写的 serverless Wasm 函数。
- [Cosmonic](http://cosmonic.com/) 是一个基于 Wasm 的 actor 服务，部署在 WasmCloud 上。
- [Cloudflare workers](https://workers.cloudflare.com/) 是 Cloudflare 边缘网络上由 v8 驱动的 Wasm 与 JavaScript serverless 函数运行时。
- [Fastly @Edge functions](http://fastly.com/products/edge-compute) 是一个部署在 Fastly 边缘网络上的 serverless Wasm 函数平台。
- [AKS](https://azure.microsoft.com/en-us/products/kubernetes-service)：在 Azure Kubernetes Service（AKS）中创建 WASI 节点池，用来运行你的 WebAssembly（WASM）工作负载。
- [Taubyte](https://taubyte.com/) 是一个云原生平台，用于运行你的应用，尤其适合 Wasm 应用。
- [Golem Cloud](https://www.golem.cloud/platform) 是一个持久计算（durable computing）平台，让开发者可以构建并部署长时间运行、有状态的 serverless Wasm worker。

### 去中心化平台

基于区块链的智能合约平台本质上是去中心化的云计算网络。你的云应用（也就是智能合约）不是由中心化运营方运行，而是由网络中的节点执行。由于智能合约不可信、并且必须被极其频繁地执行（每台计算机每秒数百次），Wasm 就成了这个场景的理想执行引擎。事实上，几乎所有领先的智能合约区块链网络都采用了 Wasm。

- Polkadot
- NEAR
- Dfinity
- GEAR
- Filecoin
- [Ripple](http://ripple.com/)
- EOS
- CosmWasm
- [Quai Network](http://qu.ai/)

### 调试与可观测性

调试与可观测性是重要的生产特性，让运维团队能够持续监控应用，并向开发团队提供有用的反馈。这是 Wasm 全景图目前比较欠缺的一块。随着 Wasm 越来越多地部署到生产环境，我们预期这一块会成长起来。

- [WASI logging](https://github.com/WebAssembly/wasi-logging) 是一个用于输出日志消息的 Wasm 规范。它得到了 wasmtime、WasmEdge 等主流 Wasm 运行时的支持。
- [Modsurfer](https://github.com/dylibso/modsurfer) 为运维与开发团队提供了第一个「记录系统 + 诊断」应用，用于搜索、浏览、校验、审计和调查 Wasm 二进制文件。

### 制品

制品仓库（artifact repository）是全景图中的重要元素。它们提供集中、始终可用的位置，用来存储、发现、验证、下载、追踪多个已发布版本的 Wasm 包。它们不只是便利工具，对软件供应链安全也至关重要。

- [Docker Hub](https://hub.docker.com/) 是创建、管理、交付团队容器应用的地方。如果你往 Docker Hub 上传纯 Wasm 镜像，镜像的 OS/arch 会被标记为 wasi/wasm。
- [Harbor](https://goharbor.io/) 是一个开源的受信任云原生 registry 项目，可存储、签名和扫描内容。它支持 Wasm 制品。
- [Warg](https://github.com/bytecodealliance/registry) 是一个 WebAssembly 组件 registry。
- [wapm](https://wapm.io/) 是 WebAssembly 的包管理器。
- [crates.io](http://crates.io/) 是 Rust 的 crate registry，而 Rust 是 Wasm 上使用最多的语言。

## 来一起完善 Wasm 全景图

Wasm 全景图是社区共同努力的成果。随着 Wasm 采用率的起飞，全景图本身也在快速演进。我们打算持续跟进最新进展，但只有依靠整个 Wasm 社区的帮助才能做到。

如果你发现有想添加或更新的内容，请提交 PR！可以参考[这个 PR](https://github.com/cncf/landscape/pull/3475)添加你的项目名称、logo、网站、GitHub 仓库链接和 Crunchbase 链接。

---

## 总结

- **全景图的价值是分层，而不是排名**：11 个类别把「写一个 Wasm 应用」拆成语言、工具链、运行时、框架四段，把「上线」拆成编排、托管、去中心化、可观测性、制品五段，读者可以按自己卡住的环节去定位。
- **语言分四类，本质区别在「谁来提供运行时」**：编译型语言自己产出可直接执行的字节码；托管型语言需要 GC 或嵌入运行时；脚本语言靠「解释器编译成 Wasm」；而「编译到 Wasm」的新语言把 Wasm 当作第一目标平台。
- **跨平台性来自字节码这一层**：这一条同时解释了为什么 Wasm 能进边缘与 IoT（Linux 容器做不到跨 CPU 架构镜像），也解释了为什么它适合做智能合约与多租户插件沙箱。
- **Kubernetes 集成有两条成熟路线**：栈底换 OCI runtime（crun）或挂 containerd-shim（runwasi）。选哪条取决于你已有的节点运行时栈，而不是性能差异。
- **最短的板是可观测性**：整张图里只有 WASI logging 与 Modsurfer 两个条目，日志、追踪、指标的标准都还没成型，这是 2023 年时点 Wasm 上生产最实际的障碍。
- 一句话概括：**Wasm 不是「更快的容器」，而是另一条从源码到沙箱执行的运行时路线，全景图画出的正是这条路线上的每一段。**
