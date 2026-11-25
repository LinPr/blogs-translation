# Kubernetes v1.35：通过 kuberc 新增的 exec 插件 allowList 限制 kubeconfig 能调起的可执行文件

> 原文标题：Kubernetes v1.35: Restricting executables invoked by kubeconfigs via exec plugin allowList added to kuberc
> 原文链接：https://kubernetes.io/blog/2026/01/09/kubernetes-v1-35-kuberc-credential-plugin-allowlist/
> 发布日期：2026-01-09
> 原文作者：Peter Engelbert（Microsoft）、Ben Petersen（Microsoft）

---

## 核心要点

- `kubectl` 的 `users[n].exec.command` 会以调用者的完整权限执行任意可执行文件，包括 shell 脚本，而用户往往并不知道自己的 kubeconfig 里写了什么。
- Kubernetes 1.35 把凭据插件策略与白名单作为 **beta** 特性引入，无需特性门控，`client-go` 的所有客户端和 `kubectl` 都能用。
- 不写新字段时行为完全不变（所有插件放行）；显式写 `credentialPluginPolicy: AllowAll` 才是推荐写法。
- 三种策略：`AllowAll`、`Allowlist`（配 `credentialPluginAllowlist`）、`DenyAll`——把策略设成 `DenyAll` 是查明自己到底在用哪些插件的最快办法。
- 白名单条目目前只有 `name` 一个字段；只写 basename 时通过 `exec.LookPath` 解析，**不支持通配符**，写全路径更严格也更推荐。
- 后续计划加入校验和（sha256）与签名校验，让「路径对」升级成「文件内容也对」。

## 导读

这是一篇安全向的版本特性说明：`kubectl` 会执行 kubeconfig 里指定的凭据插件，而 kubeconfig 经常是下载或自动生成的——如果生成链路被投毒，攻击者就能借它在你的机器上跑任意代码。1.35 给的解法是让用户在本地的 `kuberc` 里声明「允许跑哪些插件」，策略分全放行、白名单、全拒绝三档。文章的重点是从零到有的配置顺序，以及白名单为什么建议写全路径。

---

你是否知道，`kubectl` 能在你不知情的情况下，以调用者的完整权限运行任意可执行文件——包括 shell 脚本？每当你下载或自动生成一个 `kubeconfig`，其中的 `users[n].exec.command` 字段就可以指定一个可执行文件，让它代你去获取凭据。别误会，这是个非常棒的特性，它让你可以用外部身份提供方完成集群认证。但问题也很明显：你清楚自己的 `kubeconfig` 到底在你的系统上运行了哪些可执行文件吗？你信任生成这份 `kubeconfig` 的那条流水线吗？如果生成 kubeconfig 的代码遭遇了供应链攻击，或者生成流水线被入侵，攻击者完全可以通过让 `kubeconfig` 运行任意代码，在你的机器上干些见不得人的事。

