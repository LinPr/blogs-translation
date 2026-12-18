# Kubernetes 1.27：使用 Kubelet API 查询节点日志

> 原文标题：Kubernetes 1.27: Query Node Logs Using The Kubelet API
> 原文链接：https://kubernetes.io/blog/2023/04/21/node-log-query-alpha/
> 发布日期：2023-04-21
> 原文作者：Aravindh Puthiyaparambil (Red Hat)

---

## 核心要点

- Kubernetes 1.27 引入 `Node log query` 特性：管理员可以用 `kubectl` 直接查看节点上系统服务的日志，不必再 SSH / RDP 登录机器。
- 实现方式是在 kubelet 已有的 `/var/log/` 查看端点之外加一层 shim：Linux 上调用 `journalctl`，Windows 上调用 `Get-WinEvent`。
- 启用需要同时打开 `NodeLogQuery` feature gate，以及 kubelet 的 `enableSystemLogHandler` 与 `enableSystemLogQuery` 两项配置。
- 权限上需要 `nodes/proxy` 的 **get** 与 **create**；该权限同时也能用来在节点上任意容器内执行命令，授权必须谨慎。
- 探测有优先级：先查操作系统原生日志器，拿不到再依次尝试 `/var/log/<service>`、`/var/log/<service>.log`、`/var/log/<service>/<service>.log`。

## 导读

排查节点级故障时最尴尬的一步是：Pod 状态全是 Running，服务却不可用——问题出在节点上，而节点日志只能靠 SSH。`Node log query` 把这个入口搬进了 `kubectl`，对 Windows 节点尤其有价值，因为那里「节点 Ready 但容器起不来」的 CNI 类故障几乎无法从 Pod 状态看出来。它没有发明新的日志协议，只是把 kubelet 早就存在的 `/var/log/` 端点接到了 `journalctl` 与 `Get-WinEvent` 上，并复用了它们的过滤参数。代价是一个需要格外小心的 RBAC 副作用。

---

Kubernetes 1.27 引入了一个叫 *Node log query* 的新特性，可以查看节点上运行中的服务的日志。

## 它解决了什么问题？

集群管理员在调试节点上运行异常的服务时会遇到麻烦。他们通常必须通过 SSH 或 RDP 登录节点，才能查看服务日志来定位问题。*Node log query* 特性允许集群管理员用 *kubectl* 查看日志，从而帮助解决这个场景。这一点在 Windows 节点上尤其有用——那里的典型问题是节点已进入 Ready 状态，但容器因为 CNI 配置错误等原因起不来，而这些原因很难通过查看 Pod 状态识别出来。

下图展示了一次节点日志查询经过的路径：

![kubectl 的原始请求经 kube-apiserver 的 node proxy 反向代理到 kubelet，kubelet 再 shell out 到宿主机的 journalctl 或 Get-WinEvent，把过滤后的日志原路返回。](/images/posts/kubernetes/504-node-log-query-alpha/01-flow.svg)

## 它是怎么工作的？

kubelet 本来就有一个可通过 node proxy 端点访问的 `/var/log/` 查看器。该特性在这个端点之上补充了一层 shim，在 Linux 节点上 shell out 到 `journalctl`，在 Windows 节点上 shell out 到 `Get-WinEvent` cmdlet。随后它使用这些命令已有的过滤能力来过滤日志。kubelet 还会用启发式规则获取日志：如果用户不清楚某个系统服务是把日志写入文件还是交给原生系统日志器，启发式规则会先检查操作系统的原生日志器，如果不可用，再依次尝试从 `/var/log/<servicename>`、`/var/log/<servicename>.log` 或 `/var/log/<servicename>/<servicename>.log` 获取日志。

在 Linux 上，我们假定服务日志可以通过 journald 获取，并且 `journalctl` 已安装。在 Windows 上，我们假定服务日志可以在 application log provider 中获取。另请注意，只有在你有相应授权时才能获取节点日志（在 RBAC 中，即对 `nodes/proxy` 的 **get** 与 **create** 权限）。

