# OpenKruise Agents v0.6.0：在 Agent Sandbox 的安全与自动化上再进一步

> 原文标题：OpenKruise Agents v0.6.0: Leaping ahead in agent Sandbox security and automation
> 原文链接：https://www.cncf.io/blog/2026/11/03/openkruise-agents-v0-6-0-leaping-ahead-in-agent-sandbox-security-and-automation/
> 发布日期：2026-11-03

---

## 核心要点

- v0.6.0 自 v0.3.0 以来合并了 **283 个 PR**、新增 **27 位贡献者**，把项目从"工作负载层"升级为"自带数据面的工作负载层"：新增 `traffic-control-plane` 与 `traffic-proxy` 两个组件，CRD 从 6 个翻倍到 **12 个**。
- 出站流量采用"节点侧 L4 + 集中式 L7"两段式接管：L4 在 Pod 内就地拦截（命中 Deny 不进网关），L7 在网关集中做 `ext_proc` 深检，支持 MCP 工具级 ACL 与凭据注入——**API key 永不进入 Sandbox**，轮换 Secret 无需重启。
- `SandboxUpdateOps` 新增 `CheckpointRestore` 模式（保留 rootfs）和 `stateFilter`，可以批量升级处于 Paused 状态的实例：唤醒、升级、再暂停，`spec.paused` 全程为 true。
- `PoolAutoscaler` 把预热池容量变成声明式策略：按**可用容量水位**反馈 + cron 覆写，配置 `minReplicas: 2`/`maxReplicas: 50`。
- 自动暂停/恢复由探针驱动：空闲超 `thresholdDuration`（示例 10m）即暂停，支持定时唤醒与 wake-on-traffic；单副本网关规格 4 vCPU / 8 GiB，约 **90 MB/s** 业务流量。
- 已在大规模场景验证：MiniMax 实现 **20–40 ms** 实例供给、最高 **15,000 sandboxes/minute** 弹性供给；Kimi 峰值数万并发请求、后端十万级 Pod。

## 导读

Agent Sandbox 这类工作负载有个尴尬之处：它既是 Kubernetes 上的普通 Pod，又承载着一段你无法完全信任的、由模型生成的代码。v0.3.0 只回答了"交出去之后怎么升级、怎么调规格、怎么算账"，把网络治理和身份集成留成了排期上的两条承诺。v0.6.0 把这两条都兑现了，并且顺手补齐了围绕它们的运维机械：批量升级暂停实例、预热池自动伸缩、空闲自动暂停。本文按"架构变化 → 四项能力深挖 → 价值与路线图"三段展开，值得关注的是它对边界的坦诚——这些控制只覆盖经过网关的流量，root 容器或持有 `NET_ADMIN` 的容器仍可绕过。

---

### 关于 OpenKruise Agents

OpenKruise Agents 是 OpenKruise 的子项目，后者是 CNCF 旗下的开源应用自动化与工作负载编排项目。它为在 Kubernetes 上大规模运行的 Agent Sandbox 提供**全生命周期管理**，并配套覆盖网络、存储与身份的完整运行时环境。OpenKruise Agents 同时暴露 **Kubernetes 与 E2B 两套接口**，因此基础设施团队、平台团队和 AI 算法工程师都能方便地操作 sandbox。

