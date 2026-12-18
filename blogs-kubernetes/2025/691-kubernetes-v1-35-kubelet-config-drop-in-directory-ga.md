# Kubernetes v1.35：kubelet 配置 drop-in 目录正式 GA

> 原文标题：Kubernetes v1.35: Kubelet Configuration Drop-in Directory Graduates to GA
> 原文链接：https://kubernetes.io/blog/2025/12/22/kubernetes-v1-35-kubelet-config-drop-in-directory-ga/
> 发布日期：2025-12-22
> 原文作者：Sohan Kunkerkar (Red Hat)

---

## 核心要点

- kubelet 的 `--config-dir` 参数在 Kubernetes v1.35 从 Beta 晋级 **Stable（GA）**，可以放心在生产集群里依赖它。
- 特性演进路径：v1.28 Alpha → v1.30 Beta → v1.35 GA，全程由 SIG Node 推进。
- 机制是「主配置 + 目录内多份 drop-in 文件」按文件名升序依次合并，后加载的同名字段覆盖先加载的。
- 解决的问题是大规模异构节点池的配置漂移：GPU 节点、边缘节点、标准计算节点可以共享一份基线，只覆写差异项。
- 合并后的最终配置可以用 kubelet 的 `/configz` 端点核对，命令行的覆盖项也包含在内。
- 一个容易踩的坑：编辑器的备份文件（`.bak`、`.swp`、`~` 结尾）如果留在配置目录里，可能被 kubelet 当作 drop-in 加载。

## 导读

集群一大，kubelet 配置就变成运维债：GPU 节点要调 `maxPods`，边缘节点要放宽驱逐阈值，标准节点只想跟集群基线走。过去只有三条路——一份巨型配置通吃、手工维护十几份完整配置、或者上外部配置管理工具，各有各的痛。v1.35 把 `--config-dir` 做到 GA，给出官方支持的第四条路：一份基线，加上按目录排布的差异化覆写。下面讲它解决什么问题、合并语义怎么算、以及上线前该注意哪些细节。

---

随着 Kubernetes v1.35 发布，kubelet 配置 drop-in 目录支持已正式可用（generally available）。这个新晋稳定的特性简化了在大型异构集群中管理 kubelet 配置的工作。

在 v1.35 中，kubelet 命令行参数 `--config-dir` 已可用于生产环境并得到完整支持：你可以指定一个目录，里面放 kubelet 配置的 drop-in 文件。该目录下所有文件都会被自动合并进 kubelet 的主配置。这样一来，集群管理员既能为所有 kubelet 维护一份统一的*基线配置*，又能针对不同节点组或用例做定向定制，而且不需要复杂工具或手工的配置管理。

下图示意合并顺序：

![主配置作为第 0 层，drop-in 目录内文件按文件名升序依次叠加，最终得到 /configz 里看到的那份生效配置。](/images/posts/kubernetes/691-kubernetes-v1-35-kubelet-config-drop-in-directory-ga/01-merge-order.svg)

> 💡 **译注**：为什么不干脆用 ConfigMap 加 DaemonSet 把配置文件渲染下去？因为那套做法要求你重新发明「哪一层覆盖哪一层」的语义，而 kubelet 自己实现并文档化了合并规则（标量逐字段覆盖、列表整体替换）。把差异表达成少量小文件，比生成一份完整配置更容易 review 和回滚——这是这次 GA 的真正价值：语义由上游保证，而不是由你的模板引擎保证。

## 问题：大规模管理 kubelet 配置

随着 Kubernetes 集群变得更大、更复杂，它们往往包含能力各异的节点池——硬件能力、工作负载需求、运维约束都不相同。这种多样性意味着不同节点组需要不同的 kubelet 配置，而在规模化场景下管理这些差异化配置越来越困难。具体会出现几类痛点：

- **配置漂移**：不同节点可能存在细微差异，导致行为不一致
- **节点组定制**：GPU 节点、边缘节点和标准计算节点往往需要不同的 kubelet 设置
- **运维开销**：为每种节点类型维护一份独立的完整配置文件既容易出错，也难于审计
- **变更管理**：把配置变更滚动推送到异构节点池需要仔细协调

在 Kubernetes 加入这项支持之前，集群管理员只能在三种方案中选：对所有节点使用一份单体配置文件、手工维护多份完整配置文件，或依赖独立的工具。每种方案都有自己的缺点。这次晋级到 Stable，给了集群管理员完全受支持的第四种解决办法。

## 示例用例

### 管理异构节点池

设想一个集群包含多种节点类型：标准计算节点、高容量节点（例如带 GPU 或大容量内存的节点），以及有特殊需求的边缘节点。

#### 基线配置

文件：`00-base.conf`

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
clusterDNS:
  - "10.96.0.10"
clusterDomain: cluster.local
```

#### 高容量节点覆写

文件：`50-high-capacity-nodes.conf`

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
maxPods: 50
systemReserved:
  memory: "4Gi"
  cpu: "1000m"
```

