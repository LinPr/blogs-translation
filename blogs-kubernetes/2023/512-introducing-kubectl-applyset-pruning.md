# Kubernetes 1.27：更安全、更高性能的 kubectl apply 裁剪

> 原文标题：Kubernetes 1.27: Safer, More Performant Pruning in kubectl apply
> 原文链接：https://kubernetes.io/blog/2023/05/09/introducing-kubectl-applyset-pruning/
> 发布日期：2023-05-09
> 原文作者：Katrina Verey（independent）、Justin Santa Barbara（Google）

---

## 核心要点

- `kubectl apply --prune` 从 1.5 起就有，但旧实现从未显式记录「上一次 apply 了哪些对象」，只能靠动态发现反推集合，因此会漏删（对象泄漏）、误删（范围过大），对 CRD 兼容也差。
- 1.27 引入 **ApplySet** 的 Alpha 版裁剪实现：用一个*父*对象（parent）加标准化的 label/annotation 来精确标识成员集合。
- 启用方式只有两件事：设置环境变量 `KUBECTL_APPLYSET=true`，并在 `kubectl apply` 时同时加 `--prune` 与 `--applyset=<name>`。
- 父对象默认用 Secret；也可写成 `--applyset=configmaps/<name>` 用 ConfigMap，父对象不存在时 `kubectl` 会自动创建，自定义资源也能做父对象。
- ApplySet 同时是一份底层规范，生态工具可以在保留自己分组体系的前提下兼容这套元数据，避免被 `kubectl` 误改。

## 导读

`kubectl apply` 的声明式管理一直有个尾巴没收拾干净：怎么删掉「上次配置里有、这次配置里没了」的资源。1.5 时代加的 `--prune` 靠标签和动态发现去猜上次管过哪些对象，猜漏了就留下孤儿资源，猜宽了就把别人的对象删了。这篇短文介绍 1.27 的 Alpha 新实现 ApplySet：它要求把「成员集合」显式记录在一个父对象上，裁剪因此变成一次集合运算而不是一次猜测。文章很短，但给出了启用命令、父对象的选择方式，以及为什么这套设计对生态工具友好的理由。

---

用 `kubectl apply` 命令做声明式配置管理，是创建或修改 Kubernetes 资源的黄金标准做法。但它带来一个挑战：如何删除那些已不再需要的资源。Kubernetes 1.5 引入了 `--prune` 参数来应对这个问题，允许 `kubectl apply` 自动清理那些此前被 apply 过、如今已从当前配置中移除的资源。

遗憾的是，这套已有的 `--prune` 实现存在设计缺陷，既拖累了性能，也可能导致意料之外的行为。问题的根源在于：前一次 `apply` 操作并没有把它所施加的对象集合显式记录下来，于是只能依赖容易出错的动态发现。对象泄漏、对资源的意外过度选中（over-selection），以及对自定义资源有限的兼容性，都是这个实现比较突出的缺点。此外，它与 client-side apply 的耦合，也阻碍了用户升级到更优的 server-side apply 机制。

`kubectl` 1.27 版引入了一个重做过的裁剪实现的 Alpha 版本，用来解决上述问题。这个新实现基于一个称为 **ApplySet** 的概念，承诺更好的性能与安全性。

*ApplySet* 是一组与集群上某个*父*（parent）对象相关联的资源，通过标准化的 label 与 annotation 来标识和配置。额外的标准化元数据让它能精确识别集群内的 ApplySet *成员*（member）对象，从而简化裁剪这类操作。

要使用基于 ApplySet 的裁剪，请设置 `KUBECTL_APPLYSET=true` 环境变量，并在 `kubectl apply` 调用中带上 `--prune` 和 `--applyset` 两个参数：

```
KUBECTL_APPLYSET=true kubectl apply -f <directory/> --prune --applyset=<name>
```

