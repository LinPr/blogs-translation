# runc 容器逃逸漏洞：技术总览

> 原文标题：runc container breakout  vulnerabilities: A technical overview
> 原文链接：https://www.cncf.io/blog/2025/11/28/runc-container-breakout-vulnerabilities-a-technical-overview/
> 发布日期：2025-11-28
> 原文作者：Matteo Bisi

---

## 核心要点

- 2025 年 11 月公开的 **三个 runc 高危漏洞**（CVE-2025-31133、CVE-2025-52565、CVE-2025-52881）CVSS 评分均为 **7.3**，都能做到完整的容器逃逸。
- 三条漏洞的共同病根是 **绕过 runc 对 `/proc` 任意文件写入的限制**：攻击者用容器内可控的符号链接把 `/dev/null`、`/dev/console` 之类的遮蔽目标指向 procfs 文件，让 runc 在宿主侧以读写方式 bind-mount 上去。
- 触发前提是 **自定义挂载配置**，包括 Dockerfile 里的 `RUN --mount=…`；因此「谁能构建或运行镜像」直接决定了暴露面。
- 修复版本为 **runc v1.4.0-rc.3、v1.3.3、v1.2.8**；建议同时叠加 user namespace、非 root 运行、AppArmor/SELinux 三层缓解。
- 在 Kubernetes 上危害被放大：逃出容器后可触及节点 kubelet，进而控制该节点上所有 Pod，再横向到整个集群。
- 真正的长期解法是 **secure-by-default** 配置，OpenSSF 与 OCI 正在推进标准化；在未落地前，「只运行经过审查的镜像」仍是最有效的防线。

## 导读

这是一篇偏「应急响应」的漏洞通报：runc 是 Linux 上容器化的地基，Docker、Podman、Kubernetes 都默认用它，所以它的漏洞天然是全生态级别的。文章按「漏洞是什么 → 怎么被利用 → 对 Kubernetes 意味着什么 → 升到哪个版本 → 还能做什么加固」的顺序给出结论，没有多余的背景铺垫。如果你负责集群或构建流水线，读完可以直接对照自己的 runc 版本与挂载策略做一次排查。

---

2025 年 11 月，runc 中一组高危漏洞被公开，攻击者可以借此实现完整的容器逃逸。runc 是 Linux 上容器化的基石——Docker、Podman 和 Kubernetes 这类业界标准工具都把它作为默认的底层容器运行时。正因为它无处不在，runc 上的一个漏洞对整个云原生生态都有着深远影响。本文梳理这些漏洞、受影响的版本，以及推荐的缓解措施。

### 漏洞详情

此次共发现三个漏洞，它们都与绕过 runc 对「向任意 `/proc` 文件写入」的限制有关。利用方式是使用自定义挂载配置启动容器——包括 Dockerfile 中定义的挂载（`RUN --mount=…`）。

**CVE-2025-31133：「因挂载竞态条件滥用『遮蔽路径（masked path）』导致的容器逃逸」**

CVSS：7.3

描述：该漏洞利用的是遮蔽路径实现方式上的缺陷。攻击者可以把 `/dev/null` 替换成一个指向 procfs 文件的符号链接（例如 `/proc/sys/kernel/core_pattern` 或 `/proc/sysrq-trigger`）。随后 runc 会以读写方式 bind-mount 该符号链接的目标，从而导致容器逃逸或宿主机崩溃。

**CVE-2025-52565：「因 `/dev/console` 挂载及相关竞态条件，使用恶意配置实现容器逃逸」**

CVSS：7.3

描述：与前一个 CVE 类似，该漏洞利用的是 `/dev/console` bind-mount 中的缺陷。攻击者把 `/dev/pts/$n` 替换为符号链接后，就能让 runc 把该符号链接的目标 bind-mount 到 `/dev/console` 上，从而获得对敏感 procfs 文件的读写权限。

**CVE-2025-52881：「因任意写入 gadget 与 procfs 写入重定向导致的容器逃逸与拒绝服务」**

CVSS：7.3

描述：这是一个更精巧的漏洞，可以绕过 LSM（Linux Security Modules）检查。攻击者可以让 `/proc/self/attr/<label>` 引用一个真实的 procfs 文件，借此把写操作重定向到恶意目标，例如 `/proc/sysrq-trigger`（导致宿主机崩溃）或 `/proc/sys/kernel/core_pattern`（完整的容器逃逸）。

> 💡 **译注**：为什么三个 CVE 都盯着 `/proc` 和符号链接？runc 在创建容器时，要把宿主机的 mount namespace 准备好再把控制权交给容器进程，这个过程中它做的是「在宿主侧解析路径」。而「遮蔽路径」机制（把 `/proc` 下敏感文件用 `/dev/null` 之类的空设备覆盖掉）依赖的是一次性检查：检查时是 `/dev/null`，bind-mount 生效时可能已经被换成了别的东西。这种「检查与使用之间存在时间窗」的经典 TOCTOU 问题，就是竞态类容器逃逸的通用模板。这也是为什么缓解措施里反复强调 user namespace 与非 root：把宿主 root 排除在容器的映射之外，即使逃出文件系统视图，拿到的也不是宿主机上的特权身份。

