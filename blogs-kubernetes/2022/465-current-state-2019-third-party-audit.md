# 现状盘点：Kubernetes 2019 年第三方安全审计

> 原文标题：Current State: 2019 Third Party Security Audit of Kubernetes
> 原文链接：https://kubernetes.io/blog/2022/10/05/current-state-2019-third-party-audit/
> 发布日期：2022-10-05
> 原文作者：Cailyn Edwards (Shopify), Pushkar Joglekar (VMware), Rey Lejano (SUSE), Rory McCune (DataDog)

---

## 核心要点

- 2019 年那次第三方安全审计基于 Kubernetes v1.13.4，共提出 37 项发现，本文逐项给出三年后的状态。
- 37 项中有相当一部分已修复关闭：涉及 CVE-2019-11249（`kubectl cp` 目录穿越）与 CVE-2019-11250（日志泄露 Bearer token）两项被正式分配了 CVE 编号。
- 仍有 6 项明确标注「需要修复」（#4、#15、#16、#24、#25、#30），另有 5 项被标注 **Needs a KEP**（需走增强提案流程），时间和复杂度都高。
- 影响最大的一项副产品是 KEP-1933：用 `go-flow-levee` 做污点分析，阻止 secret 被写进日志；它自 v1.20 Alpha 起，v1.23 转为 Stable 并成为阻塞性 presubmit，顺带解决了 3 项审计发现。
- 少数发现的处置结论是「交给终端用户自行配置」，例如 HTTPS 连接未认证这一项。
- 残余工作的成本已量化为「时间投入 / 复杂度 / 对生态的收益」三档，最高投入的一档收益反而可能是「Very Low」。

## 导读

安全审计报告的价值不在发布那天，而在三年后回看时还能不能逐条说清「这条怎么样了」。这篇文章就是一次公开的对账：把 2019 年基于 v1.13.4 的 37 项发现摆出来，逐项标注关闭、修复、待修与需要 KEP 的状态，并解释为什么有些问题修起来慢。对读者来说，它同时是一份安全威胁模型清单和一份社区协作的诚实体检报告。

---

我们预计全新的 Kubernetes 第三方安全审计报告将在本月晚些时候（2022 年 10 月）发布。

