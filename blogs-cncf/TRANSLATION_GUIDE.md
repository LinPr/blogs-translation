# CNCF 博客翻译规范

本文件面向翻译 subagent，规定 `blogs-cncf/` 下译文的具体要求。
通用规范（语言风格、ASCII 图约定）见仓库根目录 [`../AGENTS.md`](../AGENTS.md) 第 2–3 节。

---

## 1. 输入与输出

### 输入

`.staging/<NNN>-<slug>.md`，英文原文，已含四要素头部。

### 输出

`<年份>/<NNN>-<slug>.md`，年份取自 `_manifest.json` 的 `date` 前四位（或 `year` 字段）。
**文件名必须与 `_manifest.json` 完全一致**（含编号），否则索引会错。

---

## 2. 文件头部格式（严格）

```markdown
# <中文标题>

> 原文标题：<English Title 原文照抄>
> 原文链接：<https://www.cncf.io/blog/YYYY/MM/DD/slug/>
> 发布日期：<YYYY-MM-DD>

---

<正文>
```

---

## 3. 翻译要求

### 3.1 必须保留原文的内容

| 类别 | 例子 |
|------|------|
| 项目名 | Kubernetes、Prometheus、Envoy、etcd、containerd、Cilium、CoreDNS、Fluent Bit、Fluentd、Jaeger、OpenTelemetry、Thanos、Vitess、Linkerd、Istio、Harbor、Helm、Argo、Flux、Backstage、Crossplane、KubeEdge、Knative、Dapr、Open Policy Agent、Falco、Kyverno、TiKV、Rook、Longhorn、SPIFFE/SPIRE、TUF、Notary、Dragonfly、KubeVirt、Volcano、Karmada、Cluster API、Operator Framework |
| 组织与流程 | CNCF、TOC、TAG、SIG、KEP、Sandbox、Incubating、Graduated、End User Community、Ambassador |
| 技术术语 | eBPF、Sidecar、Service Mesh、GitOps、FinOps、WASM、WebAssembly、OCI、CRI、CNI、CSI、SLO、SLA、RBAC、mTLS、Zero Trust、Supply Chain |
| 代码与配置 | 所有 YAML / JSON / Go / shell / Dockerfile |
| 命令与参数 | `kubectl`、`helm install`、`cilium` CLI、环境变量 |

### 3.2 十个注意点

1. **CNCF 项目成熟度分级不译**
   Sandbox（沙箱）、Incubating（孵化中）、Graduated（毕业）是官方术语，
   首次出现可加中文说明，之后保留英文：「Graduated（毕业项目）」。

2. **项目名不要翻译，也不要加「项目」后缀滥用**
   Cilium 就写 Cilium，不要写「Cilium 项目」；Kubernetes 不要写「K8s 系统」。

3. **区分「项目投稿」与「厂商投稿」**
   CNCF 博客大量是会员公司投稿，含产品推介。翻译时**忠实翻译，不加评价**，
   但也**不要替厂商背书**——不要加「这是业界最佳实践」之类的译注。

4. **基准测试数据保持原值**
   "3x faster"、"99.99% availability"、"100K QPS" 不改写、不换算、不四舍五入。
   若原文给了测试环境，必须一并译出，否则数据失去意义。

5. **活动信息按事实译**
   KubeCon + CloudNativeCon 的名称保持英文；日期、地点、票价照原值。

6. **"we" 的指代要看清**
   可能是 CNCF 官方（「我们 CNCF」），也可能是投稿公司（「我们公司」）。
   根据上下文判断，必要时明确主语。

7. **URL 不改写**
   站内链接 `/blog/...`、`/case-studies/...` 保持原样；
   相对链接改写成绝对链接 `https://www.cncf.io/...`。

8. **代码块语言标记**
   YAML 用 ` ```yaml `，shell 用 ` ```bash `，Go 用 ` ```go `，
   eBPF C 用 ` ```c `，策略用 ` ```rego ` 或 ` ```yaml `。

9. **Deck/Webinar 类文章**
   有些文章本质是演讲视频/PPT 的文字版。译文要说明这是转录，
   并保留原文给出的视频链接与时间戳。

10. **不要省略、不要总结**
    全文翻译。CNCF 文章常有大段背景介绍，也要译，不要自行删减。

---

## 4. 译注（必需）