为了让用户对自己系统上跑什么有更多控制权，[SIG-Auth](https://git.k8s.io/community/sig-auth) 和 [SIG-CLI](https://git.k8s.io/community/sig-cli) 在 Kubernetes 1.35 中把凭据插件策略与白名单作为 beta 特性加入。所有使用 `client-go` 库的客户端都可以通过填充 REST config 上的 [ExecProvider.PluginPolicy](https://github.com/kubernetes/client-go/blob/master/tools/clientcmd/api/types.go#L290) 结构体来使用它。为了扩大这项改动的影响面，Kubernetes v1.35 还让你不必写一行应用代码就能管理它：在 `kuberc` 配置文件中加入 `credentialPluginPolicy` 和 `credentialPluginAllowlist` 两个字段，就能让 `kubectl` 强制执行该策略与白名单。加上其中一个或两个字段，就会限制 `kubectl` 允许执行哪些凭据插件。

## 工作方式

关于该功能的完整描述见 kuberc 的[官方文档](/docs/reference/kubectl/kuberc/)，本文只简要介绍这几个新的安全开关。新特性处于 beta 阶段，使用时不需开启任何特性门控。

下面这个例子最简单：干脆不写新字段。

```
apiVersion: kubectl.config.k8s.io/v1beta1
kind: Preference
```

这会让 `kubectl` 保持一贯的行为，所有插件都被允许。

下一个例子功能上完全相同，但更显式，因此如果这正是你想要的效果，推荐这么写：

```
apiVersion: kubectl.config.k8s.io/v1beta1
kind: Preference
credentialPluginPolicy: AllowAll
```

如果你*不清楚*自己有没有在用 exec 凭据插件，可以试着把策略设为 `DenyAll`：

```
apiVersion: kubectl.config.k8s.io/v1beta1
kind: Preference
credentialPluginPolicy: DenyAll
```

如果你*确实*在用凭据插件，很快就会弄清 `kubectl` 到底想执行什么，并报出类似下面这样的错误。

> Unable to connect to the server: getting credentials: plugin "cloudco-login" not allowed: policy set to "DenyAll"

如果报错信息不足以让你定位问题，下次执行命令时把日志详细程度调高。例如：

```
# 如果问题仍然不清楚，可以调高或调低 verbosity
kubectl get pods --verbosity 5
```

### 选择性放行插件

如果你日常工作就需要 `cloudco-login` 插件呢？这就是策略的第三个选项 `Allowlist` 的用途。要放行某个特定插件，把策略设为白名单并加上 `credentialPluginAllowlist`：

```
apiVersion: kubectl.config.k8s.io/v1beta1
kind: Preference
credentialPluginPolicy: Allowlist
credentialPluginAllowlist:
  - name: /usr/local/bin/cloudco-login
  - name: get-identity
```

你会注意到白名单里有两个条目：一个用完整路径指定，另一个 `get-identity` 只是 basename。当你只写 basename 时，完整路径会通过 `exec.LookPath` 查找，而它不会展开 glob、也不处理通配符。目前不支持通配符匹配。两种形式（basename 和完整路径）都可以接受，但完整路径更好，因为它进一步收窄了允许运行的可执行文件范围。

下图展示了三档策略的分岔关系，以及它们与 kubeconfig 中 `exec.command` 的关系。

{{< figure src="/images/posts/kubernetes/700-kubernetes-v1-35-kuberc-credential-plugin-allowlist/01-policy-decision.svg"
    caption="kuberc 中的凭据插件策略：kubeconfig 声明要跑哪个插件，kuberc 决定这个插件是否被允许；AllowAll 等价于旧行为，DenyAll 可直接用来盘点自己在用哪些插件。" >}}

> 💡 **译注**：为什么要把这个开关放在 `kuberc` 而不是 `kubeconfig` 里？因为威胁模型的方向正好相反。`kubeconfig` 是**被信任的对象**，却常常来自下载或自动生成，攻击者能改它；`kuberc` 是用户本地的偏好文件，攻击者改不到。把「允许什么」写在一个攻击者触不到的地方，才能真正约束住 `kubeconfig` 里那个 `exec.command`。这也解释了为什么策略默认是全放行——先保证升级不破坏现有用户，再让在意安全的人主动收紧。

### 后续增强

目前白名单条目只有一个字段 `name`。未来我们（Kubernetes SIG CLI）希望加入其他约束条件。一个看起来有用的想法是校验和验证，例如只有当某个可执行文件的 sha256 为 `b9a3fad00d848ff31960c44ebb5f8b92032dc085020f857c98e32a5d5900ff9c` **且**它位于路径 `/usr/bin/cloudco-login` 时才允许运行。

另一种可能是只允许由一组受信任签名密钥中某一把签过名的可执行文件。

## 参与进来

凭据插件策略仍在开发中，我们非常希望听到你的反馈。我们很想了解你喜欢它哪些地方、希望它解决什么问题。或者，如果你有余力贡献上面提到的某项增强，那会是开始为 Kubernetes 做贡献的好切入点。欢迎在 Slack 上加入讨论：

- [#sig-cli](https://kubernetes.slack.com/archives/C2GL57FJ4)，
- [#sig-auth](https://kubernetes.slack.com/archives/C0EN96KUY)。

---

## 总结

- **风险来源**：`kubectl` 会以你的权限执行 kubeconfig 指定的凭据插件；kubeconfig 又多来自下载或自动生成，因此生成链路被投毒就等于本机被任意代码执行。
- **控制点选择**：策略写在用户本地的 `kuberc` 里，而不是可能被篡改的 kubeconfig 里，这是整个设计成立的前提。
- **落地方式**：`credentialPluginPolicy` 取 `AllowAll` / `Allowlist` / `DenyAll`，配合 `credentialPluginAllowlist` 使用；两个字段都不写 = 旧行为，升级不会破坏现有环境。
- **排查技巧**：不确定自己在用哪些凭据插件时，先设 `DenyAll` 跑一遍，报错会直接把插件名打出来，再加白名单。
- **写全路径**：白名单里的 basename 走 `exec.LookPath` 且不支持通配符，写完整路径能同时锁住文件名和位置。
- **已知缺口**：条目目前只认路径，不校验文件内容；sha256 与签名校验还在计划中，在此之前「路径没变但二进制被替换」仍然拦不住。
