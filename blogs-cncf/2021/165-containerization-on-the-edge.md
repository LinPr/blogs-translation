# 边缘场景的容器化

> 原文标题：Containerization on the edge
> 原文链接：https://www.cncf.io/blog/2021/11/11/containerization-on-the-edge/
> 发布日期：2021-11-11
> 原文作者：Second State 与 FutureWei

---

## 核心要点

- Docker 这类应用容器撑不起边缘场景：它不实时、只跑在 POSIX 系统上、假定底层 OS 服务齐备，而这三点恰好是车载与工控 RTOS 最缺的。
- 作者主张用 WebAssembly 字节码 VM 替代容器做边缘运行时的底座：比 Docker 更轻更快、基于 capability 的沙箱、几乎不假设 OS 提供什么、前端支持多语言。
- 具体实现是 WasmEdge（CNCF 托管的开源 Wasm 运行时）+ seL4（形式化验证的实时 microkernel）：agent 跑在 guest Linux 里负责上传与热部署，runner 跑在 seL4 侧负责执行。
- seL4 官方只支持 C/C++ 应用，套上 WasmEdge 之后可以写 Rust、Swift、AssemblyScript、JavaScript 来开发 seL4 应用，开发者体验是这次改造最大的收益。
- 现状是 QEMU 模拟器里跑通的 demo（guest OS 为 Ubuntu 20.04），需要给 LLVM、seL4 系统库、guest Linux 库打三组补丁；下一步才是上真实硬件。

## 导读

这篇文章回答的是「云原生那一套能不能搬到边缘」这个问题，具体点是：为什么容器不适合实时操作系统，替代方案应该长什么样。作者的判断很直接——Docker 在边缘 RTOS 上是错配，正确的抽象层是高阶字节码 VM，而 WebAssembly 恰好同时具备轻量、沙箱安全、多语言前端三个属性。文章给出了 WasmEdge + seL4 的 agent/runner 架构、三组必须打的补丁、以及一个可复现的 QEMU 模拟器 demo。读完你能看清边缘运行时的选型逻辑，也能判断这类方案离生产还有多远。

---

应用容器（例如 Docker）是云原生应用增长的关键驱动力。然而，尽管云原生开发范式被证明极受欢迎，要把云原生基础设施扩展到大型数据中心之外却很困难，因为应用容器需要消耗大量计算资源。举例来说，Docker 不支持实时操作系统（RTOS），而且只能在 POSIX 系统上工作。此外，在边缘网络与边缘设备上——比如智能工厂和智能汽车——行业生态与供应商网络决定了应用必须由多个相互独立的厂商拼装而成。以一辆典型的电动汽车为例，有超过 100 家供应商在为车辆的不同部位编写软件组件。对汽车 OEM 来说，为这些供应商提供一个安全、高性能、实时的运行环境，让他们的软件组件能集成进来，是至关重要的。目前已经有一些在边缘 RTOS 上支持应用容器的尝试。