#### 边缘节点覆写

文件：`50-edge-nodes.conf`（边缘计算通常容量较低）

```
apiVersion: kubelet.config.k8s.io/v1beta1
kind: KubeletConfiguration
evictionHard:
  memory.available: "500Mi"
  nodefs.available: "5%"
```

在这种结构下，高容量节点会同时应用基线配置和针对容量的覆写，而边缘节点则应用基线配置加上边缘专属设置。

### 渐进式配置滚动

在滚动推送配置变更时，你可以：

1. 添加一个带较高数字前缀的新 drop-in 文件（例如 `99-new-feature.conf`）
2. 在一部分节点上测试变更
3. 逐步推送到更多节点
4. 稳定之后再把这些变更合入基线配置

## 查看合并后的配置

配置现在分散在多个文件里，因此可以用 kubelet 的 `/configz` 端点查看最终合并后的配置：

```
# Start kubectl proxy
kubectl proxy

# In another terminal, fetch the merged configuration
# Change the '<node-name>' placeholder before running the curl command
curl -X GET http://127.0.0.1:8001/api/v1/nodes/<node-name>/proxy/configz | jq .
```

它展示的是所有合并动作都完成之后，kubelet 实际正在使用的配置。合并后的配置同样包含通过 kubelet 命令行参数指定的配置项。

关于详细的安装步骤、配置示例和合并行为，参见官方文档：

- [通过配置文件设置 kubelet 参数](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-config-file/#kubelet-conf-d)
- [kubelet 配置目录合并（Kubelet Configuration Directory Merging）](https://kubernetes.io/docs/reference/node/kubelet-config-directory-merging/)

> 💡 **译注**：`/configz` 是排查「我明明改了配置为什么没生效」最直接的入口。drop-in 的价值同时也是它的风险——生效的那份配置你看不全，除非把合并结果打出来核对。迁移期建议把它当作验收步骤：改完 drop-in，先看 `/configz`，再看节点行为。

## 良好实践

使用 kubelet 配置 drop-in 目录时：

1. **增量测试配置**：新 drop-in 配置一定要先在部分节点上验证，再全集群滚动，把风险降到最低
2. **把 drop-in 纳入版本控制**：把 drop-in 配置文件（或生成它们的那份配置源）和基础设施即代码一起放进版本控制，以便追踪变更、方便回滚
3. **用数字前缀保证顺序可预期**：文件名加数字前缀（如 `00-`、`50-`、`90-`）来显式控制合并顺序，让配置分层对别的管理员一目了然
4. **留意临时文件**：某些文本编辑器在编辑时会自动在同目录生成备份文件（例如 `.bak`、`.swp` 或以 `~` 结尾的文件）。不要让这些临时或备份文件留在配置目录里，因为它们可能被 kubelet 处理

## 致谢

该特性由 [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node) 协作开发完成。特别感谢所有参与设计、实现、测试和文档工作的贡献者——这个特性从 v1.28 的 Alpha，经 v1.30 的 Beta，一路走到 v1.35 的 GA。

如果想反馈这个特性，请加入 [Kubernetes Node Special Interest Group](https://github.com/kubernetes/community/tree/master/sig-node)，在[公开 Slack 频道](http://slack.k8s.io/)（#sig-node）参与讨论，或在 [GitHub](https://github.com/kubernetes/kubernetes/issues) 上提交 issue。

## 参与进来

如果你对 kubelet 配置管理有反馈或疑问，或者想分享使用这个特性的经验，欢迎加入讨论：

- [SIG Node 社区页面](https://github.com/kubernetes/community/tree/master/sig-node)
- [Kubernetes Slack](http://slack.k8s.io/) 的 #sig-node 频道
- [SIG Node 邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-node)

SIG Node 非常希望听到你在生产环境使用该特性的经验！

---

## 总结

- **定位**：`--config-dir` 是官方支持的「基线 + 差异覆写」方案，v1.35 起 GA，不再需要自建模板渲染或外部配置工具来实现同样的分层。
- **合并语义**：主配置为基底，目录内文件按文件名升序叠加；标量与嵌套结构逐字段覆盖，**列表是整体替换而非追加**——`clusterDNS`、`evictionHard` 这类列表要写全，不能只写想新增的那一项。
- **验收动作**：任何一次 drop-in 变更，先 `kubectl proxy` + `/configz` 看合并结果，再观察节点行为；这是唯一能确认「你以为的配置」和「实际生效的配置」一致的办法。
- **容易踩的坑**：编辑器备份文件（`.bak`、`.swp`、`~`）留在目录里会被当成 drop-in 加载；用数字前缀命名并保证目录干净，是两条最低成本的防御。
- **边界**：它只解决静态配置的分层问题，不做运行时热加载——变更仍需重启 kubelet（或由节点滚动替换）才生效；标为 GA 的是合并机制本身，不是你任意写入文件的自由度。