每篇**至少一条** `> 💡 **译注**：…`，放在难概念**首次出现处**。

优先补注的高频概念：

- **CNCF 成熟度分级**：Sandbox → Incubating → Graduated 的准入条件与含义
- **TOC / TAG**：技术监督委员会 / 技术咨询组的分工
- **eBPF**：内核态可编程虚拟机，Cilium、Falco、Pixie 的基础
- **Service Mesh**：数据平面（Envoy）+ 控制平面的结构，sidecar vs ambient
- **GitOps**：以 Git 为唯一事实来源，Argo CD / Flux 持续调和
- **FinOps**：云成本治理的方法论
- **WASM（WebAssembly）**：可移植字节码，用作插件沙箱
- **SPIFFE / SPIRE**：工作负载身份标准与实现
- **Supply Chain Security**：SBOM、签名、SLSA、准入校验
- **Operator 模式**：CRD + controller 的封装范式
- **Sidecar vs Sidecarless**：Istio ambient、Cilium 的架构差异
- **多集群**：Karmada、Cluster API、ClusterSet 的定位差异
- **KubeVirt**：把 VM 纳入 Kubernetes 调度的方案
- **Volcano**：批处理/GPU 调度器
- **Dapr**：分布式应用运行时（build blocks）

行内补充用 `（译注：……）`。

---

## 5. ASCII 示意图（必需）

每篇**至少一个** fenced code block 画的 ASCII 图，紧跟在相关段落后，
图上下各有 1–2 句中文说明。字符集与对齐要求见 [`../AGENTS.md`](../AGENTS.md) 第 3 节。

### 适合画图的场景（CNCF 博客高频）

| 场景 | 画什么 |
|------|--------|
| 项目在栈中的位置 | 从基础设施到应用的分层图 |
| Service Mesh 流量 | 应用 → sidecar → 对端 sidecar → 应用 |
| eBPF 挂载点 | 系统调用 → 内核 hook → 用户态 agent |
| GitOps 循环 | Git repo → controller → 集群 → 状态回写 |
| 供应链安全 | build → sign → SBOM → registry → admission → run |
| 多集群拓扑 | 控制平面 / 工作集群 / 数据面 |
| 调度流程 | 准入 → 排队 → 过滤 → 打分 → 绑定 |
| 请求链路 | 网关 → 服务 → 依赖 的调用图 |
| 对比关系 | 左右并排：传统方案 vs 云原生方案 |
| 迁移路径 | 旧架构 → 中间态 → 新架构 |

### 示例（写进译文的样式）

````markdown
下图示意 eBPF 在可观测性工具链中的位置：

```
  用户态                     内核态
  ┌──────────────────┐    ┌──────────────────────────┐
  │  agent / loader  │    │  ┌────────────────────┐  │
  │  · 装载 eBPF 程序 │───▶│  │  eBPF 程序         │  │
  │  · 读 ring buffer│◀───│  │  · kprobe/tracepoint│  │
  └──────────────────┘    │  │  · 过滤与聚合       │  │
                          │  └────────────────────┘  │
                          │           ▲              │
                          │           │ hook         │
                          │  ┌────────┴───────────┐  │
                          │  │  系统调用 / 网络栈  │  │
                          │  └────────────────────┘  │
                          └──────────────────────────┘
```

eBPF 程序在内核里跑过滤逻辑，只把感兴趣的事件送到用户态，
因此开销远低于把所有系统调用都复制出来。
````

要求：

- 框线对齐（同一张图内框宽一致，中文按 2 字符宽估算）
- 节点名用英文术语，旁注可用中文
- 不要为了凑数画无意义的图

---

## 6. 完稿自查

- [ ] 头部四要素齐全，格式与第 2 节完全一致
- [ ] `# ` 是中文标题
- [ ] 文件名 = `_manifest.json` 里的 `filename`，放在 `year` 目录
- [ ] 正文完整翻译，无漏段、无概括
- [ ] 所有代码块保留，未翻译
- [ ] 所有 URL 完整且可点击
- [ ] 至少一条 `> 💡 **译注**：`
- [ ] 至少一个 ASCII 图，框线对齐
- [ ] 项目名（Cilium/Envoy/Prometheus…）未被译成中文
- [ ] Sandbox / Incubating / Graduated 未被生造译名
- [ ] 基准测试数据与环境描述完整保留
- [ ] 未添加替厂商背书的评价
