# Kubescape：首个运行 NSA 与 CISA Kubernetes 加固检查的开源工具

> 原文标题：Kubescape: The first open source tool for running NSA and CISA Kubernetes hardening tests
> 原文链接：https://www.cncf.io/blog/2021/09/03/kubescape-the-first-open-source-tool-for-running-nsa-and-cisa-kubernetes-hardening-tests/
> 发布日期：2021-09-03
> 原文作者：Ben Hirschberg

---

## 核心要点

- NSA 与 CISA 联合发布了一份 52 页的 Kubernetes 加固指引，Kubescape 是第一个把这套建议变成可执行检查的开源工具。
- Kubescape 基于 OPA（Open Policy Agent）引擎，用 ARMO 编写的 Rego 片段对集群对象做评估，只读取、不写回。
- 它从 API server 拉取 Kubernetes 对象后批量扫描，判断配置与 NSA / CISA 最佳实践建议的吻合程度。
- 默认输出是「适合终端阅读」的格式，同时支持导出 JSON，便于接入 CI / 流水线做后续处理。
- 首版覆盖 13 项检查，包括非 root 容器、不可变文件系统、特权容器、hostPID / hostIPC、hostNetwork、加密 Secret、匿名请求等。

## 导读

这篇文章回答的是一个很具体的问题：NSA 和 CISA 那份几十页的 Kubernetes 加固建议，怎么变成可以每天跑一遍的检查？作者给出的答案是 Kubescape——一个把 OPA 的 Rego 策略包装成 CLI 的工具，输入是集群里现有的对象，输出是「你的配置和官方建议差多远」。读完你会知道它扫什么、怎么扫、结果能怎么用，以及这套检查的边界在哪里。

---

美国国家安全局（NSA）与网络安全和基础设施安全局（CISA）发布了一份[综合性建议](https://www.armosec.io/post/kubernetes-hardening-guidance-summary-by-armo)，用于加强组织 Kubernetes 系统的安全性，帮助企业让自己的 Kubernetes 环境更难被攻破。

这份 52 页的网络安全技术报告为管理员安全地管理 Kubernetes 提供了实用指导，重点关注导致 Kubernetes 环境被攻破的常见来源。

想了解更多，请访问 [**kubescape GitHub 页面**](https://github.com/armosec/kubescape)。

Kubescape 基于 OPA 引擎：<https://github.com/open-policy-agent/opa>，以及 ARMO 的 posture controls。

Kubescape 从 API server 获取 Kubernetes 对象，然后运行一组由 [ARMO](https://www.armosec.io/) 开发的 [Rego 片段](https://www.openpolicyagent.org/docs/latest/policy-language/)来扫描它们。

它评估的是：你的 Kubernetes 配置在多大程度上满足了 NSA 与 CISA 指引中的最佳实践建议。

下图示意这条扫描链路，注意它是只读的：

{{< figure src="/images/posts/cncf/146-kubescape-the-first-open-source-tool-for-running-nsa-and-cisa-kubernetes-hardening-tests/01-flow.svg" caption="Kubescape 的评估路径：从 API server 读取对象 → 用 OPA 执行 ARMO 的 Rego 控制项 → 输出到终端或 JSON，全程不回写集群。" >}}

默认情况下，输出结果以「对控制台友好」的方式打印，但也可以取回 JSON 格式以便进一步处理。

*（原文此处配了一张 Kubescape 的示例测试输出截图）*

Kubescape 目前按照 NSA 与 CISA 定义的 Kubernetes Hardening Guidance 运行以下检查。后续会加入更多检查——敬请关注！

- 非 root 容器
- 不可变的容器文件系统
- 构建安全的容器镜像
- 特权容器
- hostPID、hostIPC 特权
- hostNetwork 访问
- `allowedHostPaths` 字段
- 保护 Pod 的 ServiceAccount token
- kube-system 与 kube-public 中的 Pod
- 资源策略
- 控制面加固
- 加密 Secret
- 匿名请求

> 💡 **译注**：为什么用 Rego 而不是把检查硬编码进 Go 代码？加固建议会随版本演进（这份 52 页文档本身就会更新），策略与执行引擎解耦后，新增一条检查只需要加一段 Rego，不用重新发版；也正因如此，这些检查才能被社区共同维护，而不是锁在一家厂商的二进制里。

Kubescape 是一个[开源](https://github.com/armosec/kubescape)项目，我们欢迎你的反馈与改进建议。我们也希望与 Kubernetes 社区协作，随着 Kubernetes 的发展，让这些检查本身更健壮、更完整。

---

## 总结

- **价值在「把文档变成可执行项」**：52 页的 NSA / CISA 加固指引本身无法直接执行，Kubescape 把它翻译成 13 项可批量跑、可复跑的检查。
- **只读是关键设计**：它从 API server 拉对象做评估，不回写集群，因此可以在生产环境直接跑，风险仅限于权限配置本身。
- **输出两种形态对应两种用途**：终端格式给人看、做首次盘点；JSON 格式给流水线，用于门禁与趋势跟踪。
- **边界要说清**：它评估的是「静态配置是否符合建议」，不检查运行时行为（如实际进程是否有特权逃逸），也不替代镜像扫描与网络流量分析。
- **容易踩的坑**：`kube-system`、`kube-public` 相关检查会命中大量系统自带工作负载，直接把全部告警当阻塞项会导致流水线永远红；应按本体 / 工作负载分层设阈值。
- **时效提醒**：文中检查项清单是 2021 年 9 月的首版内容，后续版本已扩充，实际使用请以当前仓库文档为准。

一句话概括：Kubescape 把一份「合规愿望清单」变成了可以接进 CI 的评分卡。
