# 用 Prometheus、Ansible 和 Grafana Cloud 监控远程办公工作站

> 原文标题：Monitoring remote user workstations with Prometheus, Ansible, and Grafana Cloud
> 原文链接：https://grafana.com/blog/monitoring-remote-user-workstations-with-prometheus-ansible-and-grafana-cloud/
> 发布日期：2021-12-18
> 原文作者：Joey Bartolomeo

---

## 核心要点

- 金融科技自动化平台 Ocrolus 需要监控近 1,000 台远程办公的 Linux 工作站，这些机器直接承载有严格 SLA 的生产业务职能。
- 机器分布在两类环境：员工家里（网络不可控）与办公室（受限网络），且当时全员远程、没有任何远程管理方案可用。
- 技术选型是「推模型」：Ansible 负责管理与下发配置，Teleport（SSH 替代品）负责远程接入，Grafana Cloud + Grafana Agent 负责指标采集与后端。
- 选择 Grafana Cloud 的关键理由是可扩展性：官方称 1,000 台主机「在 Grafana Cloud 的雷达上几乎看不清」，无需自行操心指标扩展。
- 两个配置建议：用 `set_collectors` 而不是 `enable_collectors`/`disable_collectors`；显式写上 `replace_instance_label`，避免所有机器都把自己标成 localhost。
- 唯一明显痛点是排查 remote-write 失败（例如代理未把 URL 加入白名单）时 Prometheus 的报错不够友好。

## 导读

监控通常面向服务器和应用，这篇文章讲的是一个不太常见的目标：办公桌上那台低端 Linux 工作站。Ocrolus 的麻烦在于机器散落在家里和办公室、数量近千、配置各异，而且它们跑的是有 SLA 的生产业务。文章按决策顺序展开——为什么必须用推模型、为什么选 Ansible + Teleport + Grafana Cloud、Agent 配置里哪两个开关值得显式写出来、以及在把机器纳入统一管理后会撞上哪些历史遗留问题。读完你能拿到一套可直接照搬的「大量终端节点」采集方案，也能提前知道最容易卡住的地方在哪。

---

监控通常与服务器和应用联系在一起，但金融科技自动化平台 Ocrolus 最近需要为一类完全不同的对象建立监控：从近 1,000 台远程用户工作站中获取有意义的数据与洞察。

在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 的一场演讲中，Ocrolus 的技术运维经理 Travis Johnson 讲述了他的公司如何做到这一点，同时尽可能复用了业界已有的工具与知识——具体来说就是 Grafana Cloud 与 Prometheus。

