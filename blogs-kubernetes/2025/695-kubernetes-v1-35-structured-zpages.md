# Kubernetes 1.35：z-pages 端点支持版本化 API 的结构化输出

> 原文标题：Kubernetes 1.35: Enhanced Debugging with Versioned z-pages APIs
> 原文链接：https://kubernetes.io/blog/2025/12/31/kubernetes-v1-35-structured-zpages/
> 发布日期：2025-12-31
> 原文作者：Richa Banker（Google）、Han Kang（Google）

---

## 核心要点

- Kubernetes 1.35 为 `/statusz` 和 `/flagz` 两个调试端点增加带版本的结构化 JSON 响应；不指定 `Accept` 头时行为与 1.34 完全一致。
- 请求头形如 `Accept: application/json;v=v1alpha1;g=config.k8s.io;as=Statusz`——版本、API 组、资源名都写在头里，端点路径不变。
- `/statusz` 返回 `startTime`、`uptimeSeconds`、`goVersion`、`binaryVersion`、`emulationVersion` 与可用调试路径；`/flagz` 返回全部命令行参数及其值（机密值已脱敏）。
- 两个端点分别依赖 `ComponentStatusz` 与 `ComponentFlagz` 特性门控，在 1.35 中均为 Alpha。
- 访问权限限制在 `system:monitoring` 组内，与 `/healthz`、`/livez`、`/readyz` 同一套鉴权模型。
- 结构化输出让监控和 `diff` 工具不必再解析纯文本，但 Alpha 期间其 API 格式可能变化，官方不建议用于关键监控流程。

## 导读

z-pages 是控制面组件暴露的一组调试端点，从 1.32 起以 Alpha 形式存在，一直只能返回给人看的纯文本。1.35 补上的正是自动化工具最缺的那一环：内容协商。同一个 URL，带上 `Accept` 头就返回 `config.k8s.io/v1alpha1` 的 JSON，不带就还是原来的文本，两个世界互不打扰。本文交代了请求头怎么写、返回体里有什么、为什么把版本塞进 `Accept` 而不是路径里，以及 Alpha 阶段在安全和稳定性上的边界。

---

调试 Kubernetes 控制面组件向来不容易，尤其是当你需要快速了解某个组件的运行时状态、或者核对它的配置时。Kubernetes 1.35 增强了 z-pages 调试端点，让它们返回结构化、可被机器解析的响应，从而更容易构建工具、把排障流程自动化。

## 什么是 z-pages？

z-pages 是 Kubernetes 控制面组件暴露的一组特殊调试端点。它在 Kubernetes 1.32 中作为 Alpha 特性引入，为 `kube-apiserver`、`kube-controller-manager`、`kube-scheduler`、`kubelet` 和 `kube-proxy` 这类组件提供运行时诊断信息。之所以叫 z-pages，是因为约定用 `/*z` 这样的路径来暴露调试端点。

目前 Kubernetes 支持两个主要的 z-page 端点：

`/statusz`
:   展示组件的高层信息，包括版本信息、启动时间、运行时长（uptime）以及可用的调试路径。

`/flagz`
:   展示启动该组件时使用的全部命令行参数及其取值（机密值出于安全考虑会脱敏）。

对需要快速检查组件状态的人类运维者来说，这两个端点很有价值；但到目前为止，它们只返回纯文本，用程序解析起来很费劲。

## Kubernetes 1.35 带来了什么？

Kubernetes 1.35 为 `/statusz` 和 `/flagz` 都引入了结构化、带版本的响应。这项增强与既有的纯文本格式保持向后兼容，同时新增了对机器可读 JSON 响应的支持。

下图示意同一个端点如何靠 `Accept` 头在两种格式之间切换：

{{< figure src="/images/posts/kubernetes/695-kubernetes-v1-35-structured-zpages/01-content-negotiation.svg" caption="z-pages 的内容协商：不带 Accept 头返回原有纯文本，带上带版本的 Accept 头返回结构化 JSON，两者共享同一个 URL。" >}}

### 向后兼容的设计

新的结构化响应是**可选的（opt-in）**。不指定 `Accept` 头时，端点继续返回大家熟悉的纯文本格式：

