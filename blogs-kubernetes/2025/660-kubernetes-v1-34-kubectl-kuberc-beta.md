# Kubernetes v1.34：kubectl 1.34 开始可以试用用户偏好（kuberc）

> 原文标题：Kubernetes v1.34: User preferences (kuberc) are available for testing in kubectl 1.34
> 原文链接：https://kubernetes.io/blog/2025/08/28/kubernetes-v1-34-kubectl-kuberc-beta/
> 发布日期：2025-08-28

---

## 核心要点

- kubectl 的用户偏好文件 `kuberc` 在 v1.34 进入 beta 并**默认启用**：v1.33 时它还藏在 `KUBECTL_KUBERC` 环境变量后面。
- 文件默认从 kubeconfig 目录（`$HOME/.kube`）读取，也可用 `--kuberc` 选项或 `KUBERC` 环境变量指定路径。
- 两块能力：`defaults` 为内置命令的选项设置默认值，`aliases` 定义别名并可用 `prependArgs` / `appendArgs` 在参数前后插入固定内容。
- 命令行上显式给出的值优先于 `defaults` 里的默认值，例如 `kubectl delete --interactive=false`。
- 它与 kubeconfig 的职责不同：kuberc 只放偏好，不放集群地址、用户名或密码。

## 导读

每个重度使用 kubectl 的人都写过 shell alias，也都希望某些开关默认打开——但 shell 层面的做法没法跨机器、没法被 kubectl 自己理解。SIG-CLI 推动的 kuberc 把这件事收进了 kubectl 内部：用一个 YAML 文件描述默认选项和别名，格式和别的 Kubernetes 清单一样带 `apiVersion` 与 `kind`。本文用"默认开启交互式删除"和"定义 `gns` 别名"两个例子把语法讲完，最后给出调试手段与反馈渠道。

---

