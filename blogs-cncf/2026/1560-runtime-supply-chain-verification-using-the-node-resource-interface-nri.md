# 用 Node Resource Interface（NRI）在运行时校验软件供应链

> 原文标题：Runtime Supply Chain Verification using the Node Resource Interface (NRI)
> 原文链接：https://www.cncf.io/blog/2026/07/30/runtime-supply-chain-verification-using-the-node-resource-interface-nri/
> 发布日期：2026-07-30
> 原文作者：Sascha Grunert

---

## 核心要点

- 当前主流的镜像供应链校验工具（Kyverno、OPA Gatekeeper、Sigstore Policy Controller）都挂在 API Server 的 admission webhook 上，而 static pod、直接访问 kubelet、以及 webhook 本身故障这三条路径都能绕过它们。
- Supply Chain NRI Plugin 把校验点下移到容器运行时的 `CreateContainer` 钩子，运行时对每个容器**同步**调用插件，返回 error 即拒绝启动容器。
- 插件校验三类证明：**SLSA Provenance**（怎么构建的）、**VEX**（已知漏洞是否可被利用）、**VSA**（是否有可信方已完成校验），一次 OCI Referrers API 调用即可取回全部。
- VSA 优先且命中即短路：只要存在可信验证方签发的、通过的 VSA，就不再重复做 SLSA 与 VEX 校验，把密码学开销从每个节点收敛到 CI/CD 一次。
- 默认 `verification = "disabled"`，落地路径是「观察 → 按 namespace 收紧 → 强制」三段；热点配置 `SIGHUP` 热加载，无需重启 Pod。
- 威胁模型的前提是节点本身可信：攻破节点 root 的攻击者可以杀插件进程、改策略文件，或直接在运行时配置里关掉 NRI。

## 导读

这篇文章回答一个很具体的问题：镜像签名与证明的校验，究竟应该发生在哪一层？作者盘点了 admission webhook 方案在 Kubernetes 里留下的几个真实缺口——static pod 不过 webhook、直接打 kubelet 不过 webhook、webhook 挂了要在「集群锁死」和「静默放行」之间二选一——然后给出了一个下移一层的答案：把校验做成 NRI 插件，挂在容器运行时的 `CreateContainer` 钩子上。读完你能拿到三样东西：NRI 钩子为什么在架构上不可跳过、SLSA/VEX/VSA 三类证明各自回答什么问题、以及一个从只观察不拦截到全量强制的渐进式上线方案。作者也把边界划得很清楚——这套方案防的是「校验漏网」，不是「节点被攻破」。

---

当前被广泛使用的容器供应链校验工具，大多工作在 Kubernetes API 层，以 admission webhook 的形式存在（例如 Kyverno、OPA Gatekeeper、Sigstore Policy Controller）。它们拦截 Pod 创建请求，检查签名与证明（attestation），然后决定准入还是拒绝。

但 admission webhook 依赖显式配置与网络连通性。namespace selector 配错了，校验就会被静默跳过。admission webhook 出现故障时，你只能在「集群锁死」和「静默绕过」之间做选择。而 static pod 与直接访问 kubelet API 这两条路径，则完全绕开了 admission webhook。

那么，如果把校验往下挪一层——挪到容器运行时本身呢？无论容器是怎么被调度出来的，它都必须经过这里。

这正是 Supply Chain NRI Plugin 所做的事。它最初是作为 CRI-O 的一个树内（in-tree）特性提出的，但社区反馈更倾向于插件方案：这样它既能用于 CRI-O 也能用于 containerd，有独立的发布节奏，同时让运行时的关键路径保持简单。

## API Server 之下的那块空白

Kubernetes 文档明确记录过这些绕过路径。举例来说，static pod 由 kubelet 直接管理。即使它的 mirror pod 准入失败，容器依然会跑起来。一个 namespace 名非法的 static pod 会变得对 API 完全不可见。这些容器没有一个会经过 admission webhook，因此在这一层配置的镜像校验，对它们根本不生效。

这些不是理论上的风险。已经有公开披露的技术，通过操纵 mutating webhook 来迷惑 validating webhook，这意味着校验可以被静默绕过。

还有可用性这一面：OPA Gatekeeper 关于 fail-closed 的文档描述过一个死锁场景——在一次全集群范围的节点删除之后，fail-closed 的 webhook 会阻止节点恢复。也就是说 admission webhook 既可能漏掉容器（安全缺口），也可能阻断恢复（可用性缺口）。

