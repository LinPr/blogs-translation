# Grafana 与 Prometheus 网络监控进阶指南

> 原文标题：An advanced guide to network monitoring with Grafana and Prometheus
> 原文链接：https://grafana.com/blog/an-advanced-guide-to-network-monitoring-with-grafana-and-prometheus/
> 发布日期：2022-02-02

---

## 核心要点

- 监控交换机、路由器、防火墙这类设备绕不开 SNMP，而 SNMP 的数据模型是 MIB；Grafana 侧的入口是 **snmp_exporter**，它把 SNMP 采集结果翻译成 Prometheus 可抓取的指标。
- 完整链路需要三块：Prometheus server 或 Grafana **Agent**（抓取端）、**generator**（用 NetSNMP 解析 MIB 生成配置）、**snmp_exporter**（执行 SNMP walk 并暴露 HTTP 端点）。
- `snmp.yml` **不应手工编辑**——认证方式、walk 的 OID 子树、OID 到 Prometheus label 的映射，全部由 generator 生成。
- 一台上游设备动辄有 **5000+ 个 OID**，必须「外科手术式」挑选：先对设备跑 `snmpwalk`，只保留对当前用例真正有价值的 OID，再反查对应 MIB。
- 示例中 `if_mib` 模块产出 40 条指标、`ubiquiti_unifi` 模块产出 97 条指标；模块数越多，单个目标的采集成本越高。

## 导读

SNMP 是网络设备监控的事实标准，也是新手最容易卡住的一环：协议本身不复杂，但 MIB 树、OID、generator、exporter、relabel 这几层叠起来，很容易配出一个「看起来在跑但指标是空的」采集链路。这篇进阶指南把 snmp_exporter 的配置拆成可执行的步骤：选 OID、写 generator.yml、生成 snmp.yml、启动 exporter、在 prometheus.yml 里挂目标。它的价值在于把每一步的**为什么**讲清楚了——尤其是「别手改 snmp.yml」和「别把 5000 个 OID 全抓下来」这两条，能省掉大量后期维护成本。

---