```
$ curl --cert /etc/kubernetes/pki/apiserver-kubelet-client.crt \
  --key /etc/kubernetes/pki/apiserver-kubelet-client.key \
  --cacert /etc/kubernetes/pki/ca.crt \
  https://localhost:6443/statusz

kube-apiserver statusz
Warning: This endpoint is not meant to be machine parseable, has no formatting compatibility guarantees and is for debugging purposes only.

Started: Wed Oct 16 21:03:43 UTC 2024
Up: 0 hr 00 min 16 sec
Go version: go1.23.2
Binary version: 1.35.0-alpha.0.1595
Emulation version: 1.35
Paths: /healthz /livez /metrics /readyz /statusz /version
```

### 结构化 JSON 响应

要拿到结构化响应，需要带上相应的 `Accept` 头：

```
Accept: application/json;v=v1alpha1;g=config.k8s.io;as=Statusz
```

这样就会返回一份带版本的 JSON：

```
{
  "kind": "Statusz",
  "apiVersion": "config.k8s.io/v1alpha1",
  "metadata": {
    "name": "kube-apiserver"
  },
  "startTime": "2025-10-29T00:30:01Z",
  "uptimeSeconds": 856,
  "goVersion": "go1.23.2",
  "binaryVersion": "1.35.0",
  "emulationVersion": "1.35",
  "paths": [
    "/healthz",
    "/livez",
    "/metrics",
    "/readyz",
    "/statusz",
    "/version"
  ]
}
```

类似地，`/flagz` 也支持结构化响应，对应的请求头是：

```
Accept: application/json;v=v1alpha1;g=config.k8s.io;as=Flagz
```

响应示例：

```
{
  "kind": "Flagz",
  "apiVersion": "config.k8s.io/v1alpha1",
  "metadata": {
    "name": "kube-apiserver"
  },
  "flags": {
    "advertise-address": "192.168.8.4",
    "allow-privileged": "true",
    "authorization-mode": "[Node,RBAC]",
    "enable-priority-and-fairness": "true",
    "profiling": "true"
  }
}
```

> 💡 **译注**：这里用的是 HTTP 内容协商，只是把 Kubernetes 自己的约定塞进了 `Accept` 头：`v=` 是 API 版本，`g=` 是 API 组，`as=` 是「as」后面的资源类型名，所以 `as=Statusz` 对应 `kind: Statusz`。为什么不把版本写进 URL、做成 `/statusz/v1alpha1` 之类？因为 `/*z` 的路径约定是先定下来的，路径一旦带上版本，等于给每个版本新增一个端点，还得处理旧路径的存废；放进 `Accept` 头则让服务端在同一个 URL 上做协商，老客户端不带头的请求自然落到纯文本，零破坏。代价是这种 URL 用浏览器直接看永远是文本，想要 JSON 必须显式构造请求头。

## 结构化响应为什么重要

引入结构化响应打开了几个新的可能：

### 1. 自动化健康检查与监控

监控工具不再需要解析纯文本，可以直接提取特定字段。例如，你可以用程序检查某个组件是否正以预期之外的模拟版本运行，或者核对关键参数是否设置正确。

### 2. 更好的调试工具

开发者可以构建更精细的调试工具，用来对比多个组件的配置，或者追踪配置漂移（configuration drift）。有了结构化格式，`diff` 两份配置、或者校验组件是否以预期设置运行，都变得很简单。

### 3. API 版本化与稳定性

通过引入带版本的 API（从 `v1alpha1` 起步），我们给出了一条清晰的稳定化路径。随着特性成熟，我们会引入 `v1beta1`，最终引入 `v1`，让你对「工具不会因为未来 Kubernetes 版本而失效」这件事有底。

## 如何使用结构化 z-pages

### 前置条件

两个端点都需要开启特性门控：

- `/statusz`：开启 `ComponentStatusz` 特性门控
- `/flagz`：开启 `ComponentFlagz` 特性门控

### 示例：获取结构化响应

下面是用 `curl` 从 kube-apiserver 获取结构化 JSON 响应的例子：

```
# Get structured statusz response
curl \
  --cert /etc/kubernetes/pki/apiserver-kubelet-client.crt \
  --key /etc/kubernetes/pki/apiserver-kubelet-client.key \
  --cacert /etc/kubernetes/pki/ca.crt \
  -H "Accept: application/json;v=v1alpha1;g=config.k8s.io;as=Statusz" \
  https://localhost:6443/statusz | jq .

# Get structured flagz response
curl \
  --cert /etc/kubernetes/pki/apiserver-kubelet-client.crt \
  --key /etc/kubernetes/pki/apiserver-kubelet-client.key \
  --cacert /etc/kubernetes/pki/ca.crt \
  -H "Accept: application/json;v=v1alpha1;g=config.k8s.io;as=Flagz" \
  https://localhost:6443/flagz | jq .
```