admission webhook 是必要的第一层，但作为唯一的一层并不充分。纵深防御意味着要在某个无法被跳过的点上强制执行策略，无论容器是如何被调度出来的。

{{< figure src="/images/posts/cncf/1560-runtime-supply-chain-verification-using-the-node-resource-interface-nri/01-two-layers.svg"
    caption="Admission webhook 与 NRI 插件的关系：前者看得见 API 请求，后者看得见真正被执行的每个容器，二者是纵深防御的两道关卡而非替代关系。" >}}

## 在运行时这一层做校验

Node Resource Interface（NRI）是一个插件 API，CRI-O（1.28+）与 containerd（1.7+，自 2.0 起默认启用）都支持它。它让**长寿命**的插件（常驻守护进程，而不是每个容器执行一次的一次性钩子）能够挂接到容器生命周期事件上。当插件订阅了 `CreateContainer`，运行时会**在容器启动前同步调用它**。如果插件返回错误，容器就被拒绝。

Supply Chain NRI Plugin 用的正是这个钩子点。每一次 `CreateContainer` 调用，它都会：

- 从运行时注解中提取镜像引用与 digest。
- 从 OCI registry 获取供应链证明。
- 按 namespace 策略校验这些证明。
- 放行或拒绝该容器。

这补上了 CRI-O 已有的 `containers-policy.json` 的盲区：后者校验镜像签名，但不覆盖证明内容——例如来源（provenance）、漏洞状态、或验证摘要。

> 💡 **译注**：为什么「同步」这两个字是整篇文章的关键？异步钩子（比如某些 post-start 回调）只能事后补救，容器已经在跑了；而 `CreateContainer` 的同步语义意味着插件的返回值就是容器能否启动的判据。这也是为什么这条路径「无法从 API 层绕过」——它不在 API 请求链上，而在容器生命周期的必经之路上。代价同样明确：插件的延迟会直接变成容器启动延迟，所以后面所有关于缓存、并发去重、熔断的设计都不是锦上添花，而是必需品。

admission webhook 可以被跳过，但 NRI 钩子无法从 API 层绕过，因为运行时对每个容器都会同步调用它。这也包括来自预拉取或已缓存镜像的容器。校验发生在**容器创建**时，而不是镜像拉取时，所以即便镜像是几小时前拉起、当时没做证明检查，它在运行前依然会被校验。

节点上的每个容器都要经过运行时。没有会忘记配置的标签，没有会被打断的 webhook 网络路径，namespace 之间也没有缝隙。

**关于威胁模型的说明：** 这个方案假定节点完整性。拥有 root 权限的攻击者可以杀掉插件进程、替换磁盘上的策略文件，或者干脆在运行时配置里关掉 NRI（例如 containerd 的 `nri: { disable: true }`、CRI-O 的 `--enable-nri=false`）。运行时校验堵住的是 API Server 与容器之间的缺口，它并不防御一台已被完全攻破的节点。

## 校验了什么

插件校验三类证明，每一类回答关于容器镜像的一个不同问题：

**SLSA（Supply-chain Levels for Software Artifacts）Provenance（这是怎么构建出来的？）**：证明该镜像由某个特定构建器、从特定源码、在特定构建环境中产出。插件会校验证明签名、比对构建器身份是否在可信列表中、校验源码仓库，并使用 SLSA Provenance v1 的 predicate 类型确认构建类型。

**VEX（Vulnerability Exploitability eXchange）（已知漏洞到底可不可利用？）**：VEX 文档声明某个已知 CVE 的状态是 `not_affected`、`under_investigation`、`fixed` 还是 `affected`。任何 `affected` 状态都会在 enforce 模式下阻断容器。当存在多份 VEX 文档时，以最严格的结论为准。实现遵循 OpenVEX v0.2.0 规范。

**VSA（Verification Summary Attestation）（是否已有可信方替我校验过了？）**：VSA 来自一个已经完成了完整 SLSA 与 VEX 校验的可信验证服务。如果插件找到来自可信验证方的、有效的、通过状态的 VSA，它会短路掉其他所有检查，直接放行镜像。这让校验能力可以扩展到大集群，而无需在每个节点上重复做密码学运算。

三类证明都通过每个 image digest 一次 OCI Referrers API 调用被发现（以 cosign 的 tag 方式作为回退）。证明签名使用 sigstore-go 做密码学校验，同时支持 keyless（Fulcio/OIDC）与基于密钥两种模式。

## 校验流程与韧性设计

