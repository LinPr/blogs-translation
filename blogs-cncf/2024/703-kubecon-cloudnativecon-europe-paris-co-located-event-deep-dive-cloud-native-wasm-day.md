# KubeCon + CloudNativeCon Europe Paris 同期活动深潜：Cloud Native Wasm Day

> 原文标题：KubeCon + CloudNativeCon Europe Paris co-located event deep dive: Cloud Native Wasm Day
> 原文链接：https://www.cncf.io/blog/2024/02/08/kubecon-cloudnativecon-europe-paris-co-located-event-deep-dive-cloud-native-wasm-day/
> 发布日期：2024-02-08

---

## 核心要点

- Cloud Native Wasm Day 是 KubeCon 上最早把云原生与 WebAssembly 两个生态拉到一起的同期活动，2021 年在 KubeCon EU 首次举办，此后人气持续上升。
- WasmCon 已于 2023 年与 Bytecode Alliance 合作拆分出去成为独立会议，Cloud Native Wasm Day 则继续留在 KubeCon 体系内。
- 2024 年的重点是 WASI Preview 2 的发布，这是 Wasm 生态近期最重要的里程碑，也是议程的核心聚焦之一。
- 今年改为半天的下午场同期活动，覆盖从 Wasm 核心深潜到 IoT、AI 工作负载中的真实落地。
- 主办方建议参会者先补两块背景：WebAssembly 规范与 Component Model，否则现场分享的信息密度会吃不消。
- 会议主持为 co-chair Liam Randall 与 Divya Mohan；注册仍可通过 KubeCon + CloudNativeCon Europe 2024 的报名页面完成。

## 导读

同一场 KubeCon 里，为什么还要单独开一天讲 Wasm？因为 WebAssembly 的定位正在变：它原本是浏览器里的高效执行格式，现在成了云原生里一种「不打包容器也能跑、冷启动以毫秒计」的工作负载形态。这篇文章由 co-chair 亲自写的活动说明讲清了 Wasm Day 的受众、今年的重点（WASI Preview 2）以及要提前补的功课。如果你在评估 Wasm 到底能不能进生产，或者只是想知道这个生态现在走到了哪一步，这篇是短而准的入口。

---

[Cloud Native Wasm Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/cloud-native-wasm-day/#about) 是最早把爱好者、实践者和领域专家带到两个生态交汇处——云原生与 WebAssembly——的同期活动之一。自 2021 年在 KubeCon EU 创办以来，它的受欢迎程度只增不减。第一届 WasmCon 则刚在去年与 Bytecode Alliance 合作拆分出去，成为一场独立会议。

**谁会从参加 Cloud Native Wasm Day 中收获最多？**

虽然这项活动起初只是给身处两个生态交汇处的人展示最新动态的渠道，但如今 Wasm 已经不只在浏览器里无处不在，在云原生生态里也一样。因此，任何对 Wasm 和/或云原生技术感兴趣的人——不论技术水平——都欢迎来跟我们一起多了解一些。俗话说，人越多越热闹！

**今年有什么新的、不一样的地方？**

我们刚刚在 Wasm 生态里达成了一个重要里程碑——[WASI Preview 2](https://thenewstack.io/wasi-preview-2-a-new-dawn-for-webassembly/) 的发布。这将是活动期间的核心聚焦点之一。此外，我们始终希望参会者能获得关于 Wasm 如何在整个技术生态中被使用的真实洞察，无论是在 IoT 环境里还是在 AI 工作负载中。这也是我们在策划议程时考虑的另一点。

**这一天会是什么样？**

这一次，Cloud Native Wasm Day 将是一场半天的同期活动，从下午开始。我们非常兴奋能与所有演讲者、赞助商以及 CNCF 合作，为你带来一场塞满 Cloud Native Wasm 生态最新最精彩内容的盛会。

**我需要先做点功课吗？**

我们尽力让每一届 Cloud Native Wasm Day 的议程都尽可能覆盖所有技术水平。这一次，我们建议参会者先对 [WebAssembly 规范](https://webassembly.github.io/spec/#:~:text=Core%20specification&text=WebAssembly%3A%20defines%20the%20structure%20of,validation%2C%20instantiation%2C%20and%20execution.)和 [Component Model](https://github.com/WebAssembly/component-model/blob/main/design/mvp/Explainer.md)有基本了解，这样才能在活动期间充分利用知识分享。

**在找一个社区？**

你找到了！这是一场由社区举办、为社区服务的活动，我们希望鼓励一种包容的学习文化。因此，我们强烈建议参会者利用论坛提问，并与演讲者交流。

*本文由 co-chair Divya Mohan 撰写，她正期待着体验巴黎的可颂、法棍，以及咖啡馆与艺术文化！*

CTA：现在报名 KubeCon + CloudNativeCon Europe 2024（巴黎）还不算晚，当然也别忘了参加 Cloud Native Wasm Day #CNWasmDay。全部细节见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

> 💡 **译注**：为什么 WASI Preview 2 值得被单独拎出来当议程核心？关键在于它引入的 **Component Model** 改变了 Wasm 模块之间「怎么互相调用」这件事。Preview 1 时代的 Wasm 基本是个封闭沙箱，导入导出只能靠扁平的函数签名，跨语言、跨模块组合几乎要手工粘合；Component Model 定义了一套与语言无关的高层接口（WIT），让用 Rust 写的组件可以被 Python 或 JS 直接按类型调用，同时保留沙箱边界。对云原生来说，这决定了 Wasm 能不能像容器镜像那样被「组装」成应用——如果没有组件模型，Wasm 只是个更快的单文件进程；有了它，才有资格谈「Wasm 作为云原生工作负载单元」。这也是为什么活动的功课清单里，Component Model 的 Explainer 与语言规范被并列列出。

---

## 总结

- **定位已经变了**：Cloud Native Wasm Day 不再是「两个生态的交集展示」，因为 Wasm 本身已经进入云原生主流，受众扩到任何对 Wasm 或云原生感兴趣的人。
- **WasmCon 已独立**：2023 年与 Bytecode Alliance 合作拆分成独立会议，Wasm Day 继续作为 KubeCon 的同期活动存在，两者不是替代关系。
- **今年的技术焦点是 WASI Preview 2**：同时议程兼顾 IoT 与 AI 工作负载里的真实用法，说明 Wasm 的落地场景正在从边缘向数据中心扩散。
- **形式是半天下午场**：时间投入不高，适合把它当作 KubeCon 期间的一条专题支线，而不是全天的主会场。
- **参会前值得读的两份材料**：WebAssembly 规范（至少搞清验证、实例化、执行三段）与 Component Model 的 Explainer，后者是理解 WASI Preview 2 为什么重要的前提。
- **一句话**：这场活动的价值不在于宣布 Wasm 要取代容器，而在于让你看清它在哪些边界内已经把「冷启动」和「可组合性」这两个老问题解掉了。
