# Security Profiles Operator v0.4.0 有哪些新东西

> 原文标题：What's new in Security Profiles Operator v0.4.0
> 原文链接：https://kubernetes.io/blog/2021/12/17/security-profiles-operator/
> 发布日期：2021-12-17
> 原文作者：Jakub Hrozek, Juan Antonio Osorio, Paulo Gomes, Sascha Grunert

---

## 核心要点

- Security Profiles Operator（SPO）v0.4.0 是距 v0.3.0 发布半年后的大版本，累计 **290 个提交**，新增特性、打磨既有功能并重写文档。
- 新增**基于 log enricher 录制 seccomp 与 SELinux 策略**的能力，不再强依赖节点上运行 auditd 或 syslog。
- 新增可选的 **eBPF 录制器**（`enableBpfRecorder: true`），每节点跑一个专用容器收集系统调用，支持没有 BTF 的老内核以及 `amd64` / `arm64` 两种架构。
- seccomp profile API 从 `v1alpha1` 升到 **`v1beta1`**，唯一破坏性变更是 `Architectures` 字段由 `[]*Arch` 改为 `[]Arch`。
- 引入 **`AppArmorProfile` CRD**，可以用 `enableAppArmor` 特性门控开启 AppArmor 策略的加载与卸载，这是 AppArmor 支持的**初始版本**；`SelinuxProfile` 同时升到 `v1alpha2`，去掉裸 CIL 改用简单策略语言。
- Metrics 通过 `kube-rbac-proxy` 保护，并提供 `spo-metrics-client` 集群角色；OpenShift 上可直接用现成的 `ServiceMonitor`。

## 导读

seccomp、SELinux、AppArmor 这三套 Linux 安全机制在 Kubernetes 里一直难用：策略格式各不相同、分发要靠自己想办法、录制工具还得在节点上装 auditd。SPO 就是为把这三件事收进 CRD 而生的 out-of-tree 组件。v0.4.0 的重点在于**降低录制的依赖门槛**——log enricher 能直接从内核日志里抓 seccomp 与 AVC 消息，eBPF 录制器则完全绕开 auditd；同时把 seccomp 与 SELinux 的 API 各自升了一级，并首次给出 AppArmor 支持。这篇文章按功能块逐项过了一遍变化，末尾还提到了内部重构（gRPC API、log enricher 缓存、profiling 端点）以及一个值得注意的约束：selinuxd 必须与节点同发行版。

---

