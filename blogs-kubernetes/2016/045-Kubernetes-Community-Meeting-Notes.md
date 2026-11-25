# Kubernetes 社区会议纪要 - 20160114

> 原文标题：Kubernetes Community Meeting Notes - 20160114
> 原文链接：https://kubernetes.io/blog/2016/01/Kubernetes-Community-Meeting-Notes/
> 发布日期：2016-01-28
> 原文作者：Joe Beda（纪要）

---

## 核心要点

- 本期演示是 RackN 的 Digital Rebar：把裸金属的开机流程（硬件探测、RAID 配置、装 OS、装 workload）拆成有依赖顺序的单元，用 Ansible playbook 在底层执行，最终暴露成一份简单配置 + 一个 CLI。
- 演示在 Packet（裸金属即服务）上先起 4 个节点，再扩容 5 个节点；依赖树的关键是「等 etcd 起来再启 k8s master」这类同步点，角色之间可以层层带入其他必需组件。
- 关于 Go 版本：HEAD 已经用上 Go 1.5，但同时会兼容 1.4；团队还想启用 1.5 的 vendor 实验、逐步摆脱 godep，但要等 1.5 成为基线之后才能做。
- 近几天 Jenkins 提交队列不太稳定，每个问题都应有对应 issue，并打上 [flake 标签](https://github.com/kubernetes/kubernetes/labels/kind%2Fflake)；Erick Fjeta 成为新的测试负责人，测试联邦化正在推进。
- KubeCon EU 定在 3 月 10-11 日伦敦，场地当周公布，CFP 截止约在 2 月 5 日；预计规模 700-800 人，已超过旧金山场的 560 人。
- CNCF 从 Intel 拿到的一大片裸金属集群将用于规模测试，但当时还没有确定时间表。

## 导读

这是 2016 年 1 月 14 日 Kubernetes 社区电话会议的纪要，由 Joe Beda 记录。它不属于技术讲解，而是一份现场快照：一场关于裸金属自动化部署的演示，加上 Go 版本迁移、Jenkins 测试队列、KubeCon EU 筹备这几条当时最受关注的项目动向。读它的价值在于看到早期 Kubernetes 社区的运作方式——SIG 轮值汇报、issue 标签驱动的协作、以及「测试优先级不够」这类自我批评都被原样记录下来。文中大量人名与项目名保持原文，方便对照当时的邮件列表与 GitHub 记录。

---

### 1 月 14 日 —— RackN 演示、测试的烦恼，以及 KubeCon EU 的 CFP

---

## 纪要人：Joe Beda

- 演示：用 Digital Rebar 在裸金属、AWS 及其他平台上做自动化部署，讲者是 RackN 的 Rob Hirschfeld 和 Greg Althaus

  - Greg Althaus，CTO。产品是 Digital Rebar，一个裸金属 provisioning 工具。
  - 探测硬件、把机器拉起来、配置 RAID、装操作系统，最后把 workload 部署上去。
  - 最近一直在做 Kubernetes workload 这块。
  - 观察到一个趋势：先在云上起步，然后再迁回裸金属。
  - 新的 provider 模型，让同一套 provisioning 系统既能用于云上也能用于裸金属。
  - 提供 UI、REST API、CLI。
  - 演示环境：Packet —— 裸金属即服务

    - 4 个节点，被归入一个「deployment」
    - 每个节点上选择功能角色/操作
    - 把 Kubernetes 的启动过程拆成可排序、可同步的单元。依赖树——比如必须先等 etcd 起来，才能启动 k8s master。
    - 底层用的是 Ansible playbook。
    - 演示中再起 5 个节点——这些节点由 Packet 构建
    - 从 Ansible playbook 里抽出了基本参数，比如网络配置、DNS 设置等。
    - 角色之间有层级关系，会引入其他组件——把一个节点设为 master，就会带入一堆该角色必需的其他角色。
    - 以上全部整合进一个命令行工具，配一份简单的配置文件即可。

  - 后续计划：把测试环境的部署扩展到多个云上。另外还想做在裸金属与云之间的拆分/复制部署。
  - 问：密钥怎么处理？
    答：用 Ansible playbook。自己构建证书再分发出去。希望能把它们抽象出来并推到上游。
  - 问：支持从真正的裸金属通过 PXE 启动吗？
    答：支持——会发现裸金属系统，然后装操作系统、安装 SSH 密钥、构建网络等等。
- [来自 SIG-scalability] 问：迁移到 Go 1.5 的进展如何？
  答：在 HEAD 上我们已经是 1.5，但同时也会支持 1.4。有一些不稳定的问题，不过看起来现在稳定了。

  - 还在考虑启用 1.5 的 vendor 实验特性、逐步弃用 godep。但在 1.5 成为基线之前做不了。
  - Sarah：我们正在做的一件事，是给做这类事情的人一些奖励。云资源额度、T 恤、筹码、小马。

> 💡 **译注**：这里的 vendor 实验指的是 Go 1.5 引入的 `vendor/` 目录机制——依赖可以放在项目内的 `vendor` 目录里，构建时优先从那里解析，从而不再需要 `godep` 这类把依赖搬到 `Godeps/_workspace` 再改 GOPATH 的工具。它后来在 Go 1.6 成为默认行为，是 Go 依赖管理走向 `go mod` 的第一步。所谓「等 1.5 成为基线」，是因为只有所有构建环境都升级到 1.5，才能安全地依赖这个机制。

- [来自 SIG-scalability] 问：清理基于 Jenkins 的提交队列进展如何？社区能帮上什么忙？
  答：最近几天一直很不稳。每个问题都应该有对应的 issue。那些 issue 上打了 [flake 标签](https://github.com/kubernetes/kubernetes/labels/kind%2Fflake)。

  - 测试联邦化（test federation）仍在推进。测试资源变多了。进展偏慢，希望随着新人上手能加快。能让很多人在自己的环境里跑 e2e 测试会非常棒。
  - Erick Fjeta 是新的测试负责人。
  - Brendan 很乐意分享 Jenkins 的搭建细节，但应该没必要。
  - 联邦化可能会用 Jenkins API，但并不要求必须有 Jenkins 本体。
  - Joe 吐槽说，按 Jenkins 那种方式跑 e2e 测试很别扭。Brendan 说本来应该很容易跑起来。Joe 会再看一次。
  - 一致性测试（conformance tests）？etune 做过，但他今天不在。— 20150121 再议。
- KubeCon EU：3 月 10-11 日，伦敦。场地当周公布。

  - 请踊跃提交演讲！CFP 截止日期看起来是 2 月 5 日。
  - 热度很高。预计 700-800 人，比旧金山那场（560 人）更大。
  - 尽早买票——早鸟价很快结束，之后价格会涨 100 英镑。
  - 演讲者的住宿是否提供？
  - 来自三星的 Bob 提问：这类事情能不能提前多一点预警/规划：

    - 答：Sarah —— 我自己通常也拿不到很超前的信息，但会试着整理一份清单。正在让 kubernetes.io 上的 events 页面更好用。
    - 答：JJ —— 下一场美国大会我们会确保更早给出更多信息。
- 规模测试 [RackN 的 Rob Hirschfeld] —— 如果想在规模测试上协作，我们很乐意帮忙。

  - Bob 邀请 Rob 加入 SIG-scale 小组。
  - CNCF 那边还有一大片裸金属集群（来自 Intel），也会很有用。具体时间还没定。
- 纪要和视频会发在 k8s 博客上。（20150114 那次的视频没录上。失败。）

想参与 Kubernetes 社区，可以考虑加入我们的 [Slack 频道](http://slack.k8s.io/)、看看 GitHub 上的 [Kubernetes 项目](https://github.com/kubernetes/)，或者加入 [Kubernetes-dev Google 群组](https://groups.google.com/forum/#!forum/kubernetes-dev)。如果你特别有热情，可以全都做一遍，然后参加我们的下一次社区对话——2016 年 1 月 27 日。请把自己或你想了解的话题加到[议程](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit)里，并加入[这个群组](https://groups.google.com/forum/#!forum/kubernetes-community-video-chat)以获得日历邀请。

## 总结

- 这场演示的核心思路不是「又一个装机工具」，而是把集群启动拆成有依赖关系的可排序单元：etcd 先于 master、角色带动其他角色。这个思路与后来 kubeadm 的 phase 化、以及声明式 bootstrap 是同一类问题。
- Go 版本迁移受制于「基线」而非代码本身：HEAD 能用 1.5，但只要还有构建环境停在 1.4，vendor 实验就不能启用。这类迁移的时间点由最慢的一环决定。
- 测试基础设施是当时公认的短板，提交队列不稳被直接摆到台面上讨论，用 flake 标签做归因、用联邦化分摊负载是当时的应对方式。
- KubeCon EU 的规模预期（700-800 人，对比旧金山 560 人）反映了 2016 年初项目热度的增长速度，也解释了为什么「提前规划、提前公布」成为社区抱怨的焦点。
