# 一起来制定面向 AI 的 Kubernetes 一致性认证

> 原文标题：Help us build the Kubernetes conformance for AI
> 原文链接：https://www.cncf.io/blog/2025/08/01/help-us-build-the-kubernetes-conformance-for-ai/
> 发布日期：2025-08-01

---

## 核心要点

- CNCF 正在筹建一个围绕 Kubernetes 上 AI 工作负载的一致性认证（conformance）项目，2025 年 6 月已在 KubeCon + CloudNativeCon 中国站和日本站以 alpha 形态公布。
- 该项目的动机非常直接：大量终端用户反复问「跑 AI 的这套东西到底该长什么样」，而现有 Kubernetes Conformance 只覆盖了通用 API，没有覆盖 AI 负载。
- 第一版「Cloud Native AI Conformance」由厂商、终端用户和项目社区共同起草，目标是在 2025 年初秋定稿，并在 KubeCon + CloudNativeCon NA 2025 的主舞台上正式宣布。
- Kubernetes 侧的「AI-on-Kubernetes」定义在 SIG-Architecture 和新成立的 AI Conformance Working Group 里讨论，其产出会向上汇入更宽的 Cloud Native AI Conformance，覆盖 Telemetry、Storage、Security 等领域。
- 目前仍在征集意见阶段，参与方式是加入上述工作组，仓库在 `github.com/cncf/ai-conformance`。

## 导读

一致性认证是云原生里一种特殊的公共品：它不规定你怎么实现，只规定「做到什么程度才配叫这个名字」。Kubernetes 靠这套机制让「Certified Kubernetes」成为可交易的信任凭证；现在 CNCF 想把同样的办法用到 AI 工作负载上，难点在于 AI 的技术栈还在高速变化，定义一旦写死就可能过时。这篇文章篇幅很短，但把时间线、参与方和下一步都交代清楚了——它更像一张征召令，而不是技术方案。

---

CNCF 社区正在探索一个以 Kubernetes 领域的 AI 工作负载为中心的一致性认证项目。这个项目于 2025 年 6 月在 [KubeCon + CloudNativeCon 中国站](https://youtu.be/etvB-QGFtns?list=PLj6h78yzYM2P1xtALqTcCmRAa6142uERl&t=308)和 [KubeCon + CloudNativeCon 日本站](https://youtu.be/mh7Cmei3pmI?list=PLj6h78yzYM2PsNdcBGWR_mVN-SRLQl6KM&t=405)以 alpha 形态公布，形式与 Kubernetes Conformance 项目类似。[AI Conformance 项目](https://github.com/cncf/ai-conformance)的起点，是许多终端用户反复在问：「X 到底该长什么样？」由于 AI 是一个变化很快、创新密集的领域，我们预计随着更多视角的加入和新技术出现，这一定义还会继续演进。

过去几个月，我们一直在与厂商、终端用户和项目社区一起，起草「Cloud Native AI Conformance」的第一版。目标是在初秋定稿，好在 [KubeCon + CloudNativeCon NA 2025](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/) 的舞台上正式宣布！

![Gemini 生成的 Kubernetes AI Conformance 徽章示意图](https://www.cncf.io/wp-content/uploads/2025/08/image.jpeg)

*图片由 Gemini 生成，描绘的是 Kubernetes AI Conformance 徽章。*

Kubernetes 项目本身正在推进一份 [AI-on-Kubernetes 定义](https://docs.google.com/document/d/1hXoSdh9FEs13Yde8DivCYjjXyxa7j4J8erjZPEGWuzc/edit?tab=t.0)。相关讨论发生在 [SIG-Architecture](https://github.com/kubernetes/community/tree/master/sig-architecture) 以及新成立的 [Working Group](https://github.com/kubernetes/community/tree/master/wg-ai-conformance) 里。这项工作产出的内容会向上汇入更宽泛的「Cloud Native AI Conformance」定义，后者将覆盖更多领域（例如 Telemetry、Storage 和 Security）。

> 💡 **译注**：为什么一致性认证要先做「定义」再做「认证」？因为认证的效力来自可复现的测试项——只有先把「AI 工作负载跑在 Kubernetes 上必须具备哪些能力」写成可判定的条目（例如 GPU 调度、模型缓存、推理服务的健康检查），第三方才能据此跑出一致的结果。反过来，如果定义跟着具体厂商的实现走，认证就退化成兼容性列表，失去「换一家也能用」的承诺。这也解释了为什么 CNCF 要把 Kubernetes 自己的定义和更上层的 Cloud Native AI Conformance 分成两层来推进。

有想法？想参与贡献？现在加入还完全来得及！加入上面提到的这些小组，让我们一起塑造云原生世界里 AI Conformance 的未来。

---

## 总结

- **这是一个「定义先行」的项目**：先把 AI 工作负载在 Kubernetes 上的必备能力写成公开文档，再据此设计可执行的认证测试。
- **时间线明确**：2025 年 6 月 alpha 公布，目标初秋定稿，KubeCon + CloudNativeCon NA 2025 现场宣布。
- **两层结构**：Kubernetes 项目在 SIG-Architecture 与 AI Conformance WG 里产出「AI-on-Kubernetes」定义，CNCF 侧把它汇入覆盖 Telemetry、Storage、Security 的「Cloud Native AI Conformance」。
- **现在参与成本最低**：定义尚未定稿，任何一条测试项的意见都可能改变最终形态；等到认证发布，能改的就只剩实施细节了。