VxWorks 是一款领先的商业 RTOS，被用于飞机、航天器等关键任务系统。[VxWorks containers](https://blogs.windriver.com/wind_river_blog/2021/04/rtos-containers-for-the-intelligent-edge/) 是 2021 年启动的一项新计划，目标是在 VxWorks RTOS 上支持兼容 OCI 的轻量容器。

然而，Docker 的做法并不适合边缘上的 RTOS。从根本上说，Docker 不是实时的，而且它假定底层 OS 提供了大量服务。对 RTOS 来说，更好的运行时方案是高阶字节码 VM。这类 VM 可以比 Docker 轻得多、快得多。它们提供基于 capability 的安全沙箱，对底层 OS 服务几乎不做任何假设，同时在前端支持多种编程语言。WebAssembly 凭借广泛的行业支持与轻量设计，看起来正好是复杂边缘应用所需的 VM 运行时。

> 💡 **译注**：这里的关键不是「谁的运行时更小」，而是「运行时对宿主 OS 的假设有多少」。容器本质上是把 Linux 的 namespace、cgroup、文件系统这些机制打包起来复用，一旦宿主不是 POSIX、没有 fork/exec、没有完整文件系统，这些假设就全部落空。字节码 VM 自己实现了一套抽象（内存、调用、系统能力），只要求宿主提供「执行指令 + 有限的 host function」，所以能落到 seL4 这种 microkernel 上——这也是为什么换运行时比给 RTOS 补 POSIX 更现实。

WebAssembly 另一个有意思的地方是：WebAssembly 程序往往可以像 seL4 自身那样做形式化验证，以确认正确性。这让它们适用于汽车 OS 这类关键任务系统。

## WasmEdge 与 seL4

[seL4](https://sel4.systems/) 操作系统是一个经过形式化验证、高度安全且实时的 microkernel 操作系统。如今它越来越多地被用于对安全性和实时性要求严苛的自动驾驶汽车和无人机。seL4 OS 是 microkernel，不符合 POSIX，这使得运行类 Docker 容器格外困难。而 WebAssembly 可以抽象掉大部分操作系统细节，给开发者提供统一的编程语言与 SDK 集合。[WasmEdge Runtime](https://github.com/WasmEdge/WasmEdge) 是由 CNCF 托管的高性能开源 WebAssembly 运行时。在云原生基础设施中，它被用作[微服务](https://www.infoq.com/articles/webassembly-dapr-wasmedge/)、[serverless](https://www.cncf.io/blog/2021/08/25/webassembly-serverless-functions-in-aws-lambda/)[函数](https://www.secondstate.io/articles/vercel-wasmedge-webassembly-rust/)以及[插件](https://www.secondstate.io/articles/extend-golang-app-with-webassembly-rust/)的运行时。除了标准 WebAssembly 规范，WasmEdge 还支持与云原生用例相关的扩展 API，例如[网络 socket](https://github.com/second-state/wasmedge_wasi_socket)、[基于 TensorFlow 的推理](https://www.secondstate.io/articles/wasi-tensorflow/)、数据库存储等。WasmEdge 支持 Rust 与 [JavaScript](https://www.secondstate.io/articles/run-javascript-in-webassembly-with-wasmedge/) 作为前端语言，并且可以作为插件或嵌入式函数，嵌进 [Rust](https://github.com/WasmEdge/WasmEdge/tree/master/bindings/rust)、[Go](https://www.secondstate.io/articles/extend-golang-app-with-webassembly-rust/)、Python 和 [Node.js](https://www.secondstate.io/articles/getting-started-with-rust-function/) 宿主应用。与「边缘容器」用例最相关的一点是：WasmEdge 是[兼容 OCI 的运行时](https://www.secondstate.io/articles/manage-webassembly-apps-in-wasmedge-using-docker-tools/)，可以被 Docker 工具和 Kubernetes 管理与编排。在这项工作中，我们为 seL4 与 WasmEdge 构建了一个 WebAssembly 管理 agent，它让 WebAssembly 字节码应用能够方便地在 seL4 RTOS 上部署与执行。

> 💡 **译注**：「兼容 OCI 的运行时」这个属性是整套方案能接回云原生的关键。OCI runtime spec 规定的是「如何启动并运行一个镜像里的进程」，WasmEdge 实现了这套接口，意味着 `docker run`、Kubernetes 的 CRI 都能把 `.wasm` 当镜像来发，边缘侧的交付链路不需要另造一套——这比重新发明一个边缘包格式的成本低得多。

在官方支持层面，seL4 只支持用 C/C++ 编写的应用。通过 WasmEdge Runtime，开发者现在可以用任意 WebAssembly 语言来编写 seL4 RTOS 应用，包括 Rust、Swift、AssemblyScript 和 [JavaScript](https://www.secondstate.io/articles/run-javascript-in-webassembly-with-wasmedge/)。这对 seL4 的开发者体验可能是显著的改善。

## 整体设计

seL4 microkernel 可以充当 hypervisor。它能让一个 seL4 RTOS 与一个 Linux OS（下称 guest OS）在同一块硬件上并列运行。Linux guest OS 拥有文件系统、网络、用户账号、shell、CLI 等一整套功能与工具，但它不是实时的。seL4 这一侧是实时的，但没有图形界面、没有 shell（headless）。我们的做法是在 guest Linux 里运行 WasmEdge agent：把 WasmEdge 字节码文件上传并保存在 guest Linux 中，然后用 agent 调用安装在 seL4 里的 WasmEdge runner，热部署并执行这些字节码。架构如下图所示。

{{< figure src="/images/posts/cncf/165-containerization-on-the-edge/01-layers.svg" caption="WasmEdge on seL4 的 agent / runner 分工：易用性与实时性分居两个 guest，agent 把字节码热部署给 seL4 侧的 runner 执行。" >}}

这种 agent 与 runner 分离的架构，让我们能把 guest Linux 的易用性同 seL4 的健壮性、安全性与实时性能结合起来。

这个设计引出了一个有趣的设想：也许我们可以在 guest OS 里跑一个功能完整的 Kubernetes pod，用来管理和编排 seL4 上的 WasmEdge 应用。这是团队正在积极研究的方向。

## 示例 WebAssembly 应用

WasmEdge 可以在 seL4 上运行任何 WebAssembly 字节码应用。本 demo 里的示例 WebAssembly 应用是由 C 和 Rust 源码编译而来的。

- `nbody-c.wasm` 是一个用 [C 语言](https://benchmarksgame-team.pages.debian.net/benchmarksgame/program/nbody-gcc-9.html)编写的程序，用数值方法近似求解 N 体问题，随后由 C 编译为 WebAssembly 字节码。
- `hello.wasm` 是一个 [Rust 程序](https://github.com/second-state/wasm-learning/tree/master/cli/hello)，把一个字符串回显到控制台。

## 为 WasmEdge runner 打补丁

seL4 中的标准库开箱即不支持 WasmEdge runner。我们需要给这些库打补丁，以添加、开启或更新一些重要特性。我们用这些补丁构建了一个定制版的 seL4。

- [打过补丁的 LLVM 编译器](https://github.com/second-state/wasmedge-seL4/blob/main/patches/02-llvm.patch)
- [打过补丁的 seL4 系统库](https://github.com/second-state/wasmedge-seL4/blob/main/patches/03-seL4_libs.patch)
- [打过补丁的 guest Linux 库](https://github.com/second-state/wasmedge-seL4/blob/main/patches/06-vm-linux.patch)

## 模拟器 demo

[构建脚本](https://github.com/second-state/wasmedge-seL4/blob/main/build.sh)自动完成了以下流程：构建一个带补丁库的 seL4 发行版、WasmEdge runner、一个 guest Linux OS（Ubuntu 20.04），以及 WasmEdge agent（名为 `wasmedge_emit`）。

该构建脚本要求一台装好开发者工具的 Ubuntu 20.04 系统。系统所需的 apt 包完整清单见此。

定制版 seL4 发行版构建完成后，我们可以在 QEMU 模拟器中运行它。我们可以登录 guest Linux OS 的命令行 shell，上传并保存 WebAssembly 字节码文件，然后运行 `wasmedge_emit`，在 seL4 中部署并运行这些 WebAssembly 文件。[demo](https://github.com/second-state/wasmedge-seL4/blob/main/README.md) 会带你走完整个流程。你也可以看视频了解它的实际运行效果！<https://youtu.be/2Qu-Trtkspk> GitHub Actions 日志展示了成功构建任务的控制台输出，构建产物（artifact）中包含构建结果。你只需把构建产物下载到自己的 Ubuntu 20.04 机器上，启动模拟器，就能在 seL4 上运行 WebAssembly 程序。

## 下一步

在本文中，我们演示了如何用模拟器在 seL4 上管理与执行 WebAssembly 应用。下一步是在真实硬件上运行 WasmEdge 应用。WasmEdge 的一个关键特性是可扩展：可以很容易地从共享原生库向 WasmEdge 添加 host function API，让 WasmEdge WebAssembly 字节码程序能够访问 GPIO 引脚、摄像头、USB 接口、I/O 板卡、GPU 等硬件。关于 WasmEdge on seL4 的更多用例 demo，敬请期待！

---

## 总结

- **选型的判断标准是「宿主假设」而不是「镜像大小」**：容器复用了 Linux 的 namespace/cgroup/POSIX 语义，到了 seL4 这类不兼容 POSIX 的 microkernel 上根本无从落地；字节码 VM 只需宿主提供「执行指令 + host function」，才可能跨过这道鸿沟。
- **安全模型是能力制（capability-based）而非权限位**：seL4 的隔离原语本身就是 capability，Wasm 沙箱再叠一层，每个应用只能拿到显式授予的能力。这是车载、无人机这类场景真正在意的东西，也是「能跑」与「敢用」的区别。
- **收益最大的一环是语言支持，不是性能**：seL4 官方只支持 C/C++，套上 WasmEdge 后 Rust、Swift、AssemblyScript、JavaScript 都能写 seL4 应用，这直接扩大了可用的开发者池。
- **当前边界要说清楚**：这是 QEMU 模拟器里的 demo，guest OS 是 Ubuntu 20.04，需要打 LLVM、seL4 系统库、guest Linux 库三组补丁，尚未在真实硬件上验证；「guest OS 里跑 Kubernetes pod 来编排 seL4 应用」仍是研究中的设想，不是现成功能。
- **容易误读的一点是 guest Linux 的角色**：它不是运行时，只是控制面——负责上传字节码、提供 shell 和文件系统；真正执行应用的是 seL4 侧的 runner。任何「把应用跑在 Linux 里」的设计都会丢掉实时性。
- **落地时的现实约束**：实时性来自 seL4 侧的调度与 capability 隔离，一旦应用需要大量系统调用或依赖 Linux 特有的设施（比如动态链接库、完整 socket 栈），就得靠 WasmEdge 的扩展 API 补齐，能补多少决定了迁移成本。