![ObservabilityCON 2021 演讲：Ocrolus 如何监控近千台远程工作站](https://a-us.storyblok.com/f/1022730/e098207329/obscon21_wednesday10_session9_ondemand.png)

在 Ocrolus，承载严格 SLA 的生产业务职能与工作站性能直接绑定。问题在于，「我们拥有近 1,000 台低端 Linux 工作站，」Johnson 说，「较老的那些是双核、被动散热的机器，我们想开始从它们身上采集指标。」

这些机器分布在两类环境之一：一类在员工家里，那里的网络不由 Ocrolus 控制；另一类在办公室，网络受限。当时所有人都在远程办公，也没有任何远程管理方案。考虑到用户数量，Johnson 说他不想做一个一次性的方案——他很清楚，将来哪怕只是改一处配置，都会带来巨大的工作量。

Johnson 确定自己要的是推模型（push model），于是他选择 Ansible 做管理，并用 Teleport（一个 SSH 替代品）处理通用的远程接入。

整条链路最终长这样：

![Ocrolus 的推模型链路：Ansible 把 Grafana Agent 下发到近千台工作站，Agent 主动 remote_write 到 Grafana Cloud，Dashboard 与告警在托管侧消费这些指标。](/images/posts/grafana/817-monitoring-remote-user-workstations-with-prometheus-ansible-and-grafana-cloud/01-push-flow.svg)

之所以必须是推模型，而不像传统 Prometheus 部署那样由服务端拉取：这些机器在员工家中、身处不受控网络，服务端无法保证可达性，只能让采集端向外发起连接。

## Grafana Cloud 来救场

Johnson 说搭建监控系统本身很轻松，因为 Grafana Cloud 自动处理了那些困难的部分。例如 Grafana Agent 让他不必操心资源占用，他也不必考虑如何扩展指标以支撑 1,000 台主机。「我觉得 1,000 台在 Grafana Cloud 的雷达上几乎看不清，」他说。

唯一真正的痛点？「Prometheus 让 remote-write 失败的排查变得困难——比如一个代理没有把 URL 加进白名单，」Johnson 说。他在 GitHub 上找过解决方案，但没找到有用的。

随后 Johnson 进入正题，讲实际的 Agent 配置，并分享了他 Ansible 仓库里的这段代码：

![演讲中展示的 Ansible 仓库代码片段：Grafana Agent 的采集配置](https://a-us.storyblok.com/f/1022730/0e6bb629c2/ocrolusrecapcode.png)

基于自己的经验，他给出了两条具体建议：

- 使用 `set_collectors`（而不是 `enable_collectors` 或 `disable_collectors`），因为「跟默认值对着干——或者顺着它干——都不是什么好体验」。
- 使用 `replace_instance_label` 标志。它在 Grafana Agent 上是默认值，但他认为这个值太重要，所以喜欢显式写出来。「在朴素的做法下，每台机器都可能把自己标记成 local host，」他说，「而如果你用 Prometheus 去抓很多 node exporter，你拿到的就会是它们的 IP 地址。」他用 Ansible 把机器的主机名改成与机器序列号或硬盘序列号一致（如下图所示）。

![用 Ansible 把主机名改为硬件序列号，让每台机器在指标里可唯一识别](https://a-us.storyblok.com/f/1022730/a8541a994f/ocroluscard.png)

> 💡 **译注**：为什么这两条建议都指向「让实例标识稳定且唯一」？Prometheus 生态里 `instance` 标签是时序的身份之一，一旦它随机器换 IP、换主机名而漂移，同一条时间序列就会被打断成多段，历史对比、告警求值与容量趋势全部失真。`replace_instance_label` 的作用就是在采集时用节点自身的身份（此处是序列号）覆盖掉抓取目标地址派生的默认值；`set_collectors` 则是把采集器集合一次性声明清楚，避免「先注释掉默认值再补」这种在 Ansible 反复下发时极易产生漂移的写法。在近千台机器的规模上，这类漂移不会表现为报错，而是表现为「数据看起来对、但趋势对不上」。

之后，Johnson 还要处理许多不相关的问题，比如损坏的 deb 包状态、上一个项目留下的旧配置。「当你第一次把机器管理引入任何基础设施时，你会发现一切都在以各种方式漂移，」他解释说。

但一旦 Grafana Agent 装到了所有机器上，Ocrolus 就能用 text file collector 开始创建自定义指标。

所有付出都得到了回报。他说，有了这些新指标，公司得以「围绕把所有机器换成固态硬盘做出数据驱动的决策，而不只是凭大家不喜欢它」。

想进一步了解 Ocrolus 的工作站监控实践，可以观看完整的 [ObservabilityCON 演讲](https://grafana.com/go/observabilitycon/2021/monitoring-workstations-prometheus-grafana-cloud/?pg=blog&plcmt=in-text)。我们在 [ObservabilityCON 2021](https://grafana.com/about/events/observabilitycon/2021/?pg=blog&plcmt=in-text) 的所有演讲现在都可以点播观看。

想进一步了解 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)？[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看我们慷慨的永久免费额度以及适配各种使用场景的套餐。

## 总结

- **推模型是被环境逼出来的**：机器在员工家里、网络不受控，抓取模型（pull）无法保证可达，所以采集端必须主动往 Grafana Cloud 推；Ansible 顺理成章成为下发通道。
- **规模不是瓶颈**：1,000 台主机对 Grafana Cloud 属于小量级，真正的成本在「把每台机器的身份定义清楚」和「清理历史配置漂移」这两件苦力活上。
- **身份即数据质量**：`replace_instance_label` 配合序列号式主机名，保证每台工作站在指标里有稳定唯一身份；这是后续做趋势和容量决策的前提，缺失时数据看着正常但无法回溯。
- **采集器显式声明**：`set_collectors` 优于 `enable_collectors`/`disable_collectors`，因为后者依赖默认值、在反复下发时会漂移。
- **排障盲区**：remote-write 失败（代理白名单、出口网络）在 Prometheus 侧的报错信息不友好，需要提前在 Agent 与代理层留好可观测手段。
- **顺带收益**：text file collector 让团队能采集自定义指标，把「员工抱怨机器慢」变成可量化的硬件升级依据。
