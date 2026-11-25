# CRI-O 1.31 有哪些新变化

> 原文标题：What’s new in CRI-O 1.31
> 原文链接：https://www.cncf.io/blog/2024/09/12/whats-new-in-cri-o-1-31/
> 发布日期：2024-09-12
> 原文作者：Sascha Grunert

---

## 核心要点

- CRI-O v1.31.0 正式把 OCI 运行时从 runc 切换为 crun：启动更快、内存占用更低，对边缘场景与 Wasm 负载更友好（crun 其实早就是软件包和静态二进制里的默认值）。
- 新增按 Kubernetes 命名空间生效的 sigstore / cosign 签名校验：`/etc/crio/policies/[NAMESPACE].json` 里的策略会逐个 Pod 校验，比「整集群一把策略」精细得多。
- 跟进 Kubernetes v1.31 的两项特性：细粒度 `SupplementalGroups` 控制（KEP-3619）与镜像卷源 alpha（KEP-4639）。
- 新增 `--no-sync-log` / `no_sync_log` 选项，可关掉日志轮转与容器退出时的 `fsync`，用「机器崩溃可能丢日志」换性能。
- 移除项要注意：`crio.image` 里的 `registries` 配置与 `--registry` 参数、device mapper 存储驱动、`crio config --migrate-defaults` 子命令全部不再支持。

## 导读

这是 CRI-O 项目为 Kubernetes 1.31 发布的例行版本说明，作者是维护者之一 Sascha Grunert。文章把 v1.31.0 的变更分成三块：新特性（含两个 Kubernetes 侧特性的跟进、命名空间级签名校验，以及十来项小改进）、废弃与移除、以及 bug 与 CVE 修复。对运维来说最需要留意的是第一块的运行时默认值切换和第三块的移除清单——前者影响性能基线，后者会直接让旧配置在升级后失效。篇幅不长，但几乎每一行都是一条可以写进升级 checklist 的条目。

---