流程起始于容器运行时调用插件的 `CreateContainer` 钩子。插件提取 image digest、查该 namespace 的策略、查本地缓存，缓存未命中时从 registry 获取证明。

{{< figure src="/images/posts/cncf/1560-runtime-supply-chain-verification-using-the-node-resource-interface-nri/02-verify-flow.svg"
    caption="CreateContainer 钩子内的校验顺序：VSA 优先且命中即短路；无 VSA 时 SLSA 与 VEX 并行执行，最终落到放行或拒绝。" >}}

工作流里内嵌的设计决策：

- **VSA 优先**：最先检查。VSA 失败即硬拒绝，没有回退。
- **并行执行**：若不存在可信 VSA，SLSA provenance 与 VEX 校验并行执行。

**缓存与预热**：结果以「image digest + namespace」为键缓存，TTL 可配置。启动时，插件通过 NRI 的 `Synchronize` 回调拿到所有正在运行的容器，并在后台预热缓存，这样插件重启不会引发对 registry 的惊群式请求。

插件还会对并发请求去重：当多个容器引用同一镜像时，只执行一次校验，其余请求共享结果。按 registry 划分的熔断器避免某个 registry 宕机导致级联失败。并发信号量限制并行拉取数量，指数退避重试处理瞬时错误。

> 💡 **译注**：这里的设计顺序值得细看——「VSA 优先 → 并行 SLSA/VEX → 结果缓存 → 并发去重 → 熔断 → 信号量」其实是把可靠性模式按「访问远程依赖」的典型顺序叠了一遍。之所以必须这么叠，是因为 `CreateContainer` 是同步的：registry 抖动会立刻变成 Pod 起不来。缓存 TTL 与失败 TTL 分开（`cache_ttl` 与 `cache_failure_ttl`）也是同一个道理的延伸——成功的结论可以长期复用，失败的结论必须很快过期，否则一次网络抖动会让某个镜像在 24 小时内都进不来。

## 配置设计：刻意分成两层

一个只想调缓存 TTL 的运维，不应该被迫在同一份文件里翻找信任根定义。插件有意把运行参数与安全策略分开。