> 💡 **译注**：旧实现之所以只能「猜」，是因为 `kubectl` 把 apply 当成一次性动作，服务端没有留下「这批对象属于同一次声明」的印记。要判断哪些对象该删，就只能按 kind、namespace、label 去集群里扫，再假设扫到的都属于自己。任何共用同一套 label 的其他工具、任何 kind 没被正确注册的 CRD，都会让这个假设失效。ApplySet 换了个思路：先在集群里放一个父对象当「花名册」，成员在创建时把父对象 ID 写进自己的 annotation。集合是记录出来的，不是推出来的，裁剪就退化成一次精确的差集运算。

默认情况下，ApplySet 使用一个 Secret 作为父对象。不过你也可以按 `--applyset=configmaps/<name>` 的格式改用 ConfigMap。如果你想要的 Secret 或 ConfigMap 对象还不存在，`kubectl` 会替你创建。此外，自定义资源也可以被启用为 ApplySet 的父对象。

ApplySet 的实现基于一份新的底层规范，这份规范通过改善互操作性来支撑上层的生态工具。规范本身很轻量，其他工具可以继续沿用已有的对象分组体系，同时选择遵循 ApplySet 的元数据约定，从而避免被其他工具（例如 `kubectl`）意外改动。

{{< figure src="/images/posts/kubernetes/512-introducing-kubectl-applyset-pruning/01-prune-compare.svg"
    caption="两种裁剪实现的差别：旧 --prune 靠动态发现反推「上次管过哪些对象」，ApplySet 则在父对象上把成员集合显式记录下来。" >}}

基于 ApplySet 的裁剪为旧 `--prune` 实现的短板提供了一个有希望的方向，也能帮助你把 Kubernetes 资源管理理得更顺。请试用这个新特性并把体验反馈给社区——ApplySet 仍在积极开发中，你的反馈非常宝贵！

### 更多资源

- 想了解如何使用基于 ApplySet 的裁剪，请阅读 Kubernetes 文档中的[使用配置文件声明式管理 Kubernetes 对象](/docs/tasks/manage-kubernetes-objects/declarative-config/)。
- 想深入了解该特性的技术设计，或想在自己的工具里实现 ApplySet 规范，请参阅 [KEP 3659](https://git.k8s.io/enhancements/keps/sig-cli/3659-kubectl-apply-prune/README.md)：*ApplySet: `kubectl apply --prune` redesign and graduation strategy*。

### 如何参与

如果你想参与 ApplySet 的开发，可以联系 [SIG CLI](https://git.k8s.io/community/sig-cli) 的开发者。要对该特性提供反馈，请在 `kubernetes/kubectl` 仓库中[提交一个 bug](https://github.com/kubernetes/kubectl/issues/new?assignees=knverey,justinsb&labels=kind%2Fbug&template=bug-report.md)或[申请一个增强](https://github.com/kubernetes/kubectl/issues/new?assignees=knverey,justinsb&labels=kind%2Fbug&template=enhancement.md)。

## 总结

- **旧实现的病根是「没有记录」**：`--prune` 靠动态发现反推上次 apply 的对象集合，任何 label 复用、CRD 注册异常都会让它漏删或误删，而且它绑死在 client-side apply 上。
- **ApplySet 的最小可用姿势**：`KUBECTL_APPLYSET=true kubectl apply -f <dir> --prune --applyset=<name>`，环境变量是开关，`--applyset` 指定父对象名。
- **父对象怎么选**：默认 Secret，可用 `--applyset=configmaps/<name>` 换成 ConfigMap；父对象缺失会被自动创建；自定义资源也能当父对象，便于 GitOps 工具复用。
- **它的价值不只在 kubectl**：ApplySet 是一份独立规范，其他分组工具可以选择性遵循同一套元数据，从而在同一集群里与 `kubectl` 和平共存。
- **注意边界**：这是 1.27 的 Alpha、需要显式打开环境变量，行为与最终形态仍可能变化；把它用于生产自动化前应先在非关键集群验证裁剪范围。