CRI-O 的维护者们很高兴也很自豪地宣布：CRI-O [v1.31.0](https://github.com/cri-o/cri-o/releases/tag/v1.31.0) 已经发布！这个全新版本包含一长串酷炫的新特性、bug 修复和一些较小的增强。我想借这个机会，带你过一遍 CRI-O 这个符合 Kubernetes 规范的容器运行时在最新版本里最出色的那些改进。

### 新特性

CRI-O 社区投票决定用 OCI 运行时 [crun](https://github.com/containers/crun) 取代 [runc](https://github.com/opencontainers/runc) 作为新的默认运行时。这件事其实不算太新——crun 作为软件包和静态二进制分发包里的默认运行时已经有一段时间了。相比 runc，这个运行时整体性能更好、内存占用更低。它在更快的容器启动时间和更低内存使用上的效率，使它成为更适合现代工作负载的运行时，比如边缘场景以及运行 WebAssembly（Wasm）负载。

CRI-O v1.31 还支持细粒度的 `SupplementalGroups`（[KEP-3619](https://kep.k8s.io/3619)），可以控制并跟踪附加组（supplemental groups）是如何施加到容器进程上的。如果你想了解更多特性本身的内容，可以读一读[对应的 Kubernetes v1.31 博客文章](https://github.com/saschagrunert/website/blob/83577c3ceafd28bcb82c39b2af07e7af4d3abb68/blog/2024/08/22/fine-grained-supplementalgroups-control)。

除此之外，CRI-O 维护者还增加了对 Kubernetes 镜像卷源（image volume source）alpha 特性的支持（[KEP-4639](https://kep.k8s.io/4639)）。这个特性允许用户把 OCI 镜像和 artifact 用作自定义的卷源，挂载进容器化工作负载。另有一篇 [Kubernetes v1.31 博客文章](https://github.com/saschagrunert/website/blob/83577c3ceafd28bcb82c39b2af07e7af4d3abb68/blog/2024/08/16/kubernetes-1-31-image-volume-source)介绍了该特性的功能与用法细节。

CRI-O 现在支持针对某个特定 Kubernetes [命名空间](https://github.com/saschagrunert/website/blob/83577c3ceafd28bcb82c39b2af07e7af4d3abb68/docs/concepts/overview/working-with-objects/namespaces)的 [sigstore](https://www.sigstore.dev/)（[cosign](https://github.com/sigstore/cosign)）签名校验策略。也就是说，（默认）目录 `/etc/crio/policies/[NAMESPACE].json` 里的策略，会针对该 `NAMESPACE` 下每个 Pod 逐一校验。这项校验同样发生在容器创建时，相比于只作用于整个集群的策略，这是朝着「为特定 Kubernetes 命名空间强制实施 sigstore 策略」迈出的一大步。

策略文件按命名空间拆分之后，「哪个团队的工作负载必须签名」这件事就从集群级约定，变成了可以按团队边界单独评审、单独回滚的配置。

除了对更大体量 Kubernetes 特性的支持，CRI-O v1.31 还带来了一批不错的小改进，比如：

- 新增 `--no-sync-log` / `no_sync_log` 选项，用于在容器日志轮转和容器退出时禁用 `fsync`。这能提升性能，代价是机器崩溃时可能丢数据。
- 尊重 RPC context 上设置的镜像拉取超时，从而可以中止正在进行的镜像拉取。
- 把 `/dev/net/tun` 加入默认允许的设备列表，方便用户用 [Podman](https://podman.io/) 在容器里跑容器。
- 在 CRI-O 日志中打印当前运行时配置，让「内存里实际加载的配置」具备最大的透明度。
- 调整了非正常关机后 CRI-O 启动时内部修复特性所执行的检查类型，并新增 `crio check` 子命令。
- 把默认 pause 镜像更新到 v3.10，与 Kubernetes v1.31 保持同步。
- 增加对 [conmon-rs](https://github.com/containers/conmon-rs) > v0.6.5 的支持，它是必需的容器监控程序 [conmon](https://github.com/containers/conmon) 的替代品。
- 把 tracing profile 与 endpoint 监听器的默认地址改为 127.0.0.1，以加强项目的安全面。
- CRI-O 现在会在容器启动失败后将其移除。这有助于避免失败的副本不断堆积，直到某次成功为止。

> 💡 **译注**：为什么 `--no-sync-log` 值得单独强调？容器日志默认在轮转和容器退出时调用 `fsync`，保证日志真正落盘——这对审计和故障复盘很关键，但高密度创建 / 销毁容器的场景里，每次 `fsync` 都是一次真实的磁盘等待，会直接拉低启动吞吐。把它做成显式开关，等于让用户自己选「性能」还是「崩溃时不丢日志」，而不是由运行时替所有人做决定。

### 废弃与移除

值得提一下 CRI-O v1.31 里的一些废弃与移除项，它们可能影响现有用户：

- CRI-O v1.31 移除了 `crio.image` 里的 `registries` 配置，以及 `--registry` CLI 参数——这两个此前已经处于废弃状态。
- 不再支持 device mapper 存储驱动。
- `crio config --migrate-defaults` 子命令已被移除（在 v1.28 中废弃）。

### 还有更多

除了新增特性与移除项，CRI-O 维护者们在过去的多个版本里还修复了 bug、处理了 CVE，以保证 CRI-O 的稳定性。完整列表可以在[官方发布说明](https://github.com/cri-o/cri-o/releases/tag/v1.31.0)里找到。

**我想借这个机会，向 CRI-O 的所有贡献者和维护者致以巨大的敬意，感谢他们做出的出色工作！** 🙌

如果你想试试 CRI-O v1.31，可以去我们的官方[打包仓库](https://github.com/cri-o/packaging?tab=readme-ov-file#stable-versions)，它基本支持所有基于 deb 和 rpm 的发行版。

如果你有任何问题或反馈，欢迎通过 Kubernetes Slack 的 [#crio 频道](https://kubernetes.slack.com/messages/CAZH62UR1)联系我们，或者在[官方仓库](https://github.com/cri-o/cri-o/issues)里提 issue。

---

## 总结

- **升级前先看移除清单**：`registries` 配置、`--registry` 参数、device mapper 驱动、`crio config --migrate-defaults` 都在 1.31 里消失了，原文明确说这些变更「可能影响现有用户」，升级前应先把旧配置清理干净。
- **crun 成为默认是水到渠成而非突变**：发行包和静态二进制早就用 crun 了，1.31 只是把上游默认值对齐，所以如果你一直用官方包，性能基线变化不会很大。
- **命名空间级签名策略是本次最有分量的安全增量**：策略按 `/etc/crio/policies/<NAMESPACE>.json` 分文件，校验发生在容器创建阶段，天然适合多团队共享集群时做差异化管控。
- **有两处是针对特定场景的取舍**：`--no-sync-log` 用崩溃时的日志完整性换吞吐；`/dev/net/tun` 进默认设备列表是为了容器内跑 Podman 这类嵌套场景，但也意味着设备面更宽。
- **别只看特性**：本次还包含 CVE 修复与启动时 repair 检查逻辑的调整，后者会影响非正常关机后的恢复行为，值得在升级验证里专门跑一遍。
