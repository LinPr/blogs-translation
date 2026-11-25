# 用 Kyverno 自动化机密容器（CoCo）基础设施

> 原文标题：Automating Confidential Containers (CoCo) infrastructure with Kyverno
> 原文链接：https://www.cncf.io/blog/2026/05/19/automating-confidential-containers-coco-infrastructure-with-kyverno/
> 发布日期：2026-05-19
> 原文作者：Shuting Zhao（Nirmata，Project Maintainer）、Pradipta Banerjee（CNCF Confidential Containers Maintainer）

---

## 核心要点

- CoCo 的信任模型把 Kubernetes 控制平面视为**明确不可信**，因此 Pod spec 必须由运行时通过远程证明（remote attestation）自行验证——代价是应用团队被迫承担大量基础设施细节。
- 一个 CoCo 工作负载通常要写对 `runtimeClass`、`initdata`（含证明服务器地址、镜像策略、kata-agent 策略）、可选的 sealed secrets、attestation initcar 与 mTLS sidecar。
- 方案是用 Kyverno 在准入阶段自动注入这些配置并提前校验输入，把「易错的手工步骤」变成「一次定义、处处生效」的策略。
- 关键一点是「信任悖论」的化解：Kyverno 跑在不可信控制平面里，它只负责**运维自动化**，不负责建立信任；真正的安全判定点仍然是 CoCo 的远程证明与 Kata agent policy。
- 分权模型是三层：平台团队装 initdata、App Security 团队提供 initdata 与证明服务、App Dev 团队只提交业务 manifest。
- 密钥只在证明成功**之后**才下发，因此 initdata 一旦被控制平面篡改，会被证明过程检出。

## 导读

机密容器（Confidential Containers，CoCo）把安全边界挪到了「连 Kubernetes 控制平面都不信」的位置：Pod spec 由运行时自己验证，镜像与 initdata 都得通过远程证明。安全模型是严谨了，但部署体验急剧恶化——一个普通应用团队要写对好几项 CoCo 专属配置，写错就是准入失败或启动失败。这篇文章给出的答案是把这些「接线工作」交给 Kyverno：准入时自动 mutate 注入 `runtimeClass` 和 `initdata`，同时 validate 把非法配置挡在门外。文章最有价值的部分不是功能清单，而是它对「Kyverno 自己在不可信控制平面里，凭什么信它」这个反问的回答。

---

Confidential Containers（CoCo）为容器化工作负载增加了一层关键的安全防护，在平台有一部分本身不被信任的环境中尤其重要。然而，部署启用了 CoCo 的工作负载，往往要求应用团队去管理一堆基础设施细节，而这些细节很容易搞错。借助 Kyverno 作为 Policy as Code 引擎，平台团队可以自动化掉大部分 CoCo 专属的接线工作，既改善开发者体验，又保留零信任安全模型的核心。

### 理解 Confidential Containers（CoCo）

Confidential Containers（CoCo）是一个开源倡议，专注于在不可信环境中保护容器工作负载。

CoCo 信任模型的基本信条是：Kubernetes 控制平面被明确视为不可信。因此，由 Kubernetes 控制平面提供的任何 Pod spec 都被视为不可信，必须由运行时环境在使用前完成验证。这个验证过程通常通过远程证明（remote attestation）来完成。

> 💡 **译注**：这个「反直觉」的前提正是 CoCo 与常规加密方案的差别所在。传统思路是在控制平面加权限、加准入校验，默认控制平面是可信的「裁判」；而 CoCo 把控制平面当作可能已被攻破的中转站——攻击者若拿到 API server 或 kubelet 的权限，就能任意改写 Pod spec。所以 CoCo 让工作负载在里面自己「验货」：你声明的镜像摘要、initdata 摘要必须和我实际拿到的对得上，对不上就拒绝启动。这也是为什么下面那些字段必须由应用侧签名、而不能只由平台侧注入。

### 一个启用 CoCo 的工作负载通常需要什么

打算跑在 CoCo 环境里的 Pod，其 spec 需要包含以下内容：