[Security Profiles Operator（SPO）](https://sigs.k8s.io/security-profiles-operator)是一个 out-of-tree 的 Kubernetes 增强组件，目的是让 [seccomp](https://en.wikipedia.org/wiki/Seccomp)、[SELinux](https://en.wikipedia.org/wiki/Security-Enhanced_Linux) 和 [AppArmor](https://en.wikipedia.org/wiki/AppArmor) 策略的管理更简单、更顺手。我们很高兴地宣布，该 operator 的 [v0.4.0](https://github.com/kubernetes-sigs/security-profiles-operator/releases/tag/v0.4.0) 已经发布，其中包含大量新特性、修复和易用性改进。

## 新东西有哪些

距上一次 [v0.3.0](https://github.com/kubernetes-sigs/security-profiles-operator/releases/tag/v0.3.0) 发布已经有一段时间了。在过去半年里，我们通过 290 个提交加入了新特性、微调了已有功能，并重写了文档。

其中一个亮点是，我们现在可以用 operator 的 [log enricher](https://github.com/kubernetes-sigs/security-profiles-operator/blob/71b3915/installation-usage.md#log-enricher-based-recording) 来录制 seccomp 和 SELinux 策略。这让我们得以减少录制所需的依赖：以前节点上必须有 [auditd](https://linux.die.net/man/8/auditd)，或者退而求其次有 [syslog](https://en.wikipedia.org/wiki/Syslog) 在跑。operator 中所有策略录制的工作方式都是一致的：使用 `ProfileRecording` CRD 以及对应的[标签选择器](/docs/concepts/overview/working-with-objects/labels/)。log enricher 本身也可以用来收集节点的 seccomp 与 SELinux 消息，从中得到有用的信息。详情见[官方文档](https://github.com/kubernetes-sigs/security-profiles-operator/blob/71b3915/installation-usage.md#using-the-log-enricher)。

下图示意录制链路：

{{< figure src="/images/posts/kubernetes/416-security-profiles-operator/01-recording-flow.svg"
    caption="录制入口统一为 ProfileRecording CRD：log enricher 从节点日志里抓 AVC 与 seccomp 消息，eBPF 录制器直接在内核侧收集系统调用；录制结果落到 SeccompProfile / SelinuxProfile，而 AppArmorProfile 仅供加载与卸载，本版本尚不支持录制。" >}}

### seccomp 相关改进

除了基于 log enricher 的录制，我们现在还提供了一种用 [eBPF](https://ebpf.io) 录制 seccomp 策略的替代方案。这个可选特性通过把 `enableBpfRecorder` 设为 `true` 来开启，效果是在每个节点上运行一个专用容器，其中携带一个定制的 bpf 模块，用来收集容器的系统调用。它甚至支持那些默认不暴露 [BPF Type Format（BTF）](https://www.kernel.org/doc/html/latest/bpf/btf.html)的老内核版本，并同时支持 `amd64` 与 `arm64` 架构。参见[我们的文档](https://github.com/kubernetes-sigs/security-profiles-operator/blob/71b3915/installation-usage.md#ebpf-based-recording)看它如何工作。顺便说一句，我们现在还会把录制宿主机的 seccomp 策略架构一并写入录制出的策略中。

我们还把 seccomp profile API 从 `v1alpha1` 升级到了 `v1beta1`。这与我们长期稳定 CRD API 的总体目标一致。唯一变化的地方是 seccomp profile 的 `Architectures` 字段现在指向 `[]Arch`，而不再是 `[]*Arch`。

> 💡 **译注**：`[]Arch` 与 `[]*Arch` 的差别不是审美问题。切片里放指针时，每个元素都是可选的 `null`，反序列化后调用方必须逐项判空；换成值类型后，元素不可能为空，API 的语义边界更窄、更安全——这也是 CRD 从 alpha 走向 beta 时最常见的清理动作之一。

### SELinux 增强

管理 SELinux 策略（相当于你平时在单台服务器上调用的 `semodule`）并不是由 SPO 本身完成的，而是交给另一个名为 selinuxd 的容器来做，以获得更好的隔离。本次发布把使用的 selinuxd 容器从个人仓库迁到了[我们团队在 quay.io 上的仓库](https://quay.io/organization/security-profiles-operator)。selinuxd 仓库本身也迁到了 [containers GitHub 组织](https://github.com/containers/selinuxd)。

请注意，selinuxd 动态链接 `libsemanage`，并从节点挂载 SELinux 相关目录，这意味着 selinuxd 容器必须运行与集群节点相同的发行版。SPO 默认使用基于 CentOS-8 的容器，不过我们也构建了基于 Fedora 的版本。如果你使用的是其他发行版并希望我们支持，请向 [selinuxd 提 issue](https://github.com/containers/selinuxd/issues)。

#### 策略录制

本次发布增加了对 SELinux 策略录制的支持。录制本身通过一个 `ProfileRecording` 自定义资源实例来管理，可以参考我们仓库里的[示例](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/examples/profilerecording-selinux-logs.yaml)。从用户视角看，它的用法与录制 seccomp 策略几乎完全一样。

在底层，为了知道工作负载在做什么，SPO 会在启动时安装一个名为 [selinuxrecording](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/deploy/base/profiles/selinuxrecording.cil) 的特殊 permissive 策略，它允许一切操作，并把所有 AVC 记录到 `audit.log`。这些 AVC 消息会被 log enricher 组件抓取，当被录制的工作负载退出时，策略就被生成出来了。

#### `SELinuxProfile` CRD 升级

`SelinuxProfile` 对象引入了 `v1alpha2` 版本。它把裸的 Common Intermediate Language（CIL）从对象中移除，改为增加一套简单的策略语言，以简化编写与解析体验。

与此同时还引入了 `RawSelinuxProfile` 对象，其中包含策略的包装形式与原始形式。它的目的是让人们能尽快把已有的策略用起来——不过，这上面**不做**任何校验。

> 💡 **译注**：这两者的定位是「新写用 `SelinuxProfile`，迁移用 `RawSelinuxProfile`」。前者是结构化语言，SPO 能解析、能校验、能合并；后者直接塞 CIL 文本，省事但等于绕过了所有安全检查——所以它只适合作为过渡容器，不适合当长期方案。

### AppArmor 支持

这个版本引入了对 AppArmor 的初始支持：用户可以通过新的 [AppArmorProfile](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/deploy/base-crds/crds/apparmorprofile.yaml) CRD 把 AppArmor 策略加载到集群节点上，或从节点上卸载。

要启用 AppArmor 支持，请打开 SPO 配置中的 [enableAppArmor 特性门控](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/examples/config.yaml#L10)。然后用我们的 [apparmor 示例](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/examples/apparmorprofile.yaml)在集群里部署你的第一个策略。

### Metrics

operator 现在会暴露 metrics，细节见我们新的 [metrics 文档](https://github.com/kubernetes-sigs/security-profiles-operator/blob/71b3915/installation-usage.md#using-metrics)。我们决定用 [kube-rbac-proxy](https://github.com/brancz/kube-rbac-proxy) 来保护 metrics 的抓取过程，同时提供一个额外的 `spo-metrics-client` 集群角色（及其绑定），用于在集群内部抓取 metrics。如果你使用 [OpenShift](https://www.redhat.com/en/technologies/cloud-computing/openshift)，我们还提供了开箱可用的 [`ServiceMonitor`](https://github.com/kubernetes-sigs/security-profiles-operator/blob/71b3915/installation-usage.md#automatic-servicemonitor-deployment) 来访问 metrics。

#### 可调试性与健壮性

除了上述新特性之外，我们还重构了 Security Profiles Operator 的部分内部结构，使其更易于调试、更加健壮。例如，我们现在维护了一个内部 [gRPC](https://grpc.io) API，供 operator 内部不同功能之间通信。我们也改进了 log enricher 的性能，它现在会缓存结果，以便更快地取到日志数据。把 `verbosity` 从 `0` 改成 `1`，可以让 operator 进入[更啰嗦的日志模式](https://github.com/kubernetes-sigs/security-profiles-operator/blob/71b3915/installation-usage.md#set-logging-verbosity)。

我们还把所使用的 `libseccomp` 和 `libbpf` 版本在启动时打印出来，并通过 [`enableProfiling` 选项](https://github.com/kubernetes-sigs/security-profiles-operator/blob/71b3915/installation-usage.md#enable-cpu-and-memory-profiling)为每个容器暴露出 CPU 与内存 profiling 端点。operator daemon 内部专用的 liveness 与 startup 探针，现在也会进一步改善 operator 的生命周期管理。

## 结语

感谢阅读这篇更新。我们期待 operator 未来的增强，也非常希望听到你关于最新版本的反馈。欢迎通过 Kubernetes Slack 的 [#security-profiles-operator](https://kubernetes.slack.com/messages/security-profiles-operator) 频道联系我们，提出任何反馈或问题。

---

## 总结

- **v0.4.0 的主线是「降低录制门槛」。** 过去录制策略基本等于「节点上得有 auditd」，现在 log enricher 直接读内核日志，eBPF 录制器更是在内核侧收集，两个方向都在减少节点侧的额外依赖与配置。
- **录制入口统一。** 无论是 seccomp、SELinux 还是（将来的）其他类型，用户面对的都是同一个 `ProfileRecording` CRD 加标签选择器，学习成本只付一次。
- **API 各自升了一级，但破坏性都很小。** seccomp profile 从 `v1alpha1` 到 `v1beta1` 只改了 `Architectures` 的元素类型；`SelinuxProfile` 到 `v1alpha2` 则是把裸 CIL 换成结构化语言，并额外给迁移场景留了不做校验的 `RawSelinuxProfile`。
- **AppArmor 只是初始支持。** 能加载、能卸载策略，但不要期待与 seccomp / SELinux 同等成熟的录制与调优工具链。
- **运维上要记住两个约束：** selinuxd 容器必须与节点同发行版（因为它动态链接 `libsemanage` 并挂载节点的 SELinux 目录）；metrics 默认被 `kube-rbac-proxy` 保护，抓取需要 `spo-metrics-client` 角色。
- **内部重构值得留意。** gRPC 内部 API、log enricher 缓存、启动时打印 `libseccomp` / `libbpf` 版本、per-container profiling 端点，这些不是卖点，但决定了出问题时你能不能查下去。