[**运行配置**](https://github.com/saschagrunert/nri-supply-chain/blob/main/docs/config.md#operational-config)是一个 TOML 文件，控制插件行为：校验模式、超时、缓存 TTL、metrics 端点、熔断器参数。

```
verification = "enforce"
fetch_timeout = "30s"
fetch_failure_policy = "warn"
cache_ttl = "24h"
cache_failure_ttl = "5m"
policy_dir = "/etc/nri-supply-chain/policies"
```

[**策略文件**](https://github.com/saschagrunert/nri-supply-chain/blob/main/docs/config.md#policy-files)是放在一个目录里的 JSON 文档，每个 Kubernetes namespace 一份。`default.json` 应用于所有 namespace，除非被覆盖。名为 `production.json` 的文件应用于 `production` namespace。namespace 策略可以从默认策略继承并覆盖特定段落，也可以完全替换它。

```
{
  "trust": {
    "issuers": ["https://token.actions.githubusercontent.com"],
    "sanPatterns": ["https://github.com/saschagrunert/nri-supply-chain/**"],
    "sources": ["github.com/saschagrunert/*"]
  },
  "slsa": { "missingPolicy": "deny" },
  "vex": { "missingPolicy": "deny" }
}
```

缓存大小、超时这类运行参数会随基础设施变化。而安全策略——你信任谁、你要求什么——随合规要求变化。把两者分开，意味着它们可以由不同团队、按不同节奏管理。

## 上手试试

插件二进制支持 `--verify-image` 参数，可以在不连接 NRI 的前提下，用当前配置的策略测试单个镜像。`--validate` 参数用于检查配置与策略文件是否有错，全程不访问任何 registry。

用上一节的策略测试：

```
$ nri-supply-chain --config config.toml \
    --verify-image ghcr.io/saschagrunert/nri-supply-chain:0.1.5

{
  "image": "ghcr.io/saschagrunert/nri-supply-chain:0.1.5",
  "digest": "sha256:1a8b39eeff74b8bb3e20c7f9fa773d4a9935241f7cc4e1217067c8186c2cee3c",
  "namespace": "default",
  "allowed": true,
  "checkResults": [
    {
      "type": "slsa",
      "passed": true,
      "status": "pass",
      "detail": "SLSA provenance verified"
    },
    {
      "type": "vex",
      "passed": true,
      "status": "pass",
      "detail": "VEX verification passed"
    }
  ]
}
```

输出确认了两件事：镜像由可信构建器从可信源码构建（SLSA），且没有发现已知的可利用漏洞（VEX）。`allowed: true` 表示镜像通过校验。

要启用 VSA 加速校验，在策略里加上 `trust.verifiers` 条目：

```
{
  "trust": {
    "issuers": ["https://token.actions.githubusercontent.com"],
    "sanPatterns": ["https://github.com/saschagrunert/nri-supply-chain/**"],
    "sources": ["github.com/saschagrunert/*"],
    "verifiers": [
      {
        "id": "https://github.com/saschagrunert/nri-supply-chain/.github/workflows/release.yml"
      }
    ]
  },
  "slsa": { "missingPolicy": "deny" },
  "vex": { "missingPolicy": "deny" }
}
```

使用这份策略后，输出会变：

```
{
  "image": "ghcr.io/saschagrunert/nri-supply-chain:0.1.5",
  "digest": "sha256:1a8b39eeff74b8bb3e20c7f9fa773d4a9935241f7cc4e1217067c8186c2cee3c",
  "namespace": "default",
  "allowed": true,
  "reason": "VSA verification passed, skipping direct verification",
  "checkResults": [
    {
      "type": "vsa",
      "passed": true,
      "status": "pass",
      "detail": "VSA verification passed"
    }
  ]
}
```

差别在于：不再是两项独立检查（SLSA 与 VEX），而是一个来自可信验证方的 VSA 短路了整条校验链。`reason` 字段确认直接校验被跳过。在生产规模下，CI/CD 流水线可以在构建阶段校验镜像、附上签名过的 VSA 并随镜像一起推送。节点随后只需验证 VSA，而不必分别拉取和校验 SLSA 与 VEX，从而降低每个节点的 registry 流量与校验延迟。

## 部署方式

插件以单个静态二进制、多架构容器镜像以及 DEB/RPM 包的形式发布。部署有三种方式：

作为 **Kubernetes DaemonSet**，这是最常见的方式。随附的 manifest 包含一个经过安全加固的容器，并用 NetworkPolicy 把出网限制为仅 DNS 与 HTTPS。容器以非 root 运行，根文件系统只读，没有 capabilities，启用 seccomp profile，优先级为 `system-node-critical`。策略来自 ConfigMap 条目，通过卷挂载进容器的 `policy_dir`。

作为 **systemd 服务**，用于非 Kubernetes 主机或传统 Linux 基础设施。unit 文件施加了严格的沙箱：`ProtectSystem=strict`、内存限制、空的 `CapabilityBoundingSet`、syscall 过滤。

作为**预装的 NRI 插件**（二进制放在 `/opt/nri/plugins/`），由容器运行时自动拉起，不需要外部进程管理。最适合不可变节点镜像。

插件使用标准 Docker 凭据链（`~/.docker/config.json` 及配置的 credential helper）向 registry 认证，因此节点上可用的任何 registry 凭据它都能用。

## 一次务实的渐进式落地

供应链校验不是一晚上就能打开的东西。插件的 `verification` 默认是 `"disabled"`，意味着在显式配置之前它什么都不做。在此基础上，它支持一条从观测到强制的渐进路径。

**阶段一：观察。** 建一份宽松的 `default.json` 策略（`missingPolicy: "allow"`），并把 `verification` 设为 `"warn"`。插件对每个容器执行校验但从不阻断。校验失败会被记录并计数。Prometheus 指标 `nri_supply_chain_verification_total{result="fail"}` 统计「本来会被拦下」的容器数量。仓库里还包含[示例告警规则](https://github.com/saschagrunert/nri-supply-chain/blob/main/docs/operations.md)，覆盖熔断器触发、拉取错误率、校验失败。这个阶段回答一个问题：我们当前的供应链姿态究竟如何？

**阶段二：按 namespace 收紧。** 添加 namespace 专属策略文件。生产 namespace 对 SLSA provenance 使用 `missingPolicy: "deny"`，开发 namespace 保持宽松。基础设施类镜像（pause 容器、节点本地镜像）可以通过 glob 模式排除。这个阶段暴露的是：哪些 namespace 里的哪些镜像缺证明。

**阶段三：强制。** 切换到 `verification: "enforce"`。如果宽松默认值还在——比如 `fetch_failure_policy` 仍是 `warn`，或任何 `missingPolicy` 仍是 `allow`——插件会在启动时打警告。它会主动告诉你该收紧什么。校验失败的容器现在会被拒绝，错误会以结构化消息出现在 Pod 事件里：

```
supply chain verification failed: SLSA provenance: builder "X" not in trusted builders list
```

此时，运行时级别的强制执行已经生效。admission webhook 仍是第一层，NRI 插件是第二层。贯穿所有阶段的配置变更都通过 `SIGHUP` 与文件系统监听热加载，不需要重启 Pod。只有当影响策略的字段真正变化时，缓存才会被清空。

## 失败模式与取舍

任何校验系统都必须决定出错时怎么办。这个插件把这些取舍显式化、可配置化。

当 registry 不可达时，`fetch_failure_policy` 设置控制行为。默认是 `warn`：容器放行、记录一条警告、拉取错误计数器递增。这是显式的 fail-open，文档里也明确指出了这一点。把它设为 `deny` 则是用可用性换安全性：registry 故障会阻止新容器启动。

熔断器会放大这一取舍。在对某个 registry 主机连续失败之后，所有发往该主机的拉取会在一个可配置的冷却期内被短路。在 warn 模式下，这意味着冷却期内该 registry 的、从未被校验过的新镜像会绕过校验。故障发生前已校验过的镜像仍然从缓存提供。在 deny 模式下，熔断器则避免级联超时拖垮整个节点。

证明缺失是按类型分别控制的。你可以要求 SLSA provenance（`missingPolicy: "deny"`），同时容忍 VEX 文档缺失（`missingPolicy: "allow"`）——如果你的组织还没在构建流水线里采用 VEX 的话。

## 接下来

SLSA 规范除了 Build Track 之外，还定义了 Source Track，覆盖源码修订版本如何创建与保护。与 Build Track 不同，Source Track 仍在成熟过程中，工具支持有限。等生态跟上，它会是一个自然的补充。

漏洞扫描结果证明与测试结果证明在 in-toto/cosign 生态里已有定义，但尚未被广泛产出。一旦采用度上来，支持会跟进。

在支持 [Sigstore](https://sigstore.dev) 的同时支持 [Notation/Notary v2](https://github.com/notaryproject/notation)，可以覆盖使用微软签名基础设施的组织（在 Azure 环境中很常见）。

插件目前在容器创建时需要 registry 连通性来拉取证明，这意味着气隙（air-gapped）环境尚不支持。本地证明缓存将允许把证明与镜像一起打包到本地 registry 或磁盘存储中。

更远一些，向上游 Kubernetes 扩展 CRI 错误类型，可以让 kubelet 呈现精确的证明失败原因，而不是笼统的 `CreateContainerError`。这需要改动 CRI API 本身，是一项独立的上游工作。

## 结论

admission webhook 校验的是 API Server 看到的东西。NRI 插件校验的是容器运行时真正执行的东西。如果你的威胁模型里包含 admission webhook 绕过、static pod、或直接访问节点的路径，那么运行时级别的校验能提供一层稳健的纵深防御。

想进一步了解 Node Resource Interface 与容器运行时生态，可以查阅 landscape.cncf.io 上的文档。

---

## 总结

- **两类校验点的差异是「能否被跳过」，而不是「谁更好」**：admission webhook 工作在 API 请求链上，因此凡是不过 API 的路径（static pod、直接打 kubelet）都天然免疫；NRI 钩子工作在容器生命周期的必经之路上，运行时同步调用，返回值即判据。
- **VSA 是规模化部署的关键**：没有 VSA 时每个节点都要为每个镜像做一遍 SLSA+VEX 校验并拉取证明；有可信 VSA 时校验成本前移到 CI/CD，节点只需要验一个签名，registry 流量与启动延迟都会显著下降。
- **默认关闭 + 三阶段上线是刻意的产品决策**：`disabled` 默认值、`warn` 模式的「本来会被拦下」指标、启动时对宽松配置的主动告警，都是为了让你先看清现状再收紧，而不是一上线就把集群搞挂。
- **fail-open 与 fail-closed 是一道必须自己选的题**：`fetch_failure_policy` 默认 `warn` 意味着 registry 故障时放行；切到 `deny` 后，熔断器避免的是「超时拖垮节点」，而不是「拒绝放行」本身——两者要一起看。
- **别把它当成节点被攻破的防线**：能拿到节点 root 的攻击者可以杀进程、改策略、关 NRI。它补的是 API Server 与容器之间的缝隙，节点完整性仍是前提。