[v0.3.0 版本](https://openkruise.io/blog/2026/05/27/agents-v0.3.0)回答了一个问题：一旦 Sandbox 交给 Agent，如何升级它、调整它的规格、以及如何计量它。它的路线图以两个承诺收尾——通过 `TrafficPolicy / SecurityProfile` 实现网络治理，以及让平台凭据不进入 Agent 代码的安全身份集成。

OpenKruise Agents **v0.6.0** 把两者都交付了，并补上了围绕它们的运维机械：自 v0.3.0 以来累计 **283 个已合并 PR** 和 **27 位新贡献者**。本文深入介绍四项能力：

- **L4 与 L7 网络访问控制加令牌管理** —— 目标可达性、按请求检查、MCP 工具级 ACL，以及从 Kubernetes Secret 注入凭据；
- **带 CheckpointRestore 与暂停实例升级的 SandboxUpdateOps** —— 无需手工唤醒即可批量升级休眠中的实例，且不丢文件系统；
- **PoolAutoscaler** —— 带水位与 cron 调度的声明式预热池容量；
- **自动暂停与恢复** —— 探针驱动的空闲检测、定时唤醒与 wake-on-traffic，让空闲 Sandbox 不再占用 CPU。

三者合起来交付三类客户价值：**安全加固**、**运维能力**和**成本优化**。全文分三部分组织：支撑这些能力的架构变化、四项能力的深入剖析，以及价值总结与路线图。

# 第一部分：架构上发生了什么变化

如果说 v0.3.0 是一个工作负载层，那么 v0.6.0 是一个**自带数据面**的工作负载层。流量检查、策略分发和身份都成为一等组件，而不再是外部附加物。整体架构如下：

*OpenKruise Agents v0.6.0 整体架构*

**从四个组件到六个。** v0.6.0 新增了 `traffic-control-plane` 和 `traffic-proxy`：

|  |  |
| --- | --- |
| **组件** | **在 v0.6.0 中的职责** |
| sandbox-manager | 无状态后端，提供 E2B 兼容的北向 API；负责 sandbox 生命周期、配额，以及路由与流量令牌的编排 |
| sandbox-controller | 调谐 Sandbox、SandboxSet、SandboxClaim 与预热池；承载准入 webhook；驱动自动暂停/恢复控制器 |
| sandbox-gateway | 基于 Envoy Go filter 构建的数据面。入站网关代理用户流量（host/path 路由、访问令牌、wake-on-traffic）；出站网关执行策略驱动的 L7 出站管控 |
| traffic-control-plane（新增） | istiod 向网关和 Pod 内 proxy 分发 xDS 配置；Egress Policy Enforcer（EPE）在出站流量上执行 L7 策略、MCP ACL 与令牌注入 |
| agent-runtime | Sidecar，提供与 E2B envd 兼容的命令、文件与端口（49983）操作 |
| traffic-proxy（新增） | Sidecar，作为出站流量策略在 Pod 内的 L4 执行点 |

有两点推论值得内化。第一，**出站不再是 Pod 自己的事**——它在 Pod 内被捕获、被路由到出站网关、由能看到完整请求（而不只是 socket）的策略引擎来决定。第二，**入站网关可以唤醒 sandbox**，这正是 wake-on-traffic 无需外部轮询器就能成立的原因。

CRD 数量从 6 个翻倍到 **12 个**，新增了 `PoolAutoscaler`、`TrafficPolicy`、`GlobalTrafficPolicy`、`SecurityProfile` 和 `GlobalSecurityProfile` ——一套横跨集群、租户和 sandbox 三个作用域的多级控制体系。

# 第二部分：四项核心能力

## 2.1 网络访问控制与令牌管理

这是本次发布中最大的变化。它回答三个问题：**Sandbox 可以访问什么**、**谁可以访问 Sandbox**，以及——大多数平台会做错的那个——**上游 API key 到底由谁持有**。

数据面采用两段式流量接管，即**节点侧 L4 加中心化 L7**，在性能和功能之间取得平衡：

```
Sandbox 应用容器
  -> traffic-proxy（Pod 内 L4 捕获；命中 Deny 就地阻断）
  -> 出站网关（由出站路由选定的中心网关）
  -> Envoy external processing（ext_proc）
  -> Egress Policy Enforcer 决策（L7 / MCP ACL / 凭据注入）
  -> 外部服务，或一个被阻断的响应
```

{{< figure src="/images/posts/cncf/1649-openkruise-agents-v0-6-0-leaping-ahead-in-agent-sandbox-security-and-automation/01-egress-path.svg"
    caption="出站流量的两段式接管：节点侧 traffic-proxy 先做 L4 判定（命中 Deny 就地丢弃，不进网关），通过后才由出站网关上的 EPE 做 L7 深检与凭据注入。" >}}

**L4 过滤在节点侧完成，延迟极低；L7 深检集中在网关**，以便统一运维、可观测性和安全审计。这个切分是刻意的：L4 的拒绝发生在流量抵达网关**之前**，而 L7 永远无法推翻 L4 的拒绝。

> 💡 **译注**：为什么要把 L4 和 L7 拆到两个位置？如果所有判定都放网关，每个新连接都要跨节点一跳，Agent 场景下高频的短连接会把延迟放大到不可接受；反过来，若全放 Pod 内，L7 策略（尤其是 MCP 工具级 ACL）就无法集中分发和审计。两段式的关键在于**判定顺序不可逆**：L4 先给出"这个目标根本不允许"，L7 再回答"这个请求在这个目标上能做什么"。攻击面因此被收窄——被 L4 拒绝的流量连网关都到不了。

**L4：这个目标到底可不可达**

`TrafficPolicy` 选中调用方 Pod，并持有一个有序的出站规则列表；peer 支持 `fqdn`、`cidr`、`service` 和 `workload`。有三条语义比语法更重要：

- 一旦某策略选中了一个 Pod，**不匹配任何 allow 规则的出站流量即被拒绝**——策略一旦生效就是白名单；
- **缺少 peer 字段的规则会被编译器跳过**，不会构成默认拒绝——一个笔误就会静默削弱策略；
- **永远放行集群 DNS Service**，否则所有 FQDN 规则看起来都是坏的。

```
apiVersion: agents.kruise.io/v1alpha1
kind: TrafficPolicy
metadata:
  name: sandbox-egress
spec:
  selector:
    matchLabels:
      app: traffic-sample
  egress:
    rules:
      - action: allow
        to:
          - service: {name: kube-dns, namespace: kube-system}
      - action: allow
        to:
          - fqdn: api.example.com
      - action: reject
        ports: [{protocol: TCP, port: 443}]
        to:
          - cidr: 10.0.0.0/8
```

**L7：这个具体请求被允许做什么**

`SecurityProfile` 匹配 HTTP 请求并施加动作。`block` 和 `bypass` 是终结性的；`mcpToolPolicy`、`headerManipulation`、`tokenTransformation` 和 `audit` 则不是。对 Agent 工作负载而言价值最高的用法是 **SSRF 防护**——被提示注入的代码几乎总会尝试访问内网服务和云元数据端点：

```
apiVersion: agents.kruise.io/v1alpha1
kind: GlobalSecurityProfile
metadata:
  name: cluster-baseline
spec:
  selector:
    matchLabels: {app: traffic-sample}
  priority: 50          # cluster baseline deliberately ordered before tenant profiles
  rules:
    - name: deny-metadata-endpoint
      match:
        - domains:
            - metadata.internal
            - "*.internal.company.com"
      actions:
        block:
          statusCode: 403
          body: '{"error":"access to internal services is forbidden"}'
```

**MCP 工具级 ACL**

当 Agent 与 MCP Server 对话时，域名级控制太粗；真正的风险在**具体的工具**上。`mcpToolPolicy` 只管 JSON-RPC 的 tools/call，并精确匹配 `params.name`。要做白名单就配 `defaultAction: deny`。

**凭据注入：你的 API key 从不进入 Sandbox**

凭据存放在 Kubernetes Secret 中；出站代理**按请求**解析它们，并在出站请求离开集群时改写它。工作负载和 Agent 代码始终只能看到自己的占位 header。

```
apiVersion: agents.kruise.io/v1alpha1
kind: SecurityProfile
metadata:
  name: example-api-credentials
  namespace: agent-demo
spec:
  selector:
    matchLabels: {app: agent}
  rules:
    - name: inject-example-api-key
      match:
        - domains: [api.example.com]
          schemes: [https]
          paths: [{type: Prefix, value: /v1/}]
      actions:
        tokenTransformation:
          type: ApiKey
          failStrategy: Block          # fail closed when the credential is missing
          credentialRef:
            secret:
              name: example-api-credentials
          apiKey:
            targetHeaders:
              names: [authorization]
            value:
              template: "Bearer {{ .Token }}"
```

由于解析发生在代理侧，凭据**永远不会**出现在 Pod spec、环境变量或 Sandbox 元数据里，而且**轮换 Secret 无需重启 Sandbox 即可生效**。

**核心性能指标**

流量控制数据面围绕 `sandbox-gateway` 构建，并已在生产规模下验证。参考网关规格（阿里云 ACS Agent Sandbox 默认部署）：

|  |  |
| --- | --- |
| **指标** | **数值 / 规格** |
| 单副本实例规格 | 4 vCPU / 8 GiB（默认） |
| 默认副本数 | 3 |
| 单副本入站+出站带宽 | 1.5 Gbit/s |
| 理论吞吐上限 | 1.5 Gbit/s / 2（双向）/ 8 ≈ 93.75 MB/s |
| 建议业务流量 | 每副本约 90 MB/s |
| L4 过滤位置 | 节点侧 traffic-proxy，在内核空间完成，延迟极低 |
| 指标端点 | 端口 9902（Prometheus 格式） |
| 调优提示 | `envoy.concurrency` 必须与 `resources.cpu` 一起调整 |

注意：这些是理论上界，不是服务承诺指标。请通过 `gateway log` 的 `duration_ms` 字段观察请求耗时，并在生产环境中留意 502 或丢包。

在头部客户的生产环境中，这套 sandbox 与流量控制栈支撑着：

- **MiniMax（MaxClaw）：** 自定义模板预热加 MicroVM，实现 **20–40 ms 的实例供给**，弹性供给最高达 **15,000 sandboxes/分钟**。
- **Kimi（Moonshot AI）：** 峰值**数万并发请求**，后端为**十万级 Pod** 规模；分钟级千节点扩容。
- **理想汽车（Li Auto）：** 用 MicroVM 做硬件隔离，配合细粒度的东西向与南北向流量控制；约 **800 名员工**日常使用，计划扩展到数万乃至数十万 Agent。

**不能跳过的护栏。** 这些控制只覆盖**经网关路由的流量**；以 root 身份运行、或持有 `NET_ADMIN / SYS_ADMIN` 的容器可以绕过 Pod 内 ACL。请把这些策略与 Kubernetes NetworkPolicy、宿主机防火墙或云安全组结合使用——**这是纵深防御，不是一堵墙**。

## 2.2 SandboxUpdateOps：CheckpointRestore 与暂停实例升级

v0.3.0 只提供一种模式，`Recreate`：销毁并重建 Pod，内存、IP 和可写 rootfs 层全部丢失。v0.6.0 补上了两个呼声最高的能力——**保留 rootfs 的模式**，以及**把暂停中的 Sandbox 纳入批量升级**的能力。

|  |  |  |  |
| --- | --- | --- | --- |
| **模式** | **Rootfs** | **内存 / IP** | **更换业务镜像** |
| Recreate（默认） | 丢失 | 丢失 / 变化 | 支持 |
| CheckpointRestore | 保留（前快照、后恢复） | 丢失 / 变化 | 不支持 |

`CheckpointRestore` 用镜像灵活性换取数据连续性，是滚动升级 `agent-runtime`、`traffic-proxy` 这类 sidecar 的标准做法：用户数据不受影响，也不需要备份脚本。新的 `stateFilter` 让控制器能够**逐个唤醒暂停中的 Sandbox、升级它、再把它暂停回去，而 `spec.paused` 全程保持 true**——整个池子在升级前后保持同一形态，因此一次升级绝不会悄悄把一个休眠中的池子变成账单。

```
apiVersion: agents.kruise.io/v1alpha1
kind: SandboxUpdateOps
metadata:
  name: upgrade-with-paused
  namespace: default
spec:
  stateFilter:
    states: [Running, Paused]   # include paused instances in the upgrade
  selector:
    matchLabels:
      agents.kruise.io/sandbox-template: my-sandbox-pool
  updateStrategy:
    maxUnavailable: 10%
  patch:
    spec:
      containers:
        - name: sandbox
          image: my-registry/sandbox-image:v2
```

## 2.3 预热池自动伸缩

预热池是 OpenKruise Agents 能在亚秒级领到 Sandbox 的原因，也是平台账单在夜里无人使用时仍持续上涨的原因。`PoolAutoscaler` 把池容量从"跑 `kubectl scale` 的 cron job"变成**声明式策略**：它改写 `SandboxSet.spec.replicas`，基于**可用**容量提供水位反馈，并叠加时间驱动的 cron 覆写。

{{< figure src="/images/posts/cncf/1649-openkruise-agents-v0-6-0-leaping-ahead-in-agent-sandbox-security-and-automation/02-warm-pool.svg"
    caption="预热池的两层调节：PoolAutoscaler 持续改写 SandboxSet 的副本数来维持可用容量水位；SandboxClaim 领到实例后，再通过原地 resize 把资源调整到该任务实际需要的规格。" >}}

```
apiVersion: agents.kruise.io/v1alpha1
kind: PoolAutoscaler
metadata:
  name: sandbox-pool-scaler
  namespace: default
spec:
  scaleTargetRef: {kind: SandboxSet, name: sandbox-pool}
  minReplicas: 2
  maxReplicas: 50
  capacityPolicy:
    targetAvailable: "50%"      # keep half the capacity available to absorb claim bursts
    tolerance: "10%"
    scaleUp:   {stabilizationWindowSeconds: 60}    # scale up fast
    scaleDown: {stabilizationWindowSeconds: 300}   # scale down slow
  cronPolicies:
    - name: weekday-peak
      timezone: Asia/Shanghai
      schedule: "30 8 * * 1-5"   # scale up before the morning peak
      targetReplicas: 30
    - name: weekday-offpeak
      timezone: Asia/Shanghai
      schedule: "0 20 * * 1-5"   # scale down at night to save cost
      targetReplicas: 5
```

非对称的稳定窗口（快扩、慢缩）是预热池的正确默认值：用户会立刻感知到容量不足，却从不会注意到缩容慢了。cron 触发具有更高优先级，并且会在突发到来**之前**生效。

一项互补的成本能力是 **claim 时的内存原地调整**。预热池不必按业务峰值内存来保有实例：池可以统一用较小规格预热，当 `SandboxClaim` 领取实例时，原地 resize 把主容器的 CPU/内存调整到该任务真正需要的量（运行中 Pod 的原地 resize 需要 Kubernetes 1.33+；`SandboxInPlaceResourceResize` 特性门默认开启）。这牺牲了一些交付速度——原地 resize 比直接领一个刚好合身的实例略慢——但**仍远快于冷启动一个新 Sandbox**，并且大幅削减预热池的持有成本：池子持有的是一个小规格的舰队，而不是每种业务规格各养一大群。

## 2.4 自动暂停与恢复

在 Kubernetes 眼里，一个已被领取且会话活跃的 Sandbox，和一个四小时无人碰过的 Sandbox 长得一模一样。自动暂停/恢复让这个差异**可观测**并据此行动。它通过 `SandboxSet` 的两个顶层字段——探针和 `autoPausePolicy`——进行配置，具备三项能力：

- **空闲驱动暂停：** 探针（仅支持 exec）周期性上报活动状态；持续空闲超过 `thresholdDuration` 即暂停 Sandbox；
- **定时唤醒：** 对于有时间表的工作负载（例如每天午夜整理知识、每周五下午出周报），探针打印下一次激活时间，控制器提前唤醒 Sandbox；
- **wake-on-traffic：** 暂停后的第一个请求会唤醒 Sandbox 而不是失败——这是让暂停对面向用户的场景变得安全的关键。

下面的 SandboxSet 同时启用空闲暂停与定时唤醒：

```
apiVersion: agents.kruise.io/v1alpha1
kind: SandboxSet
metadata:
  name: openclaw-sbs
  namespace: default
spec:
  replicas: 4
  probes:
    - name: Active
      containerName: sandbox
      periodSeconds: 30
      timeoutSeconds: 5
      exec:
        command:
          - sh
          - -c
          - |
            # Example only; define the idle state per your business.
            if openclaw sessions list --active 900 2>/dev/null | grep -q .; then
              echo "active"
            else
              echo "inactive"
            fi
    - name: Cron
      containerName: sandbox
      periodSeconds: 30
      timeoutSeconds: 5
      exec:
        command:
          - sh
          - -c
          - |
            # Example only: next run time of the earliest enabled task
            # (daily 00:00 knowledge organization, Friday 15:00 weekly report)
            NEXT_MS=$(openclaw cron list --json 2>/dev/null \
              | jq -r '[.[] | select(.enabled != false) | .nextRunAtMs] | map(select(. != null)) | sort | .[0]')
            if [ -n "$NEXT_MS" ] && [ "$NEXT_MS" != "null" ]; then
              echo $((NEXT_MS / 1000))    # nextRunAtMs is milliseconds; divide by 1000
            else
              echo "none"                 # no pending task: no wake schedule
            fi
  autoPausePolicy:
    pause:
      whenProbedIdleState:          # idle-driven pause
        probe: Active
        messageRegex: "^inactive$"
        thresholdDuration: 10m      # pause after 10 consecutive idle minutes
    resume:
      whenProbedScheduleTime:       # scheduled wake
        probe: Cron
        timeFormat: unix
        leadTime: 5m                # wake 5 minutes before the task
  template:
    spec:
      containers:
        - name: sandbox
          image: <YOUR_IMAGE>
```

`Cron` 探针每 30 秒取一次下一个计划任务时间：示例从 `openclaw cron list` 中过滤出已启用的任务，按 `nextRunAtMs` 排序取最早的一个（即每日午夜知识整理与周五下午周报中更近的那个），把毫秒除以 1000 后以 Unix 秒输出；没有待办任务时输出 `none`，控制器就不创建唤醒计划。`leadTime: 5m` 表示在任务前 5 分钟唤醒 Sandbox。

有三条行为是通用的：**请求必须通过认证**（未授权请求返回 401，Sandbox 保持暂停——wake-on-traffic 不是一扇不需要认证的门铃）；**成功唤醒可以伴随一次失败的请求**（触发唤醒的那次调用可能返回 503；请检查 `Sandbox.status.phase` 后重试）；失败或超时的探针**永远不会**触发暂停或唤醒——落在安全的一侧。

```
from e2b_code_interpreter import Sandbox
 
sandbox = Sandbox.create(
    template="code-interpreter",
    timeout=600,
    lifecycle={"on_timeout": "pause", "auto_resume": True},
)
host = sandbox.get_host(3000)   # first request triggers wake-on-traffic
```

# 第三部分：客户价值与路线图

|  |  |
| --- | --- |
| **价值维度** | **v0.6.0 改变了什么** |
| 安全加固 | L4 白名单 + L7 请求检查 + MCP 工具白名单 + 集群级基线；凭据由代理侧从 Secret 解析，可轮换且无需重启；短时效、可轮换的 JWT 流量访问令牌 |
| 运维能力 | `stateFilter` 覆盖 Running 与 Paused；`CheckpointRestore` 保留 rootfs；`PoolAutoscaler` 让容量声明式化；自动暂停把空闲检测变成探针 |
| 成本优化 | 空闲 Sandbox 依据探针证据暂停，并按计划或首个请求唤醒；池子在夜间缩容、峰值前扩容；暂停中的舰队仍然能收到升级，避免数据丢失与不必要的唤醒成本 |

**路线图：社区能力共建。** 下一阶段强调与其他开源社区共建，而不是关起门来做内部栈：

- **与 Kata 社区共建开源 checkpoint** —— 基于 Kubernetes 1.37 引入的 `PodCheckpoint` API，摆脱对平台专有快照后端的依赖；
- **开源存储的按需挂载** —— MinIO 及类似存储通过既有的按需挂载框架按需挂载；
- **与开源身份系统集成** —— 例如 Keycloak，让平台认证复用你已有的身份提供方。

# 参与进来

OpenKruise Agents 完全在开放环境中构建。如果你在 Kubernetes 上运行 Agent Sandbox，参与塑造路线图最快的方式是提 issue 或参加社区会议。v0.6.0 已在 GitHub Releases 和各大镜像仓库发布。

- 项目 GitHub：https://github.com/openkruise/agents
- 文档：https://openkruise.io/kruiseagents/
- Slack：Kubernetes Slack `#openkruise` 频道
- 双周社区会议（中文）：每周四 19:30 GMT+8

---

## 总结

- **架构分水岭是"自带数据面"。** 从 4 个组件到 6 个、从 6 个 CRD 到 12 个，意味着流量检查、策略分发、身份不再是可选插件，而是控制面必须调谐的一等对象；升级这套系统时，网关和 istiod 的容量规划要一起做。
- **L4 与 L7 的位置取舍是这套设计最值得抄的部分。** 把高频、低判定成本的 L4 放在 Pod 内就地拒绝，把需要可见请求内容的 L7 集中在网关，既保住了延迟，也让审计与策略分发有唯一入口。
- **凭据注入的正确性来自"解析位置"。** 凭据之所以不进 Pod spec、不进环境变量，不是靠规范约束，而是因为解析发生在出站代理上；这也顺带解决了 Secret 轮换需要重启的业务痛点。
- **暂停不等于降级可用性。** `stateFilter` 让暂停中的舰队照常升级，wake-on-traffic 让暂停后的首个请求不失败——这两件事合起来，才让"空闲即暂停"成为可以开给用户场景的默认策略。
- **务必知道边界：** 这些控制只覆盖经网关路由的流量，root 容器或持有 `NET_ADMIN`/`SYS_ADMIN` 的容器可以绕过 Pod 内 ACL；必须与 NetworkPolicy、宿主防火墙或云安全组叠加使用。同理，网关性能表是理论上界，不是 SLA。
- **一句话：** v0.6.0 把 Agent Sandbox 从"能跑"推进到"能管、能省、能审计"，代价是需要接受一个更复杂的控制面。
