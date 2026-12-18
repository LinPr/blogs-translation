# Kubernetes v1.31：kubeadm v1beta4

> 原文标题：Kubernetes v1.31: kubeadm v1beta4
> 原文链接：https://kubernetes.io/blog/2024/08/23/kubernetes-1-31-kubeadm-v1beta4/
> 发布日期：2024-08-23
> 原文作者：Paco Xu (DaoCloud)

---

## 核心要点

- Kubernetes **v1.31** 中，kubeadm 配置文件格式升级到 **v1beta4**，旧的 **v1beta3** 正式弃用；v1beta3 至少还会再支持 **3 个 Kubernetes 小版本**。
- 新增两个配置类型：**`ResetConfiguration`** 与 **`UpgradeConfiguration`**，`kubeadm reset` / `kubeadm upgrade` 从此可以用 `--config` 传结构化配置。
- `extraArgs` 从 `map[string]string` 改成**支持重复项的结构化列表**，解决了同名参数（如多个 `--admission-control-config-file`）无法表达的老问题。
- `ClusterConfiguration` 新增 `certificateValidityPeriod`、`caCertificateValidityPeriod`、`encryptionAlgorithm`、`dns.disabled`、`proxy.disabled` 等字段；默认证书有效期仍是非 CA **1 年**、CA **10 年**。
- 迁移用 `kubeadm config migrate --old-config old.yaml --new-config new.yaml` 一条命令完成。

## 导读

kubeadm 的配置文件格式每换一次大版本，都会牵动所有自建集群的初始化脚本和 Git 仓库里的 YAML。v1.31 把格式推进到 v1beta4：一边补上长期被吐槽的短板——证书有效期、加密算法、超时、控制面组件的环境变量都得靠改源码或打补丁才能设；一边把 `extraArgs` 这种「用 map 表达列表」的畸形结构修正过来。这篇文章逐条列出改动，并给出迁移命令。对运维者的实际含义是：现在不用急着改，但下一个大版本周期内必须改完。

---

