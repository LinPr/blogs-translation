# LitmusChaos 中的 HTTP Chaos 入门

> 原文标题：Introduction to HTTP Chaos in LitmusChaos
> 原文链接：https://www.cncf.io/blog/2022/09/29/introduction-to-http-chaos-in-litmuschaos/
> 发布日期：2022-09-29

---

## 核心要点

- HTTP Chaos 的注入机制只有两步：在目标 Pod 内起一个 **proxy server**，再用 **IPtables** 把目标端口的入向流量重定向到 proxy 端口（默认 `20000`）。
- 重定向通过 `nsenter` 进入目标 Pod 修改其路由表实现，因此不需要改镜像、不需要重启 Pod。
- 2.11.0 起共有 5 种 HTTP 实验：Latency、Reset Peer、Status Code、Modify Header、Modify Body。
- `TOXICITY` 是概率而非轮询：设为 50 不代表隔一个请求故障一次，而是每个请求各有 50% 独立概率，大样本下才收敛到 50%。
- `TARGET_SERVICE_PORT` 必须填 **Pod 级端口**而非 Service 端口——应用在 8080、Service 暴露 80 时，这里应填 8080。
- 实验默认判为通过，因为没有设置校验条件；要真正验证故障注入是否「按预期生效」，需要用 probe 定义判据。

## 导读

这是一篇动手型入门指南，回答「HTTP 层混沌注入到底是怎么绕到我的应用前面的」。文章先用 proxy + IPtables 两个构件解释原理，再逐个拆解 5 种实验的参数语义，最后用一个 NGINX 服务完整走一遍 HTTP Status Code 实验的配置流程。读完你能拿到三样东西：一张请求改道的数据流图、一份 5 种实验的能力边界对照、以及几个参数（`TOXICITY`、`TARGET_SERVICE_PORT`、`PROXY_PORT`、`NETWORK_INTERFACE`）的踩坑式说明。

---

本文是 LitmusChaos 中 HTTP Chaos 的入门指南。我们会聊到：

1. LitmusChaos 简介

2. HTTP Chaos 如何工作——架构

3. HTTP Chaos 实验的类型

4. HTTP Chaos 演示

## 什么是 LitmusChaos

LitmusChaos 是一套做云原生混沌工程的工具集。它提供在 Kubernetes 上编排混沌的工具，帮助 SRE 发现部署中的弱点。SRE 用 Litmus 运行混沌实验，先在 staging 环境、最终在生产环境，以发现 bug 和漏洞。修复这些弱点会提升系统的韧性。

Litmus 以云原生方式创建、管理和监控混沌。混沌通过以下 Kubernetes 自定义资源定义（CRD）来编排：

\*   ChaosEngine：用于把某个 Kubernetes 应用或 Kubernetes 节点关联到某个 ChaosExperiment 的资源。ChaosEngine 由 Litmus 的 Chaos-Operator 监听，后者随后调用 Chaos-Experiment。

\*   ChaosExperiment：用于把混沌实验的配置参数分组存放的资源。ChaosExperiment CR 由 operator 在实验被 ChaosEngine 调用时创建。

\*   ChaosResult：用于保存混沌实验结果的资源。Chaos-exporter 读取结果并把指标导出到已配置的 Prometheus 服务器。