- **`runtimeClass`（通常必需）：** 指定所需的机密运行时环境。
- **`initdata`（通常必需）：** 该组件为机密环境提供引导配置。它包含远程证明服务器细节、容器镜像策略、kata-agent 策略等关键信息。这些信息对建立信任至关重要，并通过远程证明来验证。参考：<https://confidentialcontainers.org/docs/features/initdata/>
- **`sealed secrets`（可选）：** 应用所需的任何密钥。sealed secrets 是对真实密钥的引用，只有在远程证明成功之后才会提供给应用。参考：<https://confidentialcontainers.org/docs/features/sealed-secrets/>
- **`attestation initcar`（可选）：** 一个可选的初始化容器，用于辅助证明过程。
- **`mTLS sidecar`（可选）：** 一个可选 sidecar 容器，用于安全通信。

### 实际部署中的挑战

CoCo 的技术要求给最终用户带来了几个现实问题：

1. **基础设施关切被推给了应用团队：** 开发者常常被迫去管理 CoCo 相关的复杂基础设施细节，给部署流程增加了摩擦。
2. **Pod 准入与启动失败：** initdata 格式错误或不完整、annotation 不正确、缺少策略字段，都可能让工作负载创建或执行失败。

### 解决方案：用 Kyverno 自动化 CoCo 基础设施

要解决这些问题，平台需要两项能力：自动注入所需的 CoCo 相关配置，以及对 CoCo 相关输入做早期校验。提出的方案是把 Kyverno 作为 Policy as Code 引擎来用。

Kyverno 是一个 Kubernetes 原生策略引擎，可以在准入阶段用策略对资源做 mutate 和 validate，从而让 CoCo 基础设施元素被一致地应用，非法的配置被尽早拒绝。

### 信任悖论：不可信控制平面里的 Kyverno

Kyverno 本身运行在 Kubernetes 控制平面之内，而 CoCo 信任模型把这个控制平面划为不可信。这就引出一个关键问题：我们凭什么信任 Kyverno 提供的东西？

关键点在于：**Kyverno 用于运维自动化，不用于建立信任**。Kyverno 的唯一用途是让部署更容易。应用所有者始终保有通过远程证明验证一切的最终责任，包括：

- 通过使用签名容器镜像来验证容器镜像 – <https://confidentialcontainers.org/docs/features/signed-images/>
- 通过 Kata agent policy 验证 Pod spec – <https://github.com/kata-containers/kata-containers/blob/main/docs/how-to/how-to-use-the-kata-agent-policy.md>

所以 Kyverno 改善的是部署的易用性，而 CoCo 的证明与运行时策略仍然是安全决策点。

*图：Kyverno 与 Confidential Containers 集成的高层概览*

## Kyverno 实战：一个示例部署流程

实现这个方案，需要不同团队之间清晰的职责分离：

- **平台与基础设施团队：** 负责管理底层 Kubernetes 基础设施。该团队同时把 initdata 配置加入集群，通常为应用团队分配特定命名空间，并把开发者映射到这些命名空间。
- **应用安全团队：** 负责管理凭据及应用的其它安全事项。该团队提供 initdata 配置，其中包含远程证明服务器细节、容器镜像策略和密钥引用。他们还拥有实际的远程证明服务器，以及应用的凭据/密钥管理服务器。
- **应用开发团队：** 负责部署与管理应用 manifest。