作为 Kubernetes v1.31 发布的一部分，[`kubeadm`](https://kubernetes.io/docs/reference/setup-tools/kubeadm/) 开始采用新版本（[v1beta4](https://kubernetes.io/docs/reference/config-api/kubeadm-config.v1beta4/)）的配置文件格式。旧的 v1beta3 格式配置现在被正式弃用，这意味着它仍然受支持，但你应该迁移到 v1beta4 并停止使用已弃用的格式。对 v1beta3 配置的支持将在**至少 3 个 Kubernetes 小版本**之后移除。

本文会带你过一遍关键变更：说明 kubeadm v1beta4 配置格式，以及如何从 v1beta3 迁移到 v1beta4。

v1beta4 配置格式的完整参考可以看这里：[kubeadm Configuration (v1beta4)](https://kubernetes.io/docs/reference/config-api/kubeadm-config.v1beta4/)。

### 自 v1beta3 以来的变更清单

这个版本在 [v1beta3](https://kubernetes.io/docs/reference/config-api/kubeadm-config.v1beta3/) 格式的基础上修复了一些小问题，并增加了几个新字段。

简单说来：

- 两个新的配置元素：`ResetConfiguration` 和 `UpgradeConfiguration`
- `InitConfiguration` 和 `JoinConfiguration` 支持 `dryRun` 模式与 `nodeRegistration.imagePullSerial`
- `ClusterConfiguration` 新增字段，包括 `certificateValidityPeriod`、`caCertificateValidityPeriod`、`encryptionAlgorithm`、`dns.disabled` 和 `proxy.disabled`
- 所有控制面组件支持 `extraEnvs`
- `extraArgs` 从 map 改成支持重复项的结构化 extra arguments
- 为 init、join、upgrade、reset 增加 `timeouts` 结构

细节可以看下面的[官方文档](https://kubernetes.io/docs/reference/config-api/kubeadm-config.v1beta4/)：

- 支持在 `ClusterConfiguration` 下为控制面组件自定义环境变量。使用 `apiServer.extraEnvs`、`controllerManager.extraEnvs`、`scheduler.extraEnvs`、`etcd.local.extraEnvs`。
- `ResetConfiguration` API 类型现在在 v1beta4 中受支持。用户可以通过给 `kubeadm reset` 传入 `--config` 文件来重置节点。
- `dryRun` 模式现在可以在 `InitConfiguration` 和 `JoinConfiguration` 中配置。
- 把现有的 string/string 形式 extra argument map 替换为支持重复项的结构化 extra arguments。这项改动适用于 `ClusterConfiguration` 的 `apiServer.extraArgs`、`controllerManager.extraArgs`、`scheduler.extraArgs`、`etcd.local.extraArgs`，也适用于 `nodeRegistrationOptions.kubeletExtraArgs`。
- 新增 `ClusterConfiguration.encryptionAlgorithm`，用于设置该集群密钥与证书所使用的非对称加密算法。可选值为 `"RSA-2048"`（默认）、`"RSA-3072"`、`"RSA-4096"` 或 `"ECDSA-P256"`。
- 新增 `ClusterConfiguration.dns.disabled` 和 `ClusterConfiguration.proxy.disabled`，用于在集群初始化时禁用 CoreDNS 与 kube-proxy 这两个 addon。在创建集群时跳过相关的 addon 阶段，会把同样的字段置为 `true`。
- 在 `InitConfiguration` 和 `JoinConfiguration` 中新增 `nodeRegistration.imagePullSerial` 字段，用于控制 kubeadm 是串行还是并行拉取镜像。
- 在给 `kubeadm upgrade` 子命令传入 `--config` 时，v1beta4 现在支持 `UpgradeConfiguration` 这个 kubeadm API。对于 upgrade 子命令，为 kubelet 与 kube-proxy 提供组件配置、以及提供 `InitConfiguration` 和 `ClusterConfiguration` 的用法现在已弃用，传入 `--config` 时会被忽略。
- 为 `InitConfiguration`、`JoinConfiguration`、`ResetConfiguration` 和 `UpgradeConfiguration` 新增 `timeouts` 结构，用于配置各种超时。`ClusterConfiguration.timeoutForControlPlane` 字段被 `timeouts.controlPlaneComponentHealthCheck` 取代，`JoinConfiguration.discovery.timeout` 被 `timeouts.discovery` 取代。
- 为 `ClusterConfiguration` 新增 `certificateValidityPeriod` 和 `caCertificateValidityPeriod` 字段。这两个字段可以控制 kubeadm 在 `init`、`join`、`upgrade`、`certs` 等子命令中生成证书的有效期。默认值仍是非 CA 证书 1 年、CA 证书 10 年。另外注意，只有非 CA 证书能通过 `kubeadm certs renew` 续期。

下图把两个格式的关键差异并排放置：

![v1beta3 到 v1beta4 的差异集中在三类：extraArgs 的数据结构、超时与证书策略的集中化、以及 Reset/Upgrade 两个新配置类型的补齐。](/images/posts/kubernetes/604-kubernetes-1-31-kubeadm-v1beta4/01-v1beta3-vs-v1beta4.svg)

这些改动简化了使用 kubeadm 的工具的配置方式，也提升了 kubeadm 自身的可扩展性。

### 如何把 v1beta3 配置迁移到 v1beta4？

如果你的配置没有使用最新版本，建议用 [kubeadm config migrate](https://kubernetes.io/docs/reference/setup-tools/kubeadm/kubeadm-config/#cmd-config-migrate) 命令迁移。

该命令读取一个使用旧格式的现有配置文件，然后写出一个使用当前格式的新文件。

迁移链路很短，本质是一次结构映射：

![kubeadm config migrate 只做格式转换、不接触集群状态；产出仍需人工复核，尤其是 extraArgs 由 map 变列表后同名参数的顺序。](/images/posts/kubernetes/604-kubernetes-1-31-kubeadm-v1beta4/02-migrate-path.svg)

#### 示例

使用 kubeadm v1.31，运行 `kubeadm config migrate --old-config old-v1beta3.yaml --new-config new-v1beta4.yaml`

> 💡 **译注**：为什么中文社区对 `extraArgs` 的改动反应最大？因为在 v1beta3 里它是一个 JSON/YAML map，而 map 的 key 天然唯一——同一个参数只要出现两次，后一个就会静默覆盖前一个。但 kubelet 和 kube-apiserver 有些参数本身就可以重复（典型如多个 `--admission-control-config-file`、多个 `--service-account-issuer`），过去只能靠在一个字符串里拼逗号之类的土办法绕过。改成 `{name, value}` 的列表后，重复项、顺序都保住了，代价是所有直接 `sed` 拼接 YAML 的脚本都得改：`extraArgs:` 下面现在是一个数组，不再是键值对。

## 如何参与？

衷心感谢所有参与这项特性的设计、实现与评审的贡献者：

- Lubomir I. Ivanov ([neolit123](https://github.com/neolit123))
- Dave Chen([chendave](https://github.com/chendave))
- Paco Xu ([pacoxu](https://github.com/pacoxu))
- Sata Qiu([sataqiu](https://github.com/sataqiu))
- Baofa Fan([carlory](https://github.com/carlory))
- Calvin Chen([calvin0327](https://github.com/calvin0327))
- Ruquan Zhao([ruquanzhao](https://github.com/ruquanzhao))

对那些有兴趣参与 kubeadm 配置后续讨论的人，可以通过几种方式联系 kubeadm 或 [SIG-cluster-lifecycle](https://github.com/kubernetes/community/blob/master/sig-cluster-lifecycle/README.md)：

- v1beta4 相关事项在 [kubeadm issue #2890](https://github.com/kubernetes/kubeadm/issues/2890) 中跟踪。
- Slack：[#kubeadm](https://kubernetes.slack.com/messages/kubeadm) 或 [#sig-cluster-lifecycle](https://kubernetes.slack.com/messages/sig-cluster-lifecycle)
- [邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-cluster-lifecycle)

---

## 总结

- **时间线**：v1.31 起 v1beta4 是推荐格式，v1beta3 弃用但仍受支持，至少再撑 3 个小版本——留给自建集群的迁移窗口约一年。
- **最影响脚本的改动**：`extraArgs` 由 map 变结构化列表，凡是拼接 YAML 的自动化都要跟着改。
- **最实用的新增**：`certificateValidityPeriod` / `caCertificateValidityPeriod` 让证书有效期第一次可以配置，不必再靠 fork 或补丁；`encryptionAlgorithm` 让合规场景能换掉默认的 RSA-2048。
- **能力补齐**：`ResetConfiguration`、`UpgradeConfiguration` 与统一 `timeouts` 让 reset/upgrade 进入「声明式配置」的范畴。
- **迁移动作**：`kubeadm config migrate` 一条命令转换，但要人工复核转换结果，尤其是 `extraArgs` 与已弃用的 upgrade 配置项。
