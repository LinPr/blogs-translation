# 在 Kubernetes 中使用 OpenTelemetry 自动插桩 / agent

> 原文标题：Using OpenTelemetry auto-instrumentation/agents in Kubernetes (Medium)
> 原文链接：https://opentelemetry.io/blog/2021/auto-instrumentation-k8s/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry Operator 新增了一项特性，用于大幅简化 Kubernetes 上工作负载的插桩。
- 该文原发布于 Medium，官网只保留摘要与外链。
- 「自动插桩」在这里指由 Operator 向 Pod 注入插桩能力，而非修改业务代码。

## 导读

这是一条特性告知：OTel Operator 让 Kubernetes 上的插桩变成平台侧动作。官网这页只有一句话，具体用法在 Medium 原文中，故本页不虚构配置步骤。

---

本文介绍 OpenTelemetry Operator 的一项新特性，它大幅简化了为部署在 Kubernetes 上的工作负载做插桩的过程。完整细节请见 [原文][original post]。

> 💡 **译注**：自动插桩在 Kubernetes 上的关键难点不是「怎么注入」，而是**注入时机**：语言 agent 的挂载必须发生在容器主进程 exec 之前，因此要么改镜像入口、要么靠 init container 与共享卷、要么用 admission webhook 改写 Pod spec 并在启动前塞好环境变量与库路径。Operator 做的是把后者标准化——这也是为什么它属于「平台能力」而不是「SDK 能力」。

[original post]: <https://medium.com/opentelemetry/using-opentelemetry-auto-instrumentation-agents-in-kubernetes-869ec0f42377>

---

## 总结

**关键结论**

- OpenTelemetry Operator 新增了一项特性，用于大幅简化 Kubernetes 上工作负载的插桩。
- 该文原发布于 Medium，官网只保留摘要与外链。

**阅读提示**

- 官网这一页只有摘要，完整长文托管在 Medium，本页未做补写。
- 若需完整内容，请通过文中的「原文」链接前往 Medium 阅读。

*（本段由正文结构与核心要点整理。）*
