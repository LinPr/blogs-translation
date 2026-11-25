# Security Profiles Operator v1：API 稳定、安全加固，并反哺上游 Kubernetes

> 原文标题：Security Profiles Operator v1: Stable APIs, Security Hardened, and Shaping Upstream Kubernetes
> 原文链接：https://www.cncf.io/blog/2026/06/26/security-profiles-operator-v1-stable-apis-security-hardened-and-shaping-upstream-kubernetes/
> 发布日期：2026-06-26
> 原文作者：Sascha Grunert（Red Hat）

---

## 核心要点

- SPO v1.0.0 把**全部 8 个 CRD API 一次性升到 v1**，这是项目首个稳定版本，背后有第三方安全审计、一整轮加固，以及从每个历史 API 版本升级的零停机迁移路径。
- 审计结论是**零高危漏洞**：写入宿主机的路径来自对象元数据而非用户可控的 spec 字段，命令以参数数组拼装（无 shell 注入面），RBAC 默认值不给非管理员多余权限。
- 风险最高的一条路径是 `RawSelinuxProfile`——它让用户写入任意 SELinux CIL 策略并由 operator 装到节点上。v1 加了 `enableRawSelinuxProfiles` 开关供管理员整体关闭，并用准入 webhook 提前拒绝非法策略。
- 破坏性变更的机会窗口被用满了：所有 CRD 共用基于上游 conditions 的统一 status，SPOD 的 30 多个扁平字段被重组为 SELinux、Enricher、Webhook、Scheduling、Security 等逻辑分组，枚举值统一改为 PascalCase；唯一刻意的例外是 seccomp 的 `SCMP_ACT_*` 与 `SCMP_CMP_*` 常量保留全大写，以便与 OCI runtime spec 和内核头文件逐字对应。
- 迁移零手工步骤：conversion webhook 在旧版本与 v1 之间双向翻译，旧 manifest 可直接 apply，`kubectl get` 用旧 apiVersion 也能拿回旧风格枚举值。
- 上游方向是 **KEP 6061：基于 OCI Artifact 的安全 profile 分发**，把 SPO 多年前率先实现的「profile 存 OCI registry、pod 里按引用拉取」原生化进 kubelet，并新增 `PullSecurityProfileArtifact` 这个 CRI 调用。

## 导读

Linux 有三个成熟的内核级隔离机制——seccomp、SELinux、AppArmor——每一个都靠 profile 定义允许行为。问题从来不在内核能力，而在于手写、分发、维护这些 profile 极其繁琐易错。Security Profiles Operator 把这层能力做成了 Kubernetes 自定义资源，v1 则宣告它的 API 面终于可以承诺长期支持。这篇文章同时是三件事的记录：一次零高危的第三方审计、一份相当诚实的加固清单，以及一个项目如何把自身实验反向推进成上游 KEP。

---