更多信息可以访问 [litmuschaos.io](https://litmuschaos.io/) 或 [github.com/litmuschaos/litmus](https://github.com/litmuschaos/litmus)

## 架构

这些实验内部用两样东西来注入 HTTP 混沌并正确重定向流量。第一，它运行一个 proxy server 扮演中间人，按实验类型修改请求/响应。第二，它用 IPtables 库在网络路由表中创建一条路由规则，把目标服务端口上的所有入向流量重定向到 proxy 端口。

*（原文配图：没有 proxy server 时的请求路径）*

这张图展示的是未注入 HTTP 混沌时的请求。访问 Service A 的请求到达 80 端口，被转发到 Service A 处理。

*（原文配图：有 proxy server 时的请求路径）*

现在，注入 HTTP 混沌之后，访问 Service A 的请求仍然到达 80 端口，但会被转发到 8000 端口，proxy server 在该端口监听请求。这是通过用 IPtables 在路由表中加一条路由规则完成的。proxy server 修改完请求（如果需要）后，会把请求转发给 Service A 处理。响应的路径相同：proxy server 在需要时修改响应，再把它发回客户端，完成整个请求环路。

proxy server 运行在服务 Pod 内部，服务 Pod 的路由表则是通过在 Pod 内执行命令来更新的，用的是 `nsenter` 工具。

*（原文配图：proxy server 与 IPtables 如何在目标 Pod 内运行）*

为了便于创建 proxy server 并向路由表添加规则，会运行一个 helper pod，它用 `nsenter` 进入目标 Pod 内部执行命令来完成这些事。

> 💡 **译注**：为什么要绕这么一圈，而不是直接给应用打补丁？因为混沌实验必须做到「与应用无关」——Litmus 不知道你的进程用什么语言、监听哪个 socket，唯一能动的公共面是网络栈。`nsenter` 加 IPtables 的组合正好满足这一点：它从外部进入目标 Pod 的 network namespace 改路由，进程本身毫无察觉，实验结束把规则删掉即可恢复，不需要重启、不需要改镜像。这也解释了后面的两个必填参数——`TARGET_SERVICE_PORT` 必须是被重定向的 Pod 级端口，`NETWORK_INTERFACE` 必须指向真正承载该流量的网卡。

{{< figure src="/images/posts/cncf/254-introduction-to-http-chaos-in-litmuschaos/01-proxy-path.svg"
    caption="注入 HTTP Chaos 后，原本直达应用的请求先被 IPtables 改道到 proxy server，由它修改请求/响应后再转发，响应沿同一路径返回。" >}}

作为对照，未注入时请求是一条直路，中间没有任何环节能改写内容：

```
   未注入 HTTP Chaos
   ┌────────┐      :80      ┌──────────────────┐
   │ Client │──────────────▶│ Service A (pod)  │
   └────────┘               │  app :8080       │
                            └──────────────────┘
```

## 实验

目前有 5 种不同类型的 HTTP 实验可用，分别是：

1.  [HTTP Latency](https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-http-latency/)

2. [HTTP Reset Peer](https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-http-reset-peer/)

3.  [HTTP Status Code](https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-http-status-code/)

4.  [HTTP Modify Header](https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-http-modify-header/)

5.  [HTTP Modify Body](https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-http-modify-body/)

来深入了解一下它们。

## HTTP Latency

HTTP latency 通过在 proxy server 把请求转发出去之前加一个 sleep 计时器，为 HTTP 请求增加延迟。它可用于模拟 API 的延迟响应。要调整延迟值，使用 `LATENCY` 实验变量，以毫秒为单位提供数值。

## HTTP Reset Peer

HTTP Reset Peer 通过在指定超时后关闭连接，模拟 TCP 连接重置错误。它可用于模拟连接失败。要调整超时值，使用 `RESET_TIMEOUT` 实验变量，以毫秒为单位提供数值。

## HTTP Status Code

HTTP Status Code 可以修改服务响应的状态码，还可以按预定义模板修改该状态码对应的响应体。它可用于模拟 API 失败。用 `STATUS_CODE` 实验变量来指定状态码并调整其值。支持的取值见文档。你也可以提供一个逗号分隔的取值列表，实验会从中随机选一个使用。如果没提供任何值，则会从支持的取值中随机选一个。

你可以用 `MODIFY_RESPONSE_BODY` 变量来调整响应是否按状态码对应的预定义模板被改写。

## HTTP Modify Header

HTTP Modify Header 可以基于给定的值修改、添加或移除请求或响应中的 header。要指定你想修改请求还是响应，用 `HEADER_MODE` 变量，可设为 `request` 或 `response`。

`HEADERS_MAP` 需要 JSON 类型的输入。假设你想添加一个值为 `2.12.0` 的 header `litmus`，那么应该这样提供：`{"litmus": "2.12.0"}`，多个值同理。要移除某个 header，可以把它覆盖成空字符串；目前还无法彻底删除 header key。

## HTTP Modify Body

HTTP Modify Body 可以完整改写请求/响应体。这可用于修改 API 响应。你可以用 `RESPONSE_BODY` 变量提供覆盖值，它可以是 HTML、纯文本或 JSON 对象。

## 重要的可调项

以下是所有 HTTP Chaos 实验通用的可调项。

## Toxicity

`TOXICITY` 可用于给出请求受影响的概率。假设你只想让 50% 的请求受影响，把 `TOXICITY` 设为 50，那么一个请求受影响的概率就是 50%。这并不意味着每隔一个请求就会受影响，而是每个请求各有 50–50 的机会受影响。在请求量大时，最终表现约为 50% 的请求受影响。

## 目标服务端口

`TARGET_SERVICE_PORT` 是你要作为目标的服务的端口。这应该是应用在 Pod 级别运行的端口，而不是 Service 级别的端口。也就是说，如果应用 Pod 在 8080 端口运行服务，而我们创建了一个在 80 端口暴露它的 Service，那么目标服务端口应该填 8080 而不是 80——判断依据始终是 Pod 里那个真实的监听端口。（原文此处把 80 称作「Pod 级别的端口」，与前一句的定义相反，按前文应为 Service 级别端口。）

## Proxy 端口

`PROXY_PORT` 是 proxy server 将运行的端口。如果这个端口已被你的其他服务显式占用，你不需要修改默认值（默认是 20000）。如果实验因为 proxy server 的端口绑定问题而失败，你可以把这个值改成一个空闲端口使其工作。

## 网络接口

`NETWORK_INTERFACE` 是你的服务所用网络的接口名，默认值是 `eth0`。如果实验注入因网络接口错误而失败，你可以用它改成正确的值。

## 演示

我们来跑一下 HTTP Status Code 实验。为简单起见，我们会向一个 Nginx 服务注入混沌。

Nginx Service

该服务运行在 80 端口，我们将以它为目标。

如果我们访问该服务，会得到 200 OK 响应和默认的 Nginx 网页。我将用 Postman 验证状态码。

注入混沌之前的状态码

现在应用已经搭好、可以注入混沌了，让我们用 HTTP Status Code 实验开始创建一个混沌场景。

登录 Chaos Center，进入 Chaos Scenario 区域。点击 Schedule a Chaos Scenario 按钮。选择你的 agent，然后选择 chaos hub（HTTP 实验从 ChaosHub 2.11.0 版本起可用）。给场景起个名字，然后继续。现在我们进入了选择实验的页面。

我们将从实验列表中选择 `generic/pod-http-status-code` 实验。继续下一步，我们会调优实验变量。

点击实验名称旁的铅笔图标编辑实验。现在要选择注入混沌的应用。我们使用的 NGINX 应用运行在 `default` 命名空间，类型是 `deployment`，标签是 `app=nginx`。为保持简单，我们跳过添加 probe。下一部分是调优实验变量。把 `STATUS_CODE` 改成 `500`，把 `TARGET_SERVICE_PORT` 改成服务的端口，在这个例子里是 `port 80`。`MODIFY_RESPONSE_BODY` 是一个布尔值，用来指定响应体是否应该按状态码改成预定义的 HTTP 模板。至此我们已经调好了这个实验所需变量，继续往下运行它。

现在 LitmusChaos 会搭好实验然后运行它；一旦开始注入混沌，我们就会看到服务的状态码发生变化。输出大致如下。

就是这样，我们已经向应用注入了 HTTP 混沌。实验通过了，因为我们没有指定任何校验条件；这一点可以用 probe 来做。

实验完成图

## 小结

通过本文，我们理解了 HTTP 混沌实验在内部如何工作，然后讨论了当前可用的 HTTP 混沌实验类型。接着我们向一个示例 NGINX 服务注入了 HTTP Status Code 实验，并看到了实验的实际运行。在后续的教程博客里，我还会讲如何运行其他 HTTP 实验。

你可以在 [*GitHub*](https://github.com/litmuschaos/litmus) 和 *Slack* 上加入 LitmusChaos 社区。社区非常活跃，会尽快解答问题。

希望你喜欢这段旅程、觉得这篇博客有意思。你可以在下方评论里留下问题或建议（也包括赞美）。

用 ⭐ 在我们的 [*Github*](https://github.com/litmuschaos/litmus) 上表达你的 ❤️。想了解更多关于 Litmus 的信息，看看 [Litmus 文档](https://docs.litmuschaos.io/)。谢谢！🙏

感谢阅读

Akash Shrivastava

Harness 软件工程师

[Linkedin](https://www.linkedin.com/in/avaakash/) | [Github](https://github.com/avaakash) | [Instagram](https://instagram.com/avaakash) | [Twitter](https://twitter.com/_avaakash_)

---

## 总结

- **原理只有一层**：proxy server 负责改内容，IPtables 负责把流量送到 proxy 手上。搞清楚这两件事，5 种实验的区别就退化成「proxy 改了响应的哪个字段」。
- **端口填错是最常见的失败原因**：`TARGET_SERVICE_PORT` 要填 Pod 级端口，不是 Service 端口；`PROXY_PORT` 默认 20000，冲突时改成空闲端口；`NETWORK_INTERFACE` 默认 `eth0`，多网卡环境要显式指定。
- **`TOXICITY` 是独立概率不是轮询**：50 意味着每个请求各有 50% 概率中招，短期内可能连续命中或连续不中，只有样本量足够大才收敛到 50%。写断言时不要假设「隔一个中一个」。
- **实验通过 ≠ 故障生效**：没有 probe 时实验一定会通过，因为它没有可校验的判据。要验证「业务确实受影响」，得配 probe 去检查状态码、延迟或错误率。
- **适用范围有限**：这套机制只改 Pod 内的 HTTP 流量，绕不过 mTLS 终止在 sidecar 的场景，也不适用于非 IP 层协议的故障（那要用网络层实验）。
