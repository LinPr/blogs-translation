# Kubernetes v1.33：从 Secret 到 ServiceAccount，镜像拉取鉴权的演进

> 原文标题：Kubernetes v1.33: From Secrets to Service Accounts: Kubernetes Image Pulls Evolved
> 原文链接：https://kubernetes.io/blog/2025/05/07/kubernetes-v1-33-wi-for-image-pulls/
> 发布日期：2025-05-07
> 原文作者：Anish Ramasekar（Microsoft）

---

## 核心要点

- Kubernetes v1.33 以 alpha 引入 **Service Account Token Integration for Kubelet Credential Providers**（KEP-4412）：kubelet 把 Pod 专属的 ServiceAccount token 交给凭据提供者，由后者换成镜像仓库的短期凭据。
- 它取代两类旧做法：长期有效、难以轮换的 `imagePullSecrets`，以及节点级凭据提供者——后者让同节点上任何 Pod 共用同一份凭据，没有工作负载隔离。
- token 由 kubelet 生成，短生命周期、自动轮换，符合 OIDC ID token 语义，通过 `CredentialProviderRequest` 一并传给插件。
- 启用需要两步：kubelet 上开 `ServiceAccountTokenForKubeletCredentialProviders` feature gate，并在凭据提供者配置里用 `tokenAttributes` 字段声明「愿意接收 token」。
- 项目计划在 v1.34 将其推进到 beta，重点是 token 生成缓存、让提供者自行决定凭据缓存策略，以及与 Ensure Secret Pulled Images 协同。

## 导读

Kubernetes 这些年一直在把「长期凭据」换成「短生命周期、可轮换的身份」：ServiceAccount token 已经从静态 Secret 变成 OIDC 兼容的投影 token。但镜像拉取是最后一个没跟上的环节——集群要么存一堆难以轮换的 image pull secret，要么靠节点级插件，代价是同节点所有 Pod 共享凭据。v1.33 的 alpha 特性把这两条路并成一条：用 Pod 的 ServiceAccount token 去换仓库的临时凭据。读完你会清楚它解决的是哪一类权限扩散问题、请求在 kubelet 与插件之间怎么流转，以及为什么现在还不能直接上生产。

---

Kubernetes 一直在稳步演进，以减少对存放在 API 中的长期凭据的依赖。这一转变的典型例子，是 Kubernetes Service Account（KSA）token 从长期有效的静态 token，过渡为短生命周期、自动轮换、且符合 OpenID Connect（OIDC）语义的 token。这一进步让工作负载无需持久化 Secret 就能安全地向外部服务做认证。

然而，还有一大块空白：**镜像拉取认证**。今天，Kubernetes 集群要么依赖存放在 API 里的 image pull secret——长期有效、难以轮换；要么依赖节点级的 kubelet 凭据提供者——节点上任何 Pod 都能拿到同一份凭据。这带来了安全与运维上的双重挑战。

> 💡 **译注**：为什么长期 image pull secret 是块「难啃的硬骨头」？因为它是按 namespace 存放、按 Pod/ServiceAccount 引用的一份静态凭据。轮换意味着要改遍所有引用它的 namespace 和对象，于是实际运维中大家干脆不轮换；而一份泄露的 secret 往往对应仓库里的一整片镜像，而不是某个工作负载能访问的那一小片。这正是「最小权限」和「临时认证」两条原则同时被破坏的地方。

为此，Kubernetes 引入了 **Service Account Token Integration for Kubelet Credential Providers**，目前处于 **alpha** 阶段。该增强让凭据提供者可以用 Pod 专属的 ServiceAccount token 去获取仓库凭据，kubelet 再用这个凭据拉取镜像——从而不再需要长期有效的 image pull secret。

## image pull secret 的问题

目前，Kubernetes 管理员处理私有容器镜像拉取主要有两种选择：

1. **存放在 Kubernetes API 中的 image pull secret**

   - 这些 secret 往往长期有效，因为它们很难轮换。
   - 它们必须被显式挂到 ServiceAccount 或 Pod 上。
   - 拉取 secret 一旦泄露，就可能导致未授权的镜像访问。
2. **kubelet 凭据提供者**

   - 这类提供者在节点级别动态获取凭据。
   - 节点上运行的任何 Pod 都能访问同一份凭据。
   - 没有按工作负载做隔离，安全风险随之升高。

两种做法都不符合**最小权限**与**临时认证**的原则，Kubernetes 因此留下了一个安全缺口。

下图对比了两种旧做法与新做法的凭据可见范围：

{{< figure src="/images/posts/kubernetes/639-kubernetes-v1-33-wi-for-image-pulls/01-before-after.svg" caption="左边两种旧做法都把凭据的作用域放得比工作负载更大；右边把凭据绑定到 Pod 的身份上，作用域收窄到单个工作负载，且可自动轮换。" >}}

## 解决方案：为 kubelet 凭据提供者集成 ServiceAccount token

这项新增强让 kubelet 凭据提供者在获取镜像仓库凭据时可以使用**工作负载身份（workload identity）**。凭据提供者不再依赖长期 secret，而是用 ServiceAccount token 去申请与特定 Pod 身份绑定的短期凭据。

这一做法带来：

- **工作负载级认证**：
  镜像拉取凭据被限定在某个特定的工作负载上。
- **临时凭据**：
  token 自动轮换，消除了长期 secret 带来的风险。
- **无缝集成**：
  与 Kubernetes 现有的认证机制配合工作，符合云原生安全最佳实践。

## 工作机制

### 1. 为凭据提供者提供 ServiceAccount token