#### 注意

上面的示例使用客户端证书认证，并通过 `--cacert` 校验服务端证书。如果你在测试环境中需要绕过证书校验，可以使用 `--insecure`（或 `-k`），但**绝不要**在生产环境这么做，那会让你暴露在中间人攻击之下。

## 需要注意的地方

### Alpha 阶段

结构化 z-page 响应在 Kubernetes 1.35 中是 **Alpha** 特性。这意味着：

- API 格式在后续版本中可能变化
- 这些端点的定位是调试，而不是生产环境的自动化
- 在它们进入 Beta 或 Stable 之前，应避免把关键监控流程建立在它们之上

### 安全与访问控制

z-pages 会暴露组件的内部信息，因此需要恰当的访问控制。以下是几个关键的安全考量：

**授权（Authorization）**：z-page 端点的访问权限被限制在 `system:monitoring` 组成员内，这与 `/healthz`、`/livez`、`/readyz` 等其他调试端点遵循同一套授权模型。这确保只有被授权的用户和 ServiceAccount 才能访问调试信息。如果你的集群使用 RBAC，可以通过给该组授予恰当的权限来管理访问。

**认证（Authentication）**：这些端点的认证要求取决于你集群的配置。除非集群开启了匿名认证，否则通常需要用认证机制（例如客户端证书）才能访问这些端点。

**信息泄露**：这些端点会暴露集群组件的配置细节，包括：

- 组件版本与构建信息
- 全部命令行参数及其取值（机密值已脱敏）
- 可用的调试端点

请只对可信的运维者和调试工具授予访问权限。避免把这些端点暴露给未授权用户，或者并不需要这一级别访问权限的自动化系统。

### 未来的演进

随着特性成熟，我们（Kubernetes SIG Instrumentation）预期会：

- 引入 API 的 `v1beta1` 版本，最终引入 `v1`
- 就响应 schema 收集社区反馈
- 根据用户需求，可能增加更多的 z-page 端点

## 动手试试

我们鼓励你在测试环境中体验结构化 z-pages：

1. 在控制面组件上开启 `ComponentStatusz` 与 `ComponentFlagz` 特性门控
2. 分别用纯文本和结构化格式查询这些端点
3. 写一个简单的工具或脚本，消费这些结构化数据
4. 把反馈分享给社区

## 了解更多

- [z-pages 文档](/docs/reference/instrumentation/zpages/)
- [KEP-4827: Component Statusz](https://github.com/kubernetes/enhancements/blob/master/keps/sig-instrumentation/4827-component-statusz/README.md)
- [KEP-4828: Component Flagz](https://github.com/kubernetes/enhancements/blob/master/keps/sig-instrumentation/4828-component-flagz/README.md)
- 在 Kubernetes Slack 的 [#sig-instrumentation](https://kubernetes.slack.com/archives/C20HH14P7) 频道加入讨论

## 参与进来

我们非常希望听到你的反馈！结构化 z-pages 特性是为了让 Kubernetes 更容易调试和监控。无论你是在构建内部工具、给开源项目做贡献，还是仅仅在探索这个特性，你的意见都会塑造 Kubernetes 可观测性的未来。

如果你有问题、建议，或者遇到了问题，请联系 SIG Instrumentation。你可以在 Slack 上找到我们，也可以参加我们的[社区例会](https://github.com/kubernetes/community/tree/master/sig-instrumentation)。

祝调试愉快！

---

## 总结

- **这是一次格式升级，不是端点新增**：URL 没变，`/statusz` 与 `/flagz` 依旧，变的只是「能不能按需返回 JSON」。因此它不会破坏任何现有的脚本或监控。
- **版本化体现在 `Accept` 头里**：`v=`、`g=`、`as=` 三个参数合起来唯一定位一个 API 资源，这与 Kubernetes 其他聚合 API 的内容协商方式保持一致；工具的兼容性判断应该看 `apiVersion`，而不是猜字段。
- **它解决的是「不用正则解析人类-readable 文本」**：`uptimeSeconds` 这类字段一旦被机器读取，就能做阈值告警；`emulationVersion` 之类的字段还能暴露版本偏移。
- **Alpha 的边界要守住**：格式可能变、定位是调试、不建议承载关键监控。真正要长期依赖，等 `v1beta1`。
- **权限面没有扩大，但风险面要注意**：`/flagz` 会吐出全部命令行参数，虽然机密值脱敏，参数组合本身仍可能透露集群架构信息，`system:monitoring` 组的成员范围值得定期复核。