Linux 提供了强大的内核级安全机制——[seccomp](https://man7.org/linux/man-pages/man2/seccomp.2.html)、[SELinux](https://man7.org/linux/man-pages/man8/selinux.8.html)、[AppArmor](https://apparmor.net)——用来限制容器化工作负载能做什么。每一种都使用 profile 来定义允许行为，但手工编写、分发和维护这些 profile 既繁琐又容易出错。[Security Profiles Operator](https://github.com/kubernetes-sigs/security-profiles-operator)（SPO）解决的正是这个问题：它让你把安全 profile 当作 Kubernetes 自定义资源来管理、从运行中的工作负载录制 profile，并以声明式方式把它们绑定到 pod 上。

**随 [v1.0.0](https://github.com/kubernetes-sigs/security-profiles-operator/releases) 一起，Security Profiles Operator 将其全部八个 Custom Resource Definition（CRD）API 升级为 v1。这是项目首个稳定版本，背后有第三方安全审计、一整轮加固工作，以及从每一个此前 API 版本升级的零停机迁移路径。**

先把它的职责链路摆出来，后面几节讲的所有加固都发生在其中某一段上：

{{< figure src="/images/posts/cncf/1519-security-profiles-operator-v1-stable-apis-security-hardened-and-shaping-upstream-kubernetes/01-profile-to-lsm.svg"
    caption="SPO 的核心职责：把租户声明的 profile 经准入校验后落成节点上的文件，再由 kubelet 交给内核 LSM 强制。v1 的多数安全硬化都发生在这条从 CR 跨到内核的路径上。" >}}

## 六年的 API 演进

SPO 于 2020 年 4 月起步，当时只是一个仅支持 seccomp 的 operator。此后数年，项目逐步覆盖 SELinux（2020 年底）、AppArmor（2021 年底）、基于审计日志与 eBPF 的 profile 录制、基于 OCI 的 profile 分发等等。每个功能都引入新的 CRD，而这些 CRD 在 API 通过真实使用逐步成熟的过程中一直停留在 alpha 或 beta。

其中一些 API 在实践中已经稳定多年：`SeccompProfile` 以 `v1beta1` 发布了四年多，`SPOD` 以 `v1alpha1` 发布了五年多。下游消费方需要一个稳定的版本标签，才能承诺长期支持。SPO 从 2022 年起就在 [OperatorHub](https://operatorhub.io/operator/security-profiles-operator) 上提供，并自 [Red Hat OpenShift](https://docs.openshift.com/container-platform/latest/security/security_profiles_operator/spo-understanding.html) 4.12 起作为其一部分发布。v1 之前的这个窗口是做破坏性变更的最后机会，团队把它用掉了。

这轮清理涉及[许多 PR](https://github.com/kubernetes-sigs/security-profiles-operator/issues/3195)：

- **结构变更。** 所有 CRD 现在共用同一个基于上游 Kubernetes conditions 的 status 类型。SPOD 的 spec 从 30 多个字段的扁平列表重组为逻辑分组（SELinux、Enricher、Webhook、Scheduling、Security）。共享的基础类型被抽取出来，避免在多个 CRD 之间重复。
- **类型修正。** 若干字段类型被更新以遵循 Kubernetes API 约定，包括把无符号整数换成有符号整数。那些带来不必要 import 依赖的外部类型被内部化。
- **约定对齐。** 枚举值改为 PascalCase（例如 `logs` → `Logs`，`RUNNING` → `Running`）。每个字段都加上了 `+optional` 或 `+required` 标记。校验标记被加到了所有类型上。

唯一刻意的例外：seccomp 的 `SCMP_ACT_*` 与 `SCMP_CMP_*` 常量保留全大写命名，以便与 OCI runtime spec 和 Linux 内核头文件逐字一致。

## 安全审计与加固

在晋级 v1 之前，SPO 经历了一次安全代码审计。审计发现零个高危漏洞。它确认了写入宿主机的文件路径派生自对象元数据（而非用户可控的 spec 字段）、命令以参数数组形式构造（没有 shell 注入面）、RBAC 默认值不会给非管理员用户授予不必要的权限。

审计也指出了需要加固的地方，尤其是「租户的自定义资源被翻译成内核级 LSM 状态」这条边界。v1.0.0 处理了这些发现：

**RawSelinuxProfile：开关与校验。** `RawSelinuxProfile` 允许用户写入任意 SELinux CIL 策略，由 operator 装到节点上。审计把这条标为风险最高的路径。在 v1.0.0 中，SPOD 配置上新增的 `enableRawSelinuxProfiles` 字段让集群管理员可以整体禁用 raw SELinux profile 支持。一个校验型准入 webhook 现在会直接拒绝非法的 raw 策略，而不是让它在 reconcile 阶段才失败。

**SelinuxProfile：permissive 模式的控制。** `SelinuxProfile` 上的 `permissive` 布尔值被换成 `mode` 枚举（`Enforcing` 或 `Permissive`），消除了「字段未设置导致意外开启 permissive 模式」的风险。

**AppArmor 输入清洗。** AppArmor profile 接受模板输入，用于 profile 名、可执行文件路径和能力。审计指出这些输入在被加载时没有做内容校验。SPO 现在对它们全部施加严格的正则校验，并阻止覆盖那些已加载进内核的 profile。

**字段大小限制与校验标记。** `RawSelinuxProfile.spec.policy` 现在带 `maxLength` 500 KB，在输入抵达节点上的 SELinux CIL 编译器之前就限制其大小。校验标记被加到所有 CRD 类型上。

### 审计范围之外的额外加固

- **正则回溯。** seccomp、SELinux 和 AppArmor 日志解析器里的贪婪正则操作符被替换为有界模式，防止精心构造的审计日志行引发过度回溯。
- **路径限制。** `HostProcVolumePath` 现在被校验为只能匹配 `/proc`。seccomp 的 `ListenerPath` 被限制在 operator 的 socket 目录内。
- **eBPF recorder 资源限制。** 基于 eBPF 的 profile recorder 现在会限制录制文件数量与最大路径长度，防止文件系统活动很高的工作负载把内存打爆。
- **进程缓存准确性。** 进程缓存现在以 PID 加进程启动时间为键，避免 PID 复用后命中陈旧缓存。
- **录制注解处理。** 录制 webhook 现在会正确覆盖已有注解，而不是静默跳过已带注解的 pod。
- **指标基数。** 从 Prometheus counter 上移除了无界标签，防止高基数指标。

> 💡 **译注**：为什么审计报告里「零高危」这句话要和「RawSelinuxProfile 是最高风险路径」放在一起读？因为这两句说的是不同层面的事：前者说的是代码本身没有可被直接利用的漏洞（路径、注入、RBAC），后者说的是这个功能的**设计本质**就是把「写任意外壳策略」的能力交给了租户。设计上的攻击面无法靠修 bug 消除，只能靠开关和校验去收窄。这也是 v1 加 `enableRawSelinuxProfiles` 的原因——给管理员一个「这个功能我们不用」的选项，比把它修得更安全更现实。

## 零停机迁移

升级到 v1.0.0 不需要任何手工迁移步骤。conversion webhook 透明地处理新旧 API 版本之间的翻译：

- **旧 manifest 依然有效：** 你可以继续用 `v1alpha1`、`v1alpha2` 或 `v1beta1` 这些 API 版本 apply 资源。conversion webhook 会在存储之前把它们翻译成 v1。
- **旧 API 版本仍在服务：** 用旧 apiVersion 执行 `kubectl get`，返回的资源带的是旧风格的枚举值，尽管 v1 才是存储版本。
- **枚举值双向映射：** 转换层在旧风格（`logs`、`RUNNING`）与新风格（`Logs`、`Running`）之间双向翻译。

下图是这条迁移路径——注意 etcd 里只有 v1，旧版本只存在于 API 边界：

{{< figure src="/images/posts/cncf/1519-security-profiles-operator-v1-stable-apis-security-hardened-and-shaping-upstream-kubernetes/02-conversion-webhook.svg"
    caption="零停机迁移：所有旧 apiVersion 的请求在 conversion webhook 处被翻译成 v1 后写入 etcd，读取时再按请求的版本翻回旧枚举，因此升级不需要改动任何既有 manifest。" >}}

一个 `ProfileRecording` 在升级前后的样子：

```
# Before (v1alpha1)
apiVersion: security-profiles-operator.x-k8s.io/v1alpha1
kind: ProfileRecording
metadata:
  name: my-recording
spec:
  kind: SeccompProfile
  recorder: logs
  mergeStrategy: none
  podSelector:
    matchLabels:
      app: my-app

# After (v1)
apiVersion: security-profiles-operator.x-k8s.io/v1
kind: ProfileRecording
metadata:
  name: my-recording
spec:
  kind: SeccompProfile
  recorder: Logs
  mergeStrategy: None
  podSelector:
    matchLabels:
      app: my-app
```

对于没有枚举变更的 CRD，只有 `apiVersion` 一行会变。一份完整的[迁移指南](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/doc/migration-guide-v1.md)覆盖了 Go API 消费方的更新、枚举常量变更和 scheme 注册。旧 API 版本会为向后兼容继续提供，并将在未来某个版本中移除。

## 从 operator 到上游 Kubernetes

SPO 一直与 Kubernetes 上游的安全 profile 工作紧密相连。项目建立在 [seccomp 的 GA API 面](https://github.com/kubernetes/enhancements/issues/1747)（Kubernetes 1.19）之上，并与相关提案一同成长，例如[基于 ConfigMap 的 seccomp profile](https://github.com/kubernetes/enhancements/pull/1269) 和[带 complain 模式的内置 seccomp profile](https://github.com/kubernetes/enhancements/pull/1257)。

这种关联的最新例子是 [**KEP 6061：基于 OCI Artifact 的安全 profile 分发**](https://github.com/kubernetes/enhancements/issues/6061)，它作为 alpha 提案瞄准即将到来的某个 Kubernetes 版本。SPO 多年前就开创了基于 OCI 的 profile 分发，让用户可以把 seccomp、SELinux 和 AppArmor profile 推到 OCI registry，并在 pod spec 里直接引用。KEP 6061 把这个概念原生带进 kubelet，新增一个 `PullSecurityProfileArtifact` 的 CRI API 调用，让容器运行时能按需从 OCI registry 拉取 profile。

该 KEP 沿用与 localhost profile 相同的信任模型：kubelet 侧默认拒绝的 allowlist，Pod Security Admission 把 OCI profile 当作 localhost 对待。SPO 会继续提供 kubelet 不覆盖的高层能力：从运行中工作负载录制 profile、结构化的 SELinux 策略编写、把 profile 绑定到容器镜像，以及审计日志增强。

## 下一步

v1 已经发布，项目的优先级是：

- **移除旧 API 版本**，至少在经过一个发布周期之后。
- **持续加固**，包括更收紧的 RBAC 作用域，以及特权组件中更安全的路径操作。
- **集成 KEP 6061**，随着它经过 alpha 和 beta 逐步成熟，把 SPO 的 OCI 分发能力与 kubelet 的原生支持对接起来。

试用 [v1.0.0](https://github.com/kubernetes-sigs/security-profiles-operator/releases)，阅读[迁移指南](https://github.com/kubernetes-sigs/security-profiles-operator/blob/main/doc/migration-guide-v1.md)，并在 Kubernetes Slack 的 [#security-profiles-operator](https://kubernetes.slack.com/messages/security-profiles-operator) 加入讨论。

SPO 由来自多个组织的 70 多位贡献者共同构建。感谢每一位贡献代码、提交 issue、测试预发布版本、参与安全审计的人。v1 属于你们，和属于我们一样多。

---

## 总结

- **8 个 CRD 同时升到 v1 的意义在于承诺**：`SeccompProfile` 以 `v1beta1` 跑了四年多、`SPOD` 以 `v1alpha1` 跑了五年多，下游一直缺的只是一个可以写进支持承诺的版本号。
- **审计的价值一半在「确认」，一半在「暴露边界」**：确认的是路径派生自元数据、命令用参数数组、RBAC 默认最小；暴露的是 RawSelinuxProfile 这种「功能本身就是攻击面」的设计，后者只能靠开关收窄。
- **加固清单里最值得抄的是那几条非典型项**：贪婪正则换成有界模式防回溯、缓存以 PID + 启动时间作键防 PID 复用、eBPF recorder 限制文件数与路径长度防 OOM、去掉无界标签防指标基数爆炸。这些都是「功能正常但边界没想清」的典型。
- **conversion webhook 让破坏性变更不那么破坏性**：存储版本升到 v1，旧 apiVersion 继续服务且双向翻译枚举值，于是升级不需要改任何既有 manifest。代价是转换层成了长期存在的兼容负担。
- **`SCMP_ACT_*` 保留全大写是个正确的不对称决定**：一致性应该向外部规范让步——与 OCI runtime spec、内核头文件逐字对应，比内部命名统一更重要。
- **KEP 6061 是这类项目的典型归宿**：先在 operator 里验证一个机制（profile 走 OCI registry 分发），再把机制原生化进 kubelet，operator 退回到它真正不可替代的高层能力上。
