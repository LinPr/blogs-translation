# cgroup v1 CPU shares 到 v2 CPU weight：全新的换算公式

> 原文标题：New Conversion from cgroup v1 CPU Shares to v2 CPU Weight
> 原文链接：https://kubernetes.io/blog/2026/01/30/new-cgroup-v1-to-v2-cpu-conversion-formula/
> 发布日期：2026-01-30
> 原文作者：Itamar Holder（Red Hat）

---

## 核心要点

- Kubernetes 在 cgroup v2 上改用**二次函数**把 v1 的 `cpu.shares` 换算成 `cpu.weight`，让三个关键点对齐：(2→1)、(1024→100)、(262144→10000)。
- 旧的线性公式（[KEP-2254](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2254-cgroup-v2)）把 1 CPU 的容器算成 `cpu.weight = 39`，不到 cgroup v2 默认值 100 的四成，等于变相下调了 Kubernetes 负载相对系统进程的 CPU 优先级。
- 新公式下 1 CPU 得到 `cpu.weight = 102`（接近默认 100），100m 得到 `17`（旧公式只有 `4`），容器内再分子 cgroup 才分得动。
- 改动实现在 **OCI 运行时层**而不是 Kubernetes 里：runc 从 1.3.2、crun 从 1.23 起默认启用。
- 反向换算必然失真：milliCPU→shares 有整数截断，shares→weight 是多对一（90m–109m 都落到 `17`），需要精确 request 的工具应直接读 Pod spec。

## 导读

cgroup v2 取代 cgroup v1 之后，Kubernetes 从 CPU request 推导 CPU 权重的公式一直是「线性拉伸」，把 [2¹, 2¹⁸] 铺到 [10⁰, 10⁴]。问题在于两个区间的「默认点」并不在比例位置上：cgroup v1 的默认 shares 是 1024，cgroup v2 的默认 weight 是 100，线性映射会把 1 CPU 算成 39，让集群里所有 Pod 相对宿主机上非 Kubernetes 的守护进程集体降级。这篇文章讲清了这个 bug 的两种表现（优先级错位、粒度不足），给出了新的二次公式及其三个锚点，并说明这项改动实际落在 OCI 运行时里、会影响哪些自建工具。如果你的平台上有直接按旧公式推算 `cpu.weight` 的监控或审计脚本，这篇是升级前的必读。

---

## 背景

Kubernetes 最初是按 cgroup v1 设计的，其中 CPU shares 由容器的 CPU request 按下面的公式推导：

```
cpu.shares = milliCPU × 1024/1000
```

注意公式里的 1024 是 cgroup v1 中 `cpu.shares` 的默认值，和 millicore 没有关系。举例来说，请求 1 CPU（1000m）的容器会得到 `cpu.shares = 1000 × 1024 / 1000 = 1024`，请求 100m 的容器会得到 `cpu.shares = 100 × 1024 / 1000 = 102`。

过了一段时间，cgroup v1 开始被它的继任者 cgroup v2 取代。在 cgroup v2 中，CPU shares 的概念（取值范围 2 到 262144，即 2¹ 到 2¹⁸）被 CPU weight 取代（取值范围 [1, 10000]，即 10⁰ 到 10⁴）。

向 cgroup v2 迁移的过程中，[KEP-2254](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2254-cgroup-v2) 引入了一个把 cgroup v1 CPU shares 映射到 cgroup v2 CPU weight 的换算公式：

```
cpu.weight = (1 + ((cpu.shares - 2) * 9999) / 262142)
```

这个公式把 [2¹, 2¹⁸] 上的取值线性映射到 [10⁰, 10⁴]。

这种做法虽然简单，但线性映射带来了几个显著问题，同时影响性能和配置粒度。

## 旧换算公式的问题

当前的换算公式造成两个主要问题：

### 1. 相对非 Kubernetes 负载的优先级被降低