完整的实操演示可观看 CoCo 社区录屏[回放](https://zoom.us/rec/play/zC2KFSObF0bLP8YSc_WbaFqWHo56XEBqHIyuDOIOjgEiJXYmOqCdA5FNh6-MBfI0_NZ_kKpVdBhCT1v3.TMUPFCaRSz7VcG15?eagerLoadZvaPages=sidemenu.billing.plan_management&accessLevel=meeting&canPlayFromShare=true&from=share_recording_detail&continueMode=true&oldStyle=true&componentName=rec-play&originRequestUrl=https%3A%2F%2Fzoom.us%2Frec%2Fshare%2Fn6TQ7sdKejxpowMEDQcTuB9MyCQeHp-eQ-XwPUDNtqrSHan3rn7g2PLQtLGZS5Q5.BmKO9ygVqXNn-a0U)，演示片段从 18:00 开始。所有示例 CoCo 策略都可以在 [Kyverno 策略库](https://main.kyverno.io/policies/)中找到，并可用 Confidential Computing 标签筛选。

### 部署与证明流程

1. **配置：** 应用安全团队提供必要的 `initdata` 配置。
2. **策略执行：** 应用开发团队部署他们的应用 manifest。根据平台团队用 Kyverno 定义的策略，应用会被定位到特定命名空间，所有相关变更（例如添加 `initdata` 和 `runtimeClass`）会自动加到 Pod manifest 上。
3. **运行时证明：** 在 Pod 运行之前，Pod 的运行时环境会触发远程证明以获取镜像签名密钥。远程证明过程会校验 `initdata`。这确保应用安全团队能够发现 Kubernetes 控制平面对 `initdata` 所做的任何修改。
4. **有条件下发密钥：** 任何所需的凭据或密钥只在证明成功**之后**才下发。这确保敏感数据——例如容器镜像签名验证密钥或应用密钥——受到保护，只有经过验证的机密环境中才可用。

下图把这三层职责和准入/运行时的分界画在一起：

{{< figure src="/images/posts/cncf/1486-automating-confidential-containers-coco-infrastructure-with-kyverno/01-admission-flow.svg" caption="职责与流程分界：平台团队装好 Kyverno 策略，应用开发团队只提交业务 manifest，准入阶段由 Kyverno 注入 runtimeClass 与 initdata；真正的安全判定发生在运行时——远程证明校验 initdata，通过后才下发 sealed secrets。" >}}

通过用 Kyverno 自动化 CoCo 的基础设施层面，组织可以为开发者提供一条更简单、更健壮的路径来部署机密工作负载，同时不损害零信任安全模型。

### 结论

Confidential Containers 通过假设控制平面不可信来强化工作负载安全，但同样的模型会让应用团队的日常部署变得更困难。Kyverno 帮助弥合这个运维缺口：在 Pod 被准入之前自动注入所需的 CoCo 配置，并校验关键输入，减少脆弱的手工步骤，把常见配置错误挡在早期。

对平台团队而言，这为规模化机密工作负载提供了一条可行的路径：一次性标准化 CoCo 要求，在所有地方强制执行，让应用团队专注于交付代码，而不是把基础设施细节一块块缝进每个 manifest。结果是更可靠的接入体验、更少的部署失败，以及在不牺牲交付速度的前提下更强的零信任态势。

---

## 总结

1. **安全边界搬到了运行时，运维复杂度却落在开发者身上**：CoCo 假设控制平面不可信，于是每个 Pod 都要自带 `runtimeClass`、`initdata`（证明服务器、镜像策略、kata-agent 策略），这几项写错就是准入失败或启动失败，天然适合交给策略引擎处理。
2. **Kyverno 的定位要说清楚**：它是「运维自动化」而不是「信任根」。信任来自远程证明和 Kata agent policy，Kyverno 只是把易错的重复劳动自动化；把这句话写进架构文档，能避免安全评审被「策略引擎本身不可信」卡住。
3. **分权比自动化更重要**：平台团队管命名空间与策略，App Security 团队产出并签名 initdata，App Dev 团队只管业务 manifest。三者分离之后，initdata 的改动必须经过安全团队，控制平面篡改会在证明时暴露。
4. **密钥下发点是天然的信任边界**：sealed secrets 只在证明成功后交付，这是整个模型里最值得强调的一步——它让「篡改 Pod spec」从「悄悄生效」变成「拿不到密钥」。
5. **边界仍要守住**：Kyverno 能保证配置一致、拦截明显错误，但无法证明镜像内容本身；镜像仍需签名与验证，否则自动化只是把错误配置做得更快、更一致。