#### 警告：

授予 `nodes/proxy` 权限（哪怕只是 **get** 权限）同时也授权访问一些强大的 kubelet API，这些 API 可以用来在节点上任何运行中的容器里执行命令，因此请谨慎管理这些权限。更多信息见 [Kubelet authentication/authorization](https://kubernetes.io/docs/reference/access-authn-authz/kubelet-authn-authz/#get-nodes-proxy-warning)。

*（这条警告是 2026 年初补进文章的）*

> 💡 **译注**：为什么这条 2026 年才补的警告值得单独记住？因为 `nodes/proxy` 是一个典型的「权限放大」入口：你以为自己只是给了一个「看日志」的权限，实际交出去的是 kubelet 的完整代理通道——kubelet 的 `/exec`、`/run` 等端点都挂在同一个 `nodes/proxy` 之下，拿到它就等于拿到了在节点上任意容器里执行命令的能力。这正是官方文档要为这一个子资源单独写警告的原因。实践建议：不要让人长期持有该权限，需要时用带过期时间的短期凭据（例如 `kubectl create token` 生成的 token）临时获取，或者干脆用日志采集系统代替直连 kubelet。

## 我要怎么用？

要使用该特性，确保该节点的 `NodeLogQuery` [feature gate](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/) 已启用，并且 kubelet 配置项 `enableSystemLogHandler` 和 `enableSystemLogQuery` 都设为 true。之后你就可以查询所有节点、或其中一部分节点的日志。下面是从某个节点获取 kubelet 服务日志的例子：

```
# Fetch kubelet logs from a node named node-1.example
kubectl get --raw "/api/v1/nodes/node-1.example/proxy/logs/?query=kubelet"
```

你还可以进一步过滤查询来缩小结果范围：

```
# Fetch kubelet logs from a node named node-1.example that have the word "error"
kubectl get --raw "/api/v1/nodes/node-1.example/proxy/logs/?query=kubelet&pattern=error"
```

在 Linux 节点上，你也可以获取 `/var/log/` 下的文件：

```
kubectl get --raw "/api/v1/nodes/<insert-node-name-here>/proxy/logs/?query=/<insert-log-file-name-here>"
```

所有可用选项请阅读[文档](https://kubernetes.io/docs/concepts/cluster-administration/system-logs/#log-query)。

> 💡 **译注**：注意这里用的是 `kubectl get --raw`，而不是某种新的子命令。这意味着返回的是一段**未解析的原始响应体**——它就是纯文本日志，不会经过 kubectl 的表格化处理。这也解释了为什么过滤参数要写在 URL 的 query string 里（`query=`、`pattern=`）：kubelet 把请求原样转成 `journalctl` 的参数，参数名由 kubelet 定义，而不是由 kubectl 的参数解析器定义。

## 我能帮什么忙？

请试用该特性，并通过提交 GitHub issue 反馈，或者在 Kubernetes Slack 的 [#sig-windows](https://kubernetes.slack.com/archives/C0SJ4AFB7) 频道、SIG Windows [邮件列表](https://groups.google.com/g/kubernetes-sig-windows)联系我们。

---

## 总结

- **它把「登机器」变成「走 API」**：日志查询从此受 RBAC、审计日志和网络策略约束，而不是依赖谁能拿到 SSH 私钥。
- **Windows 是主要受益方**：Linux 上你多少还能 SSH 进节点，Windows 节点的 RDP 门槛与 CNI 故障的隐蔽性让这个特性价值更明显。
- **前提条件有两个层面**：feature gate 管 API 是否暴露，kubelet 的两个配置项管实现是否就绪，缺一不可。
- **日志来源靠启发式探测**：原生日志器优先，文件路径兜底；如果两处都没有，查询会返回空而不是回退到别处，排查时先确认日志实际落在哪儿。
- **授权风险大于功能风险**：`nodes/proxy` 不只是「看日志」，它等于 kubelet 的管理通道，务必按最小权限和短期授权来管。