为此，先让我们回顾一下上一次[2019 年第三方安全审计](https://github.com/kubernetes/sig-security/tree/main/sig-security-external-audit/security-audit-2019)中公开的发现项现状。那次审计基于 [Kubernetes v1.13.4](https://github.com/kubernetes/kubernetes/tree/release-1.13)。

## 动机

[Craig Ingram](https://github.com/cji) 多年来一直在 issue [kubernetes/kubernetes#81146](https://github.com/kubernetes/kubernetes/issues/81146) 中跟踪上次审计所报告发现的处理状态，这份工作值得感谢。本文试图更进一步，补上跟踪中的空白，并给出一份「2019 年所报告发现状态」的时点总结。

本文也希望借助透明的沟通，让读者对社区为解决这些发现所做的工作建立信心，同时把那些仍需社区贡献者帮助的发现凸显出来。

## 当前状态

这里每一项 issue / 发现的状态都以尽力而为的方式呈现。作者不声称状态 100% 准确；如果当前状态反映得不准，欢迎直接在相关 issue 下评论纠正或反馈。

| **#** | **标题** | **Issue** | **状态** |
| --- | --- | --- | --- |
| 1 | hostPath PersistentVolume 可绕过 PodSecurityPolicy | [#81110](https://github.com/kubernetes/kubernetes/issues/81110) | 已关闭，由 [kubernetes/website#15756](https://github.com/kubernetes/website/pull/15756) 与 [kubernetes/kubernetes#109798](https://github.com/kubernetes/kubernetes/pull/109798) 处理 |
| 2 | Kubernetes 不提供证书吊销能力 | [#81111](https://github.com/kubernetes/kubernetes/issues/81111) | 与 [#18982](https://github.com/kubernetes/kubernetes/issues/18982) 重复，且 **需要 KEP** |
| 3 | HTTPS 连接未做认证 | [#81112](https://github.com/kubernetes/kubernetes/issues/81112) | 基本留作终端用户自行配置正确参数 |
| 4 | kubelet 把 PID 移入 manager cgroup 时的 TOCTOU | [#81113](https://github.com/kubernetes/kubernetes/issues/81113) | 成功利用需具备节点访问权限。仍需修复 |
| 5 | `kubectl cp` 目录穿越补丁不完整 | [#76788](https://github.com/kubernetes/kubernetes/pull/76788) | 已关闭，分配 [CVE-2019-11249](https://github.com/advisories/GHSA-v8c4-hw4j-x4pr)，由 [#80436](https://github.com/kubernetes/kubernetes/pull/80436) 修复 |
| 6 | Bearer token 被写入日志 | [#81114](https://github.com/kubernetes/kubernetes/issues/81114) | 已关闭，分配 [CVE-2019-11250](https://github.com/advisories/GHSA-jmrx-5g74-6v2f)，由 [#81330](https://github.com/kubernetes/kubernetes/pull/81330) 修复 |
| 7 | Seccomp 默认关闭 | [#81115](https://github.com/kubernetes/kubernetes/issues/81115) | 已关闭，由 [#101943](https://github.com/kubernetes/kubernetes/pull/101943) 处理 |
| 8 | 普遍存在全局可访问的文件权限 | [#81116](https://github.com/kubernetes/kubernetes/issues/81116) | [#112384](https://github.com/kubernetes/kubernetes/pull/112384)（进行中） |
| 9 | 环境变量泄露敏感数据 | [#81117](https://github.com/kubernetes/kubernetes/issues/81117) | 已关闭，由 [#84992](https://github.com/kubernetes/kubernetes/pull/84992) 与 [#84677](https://github.com/kubernetes/kubernetes/pull/84677) 处理 |
| 10 | SSH 连接使用 InsecureIgnoreHostKey | [#81118](https://github.com/kubernetes/kubernetes/issues/81118) | 该功能已在 v1.22 移除：[#102297](https://github.com/kubernetes/kubernetes/pull/102297) |
| 11 | 使用 InsecureSkipVerify 及其他 TLS 弱点 | [#81119](https://github.com/kubernetes/kubernetes/issues/81119) | **需要 KEP** |
| 12 | `kubeadm` 执行可能危险的 reset 操作 | [#81120](https://github.com/kubernetes/kubernetes/issues/81120) | 已关闭，由 [#81495](https://github.com/kubernetes/kubernetes/pull/81495)、[#81494](https://github.com/kubernetes/kubernetes/pull/81494) 与 [kubernetes/website#15881](https://github.com/kubernetes/website/pull/15881) 修复 |
| 13 | strconv.Atoi 结果向下转型时溢出 | [#81121](https://github.com/kubernetes/kubernetes/issues/81121) | 已关闭，由 [#89120](https://github.com/kubernetes/kubernetes/pull/89120) 修复 |
| 14 | kubelet 可被恶意 manifest 触发 OOM | [#81122](https://github.com/kubernetes/kubernetes/issues/81122) | 已关闭，由 [#76518](https://github.com/kubernetes/kubernetes/pull/76518) 修复 |
| 15 | `kubectl` 可被恶意 Pod 描述触发 OOM | [#81123](https://github.com/kubernetes/kubernetes/issues/81123) | 需要修复 |
| 16 | PID 获取不当导致 cgroup 迁移错误 | [#81124](https://github.com/kubernetes/kubernetes/issues/81124) | 需要修复 |
| 17 | kube-apiserver 与 kubelet 主机日志的目录穿越 | [#81125](https://github.com/kubernetes/kubernetes/issues/81125) | 已关闭，由 [#87273](https://github.com/kubernetes/kubernetes/pull/87273) 修复 |
| 18 | 密码比较非常量时间 | [#81126](https://github.com/kubernetes/kubernetes/issues/81126) | 已关闭，由 [#81152](https://github.com/kubernetes/kubernetes/pull/81152) 修复 |
| 19 | 加密建议不符合最佳实践 | [#81127](https://github.com/kubernetes/kubernetes/issues/81127) | 进行中 |
| 20 | 默认向容器注入凭据不安全 | [#81128](https://github.com/kubernetes/kubernetes/issues/81128) | 已关闭，由 [#89193](https://github.com/kubernetes/kubernetes/pull/89193) 修复 |
| 21 | kubelet liveness 探针可用于探测主机网络 | [#81129](https://github.com/kubernetes/kubernetes/issues/81129) | **需要 KEP** |
| 22 | iSCSI 卷存储明文 secret 进日志 | [#81130](https://github.com/kubernetes/kubernetes/issues/81130) | 已关闭，由 [#81215](https://github.com/kubernetes/kubernetes/pull/81215) 修复 |
| 23 | 硬编码的凭据路径 | [#81131](https://github.com/kubernetes/kubernetes/issues/81131) | 已关闭，等待更多证据 |
| 24 | 日志轮转不是原子操作 | [#81132](https://github.com/kubernetes/kubernetes/issues/81132) | 需要修复 |
| 25 | 任意文件路径缺少边界限制 | [#81133](https://github.com/kubernetes/kubernetes/issues/81133) | 需要修复 |
| 26 | 不安全的 JSON 构造 | [#81134](https://github.com/kubernetes/kubernetes/issues/81134) | 部分修复 |
| 27 | kubelet 因错误处理不当而崩溃 | [#81135](https://github.com/kubernetes/kubernetes/issues/81135) | 已关闭，由 [#81135](https://github.com/kubernetes/kubernetes/issues/81135) 修复 |
| 28 | 旧式 token 永不过期 | [#81136](https://github.com/kubernetes/kubernetes/issues/81136) | 已关闭，作为 [#70679](https://github.com/kubernetes/kubernetes/issues/70679) 的一部分修复 |
| 29 | CoreDNS 跨 namespace 泄露集群内部信息 | [#81137](https://github.com/kubernetes/kubernetes/issues/81137) | 已关闭，随 CoreDNS v1.6.2 解决。[#81137](https://github.com/kubernetes/kubernetes/issues/81137)（评论） |
| 30 | Services 使用了可疑的默认函数 | [#81138](https://github.com/kubernetes/kubernetes/issues/81138) | 需要修复 |
| 31 | 容器管理器中 docker daemon 进程名不正确 | [#81139](https://github.com/kubernetes/kubernetes/issues/81139) | 已关闭，由 [#81083](https://github.com/kubernetes/kubernetes/pull/81083) 修复 |
| 32 | 在各处统一使用标准格式 | [#81140](https://github.com/kubernetes/kubernetes/issues/81140) | **需要 KEP** |
| 33 | 浅层健康检查带来虚假的安全感 | [#81141](https://github.com/kubernetes/kubernetes/issues/81141) | 已关闭，由 [#81319](https://github.com/kubernetes/kubernetes/pull/81319) 修复 |
| 34 | 硬编码使用不安全的 gRPC 传输 | [#81142](https://github.com/kubernetes/kubernetes/issues/81142) | **需要 KEP** |
| 35 | `Retry-After` 处理不正确 | [#81143](https://github.com/kubernetes/kubernetes/issues/81143) | 已关闭，由 [#91048](https://github.com/kubernetes/kubernetes/pull/91048) 修复 |
| 36 | isKernelPid 检查不正确 | [#81144](https://github.com/kubernetes/kubernetes/issues/81144) | 已关闭，由 [#81086](https://github.com/kubernetes/kubernetes/pull/81086) 修复 |
| 37 | Kubelet 支持不安全的 TLS 密码套件 | [#81145](https://github.com/kubernetes/kubernetes/issues/81145) | 已关闭，但 [#91444](https://github.com/kubernetes/kubernetes/issues/91444) 仍需修复（见[此评论](https://github.com/kubernetes/kubernetes/issues/81145#issuecomment-630291221)） |

> 💡 **译注**：注意第 3 项与第 5 项的差别，它解释了审计「发现」与「漏洞」不是一回事。第 3 项（HTTPS 连接未认证）被归为「留给用户配置」——因为该组件的设计前提就是由使用者提供证书校验配置，源码里不存在一个「本该校验却没校验」的缺陷；而第 5 项（`kubectl cp` 目录穿越）是实打实的输入校验缺失，因此被分配 CVE 编号。读这类表格时，`closed` 与 `CVE assigned` 是两种不同性质的收尾：前者表示社区已按某种方式回应，后者才有确定的攻击面修正。

### 意外收获

除了对具体 issue 的修复，2019 年第三方安全审计还推动了 Kubernetes 后续几个版本中面向安全的增强。一个例子是 [Kubernetes 增强提案（KEP）1933：通过静态分析防止日志泄露 secret](https://github.com/kubernetes/enhancements/tree/master/keps/sig-security/1933-secret-logging-static-analysis)，由 [Patrick Rhomberg](@PurelyApplied) 推动实现。作为该 KEP 的成果，[`go-flow-levee`](https://github.com/google/go-flow-levee)——一个配置用来检测 secret 被记录到日志的污点传播分析工具——被放进[脚本](https://github.com/kubernetes/kubernetes/blob/master/hack/verify-govet-levee.sh)中，作为 Prow presubmit 作业执行。该 KEP 在 v1.20.0 作为 Alpha 特性引入，v1.21.0 升为 Beta，v1.23.0 转为 Stable。稳定之后，该分析作为阻塞性 presubmit 测试运行。这个 KEP 也帮助解决了 2019 年第三方安全审计中的以下 issue：

- [#81114 Bearer token 被写入日志](https://github.com/kubernetes/kubernetes/issues/81114)
- [#81117 环境变量泄露敏感数据](https://github.com/kubernetes/kubernetes/issues/81117)
- [#81130 iSCSI 卷存储明文 secret 进日志](https://github.com/kubernetes/kubernetes/issues/81130)

{{< figure src="/images/posts/kubernetes/465-current-state-2019-third-party-audit/01-secret-logging-analysis.svg"
    caption="KEP-1933 的落地链路：污点分析工具以 go vet 插件形式进入 hack 脚本，最终作为阻塞性 Prow presubmit，从「人工审查 secret 是否进日志」变成「提交即拦截」。" >}}

## 遗留工作

37 项发现中的许多项，已在过去三年里由社区成员的工作修复。但我们仍有一些工作要做。以下是遗留工作的拆分，附带对修复这些待办 issue 的时间投入、复杂度以及生态收益的粗略估计。

#### 说明：

任何需要 KEP（Kubernetes 增强提案）的事项，都被视为*高*时间投入与*高*复杂度。对生态的收益大致等同于「保持该发现未修复」的风险，而风险由严重程度（Severity Level）加上漏洞被成功利用的可能性（Likelihood）决定。下表中的这些估计值与评级是作者的个人意见。个人或终端用户的威胁模型可能对修复某个具体 issue 的收益给出更高或更低的评价。

| 标题 | Issue | 时间投入 | 复杂度 | 对生态的收益 |
| --- | --- | --- | --- | --- |
| Kubernetes 不提供证书吊销能力 | [#81111](https://github.com/kubernetes/kubernetes/issues/81111) | 高 | 高 | 中 |
| 使用 InsecureSkipVerify 及其他 TLS 弱点 | [#81119](https://github.com/kubernetes/kubernetes/issues/81119) | 高 | 高 | 中 |
| `kubectl` 可被恶意 Pod 描述触发本地 OOM | [#81123](https://github.com/kubernetes/kubernetes/issues/81123) | 中 | 中 | 中 |
| PID 获取不当导致 cgroup 迁移错误 | [#81124](https://github.com/kubernetes/kubernetes/issues/81124) | 中 | 中 | 中 |
| kubelet liveness 探针可用于探测主机网络 | [#81129](https://github.com/kubernetes/kubernetes/issues/81129) | 高 | 高 | 中 |
| API Server 支持不安全的 TLS 密码套件 | [#81145](https://github.com/kubernetes/kubernetes/issues/81145) | 中 | 中 | 低 |
| kubelet 把 PID 移入 manager cgroup 时的 TOCTOU | [#81113](https://github.com/kubernetes/kubernetes/issues/81113) | 中 | 中 | 低 |
| 日志轮转不是原子操作 | [#81132](https://github.com/kubernetes/kubernetes/issues/81132) | 中 | 中 | 低 |
| 任意文件路径缺少边界限制 | [#81133](https://github.com/kubernetes/kubernetes/issues/81133) | 中 | 中 | 低 |
| Services 使用了可疑的默认函数 | [#81138](https://github.com/kubernetes/kubernetes/issues/81138) | 中 | 中 | 低 |
| 在各处统一使用标准格式 | [#81140](https://github.com/kubernetes/kubernetes/issues/81140) | 高 | 高 | 极低 |
| 硬编码使用不安全的 gRPC 传输 | [#81142](https://github.com/kubernetes/kubernetes/issues/81142) | 高 | 高 | 极低 |

如果你想动手修复这些需要帮助的发现，请考虑加入 [Kubernetes SIG Security](https://github.com/kubernetes/community/tree/master/sig-security#contact)：参加我们每两周一次的会议，或到我们的 Slack 频道聊聊。

---

## 总结

- **这是一次公开对账**：37 项发现逐条给出三年后的状态，比审计报告本身更有参考价值——它展示了社区处理安全问题的真实节奏。
- **两类收尾要分清**：`closed` 只表示社区已回应（可能通过文档、重构或声明为「用户责任」），`CVE assigned` 才意味着有明确的攻击面被修补。
- **慢在哪**：需要 KEP 的 5 项大多是设计层面的改动（证书吊销、TLS 默认值、gRPC 传输安全），它们动的是 API 与兼容性承诺，不是补丁能解决的。
- **副产品最重要**：KEP-1933 把「secret 别进日志」从人工审查变成阻塞性 presubmit，一次解决 3 项发现，这类机制性修复的收益远大于逐条打补丁。
- **读表的正确姿势**：把「时间投入 / 复杂度 / 收益」三列一起看——有 2 项是高投入 + 极低收益，说明并非所有发现都值得优先修，威胁模型决定优先级。
