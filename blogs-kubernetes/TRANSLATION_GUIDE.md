# Kubernetes 博客翻译规范

本文件面向翻译 subagent，规定 `blogs-kubernetes/` 下译文的具体要求。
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
> 原文链接：<https://kubernetes.io/blog/YYYY/MM/DD/slug/>
> 发布日期：<YYYY-MM-DD>

---

<正文>
```

- `# ` 后是**翻译后的中文标题**
- 原文标题逐字照抄
- 链接完整保留
- 日期格式 `YYYY-MM-DD`；若原文 URL 只有年月，用 `YYYY-MM` 并在正文首次出现处说明

---

## 3. 翻译要求

### 3.1 必须保留原文的内容

| 类别 | 例子 |
|------|------|
| API 对象 | Pod、Deployment、StatefulSet、DaemonSet、Job、CronJob、Service、Ingress、Gateway、NetworkPolicy、ConfigMap、Secret、PersistentVolume、PersistentVolumeClaim、CustomResourceDefinition、ServiceAccount、ResourceQuota、LimitRange、PodDisruptionBudget |
| 子系统 | kubelet、kube-proxy、kube-apiserver、kube-scheduler、kube-controller-manager、etcd、containerd、CRI、CNI、CSI |
| 缩写 | SIG、WG、KEP、CRD、CRI、CNI、CSI、RBAC、HPA、VPA、PDB、PSP、PSA、DRA、OCI、QoS、IPAM、CIDR |
| 工具 | kubectl、kubeadm、kube-scheduler、Helm、Kind、minikube、etcdctl、crictl、containerd、Prometheus、OpenTelemetry |
| 代码 | 所有 YAML / JSON / Go / shell，包括 `apiVersion:`、`kind:`、`spec:` |
| 命令与参数 | `kubectl apply -f`、`--dry-run=server`、环境变量 |

### 3.2 十个注意点

1. **SIG 名字不译**
   SIG Node、SIG Network、SIG Storage、SIG API Machinery、SIG Release、
   SIG Architecture、SIG Contribex、WG Device Management 等，一律保留英文缩写。
   首次出现可加中文说明：「SIG Node（节点特别兴趣小组）」。

2. **版本号与 KEP 编号一字不改**
   "Kubernetes v1.34"、"KEP-1287"、"alpha in 1.29, beta in 1.31" 保持原样，
   不要改写成「1.34 版」这种失去精确性的说法。

3. **feature gate 名保留**
   `SidecarContainers`、`DynamicResourceAllocation`、`PodIndexLabel` 等
   feature gate 名称是代码标识符，不译。

4. **YAML 清单绝不能翻译**
   包括注释里明显是英文说明的，也保持原样（读者会复制粘贴）。

5. **deprecation / removal 要译准**
   "deprecated" = 已弃用（仍可用），"removed" = 已移除（不可用），
   "graduated to stable" = 毕业为稳定版。三者不能混用。

6. **alpha / beta / stable 保留英文**
   这是 Kubernetes 的 API 成熟度分级，直译成「阿尔法/贝塔」反而增加理解成本。

7. **"we" 的处理**
   Kubernetes 博客常是 SIG 成员以第一人称写。可译「我们」，也可省略主语，
   保持技术文档的克制语气。

8. **URL 路径不改写**
   站内链接 `/docs/concepts/...`、`/blog/2024/...` 保持原样，
   相对链接改写成绝对链接 `https://kubernetes.io/...`。