在 cgroup v1 中，CPU shares 的默认值是 `1024`，这意味着请求 1 CPU 的容器与运行在 Kubernetes 范围之外的系统进程具有同等优先级。而在 cgroup v2 中，默认 CPU weight 是 `100`，但当前公式把 1 CPU（1000m）只换算成 `≈39` 的权重——不到默认值的 40%。

**示例：**

- 容器请求 1 CPU（1000m）
- cgroup v1：`cpu.shares = 1024`（等于默认值）
- cgroup v2（当前公式）：`cpu.weight = 39`（远低于默认值 100）

这意味着迁移到 cgroup v2 之后，Kubernetes（或 OCI）负载实际上降低了自己相对非 Kubernetes 进程的 CPU 优先级。对于那些在 Kubernetes 之外运行了大量系统守护进程、并期望 Kubernetes 负载享有优先级的部署，这个问题可能很严重，在资源争抢的情况下尤其明显。

### 2. 粒度无法管理

当前公式会为较小的 CPU 请求产出非常低的值，限制了在容器内创建子 cgroup 做细粒度资源分配的能力（未来这可能会容易得多，参见 [KEP #5474](https://github.com/kubernetes/enhancements/issues/5474)）。

**示例：**

- 容器请求 100m CPU
- cgroup v1：`cpu.shares = 102`
- cgroup v2（当前公式）：`cpu.weight = 4`（对子 cgroup 配置来说太低）

在 cgroup v1 下，请求 100m CPU 对应 102 个 CPU shares 是可管理的：可以在主容器内部创建子 cgroup，为不同进程组分配细粒度的 CPU 优先级。但在 cgroup v2 下，只有 4 个权重很难在子 cgroup 之间分配，粒度不够。

考虑到社区计划允许[为非特权容器提供可写 cgroup](https://github.com/kubernetes/enhancements/issues/5474)，这一点会变得更加重要。

## 新换算公式

### 说明

新公式更复杂，但在 cgroup v1 CPU shares 与 cgroup v2 CPU weight 之间的映射上做得好得多：

```
cpu.weight = ⌈10^(L²/612 + 125L/612 - 7/34)⌉，其中 L = log₂(cpu.shares)
```

思路是用一个二次函数穿过以下三个值：

- (2, 1)：两个区间的最小值。
- (1024, 100)：两个区间的默认值。
- (262144, 10000)：两个区间的最大值。

原文在这里配了两张函数曲线图：一张是完整的映射曲线，另一张放大到关键段，说明这条「近似线性」的曲线在三个锚点上被刻意弯折。下面这张图把等效的数值结果直接摆出来对照：

{{< figure src="/images/posts/kubernetes/707-new-cgroup-v1-to-v2-cpu-conversion-formula/01-weight-compare.svg" caption="同一个 CPU request 在两套公式下的结果：线性公式把 1 CPU 算成 39、100m 算成 4，双双跌破 cgroup v2 的默认权重 100 与可用粒度；二次公式让 1 CPU 落到 102、100m 落到 17，分别贴近默认值与可分配的粒度。" >}}

> 💡 **译注**：为什么一个换算公式值得单独发博客？因为 `cpu.weight` 不是「CPU 配额」，而是 CFS 的**比例份额权重**——只有在 CPU 被争抢时它才生效，生效方式是「按权重比例切分 CPU 时间」。所以它的绝对值本身没有意义，**相对值**才有意义。cgroup v1 时代 Kubernetes 让 1 CPU 的容器拿到 1024，正好等于系统默认值，语义是「这个容器和宿主机上的普通进程同等重要」；线性公式换成 weight 39 之后，同一个容器在争抢时就只能拿到约 39/(39+100) 的时间片，优先级被悄悄改掉了。这就是为什么新公式宁可复杂，也要让 1024 精确落在 100 上：保持语义，而不是保持数值比例。

新公式「近似线性」，但经过精心设计，用聪明的方式映射区间，从而穿过上面三个关键点。

### 它如何解决问题

1. **优先级对齐更好：**

   - 请求 1 CPU（1000m）的容器现在会得到 `cpu.weight = 102`。这个值接近 cgroup v2 的默认值 100，恢复了 Kubernetes 负载与系统进程之间原本的优先级关系。
2. **粒度更好：**

   - 请求 100m CPU 的容器会得到 `cpu.weight = 17`，参见[这个示例](https://go.dev/play/p/sLlAfCg54Eg)。这让容器内的细粒度资源分配成为可能。

## 采用与集成

这项改动实现在 OCI 层。换句话说，它不在 Kubernetes 本身实现，因此新换算公式的采用完全取决于各 OCI 运行时。

例如：

- runc：从 [1.3.2](https://github.com/opencontainers/runc/releases/tag/v1.3.2) 版本起启用新公式。
- crun：从 [1.23](https://github.com/containers/crun/releases/tag/1.23) 版本起启用新公式。

### 对现有部署的影响

**重要：** 如果某些使用方假设了旧的线性换算公式，可能会受到影响。直接按旧公式计算预期 CPU weight 值的应用或监控工具，可能需要更新以适配新的二次换算。这尤其涉及：

- 预测 CPU weight 值的自定义资源管理工具。
- 校验或期望特定 weight 值的监控系统。
- 以编程方式设置或验证 CPU weight 值的应用。

另外要注意，把 `cpu.weight` 反向换算回 milliCPU 并不总能得到完全原始的值。失真来自两个地方：milliCPU 到 `cpu.shares` 的换算涉及整数截断（例如 100m 变成 102 shares，而不是 102.4）；更关键的是，shares 到 weight 的映射是多对一的（例如 90m 到 109m 之间的 milliCPU 值全部映射到 `cpu.weight = 17`）。需要精确 CPU request 数值的工具应该直接从 Pod spec 读取，而不是从 cgroup 参数反推。

Kubernetes 项目建议在升级 OCI 运行时之前，先在非生产环境测试新换算公式，确认与现有工具链的兼容性。

## 在哪里可以了解更多？

对这项增强感兴趣的人可以看：

- [Kubernetes GitHub Issue #131216](https://github.com/kubernetes/kubernetes/issues/131216)——详细的技术分析与示例，包含选择上述公式的讨论与理由。
- [KEP-2254: cgroup v2](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2254-cgroup-v2)——Kubernetes 中最初的 cgroup v2 实现。
- [Kubernetes cgroup 文档](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)——当前的资源管理指南。

## 如何参与？

对 Kubernetes 节点级特性感兴趣的人，可以加入 [Kubernetes Node Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-node)。我们始终欢迎新的贡献者，以及针对资源管理难题的多样视角。

---

## 总结

- **改动本质**：Kubernetes 在 cgroup v2 上的 CPU 权重换算从「按数值区间线性拉伸」改成「按对数区间二次插值」，代价是公式不再直观，收益是三个语义锚点精确对齐。
- **改的是相对优先级，不是绝对配额**：旧公式下 1 CPU 容器 weight 只有 39，争抢时相对宿主机系统进程被降级；新公式给出 102，恢复到 cgroup v1 下「1 CPU ≈ 系统默认」的相对关系。CPU 配额仍由 `cpu.max` 决定，两者互不影响。
- **粒度问题同样真实**：100m 从 weight 4 提升到 17，才够在容器内再切子 cgroup；随着「非特权容器可写 cgroup」推进，这一点会更关键。
- **谁在生效**：Kubernetes 本身不改代码，真正的开关在 OCI 运行时——runc ≥ 1.3.2、crun ≥ 1.23。升级运行时等于静默改变全集群的 CPU 争抢权重。
- **容易踩的坑**：任何按旧线性公式反推 `cpu.weight` 的判断逻辑（监控告警、容量预测、准入校验）都需要重写；反向换算不可逆，要精确值请读 Pod spec。

一句话：这次换公式没有新增 API、没有新增字段，却改掉了整个集群在 CPU 争抢时的行为——升级 OCI 运行时之前，先想清楚有哪些东西在「读」`cpu.weight`。
