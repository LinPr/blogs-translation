# Kubernetes 1.14 中为提升稳定性而引入的 PID 限制

> 原文标题：Process ID Limiting for Stability Improvements in Kubernetes 1.14
> 原文链接：https://kubernetes.io/blog/2019/04/15/process-id-limiting-for-stability-improvements-in-kubernetes-1.14/
> 发布日期：2019-04-15

---

## 核心要点

- 节点上的 PID 总数是**有限且被所有 Pod 共享**的资源，此前没有任何机制阻止单个 Pod 把整台机器的 PID 吃光。
- Kubernetes 1.14 新增 kubelet 级别的 **Pod PID 限制**：可为每个 Pod 设置 PID 上限。例如一台支持 **32,768** 个 PID 的机器跑 100 个 Pod，每个 Pod 给 **300** 的额度即可避免整体耗尽。
- 管理员也可以像对 CPU / 内存那样**超卖 PID**，但会带来额外风险；无论哪种方式，单个 Pod 都再也无法拖垮整台机器。
- Pod 级限制只保护「Pod 之间」，不保护「节点代理（kubelet、runtime）不被 Pod 饿死」。
- 同版本另有一个 **alpha** 特性：为节点代理预留固定数量的 PID，思路与今天预留 CPU / 内存相同，需等它走到 beta、stable 才有完整保护。

## 导读

这篇文章讲的是一个容易被忽视的资源：PID。作者用「有人把一整盘饼干端走」的比喻开场，说明在某些跑测试的集群里，失控进程甚至 fork bomb 会不断繁殖子进程，慢慢把节点的 PID 耗尽，导致同节点上其他正当工作负载被饿死、节点挂掉、副本被重建到新机器后同样的问题再演一遍。1.14 的解法分两层：先让 kubelet 能限制单个 Pod 的 PID 数量（阻止一个 Pod 拖垮整机），再以 alpha 形式引入给节点代理预留 PID 的能力（阻止所有 Pod 合起来拖垮 kubelet）。读完你能算清自己集群该给每个 Pod 多少 PID 额度，以及为什么「Pod 级配额」本身还不够。

---

你有没有见过有人拿的饼干远超自己那份？就是那种伸手一把抓起六块刚出炉的巧克力碎饼干、然后像 Cookie Monster 一样喊着「Om nom nom nom」溜走的人。

在某些罕见的工作负载中，Kubernetes 集群内部也上演过类似的事情。每个 Pod 与每个 Node 上，可供所有应用共享的进程 ID（PID）数量都是有限的。虽然单个进程或 Pod 抢走全部 PID 的情况很罕见，但确实有用户因为这类行为遭遇了资源饥饿。因此在 Kubernetes 1.14 中，我们引入了一项增强特性，用于降低单个 Pod 独占全部可用 PID 的风险。

## 能分我几个 PID 吗？

这里说的是某些容器的贪心。理想之外，失控进程时有发生，尤其是在进行测试的集群里——于是就会出现一些完全不像生产环境该有的行为。

在这种场景下，节点内部有可能发生类似 fork bomb 的事情。随着资源被某个不断产生子进程的僵尸式进程慢慢蚕食，其他正当工作负载开始被挤掉，为这团不断膨胀的、被浪费的算力让路。这可能导致同一 Pod 上的其他进程拿不到它们所需的 PID。它还可能带来一些有趣的连带效应：节点挂掉后，该 Pod 的某个副本会被调度到新机器上，然后同样的事情在你的整个集群里重演一遍。

## 修复问题

因此在 Kubernetes 1.14 中，我们加入了一项特性，允许配置 kubelet 来限制某个给定 Pod 可消耗的 PID 数量。如果那台机器支持 32,768 个 PID、上面有 100 个 Pod，就可以给每个 Pod 300 个 PID 的预算，从而避免 PID 被彻底耗尽。如果管理员希望像对 CPU 或内存那样超卖 PID，也可以这么做，但要承担一些额外风险。无论哪种方式，都没有任何单个 Pod 能把整台机器拖垮。这通常足以防住简单的 fork bomb 接管你的集群。

> 💡 **译注**：这里的关键在于「PID 是被所有进程共享的、不可压缩的全局资源」，它不像 CPU 那样可以按时间片切分。一旦节点的 PID 表被填满，`fork()` 会直接失败——kubelet 无法创建容器进程、runtime 的 shim 无法启动，节点的自我修复能力也随之丧失。所以限制 PID 的意义不在于「公平分配」，而在于把「一个 Pod 的失控」控制成「一个 Pod 的故障」，而不是「一台节点的故障」。

这项改动让管理员能用一个 Pod 保护另一个 Pod，但并不能保证机器上所有 Pod 合起来能保护节点本身、以及节点代理不被拖垮。因此我们在本版本中以 alpha 形式引入了一项特性，把 Pod 中终端用户工作负载的 PID 与节点代理（kubelet、runtime 等）隔离开来。管理员可以预留特定数量的 PID——就像今天预留 CPU 或内存那样——并确保这些 PID 永远不会被该机器上的 Pod 消耗。等它从 alpha 晋级到 beta、再到未来版本中的 stable，我们就能对这项极易被饿死的 Linux 资源拥有完整保护了。

{{< figure src="/images/posts/kubernetes/276-process-id-limiting-for-stability-improvements-in-kubernetes-1.14/01-pid-budget.svg" caption="Pod 级限额把「一个 Pod 吃光整机 PID」变成「一个 Pod 自己失败」；只有再加上 alpha 的代理预留，才能保证 kubelet 与 runtime 始终有 PID 可用。" >}}

上手 [Kubernetes 1.14](https://github.com/kubernetes/kubernetes/releases/tag/v1.14.0) 开始使用吧。

## 参与其中

如果你对该特性有反馈，或有意参与设计与开发，欢迎加入 [Node Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-node)。

### 关于作者

Derek Carr 是 Red Hat 的高级首席软件工程师。他是 Kubernetes 贡献者，也是 Kubernetes 社区指导委员会（Steering Committee）成员。

## 总结

- **保护对象要分清**：1.14 的 Pod 级 PID 限制防的是「一个 Pod 吃掉整机 PID」；节点代理的 PID 预留还是 alpha，防的是「所有 Pod 合起来饿死 kubelet」。
- **额度怎么算**：可用 PID 总量 ÷ Pod 数即为安全上限的下取整（32,768 ÷ 100 ≈ 300），留出余量比算到极限更实际。
- **超卖要谨慎**：PID 可以像 CPU / 内存一样超卖，但一旦真实用量顶到系统上限，`fork()` 失败的表现是节点级故障，而不是某个 Pod 报错。
- **适用边界**：这是节点侧的兜底，不是替代品——排查失控进程、给容器加进程数上限（如 `pids` cgroup）仍是应用与运维的责任。
- **别忘了升级路径**：alpha 的代理 PID 预留不会自动生效，需要显式配置 kubelet 参数才有效果。