9. **代码块语言标记**
   YAML 用 ` ```yaml `，shell 用 ` ```bash `，Go 用 ` ```go `，
   输出日志用 ` ```console ` 或 ` ```text `。

10. **不要省略、不要总结**
    全文翻译。宁可句子生硬，也不要漏段。

---

## 4. 译注（必需）

每篇**至少一条** `> 💡 **译注**：…`，放在难概念**首次出现处**。

优先补注的高频概念：

- **SIG（Special Interest Group）**：Kubernetes 社区的组织单位，负责某个领域的设计与实现
- **KEP（Kubernetes Enhancement Proposal）**：功能提案流程，从 alpha 到 beta 到 stable
- **feature gate**：控制功能开关的编译期/运行期标志
- **CRI / CNI / CSI**：容器运行时、容器网络、容器存储三套插件接口
- **DRA（Dynamic Resource Allocation）**：新一代设备（GPU/FPGA）分配机制，替代 device plugin
- **Device Plugin**：旧的设备扩展机制，通过 gRPC 向 kubelet 注册资源
- **RuntimeClass**：为 Pod 选择不同容器运行时（如 runc / kata / gVisor）
- **Pod Security Admission（PSA）**：命名空间级的安全基线（privileged/baseline/restricted）
- **Topology Spread Constraints**：按拓扑域均匀分布 Pod
- **PriorityClass / Preemption**：调度优先级与抢占
- **PDB（PodDisruptionBudget）**：自愿中断时保障可用副本数
- **HPA / VPA / Cluster Autoscaler**：三种扩缩容的层次
- **Gateway API**：Ingress 的继任者，角色分离（infra / cluster / app owner）
- **CRD + controller + reconcile loop**：声明式 API 的核心机制
- **informer / workqueue / list-watch**：controller 的实现骨架
- **admission webhook（mutating / validating）**：apiserver 请求拦截改造
- **sidecar 容器**：与主容器共享网络/存储的辅助容器；1.29+ 有原生 sidecar（initContainer + restartPolicy: Always）
- **节点压力驱逐（eviction）**：kubelet 在资源不足时按 QoS 排序驱逐 Pod

行内补充用 `（译注：……）`。

---

## 5. ASCII 示意图（必需）

每篇**至少一个** fenced code block 画的 ASCII 图，紧跟在相关段落后，
图上下各有 1–2 句中文说明。字符集与对齐要求见 [`../AGENTS.md`](../AGENTS.md) 第 3 节。

### 适合画图的场景（K8s 博客高频）

| 场景 | 画什么 |
|------|--------|
| 控制平面架构 | apiserver ← etcd，controller-manager / scheduler 与 apiserver 的关系 |
| Pod 创建流程 | kubectl → apiserver → etcd → scheduler → kubelet → CRI → containerd |
| 调度决策 | filter → score → bind 三阶段 |
| 控制器循环 | list-watch → informer → workqueue → reconcile → 更新 status |
| 网络链路 | Pod veth → bridge → CNI → 节点网络 → Service iptables/IPVS → 后端 Pod |
| Service 转发 | ClusterIP → kube-proxy 规则 → EndpointSlice → Pod |
| 存储挂载 | PVC → PV → StorageClass → CSI driver → 后端存储 |
| 请求鉴权链 | authentication → authorization(RBAC) → admission → etcd |
| 滚动更新 | 新旧 ReplicaSet 副本数随时间变化 |
| 对比关系 | 左右并排：旧机制 vs 新机制 |
| 状态机 | Pod 生命周期：Pending → Running → Succeeded/Failed |

### 示例（写进译文的样式）

````markdown
下图示意 `kubectl apply` 一个 Pod 之后，请求在控制平面里的流转路径：

```
  kubectl               控制平面                          节点
  ┌──────┐          ┌──────────────┐              ┌──────────────┐
  │apply │── HTTPS ▶│ kube-apiserver│              │   kubelet    │
  └──────┘          │  · 鉴权       │              │  · watch     │
                    │  · 准入控制   │              └──────┬───────┘
                    └──┬────────┬──┘                     │ CRI
                       │        │                        ▼
                 写 │        │ watch              ┌──────────────┐
                       ▼        ▼                 │  containerd  │
                  ┌────────┐  ┌──────────────┐    └──────┬───────┘
                  │  etcd  │  │ kube-        │           │
                  │        │  │ scheduler    │           ▼
                  └────────┘  └──────────────┘    ┌──────────────┐
                                                  │   Pod 运行   │
                                                  └──────────────┘
```

apiserver 是唯一与 etcd 对话的组件；scheduler 与 kubelet 都通过 watch 感知变化，
而不是被直接调用。这是 Kubernetes 声明式 API 的核心。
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
- [ ] 所有 YAML / Go / shell 代码块保留，未翻译
- [ ] 所有 URL 完整且可点击
- [ ] 至少一条 `> 💡 **译注**：`
- [ ] 至少一个 ASCII 图，框线对齐
- [ ] API 对象名（Pod/Deployment/Ingress…）未被译成中文
- [ ] SIG 名、KEP 编号、feature gate 名未被翻译
- [ ] deprecated / removed / graduated 三者未混用