如果 kubelet 通信的凭据提供者已经声明愿意接收用于镜像拉取的 ServiceAccount token，kubelet 就会为 ServiceAccount 生成**短生命周期、自动轮换**的 token。这些 token 符合 OIDC ID token 语义，作为 `CredentialProviderRequest` 的一部分提供给凭据提供者。凭据提供者随后可以用这个 token 向外部服务做认证。

### 2. 镜像仓库认证流程

- Pod 启动时，kubelet 向**凭据提供者**请求凭据。
- 如果凭据提供者已声明接收 token，kubelet 会为该 Pod 生成一个 **ServiceAccount token**。
- **该 ServiceAccount token 被包含在 `CredentialProviderRequest` 中**，凭据提供者据此完成认证，并用它向仓库（例如 AWS ECR、GCP Artifact Registry、Azure ACR）换取**临时的镜像拉取凭据**。
- kubelet 随后用这些凭据代表该 Pod 拉取镜像。

{{< figure src="/images/posts/kubernetes/639-kubernetes-v1-33-wi-for-image-pulls/02-token-exchange.svg" caption="一次镜像拉取的四方交互：kubelet 把 Pod 的 ServiceAccount token 塞进 CredentialProviderRequest，插件拿 token 向仓库换取短期凭据，最后 kubelet 用该凭据拉镜像。" >}}

> 💡 **译注**：注意分工——kubelet 只负责「签发 token 和最终拉镜像」，真正的协议细节（怎么把 token 换成 ECR/ACR 凭据）留在外部插件里。这样 Kubernetes 核心不必内置各家云厂商的认证方言，插件也能自行演进；代价是这份能力能否落地，取决于你是否有一个支持 `tokenAttributes` 的提供者。

## 这一做法的收益

- **安全性**：
  消除长期有效的 image pull secret，缩小攻击面。
- **更细的访问控制**：
  凭据绑定到单个工作负载，而不是整个节点或整个集群。
- **运维简化**：
  管理员不再需要手工管理和轮换 image pull secret。
- **合规性改善**：
  帮助企业满足「禁止在集群中存放持久凭据」的安全策略。

## 下一步

针对 Kubernetes **v1.34**，我们计划把该特性推进到 **beta**，同时继续收集用户反馈。

在接下来的版本中，我们将聚焦于：

- 实现**缓存机制**，提升 token 生成的性能。
- 给凭据提供者更多**灵活性**，由其决定返回给 kubelet 的仓库凭据如何缓存。
- 让该特性与 [Ensure Secret Pulled Images](https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/2535-ensure-secret-pulled-images) 协同工作，确保在用 ServiceAccount token 做认证时，使用某镜像的 Pod 确实有权访问该镜像。

你可以在 Kubernetes 文档的 [service account token for image pulls](/docs/tasks/administer-cluster/kubelet-credential-provider/#service-account-token-for-image-pulls) 页面了解更多细节。

也可以关注 [KEP-4412](https://kep.k8s.io/4412)，跟踪该特性在后续 Kubernetes 版本中的进展。

## 试用

要试用该特性：

1. **确保运行 Kubernetes v1.33 或更高版本**。
2. **在 kubelet 上启用 `ServiceAccountTokenForKubeletCredentialProviders` feature gate**。
3. **确保凭据提供者支持**：
   修改或更新你的凭据提供者，使其使用 ServiceAccount token 做认证。
4. **更新凭据提供者配置**，通过设置 `tokenAttributes` 字段，让提供者声明愿意接收用于镜像拉取的 ServiceAccount token。
5. **部署一个 Pod**，让它通过该凭据提供者从私有仓库拉取镜像。

我们非常希望听到你对这个特性的反馈。请在 Kubernetes Slack 的 [#sig-auth-authenticators-dev](https://kubernetes.slack.com/archives/C04UMAUC4UA) 频道联系我们（邀请链接见 <https://slack.k8s.io/>）。

## 如何参与

如果你有兴趣参与该特性的开发、提供反馈，或参与其他正在进行的 **SIG Auth** 项目，请在 Kubernetes Slack 的 [#sig-auth](https://kubernetes.slack.com/archives/C0EN96KUY) 频道联系我们。

也欢迎参加每两周一次的 [SIG Auth 会议](https://github.com/kubernetes/community/blob/master/sig-auth/README.md#meetings)，会议在隔周的周三举行。

---

## 总结

- **它补的是「最后一公里」**：ServiceAccount token 早已 OIDC 化，唯独镜像拉取还在用静态 secret 或节点级凭据。KEP-4412 把这条链路接到工作负载身份上，最小权限和可轮换这两件事才算闭环。
- **隔离粒度是节点 vs Pod**：旧方案的根因不是「凭据存在哪」，而是「谁能用它」。节点级提供者的作用域是整个节点，任何调度上来的 Pod 都能借用；新方案把作用域压到单个 Pod 的 ServiceAccount 身份。
- **启用是两步，不是一步**：除了 kubelet 的 feature gate，还必须在凭据提供者配置里写 `tokenAttributes` 显式 opt-in。只开 gate 而没有改插件，行为与之前完全一样——这点最容易在试用时误判。
- **alpha 阶段的边界**：token 生成还没有缓存、凭据缓存策略由核心决定、与 Ensure Secret Pulled Images 的联动尚未完成。对镜像拉取频率高的集群，这些都会直接影响 kubelet 与仓库的压力，v1.34 beta 前不建议上生产。
- 一句话：这是 Kubernetes 把「长期凭据」系统性替换成「工作负载身份」的又一步，方向明确，但眼下是一个需要配套插件才能兑现的 alpha 能力。