在职业生涯中，如果你的角色曾经包含监控或管理任何网络基础设施设备——交换机、路由器、防火墙等——那你很可能听说过 [SNMP](https://en.wikipedia.org/wiki/Simple_Network_Management_Protocol)。

如果你没听过：SNMP 是 Simple Network Management Protocol（简单网络管理协议）的缩写，而它跟名字暗示的恰好相反，一点都不简单。它是从网络设备采集信息、并把信息组织成人（勉强）能看懂的形式的标准协议。这个协议负责对网络设备进行读写操作。SNMP 依赖 [MIB](https://en.wikipedia.org/wiki/Management_information_base)（Management Information Base，管理信息库），最简单的理解是：MIB 是描述「可以从设备读哪些信息、可以往设备写哪些信息」的对象。

在 Grafana Labs，我们经常被问到：怎么监控网络设备，并在 Grafana dashboard 里把数据可视化出来？答案是 **snmp_exporter**。snmp_exporter 把 SNMP 采集到的信息暴露出来，供 Prometheus 监控系统使用。

> 💡 **译注**：要理解这条链路，关键是分清「谁在采集」和「谁在抓取」。snmp_exporter 自己不主动去采，它只是把一次 SNMP walk 的结果转成 `/metrics` 文本；Prometheus 每次 scrape 时带着 `target` 参数请求它，它才临时去问设备。所以真实设备是 Prometheus 的「逻辑 target」，物理 target 却始终是 exporter 的地址——这正是后面 relabel_configs 那三行在做的事。这种设计的好处是 Prometheus 不需要懂 SNMP，坏处是 scrape 超时要给得比普通 exporter 更宽裕。

## 配置 snmp_exporter

乍看之下 snmp_exporter 有点吓人。我们在这里试着把它讲明白。（如果你想要的是入门指南，请看我们之前那篇关于 SNMP 与 Grafana 入门的[文章](https://grafana.com/blog/2022/01/19/a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus/?pg=an-advanced-guide-to-network-monitoring-with-grafana-and-prometheus&plcmt=in-text)。）

**运行 snmp_exporter 需要三个主要组件：**

1. 第一，既然我们要通过 Prometheus 监控这些设备，就需要一个 Prometheus server 或 Grafana [Agent](https://github.com/grafana/agent)。（这不属于 snmp_exporter 本身，而是前置条件。）
2. 第二，如果你不使用 snmp_exporter 自带的现成配置，就需要 [generator](https://github.com/prometheus/snmp_exporter/tree/main/generator)：它用 NetSNMP 解析 MIB，生成供 snmp_exporter 使用的 `snmp.yml` 配置文件。
3. 最后，还需要 [snmp_exporter](https://github.com/prometheus/snmp_exporter) 本身：它执行 SNMP walk，并把结果发布出来供 Prometheus 抓取（作为 target）。

**下面是搭建 snmp_exporter 的高层步骤：**

1. 获取与你设备对应的 MIB；generator 需要它。*这个过程必须像外科手术一样精准。*可用的 SNMP 数据量可能大到让人窒息。
2. 推荐做法是对设备跑一次 `snmpwalk`，根据你的用例挑出真正有价值的 OID（Object Identifier，对象标识符）。找到合适的 OID 之后，再把这些 OID 反查成 MIB。
3. 和已经在从这些设备取数据的人聊聊也很重要，这样你能知道对他们来说哪些数据重要，并确保在配置时把这些数据包含进去。
4. 针对一个 `generator.yml` 文件运行 generator，按你的用例选择所需内容。它会生成名为 **`snmp.yml`** 的配置文件。这个文件还会包含：
   - SNMP 版本 / 认证方式
   - 需要 bulkget 的 OID 子树
   - OID 子树到 Prometheus label 集合的映射
5. 运行 snmp_exporter。这个 exporter 是一个 SNMP ⟷ HTTP 代理，它通过 SNMP 采集数据，并把结果发布出来供 Prometheus 抓取。
6. 现在你可以把 target 加到 Prometheus 里了。

## 配置 snmp generator

我们必须强调 generator 的必要性——没有它，你就无法指定认证方式、无法指定要 walk 哪些对象，也无法把这些对象映射到 label 集合。**`snmp.yml` 文件不应该手工编辑，那是 generator 的活！**

- 开始之前，你希望监控的设备上必须启用 SNMP。如何在特定设备上启用 SNMP，请查阅厂商文档。
- 注意，对于 snmp generator，你需要把厂商 MIB 放在正确的路径：**`./snmp_exporter/generator/mibs`**
- 对目标设备运行一次 snmpwalk。例如：

  - **`snmpwalk -v2c -c public 192.168.2.1 1.3.6.1`**

    - 第一个参数指定 SNMP 版本，这里是 v2c。第二个参数是 community string（我们不建议保留为 `public`，这是常见的默认值）以及端点 IP 地址。最后是根 OID。*如果你的设备支持、并且需要更强的安全性，强烈推荐 SNMP v3。*

运行上面那条 snmpwalk 命令时，我们会看到 **5000 多个 OID**！天哪，有点招架不住！

还记得我们说的「外科手术式」吗？这里就用得上。在这个例子里，我们准备用 `if_mib` 和[厂商专有 MIB](https://oidref.com/1.3.6.1.4.1.41112.1.2)。

generator 默认使用 SNMP v2，community string 默认为 `public`；下面的示例里我们显式写了这些配置。更多认证示例见[这里](https://github.com/prometheus/snmp_exporter/tree/master/generator#file-format)。

下面是一个可用的 `generator.yml` 示例。（开箱即用的 [generator](https://github.com/prometheus/snmp_exporter/blob/master/generator/generator.yml) 默认配置文件包含这份内容，另外还有很多其他示例帮你上手。）

```
modules:
  # Default IF-MIB interfaces table with ifIndex.
  if_mib_if_name:
    walk: [sysUpTime, interfaces, ifXTable]
    lookups:
      - source_indexes: [ifIndex]
        lookup: ifAlias
      - source_indexes: [ifIndex]
        # Uis OID to avoid conflict with PaloAlto PAN-COMMON-MIB.
        lookup: 1.3.6.1.2.1.2.2.1.2 # ifDescr
      - source_indexes: [ifIndex]
        # Use OID to avoid conflict with Netscaler NS-ROOT-MIB.
        lookup: 1.3.6.1.2.1.31.1.1.1.1 # ifName
    overrides:
      ifAlias:
        ignore: true # Lookup metric
      ifDescr:
        ignore: true # Lookup metric
      ifName:
        ignore: true # Lookup metric
      ifType:
        type: EnumAsInfo
    auth:
      community: public

  ubiquiti_unifi:
    walk:
      - sysUpTime
      - interfaces
      - ifXTable
      - 1.3.6.1.4.1.41112.1.6 # ubntUniFi
    overrides:
      ifType:
        type: EnumAsInfo
    auth:
      community: public
```

现在配置有了，[你需要构建 generator](https://github.com/prometheus/snmp_exporter/tree/master/generator#building)，或者直接在 Docker 里运行它。例如：

```
docker build -t snmp-generator .
```

把你的 `generator.yml` 创建在 `./snmp_exporter/generator.yml`，或者使用提供的示例。

配置生成器用 NetSNMP 解析 MIB，并据此为 snmp_exporter 生成配置，所以我们必须确保 MIB 放在正确路径（例如 **`./snmp_exporter/generator/mibs`**）。

运行：

```
docker run -ti   -v "${PWD}:/opt/"   snmp-generator generate
```

输出示例：

```
level=info ts=2021-01-22T21:18:55.619Z caller=net_snmp.go:142 msg="Loading MIBs" from=mibs
level=info ts=2021-01-22T21:18:55.988Z caller=main.go:52 msg="Generating config for module" module=if_mib
level=info ts=2021-01-22T21:18:56.015Z caller=main.go:67 msg="Generated metrics" module=if_mib metrics=40
level=info ts=2021-01-22T21:18:56.015Z caller=main.go:52 msg="Generating config for module" module=ubiquiti_unifi
level=info ts=2021-01-22T21:18:56.042Z caller=main.go:67 msg="Generated metrics" module=ubiquiti_unifi metrics=97
level=info ts=2021-01-22T21:18:56.059Z caller=main.go:92 msg="Config written" file=/opt/snmp.yml
```

现在你的 `./snmp_exporter/` 文件夹里应该有一个 **`snmp.yml`** 文件了；这就是 snmp-generator 生成的文件。

恭喜，你**差不多**完成了！

下图示意这三个组件在这条链路上的位置：

![generator 只在配置阶段跑一次，把 MIB 编译成 snmp.yml；运行时是 Prometheus 带 target 参数抓 snmp_exporter，由它代问设备。](/images/posts/grafana/848-an-advanced-guide-to-network-monitoring-with-grafana-and-prometheus/01-snmp-exporter-chain.svg)

## 运行 snmp_exporter

现在进入 **snmp_exporter** 本身。如果你还没做，下载[最新版本](https://github.com/prometheus/snmp_exporter/releases)并解包。

**snmp_exporter** 的根目录自带一份默认的 `snmp.yml`。你需要把它改名或删掉，因为我们要把自己刚生成的那份 `snmp.yml` 从 generator 目录复制过来。新生成的 snmp 文件放进 snmp_exporter 目录后，就可以启动服务了。

```
./snmp_exporter
```

你可以访问该主机的 URL 来确认 exporter 是否正常工作。例如：[http://192.168.2.213:9116/](http://localhost:9116/)

确认 snmp_exporter 工作正常后，一定要把 SNMP target 和对应的 MIB（模块）加到 `prometheus.yml` 里，这样它才会抓取你的指标！

```
 - job_name: 'network'
    static_configs:
    - targets: ['192.168.2.1']
      labels:
        job: 'gateway'
    - targets: ['192.168.2.90']
      labels:
        job: 'downstairsap'
    - targets: ['192.168.2.89']
      labels:
        job: 'upstairsap'
    - targets: ['192.168.2.12']
      labels:
        job: 'switch'
    metrics_path: /snmp
    params:
      module: [if_mib_ifname]
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: 192.168.2.213:9116  # The SNMP exporter's real hostname:port.
```

> 💡 **译注**：这三段 `relabel_configs` 是 snmp_exporter 配置里最容易抄错的部分，值得逐行看。第一段把 Prometheus 原本要抓的地址（`__address__`，这里写的是设备 IP）搬到 URL 参数 `__param_target`，于是请求变成 `/snmp?target=192.168.2.1`；第三段再把 `__address__` 改写成 exporter 的真实地址，Prometheus 才会连 exporter 而不是连设备。这样每条时间序列的 `instance` label 仍然是设备 IP（第二段），但抓取动作发生在 exporter 上。漏掉任何一段，结果不是「连不上设备」就是「所有设备的数据都挂在一个 instance 下」。

最后，原文还附了一个用家里几台设备经 snmp_exporter 采集的数据做出来的 Grafana dashboard 截图（原文图片，此处不再转录）。

## 结语

希望这是一份足够好上手的网络设备监控指南，也希望我们真的把 snmp_exporter 和 generator 讲明白了，让你现在就能开始监控自己的网络设备！你也可以看看我们那篇用 SNMP mixin 和 Grafana 做的[网络监控入门指南](https://grafana.com/blog/2022/01/19/a-beginners-guide-to-network-monitoring-with-grafana-and-prometheus/?pg=an-advanced-guide-to-network-monitoring-with-grafana-and-prometheus&plcmt=in-text)。

我要特别感谢两位出色的同事 Eldin Nikocevic 和 Richard “RichiH” Hartmann 对本文的贡献！如果你有兴趣加入我们的 solutions engineer 或 customer success engineer 团队，帮助用户走完他们的可观测性旅程，请看看[招聘页面](https://grafana.com/about/careers/?pg=an-advanced-guide-to-network-monitoring-with-grafana-and-prometheus&plcmt=in-text)。

*上手 Prometheus 与 Grafana 最省事的方式是[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)。我们的永久免费额度现在包含 10K 条 metrics series、50GB 日志与 50GB traces。[立即免费注册](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)！*

## 总结

- **组件分工要记牢**：generator 是构建期工具（MIB → snmp.yml），snmp_exporter 是运行期代理（SNMP → HTTP），Prometheus 是抓取端；把三者混成一件事就会反复踩「配置改了不生效」的坑。
- **OID 选择决定成败**：一台设备 5000+ OID，全抓会让 scrape 变慢、series 爆炸。先 `snmpwalk` 看实际有哪些值，再按用例裁剪，是唯一可持续的做法。
- **不要手改 snmp.yml**：手工改动会在下次 `generator generate` 时被覆盖；要改就改 `generator.yml`，并把它纳入版本管理。
- **安全默认值要改**：示例里的 `community: public` 只是为了演示；生产环境至少换掉 community string，条件允许就上 SNMP v3。
- **接入顺序**：先用一个模块、一个目标跑通 `snmpwalk` → `generator` → `/snmp?target=` 这条链路并确认 `/metrics` 有数，再批量加设备；批量接入后出问题，很难判断是 MIB 缺、认证错还是 relabel 写错。