下图示意三条 CVE 共用的攻击路径：

{{< figure src="/images/posts/cncf/1360-runc-container-breakout-vulnerabilities-a-technical-overview/01-attack-path.svg"
    caption="攻击者先拿到自定义挂载配置，再在容器内把遮蔽目标替换为符号链接，runc 在宿主侧解析该链接并 bind-mount，最终把写权限落到 procfs 上。" >}}

### 利用场景与威胁模型

在真实环境中，只要用户能够用恶意或被攻破的镜像运行容器，这些漏洞就可能被滥用。典型如多租户环境——用户可以自行定义容器。攻击者可以构造一个 Dockerfile，其中包含恶意的 `RUN --mount=…` 指令；这个镜像被构建并运行时就会触发上述漏洞之一，从而逃出容器并控制底层宿主机。

### 对 Kubernetes 与云原生的影响

在 Kubernetes 环境中，这些漏洞的影响会被放大。

一次成功的利用可以让攻击者逃出容器，并有可能接触到节点的 kubelet——这就意味着他能控制该节点上运行的所有其他 Pod。再往前走一步，整个集群都可能被攻陷。这正是所有 Kubernetes 用户必须尽快更新容器运行时的原因。

下图示意影响面是如何逐级放大的：

{{< figure src="/images/posts/cncf/1360-runc-container-breakout-vulnerabilities-a-technical-overview/02-blast-radius.svg"
    caption="同一个逃逸能力在裸机上只丢一台主机，在 Kubernetes 里则经由节点 kubelet 扩成集群级风险。" >}}

### 受影响版本与补丁

强烈建议用户尽快升级到以下 runc 版本之一：

runc v1.4.0-rc.3

runc v1.3.3

runc v1.2.8

### 缓解措施

除升级 runc 外，还可以采用以下缓解措施：

- User namespaces：使用 user [namespaces](https://www.cncf.io/blog/2025/07/16/securing-kubernetes-1-33-pods-the-impact-of-user-namespace-isolation/)，并且不要将宿主机 root 用户映射进容器的 namespace。
- 非 root 用户：不要在容器内以 root 用户运行。
- AppArmor/SELinux：这并非完整的解决方案，但启用 AppArmor 与 SELinux 有助于缓解部分攻击向量。

同样需要指出的是，在遵循安全最佳实践的环境中，这些漏洞的实际影响会显著降低。如果你使用的是受控的一套加固过的容器镜像，并且通过 CI/CD 流水线对部署施加安全与 lint 检查，被利用的风险要低得多。这些漏洞最危险的场景，是那些未经信任或未经审查的容器镜像能够被引入并运行的地方。

### 更大的图景：secure-by-default 配置

这些漏洞凸显了容器运行时采用 secure-by-default（默认安全）配置的必要性。OpenSSF 与 Open Container Initiative（OCI）正在推进此类配置的标准化，以缩小攻击面、避免未来出现同类漏洞。这是一项仍在进行中的工作，社区参与和贡献至关重要。

其他容器运行时

据说 youki 和 crun 等其他容器运行时也存在类似缺陷，正在修复中。使用其他运行时的用户应向各自供应商确认安全更新。

### 致谢

这些漏洞的发现者如下：

Lei Wang（@ssst0n3，来自华为）

Li Fubang（@lifubang，来自 acmcoder.com、CIIC）

Tõnis Tiigi（@tonistiigi，来自 Docker）

Aleksa Sarai（@cyphar，来自 SUSE）

---

## 总结

- **先看版本，再看策略。** 先确认节点上的 runc 是否已到 v1.4.0-rc.3 / v1.3.3 / v1.2.8，再回头审视谁有权定义 `RUN --mount=…` 这类挂载配置——后者才是真正的触发入口。
- **补丁与加固是两件事。** user namespace、非 root、AppArmor/SELinux 都不能替代升级，但它们能把同一次逃逸的收益从「宿主机 root」压到「一个无特权用户」。
- **Kubernetes 放大了后果。** 单机逃逸只是丢一台机器；在集群里则有 kubelet 这条横向通道，所以运行时升级应当按集群维度排期，而不是按机器。
- **镜像来源就是攻击面边界。** 文章明确说：只跑受控、加固、经 CI/CD 审查的镜像时风险显著下降；反过来，能引入未审查镜像的多租户环境风险最高。
- **同类运行时同样要查。** youki、crun 被指存在类似缺陷，换运行时并不等于免疫。
- 一句话：runc 的漏洞没法靠配置绕过，但「能跑什么镜像」始终是你可以控制的最后一道闸门。
