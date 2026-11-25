# Kubernetes v1.33：镜像拉取策略终于变成你一直以为的样子

> 原文标题：Kubernetes v1.33: Image Pull Policy the way you always thought it worked!
> 原文链接：https://kubernetes.io/blog/2025/05/12/kubernetes-v1-33-ensure-secret-pulled-images-alpha/
> 发布日期：2025-05-12
> 原文作者：Ben Petersen（Microsoft）、Stanislav Láznička（Microsoft）

---

## 核心要点

- 存在十年之久的 [issue 18787](https://github.com/kubernetes/kubernetes/issues/18787) 在 v1.33 得到 alpha 阶段的修复：`imagePullPolicy: IfNotPresent` 复用了本地镜像前，kubelet 现在会先校验 Pod 的凭据。
- 此前的漏洞是：任何一个被调度到该节点的 Pod，即使从未提供过凭据，也能运行别的 Pod 拉下来的私有镜像。
- 校验依据是节点上的文件缓存：比对凭据的 hash 或凭据来源 Secret，二者其一命中即允许复用；同一来源的 Pod 不必重复认证，secret 轮换后仍然有效。
- `Never` 同样受约束——镜像在本地也要提供可校验的凭据；`Always` 行为不变，仍走仓库认证。
- 通过 kubelet 的 `KubeletEnsureSecretPulledImages` feature gate 启用；后续计划与 Projected SA token 集成、加基准测试、加内存缓存、支持凭据过期。

## 导读

`IfNotPresent` 的字面意思是「本地有就不拉」，但过去十年它的实际行为是「本地有就直接用」——不管你凭什么身份拿到这份镜像的。同节点上一个无关 Pod 拉下的私有镜像，可以被另一个从未提供过任何凭据的 Pod 直接复用。v1.33 的 alpha 特性在复用之前插入了一次凭据校验，把「在不在」变成「有没有资格」。这篇由 SIG Auth 与 SIG Node 合写的文章用一个两 Pod 的场景讲清了漏洞，再用一份节点上的文件缓存解释了修复为什么不会带来明显的性能代价。

---

Kubernetes 里有些事是反直觉的，`imagePullPolicy` 的行为可能就是其中之一。Kubernetes 的一切都围绕运行 Pod，但得知「限制 Pod 访问已认证镜像」这件事上存在一个长达十多年的注意事项——以 [issue 18787](https://github.com/kubernetes/kubernetes/issues/18787) 的形式存在——可能会让你觉得奇怪。能解决一个十年老 issue，这是个令人兴奋的版本。

#### 说明：

在这篇博客中，「pod credentials」一词会频繁出现。在此语境下，该术语泛指 Pod 可用于对容器镜像拉取进行认证的认证材料。

## IfNotPresent，哪怕我本不该拥有它

问题的要点是：`imagePullPolicy: IfNotPresent` 策略一直严格按字面执行，仅此而已。我们来设定一个场景。首先，*Namespace X* 中的 *Pod A* 被调度到 *Node 1*，它需要从私有仓库拉取 *image Foo*。作为镜像拉取的认证材料，该 Pod 在 `imagePullSecrets` 中引用了 *Secret 1*。*Secret 1* 包含从该私有仓库拉取所需的凭据。Kubelet 会使用 *Pod A* 所提供的 *Secret 1* 中的凭据，从仓库拉取 *container image Foo*。这是预期（且安全）的行为。

但接下来事情就变得微妙了。如果 *Namespace Y* 中的 *Pod B* 恰好也被调度到 *Node 1*，就会发生意料之外（且可能不安全）的事。*Pod B* 可能引用同一个私有镜像，并指定 `IfNotPresent` 拉取策略。*Pod B* 在 `imagePullSecrets` 中并未引用 *Secret 1*（在我们的场景里，它没有引用任何 secret）。当 Kubelet 尝试运行该 Pod 时，它会遵循 `IfNotPresent` 策略。Kubelet 看到 *image Foo* 已存在于本地，于是把 *image Foo* 提供给 *Pod B*。*Pod B* 得以运行该镜像，尽管它一开始并没有提供授权其拉取该镜像的凭据。

*（原文此处配图：Using a private image pulled by a different pod）*

虽然 `IfNotPresent` 在 *image Foo* 已存在于节点上时不应该再拉取它，但「允许所有调度到该节点的 Pod 访问此前已拉取的私有镜像」是一种不正确的安全姿态。这些 Pod 从一开始就没有被授权拉取该镜像。

## IfNotPresent，但只有在我本应拥有它时才行

在 Kubernetes v1.33 中，我们——SIG Auth 与 SIG Node——终于开始着手解决这个（非常古老的）问题，并把校验做对了！基本的预期行为没有改变。如果镜像不存在，Kubelet 会尝试拉取镜像，每个 Pod 提供的凭据会用于这项任务。这与 1.33 之前的行为一致。

如果镜像已存在，Kubelet 的行为就变了。Kubelet 现在会先校验 Pod 的凭据，然后才允许该 Pod 使用该镜像。

在修订该特性时，性能与服务稳定性一直被纳入考量。使用同一凭据的 Pod 不需要重新认证。当多个 Pod 的凭据来自同一个 Kubernetes Secret 对象时同样如此，即便凭据发生了轮换。

{{< figure src="/images/posts/kubernetes/642-kubernetes-v1-33-ensure-secret-pulled-images-alpha/01-ifnotpresent.svg" caption="同一台节点、同一个私有镜像，两种情况的分野只在于「是否校验凭据」：左边是 v1.32 及之前，右边是 v1.33 的 alpha 行为。" >}}

## Never 拉取，但授权后可以使用

`imagePullPolicy: Never` 选项不会获取镜像。然而，如果容器镜像已存在于节点上，任何尝试使用该私有镜像的 Pod 都必须提供凭据，且这些凭据需要通过校验。

使用同一凭据的 Pod 不需要重新认证。没有提供过「此前成功拉取该镜像所用凭据」的 Pod，将不被允许使用该私有镜像。

## Always 拉取，前提是已授权

`imagePullPolicy: Always` 一直按预期工作。每次请求镜像时，请求都会发往仓库，由仓库执行认证检查。

过去，通过 Pod 准入强制使用 `Always` 拉取策略，是确保私有容器镜像不被节点上其他 Pod 复用的唯一办法。

幸运的是，这种做法在性能上还算过得去：只拉取镜像 manifest，而不是镜像本身。但仍有成本和风险。在新一轮发布、扩容或 Pod 重启期间，提供该镜像的镜像仓库必须在线以完成认证检查，这就把镜像仓库放到了集群内服务稳定性的关键路径上。

> 💡 **译注**：这一段解释了为什么这次修复值得关注：过去要避免镜像被「白嫖」，唯一手段是把 `imagePullPolicy` 强制改成 `Always`，代价是每次启动都要访问仓库——仓库一旦抖动，集群里所有重启的 Pod 都跟着卡住。v1.33 的做法把「授权校验」和「访问仓库」解耦：多数情况下只需读一次节点上的本地记录，仓库也就不必再站在关键路径上。

## 这一切如何工作

该特性基于每台节点上都存在的、持久化的文件缓存。以下是对其工作原理的简化描述。完整版本请见 [KEP-2535](https://kep.k8s.io/2535)。

首次请求某个镜像的过程是这样的：

1. 一个从私有仓库请求镜像的 Pod 被调度到某个节点。
2. 该镜像在节点上不存在。
3. Kubelet 记录下「打算拉取该镜像」的意图。
4. Kubelet 从 Pod 作为 image pull secret 引用的 Kubernetes Secret 中取出凭据，并用它们从私有仓库拉取镜像。
5. 镜像成功拉取后，Kubelet 记录下这次成功拉取。该记录包含所用凭据的细节（以 hash 形式）以及这些凭据来自哪个 Secret。
6. Kubelet 删除最初的「意图」记录。
7. Kubelet 保留成功拉取的记录以供后续使用。

当之后调度到同一节点的 Pod 请求此前拉取过的私有镜像时：

1. Kubelet 检查新 Pod 为本次拉取提供的凭据。
2. 如果这些凭据的 hash，或凭据的来源 Secret，与该镜像此前成功拉取记录中的 hash 或来源 Secret 匹配，则允许该 Pod 使用此前拉取的镜像。
3. 如果这些凭据或其来源 Secret 在该镜像的成功拉取记录中找不到，Kubelet 将尝试用这些新凭据向远程仓库发起拉取请求，从而触发授权流程。

{{< figure src="/images/posts/kubernetes/642-kubernetes-v1-33-ensure-secret-pulled-images-alpha/02-verify-loop.svg" caption="节点上的凭据校验闭环：意图记录先落盘，成功拉取后换成带凭据 hash 与来源 Secret 的记录；后续 Pod 命中即复用，未命中则回源认证一次。" >}}

## 试用

我们在 Kubernetes v1.33 中交付了该特性的 alpha 版本。想试一试，请为你的 1.33 Kubelet 启用 `KubeletEnsureSecretPulledImages` feature gate。

你可以在 Kubernetes 官方文档的[镜像概念页](/docs/concepts/containers/images/#ensureimagepullcredentialverification)了解该特性及额外可选配置。

## 下一步

在未来的版本中，我们将：

1. 让该特性与 [Projected service account tokens for Kubelet image credential providers](https://kep.k8s.io/4412) 协同工作，后者增加了一种新的、工作负载专属的镜像拉取凭据来源。
2. 编写基准测试套件，衡量该特性的性能，并评估未来任何改动的影响。
3. 实现内存缓存层，从而不必为每个镜像拉取请求都读取文件。
4. 支持凭据过期，从而强制此前已校验过的凭据重新认证。

## 如何参与

[阅读 KEP-2535](https://kep.k8s.io/2535) 是深入理解这些改动的好办法。

如果你有兴趣进一步参与，请在 Kubernetes Slack 的 [#sig-auth-authenticators-dev](https://kubernetes.slack.com/archives/C04UMAUC4UA) 频道联系我们（邀请链接见 <https://slack.k8s.io/>）。也欢迎参加每两周一次的 [SIG Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md#meetings)，会议在隔周的周三举行。

---

## 总结

- **这个 bug 的本质是「状态被跨权限边界复用」**：镜像是一份落在节点上的共享缓存，而授权是每个 Pod 各自的。`IfNotPresent` 只检查了缓存是否存在，没检查调用者是否有权访问，于是缓存变成了权限绕过通道。
- **修复思路是给缓存加「来源标记」**：成功拉取的记录不只记「拉过」，还记「谁拉的」——凭据 hash 与来源 Secret。后续校验就是比对这两个值，逻辑简单，但足以区分「同一身份」与「碰巧在同一节点」。
- **性能考虑体现在「不重复认证」**：同凭据、同 Secret 的 Pod 直接命中记录，不访问仓库。这也是它可能替代「强制 Always」这一 workaround 的关键——把仓库从关键路径上摘下来。
- **`Never` 也被覆盖了，容易漏读**：很多人以为只有 `IfNotPresent` 行为变了。`Never` 的语义现在是「不拉取，但必须证明你有权使用本地镜像」，这对靠预置镜像做离线部署的环境有直接影响。
- **alpha 的边界要清楚**：仍是文件读取（尚无内存缓存）、不支持凭据过期、与 Projected SA token 的联动未完成。凭据一旦被记录且未过期，长期有效——所以「轮换 secret 就能撤销访问」在当前阶段并不成立。
- 一句话：v1.33 让 `IfNotPresent` 的语义终于配得上它的名字——不是「本地有没有」，而是「你该不该有」。
