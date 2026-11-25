# 新课程：用 Dapr 和 WebAssembly 构建可扩展且安全的云应用

> 原文标题：A new course: how to use Dapr and WebAssembly to build scalable and secure cloud apps
> 原文链接：https://www.cncf.io/blog/2024/05/10/a-new-course-how-to-use-dapr-and-webassembly-to-build-scalable-and-secure-cloud-apps/
> 发布日期：2024-05-10

---

## 核心要点

- Linux Foundation Training and Certification 与 CNCF 联合推出新课程 **Dapr with WebAssembly（LFD233）**，时长 **7 小时**，自定进度在线学习。
- 课程面向希望把 Dapr 与 WebAssembly 组合使用的开发者、云工程师和 IT 从业者，包含动手实验与讨论区。
- 覆盖 **7 个主题**，从构建 WASM Web 服务、Dapr 配合 WasmEdge，到状态管理、Pub/Sub、Kubernetes 上运行 Dapr、配置与密钥管理、Input/Output Binding、以及在 Dapr 中运行 WASM。
- 2023 年一项关于 IT 认证价值的调研显示，**37% 的受访者在拿到新认证后获得加薪，27% 获得晋升**。
- 完成课程并通过考核可获得证书与数字徽章。

## 导读

这是一篇课程发布公告，篇幅很短，但把「为什么值得学」和「学什么」说清楚了。它给出的论据是一条调研数据：认证与加薪、晋升之间存在可观测的相关性。课程本身的定位很具体——不是泛泛讲 WebAssembly，而是讲 Dapr 这个分布式应用运行时如何把 WASM 当作更轻、更安全的业务逻辑载体。7 小时、自定进度、带实验和讨论区，属于典型的基础入门课。如果你正在评估「要不要把 sidecar 里的业务逻辑换成 WASM」，这门课能帮你把概念和工具链先跑通一遍。

---

如果你想扩充技能栈、掌握相关的新技术，Linux Foundation Training and Certification 与 Cloud Native Computing Foundation 推出了一门新课程：[Dapr with WebAssembly（LFD233）](https://training.linuxfoundation.org/training/dapr-with-webassembly-lfd233/)。

在技术演进速度前所未有的当下，对希望扩充技能、争取晋升、甚至寻找新岗位的开发者和 IT 从业者来说，认证可以起到关键作用。一项[关于 IT 认证价值的 2023 年调研](https://home.pearsonvue.com/About/News/2023/2023-Value-of-IT-Certification-Candidate-Report.aspx)的数据显示，37% 的受访者在获得新认证后加薪，27% 获得晋升。

> 💡 **译注**：Dapr 与 WebAssembly 的组合之所以值得单独开一门课，是因为两者解决的是互补的问题。Dapr 把服务调用、状态管理、Pub/Sub、密钥管理等分布式系统的通用能力下沉到 sidecar，让业务代码不必自己实现重试、序列化和连接池；但 sidecar 里的业务逻辑过去仍以容器形式运行，启动慢、镜像大、隔离弱。WebAssembly 提供的是一种沙箱化的、毫秒级启动的、可跨语言编译的执行单元——把 WASM 装进 Dapr 的组件里，等于给「通用能力」配上了「轻量可信的计算载体」。这也是 WasmEdge 在这门课里出现的原因：它负责提供 WASM 运行时。

Dapr with WebAssembly 适合希望深入了解这两项开源技术如何协同工作的开发者、云工程师和 IT 从业者。学员将学会如何借助 Dapr 与 WebAssembly 更高效、更安全地开发软件，并把重点放在构建能够跨不同环境运行的、前沿的应用上。

Dapr with WebAssembly 允许学员按自己的节奏「e-learning」，同时保留传统授课的全部好处，例如动手实验和讨论论坛。课程时长 7 小时。

涵盖的主题包括：

- 构建一个 WASM Web 服务
- Dapr 配合 WasmEdge
- 状态管理与 Pub/Sub
- 在 Kubernetes 上运行 Dapr 应用
- 配置与密钥管理
- Input 与 Output Binding
- 在 Dapr 中运行 WASM

顺利完成课程并通过考核的学员将获得证书和数字徽章。

## 总结

- **这是一门 7 小时的自定进度入门课**，不是深度专题：它把 Dapr 的核心构建块（服务调用、状态管理、Pub/Sub、Binding、配置与密钥）过一遍，再把 WASM 作为执行载体接进去。
- **技术组合的落点是 WasmEdge**：课程里 Dapr 与 WASM 的粘合点是 WasmEdge 这个 WASM 运行时，想动手实践的话这是必须提前装好的依赖。
- **认证的收益有调研支撑但只是相关性**：37% 加薪、27% 晋升是受访者自报数据，不能当成因果结论，但可以作为「投入 7 小时是否值得」的参考。
- **适合的人群边界很清楚**：已经了解容器与 Kubernetes 基础、想评估 WASM 在 sidecar 场景下可行性的人最划算；完全没接触过 Dapr 的人需要先补分布式应用运行时的概念。
- 学完能拿到的是「跑通一遍」的能力，离生产落地还差可观测性、性能基准和安全边界评估这几步。