你有没有希望过能在 `kubectl` 里默认启用[交互式删除](https://kep.k8s.io/3895)？或者，你想要自定义别名，但不想[手工生成几百个](https://github.com/ahmetb/kubectl-aliases)？不用再找了。[SIG-CLI](https://git.k8s.io/community/sig-cli/) 一直在努力为 kubectl [加入用户偏好](https://kep.k8s.io/3104)，我们很高兴地宣布，作为 Kubernetes v1.34 发布的一部分，这项功能进入了 beta。

## 工作原理

完整的功能说明可以在[官方文档](https://kubernetes.io/docs/reference/kubectl/kuberc/)里找到，而这篇博客会回答文章开头提出的那两个问题。

在深入细节之前，先快速说说用户偏好文件长什么样、该放在哪里。默认情况下，`kubectl` 会在你的默认 [kubeconfig](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/) 目录（即 `$HOME/.kube`）里找 `kuberc` 文件。你也可以用 `--kuberc` 选项或 `KUBERC` 环境变量来指定这个位置。

和每个 Kubernetes 清单一样，`kuberc` 文件也以 `apiVersion` 和 `kind` 开头：

```
apiVersion: kubectl.config.k8s.io/v1beta1
kind: Preference
# the user preferences will follow here
```

下图示意这个文件在一次调用中介入的位置：

![kuberc 在 kubectl 客户端进程内生效：先匹配内置命令并展开别名，再注入默认值，最后用改写后的参数发起请求。](/images/posts/kubernetes/660-kubernetes-v1-34-kubectl-kuberc-beta/01-kuberc-pipeline.svg)

### 默认值

先从为 `kubectl` 命令选项设置默认值开始。我们的目标是始终使用交互式删除，也就是让 `kubectl delete` 的 `--interactive` 选项默认为 `true`。在 `kuberc` 文件里加上下面这段即可：

```
defaults:
- command: delete
  options:
  - name: interactive
    default: "true"
```

在上面的例子里，我引入了 `defaults` 段，它允许用户为 `kubectl` 选项定义默认值。这里我们把 `kubectl delete` 的 interactive 选项默认设为 `true`。如果用户显式提供了别的值，比如 `kubectl delete --interactive=false`，这个默认值就会被覆盖——显式选项优先。

SIG-CLI 另一个强烈推荐的默认项是使用 [Server-Side Apply](https://kubernetes.io/docs/reference/using-api/server-side-apply/)。要做到这一点，在偏好文件里加上这段：

```
# continuing defaults section
- command: apply
  options:
  - name: server-side
    default: "true"
```

### 别名

定义别名的能力让我们在敲命令时省下宝贵的时间。我敢打赌你多半为 `kubectl` 定义过一个别名，因为敲七个字母确实比只按一个 `k` 要久。

正因如此，在我们决定实现用户偏好时，定义别名的能力和默认值一样是必备项。要为任何内置命令定义别名，在 `kuberc` 文件里加上这段：

```
aliases:
- name: gns
  command: get
  prependArgs:
   - namespace
  options:
   - name: output
     default: json
```

上面内容不少，我来拆解一下。首先，我们引入了一个新段落：`aliases`。这里定义了一个新别名 `gns`，它映射到 `get` 命令。接着，我们定义了会被插入到命令名之后的参数（`namespace` 这个资源）。另外，我们还为这个别名设置了 `--output=json` 选项。`options` 块的结构与 `defaults` 段里的完全一致。

你可能注意到了，我们引入了一个前置参数的机制，并且想知道有没有对应的追加设置（换句话说，把内容加到命令末尾，位于用户提供的参数之后）。这可以通过 `appendArgs` 块实现，如下所示：

```
# continuing aliases section
- name: runx
  command: run
  options:
    - name: image
      default: busybox
    - name: namespace
      default: test-ns
  appendArgs:
    - --
    - custom-arg
```

这里我们引入了另一个别名：`runx`，它调用 `kubectl run` 命令，传入预设了值的 `--image` 和 `--namespace` 选项，并在调用末尾追加 `--` 和 `custom-arg`。

> 💡 **译注**：为什么 kuberc 要独立于 kubeconfig，而不干脆塞进同一个文件？因为两者的生命周期和机密级别不同。kubeconfig 里常有集群证书、token、exec 插件配置，通常按"敏感文件"管理、可能由云厂商工具生成或覆盖；kuberc 只是一份纯本地的个人习惯，可以随手提交到 dotfiles 仓库。把偏好拆出来，也避免了 `kubectl config` 系列命令重写文件时把你的默认值和别名弄丢。

## 调试

我们希望 kubectl 的用户偏好能为用户打开新的可能性。任何时候有疑问，都可以带着更高的日志等级运行 `kubectl`。在 `-v=5` 时，你应该能拿到这个特性所有可能的调试信息，这在报问题时非常关键。

想了解更多，我建议读一读[官方文档](https://kubernetes.io/docs/reference/kubectl/kuberc/)和[实际的提案](https://git.k8s.io/enhancements/keps/sig-cli/3104-introduce-kuberc/README.md)。

## 参与其中

kubectl 用户偏好特性已经进入 beta，我们非常想听到你的反馈。我们很想知道你喜欢它哪一点、你希望它解决哪些问题。欢迎加入 [SIG-CLI 的 Slack 频道](https://kubernetes.slack.com/archives/C2GL57FJ4)，或者向 [kubectl 仓库](https://git.k8s.io/kubectl/)提 issue。你也可以参加我们的[社区例会](https://git.k8s.io/community/sig-cli/#meetings)，会议每两周的周三举行，来把你的故事讲给我们听。

## 总结

- **kuberc 是 kubectl 首次拥有官方支持的"个人配置层"**，比 shell alias 的好处是可移植、可被 kubectl 自身感知，也比 kubeconfig 更安全地承载个人习惯。
- **`defaults` 与 `aliases` 共用同一套 `options` 结构**，学一遍语法就能覆盖两种用法，这是这个设计里成本最低的部分。
- **优先级是显式 > 默认**，所以 `defaults` 不会变成"悄悄改变行为"的陷阱：脚本里写死的参数永远赢。
- **`prependArgs` / `appendArgs` 让别名能表达完整命令形态**，不只是同义词替换；`runx` 例子里末尾追加 `--` 就是为后续自定义参数留出边界。
- **beta 意味着默认启用**：升级到 1.34 后 `$HOME/.kube/kuberc` 会被自动读取，如果团队里有共享的 `$HOME`（比如 CI 镜像），要留意这份文件是否被意外继承。
