# Kubernetes 官方博客中文翻译

[Kubernetes Blog](https://kubernetes.io/blog/) 全量中文翻译，按年份归档。

**共计 778 篇**（2015-01 → 2026-11）。

> 注：2019 年及更早的部分文章，官网 URL 只有年月没有日（`/blog/YYYY/MM/slug/`），
> 这类文章的发布日期在 manifest 里以 `YYYY-MM-00` 记录，译文头部会写实际抓取到的日期
> 或标注「原文未注明具体日期」。

---

## 目录结构

```
blogs-kubernetes/
├── README.md                # 本文件，总索引
├── TRANSLATION_GUIDE.md     # 翻译规范
├── _manifest.json           # 原文清单（编号 / URL / 日期 / 文件名）
├── scripts/fetch.py         # 抓取脚本（枚举 / 暂存 / 状态）
├── .staging/                # 英文原文暂存（可删除，用 --stage 重新生成）
├── 2015/  … 2026/           # 译文，文件名 = NNN-slug.md
```

## 文件名编号规则（重要）

文件名统一为 `<三位编号>-<原文 slug>.md`，编号**全局连续**，按原始发布日期**从旧到新**递增：

- `001-…` 是最早的一篇，编号越大越新
- 想找最新文章，看最大编号即可
- 后续官网新增文章时，编号在现有最大值后**追加**，不重排旧文件

## 年份分布

| 年份 | 篇数 |
|------|------|
| 2015 | 44 |
| 2016 | 90 |
| 2017 | 53 |
| 2018 | 70 |
| 2019 | 52 |
| 2020 | 56 |
| 2021 | 53 |
| 2022 | 67 |
| 2023 | 78 |
| 2024 | 54 |
| 2025 | 78 |
| 2026 | 82 |
| **合计** | **777** |

## 阅读线索

Kubernetes 博客的内容大致分几类，按关键词搜索即可：

- **版本发布公告**：搜索 `kubernetes-1-`、`release`、`enhancements`
- **SIG 深度文**：搜索 `sig-`、`spotlight`、`intro`
- **存储**：搜索 `csi`、`volume`、`storage`、`snapshot`
- **网络**：搜索 `networkpolicy`、`ingress`、`ipvs`、`gateway-api`、`cni`
- **调度**：搜索 `scheduler`、`topology`、`affinity`、`priority`
- **安全**：搜索 `rbac`、`security`、`admission`、`pod-security`
- **多租户 / 多集群**：搜索 `multi-tenancy`、`cluster-api`、`federation`
- **AI / GPU**：搜索 `ai`、`gpu`、`dranet`、`llm`
- **可观测性**：搜索 `observability`、`metrics`、`logging`、`tracing`

## 翻译约定

完整规范见 [`TRANSLATION_GUIDE.md`](./TRANSLATION_GUIDE.md)。要点：

- 正文简体中文，Kubernetes API 对象名（Pod、Deployment、Ingress 等）保留英文
- `kubectl` 命令、YAML 清单、Go 代码一律保留原文
- 每篇至少一条 `> 💡 **译注**：` 解释难概念（如 Device Plugin、RuntimeClass、SIG 流程）
- 每篇至少一个 ASCII 示意图（架构、控制器循环、调度流程、请求链路）
- 文件头部固定四要素：中文标题 / 原文标题 / 原文链接 / 发布日期

## 抓取脚本

```bash
# 枚举全部文章（读 https://kubernetes.io/en/sitemap.xml）
python3 scripts/fetch.py --enumerate

# 抓正文到 .staging/
python3 scripts/fetch.py --stage
python3 scripts/fetch.py --stage --year 2026

# 查看进度
python3 scripts/fetch.py --status
```

> 抓取要点：日期在 URL 路径里（`/blog/YYYY/MM/DD/slug/`），无需额外抓取。
> 注意老文章是 `/blog/YYYY/MM/slug/`，缺日；个别 slug 自身含 `/`，需压平。

## 相关目录

- [`../blogs-otel/`](../blogs-otel/) — OpenTelemetry 官方博客
- [`../blogs-grafana/`](../blogs-grafana/) — Grafana 官方博客
- [`../blogs-victoriametrics/`](../blogs-victoriametrics/) — VictoriaMetrics 官方博客
- [`../blogs-cncf/`](../blogs-cncf/) — CNCF 官方博客

<!-- ARTICLES:BEGIN -->

## 篇目表

| # | 日期 | 中文标题 | 原文标题 |
|---:|------|---------|---------|
| 001 | 2015-03-00 | [Kubernetes 社区周会纪要 —— 2015 年 3 月 27 日](2015/001-Weekly-Kubernetes-Community-Hangout.md) | Weekly Kubernetes Community Hangout Notes - March 27 2015 |
| 002 | 2015-03-00 | [Kubernetes 聚会视频](2015/002-kubernetes-gathering-videos.md) | Kubernetes Gathering Videos |
| 003 | 2015-03-00 | [参与 Kubernetes 用户体验研究](2015/003-participate-in-kubernetes-user.md) | Participate in a Kubernetes User Experience Study |
| 004 | 2015-03-00 | [欢迎来到 Kubernetes 博客！](2015/004-welcome-to-kubernetes-blog.md) | Welcome to the Kubernetes Blog! |
| 005 | 2015-04-00 | [Kubernetes 社区周会纪要 —— 2015 年 4 月 3 日](2015/005-Weekly-Kubernetes-Community-Hangout.md) | Weekly Kubernetes Community Hangout Notes - April 3 2015 |
| 006 | 2015-04-00 | [Borg：Kubernetes 的前身](2015/006-borg-predecessor-to-kubernetes.md) | Borg: The Predecessor to Kubernetes |
| 007 | 2015-04-00 | [比一杯拿铁还快](2015/007-faster-than-speeding-latte.md) | Faster than a speeding Latte |
| 008 | 2015-04-00 | [认识 Kubernetes API 版本 v1beta3](2015/008-introducing-kubernetes-v1beta3.md) | Introducing Kubernetes API Version v1beta3 |
| 009 | 2015-04-00 | [Kubernetes 与 Mesosphere DCOS](2015/009-kubernetes-and-mesosphere-dcos.md) | Kubernetes and the Mesosphere DCOS |
| 010 | 2015-04-00 | [Kubernetes 发布：0.15.0](2015/010-kubernetes-release-0150.md) | Kubernetes Release: 0.15.0 |
| 011 | 2015-04-00 | [Kubernetes 社区周会纪要 —— 2015 年 4 月 10 日](2015/011-weekly-kubernetes-community-hangout_11.md) | Weekly Kubernetes Community Hangout Notes - April 10 2015 |
| 012 | 2015-04-00 | [Kubernetes 社区周会纪要 —— 2015 年 4 月 17 日](2015/012-weekly-kubernetes-community-hangout_17.md) | Weekly Kubernetes Community Hangout Notes - April 17 2015 |
| 013 | 2015-04-00 | [Kubernetes 社区周会纪要 —— 2015 年 4 月 24 日](2015/013-weekly-kubernetes-community-hangout_29.md) | Weekly Kubernetes Community Hangout Notes - April 24 2015 |
| 014 | 2015-05-00 | [Kubernetes 社区周会纪要 —— 2015 年 5 月 1 日](2015/014-Weekly-Kubernetes-Community-Hangout.md) | Weekly Kubernetes Community Hangout Notes - May 1 2015 |
| 015 | 2015-05-00 | [通过 RKT 为 Kubernetes 引入 AppC 支持](2015/015-appc-support-for-kubernetes-through-rkt.md) | AppC Support for Kubernetes through RKT |
| 016 | 2015-05-00 | [Docker、Kubernetes 与 AppC](2015/016-docker-and-kubernetes-and-appc.md) | Docker and Kubernetes and AppC |
| 017 | 2015-05-00 | [OpenStack 上的 Kubernetes](2015/017-kubernetes-on-openstack.md) | Kubernetes on OpenStack |
| 018 | 2015-05-00 | [Kubernetes 发布：0.16.0](2015/018-kubernetes-release-0160.md) | Kubernetes Release: 0.16.0 |
| 019 | 2015-05-00 | [Kubernetes 发布：0.17.0](2015/019-kubernetes-release-0170.md) | Kubernetes Release: 0.17.0 |
| 020 | 2015-05-00 | [Kubernetes 中的资源使用监控](2015/020-resource-usage-monitoring-kubernetes.md) | Resource Usage Monitoring in Kubernetes |
| 021 | 2015-05-00 | [每周 Kubernetes 社区 Hangout 纪要 —— 2015 年 5 月 15 日](2015/021-weekly-kubernetes-community-hangout_18.md) | Weekly Kubernetes Community Hangout Notes - May 15 2015 |
| 022 | 2015-06-00 | [每周 Kubernetes 社区 Hangout 纪要 —— 2015 年 5 月 22 日](2015/022-Weekly-Kubernetes-Community-Hangout.md) | Weekly Kubernetes Community Hangout Notes - May 22 2015 |
| 023 | 2015-06-00 | [用 Kubernetes 做集群级日志收集](2015/023-cluster-level-logging-with-kubernetes.md) | Cluster Level Logging with Kubernetes |
| 024 | 2015-06-00 | [幻灯片：Kubernetes 与集群管理（爱丁堡大学演讲）](2015/024-slides-cluster-management-with.md) | Slides: Cluster Management with Kubernetes, talk given at the University of Edinburgh |
| 025 | 2015-06-00 | [分布式系统工具箱：组合容器的几种模式](2015/025-the-distributed-system-toolkit-patterns.md) | The Distributed System ToolKit: Patterns for Composite Containers |
| 026 | 2015-07-00 | [Kubernetes 社区周会纪要 —— 2015 年 7 月 10 日](2015/026-Weekly-Kubernetes-Community-Hangout.md) | Weekly Kubernetes Community Hangout Notes - July 10 2015 |
| 027 | 2015-07-00 | [Kubernetes 首门企业培训课程开放报名](2015/027-announcing-first-kubernetes-enterprise.md) | Announcing the First Kubernetes Enterprise Training Course |
| 028 | 2015-07-00 | [DockerCon 上的 Quake 演示是怎么跑起来的？](2015/028-how-did-quake-demo-from-dockercon-work.md) | How did the Quake demo from DockerCon Work? |
| 029 | 2015-07-00 | [Kubernetes 1.0 发布活动将在 OSCON 举行](2015/029-kubernetes-10-launch-party-at-oscon.md) | Kubernetes 1.0 Launch Event at OSCON |
| 030 | 2015-07-00 | [为 Kubernetes 服务提供强度足够、配置简单的 SSL](2015/030-strong-simple-ssl-for-kubernetes.md) | Strong, Simple SSL for Kubernetes Services |
| 031 | 2015-07-24 | [不断壮大的 Kubernetes 生态](2015/031-the-growing-kubernetes-ecosystem.md) | The Growing Kubernetes Ecosystem |
| 032 | 2015-07-23 | [Kubernetes 社区周会纪要 —— 2015 年 7 月 17 日](2015/032-weekly-kubernetes-community-hangout_23.md) | Weekly Kubernetes Community Hangout Notes - July 17 2015 |
| 033 | 2015-08-04 | [Kubernetes 社区周会纪要 —— 2015 年 7 月 31 日](2015/033-Weekly-Kubernetes-Community-Hangout.md) | Weekly Kubernetes Community Hangout Notes - July 31 2015 |
| 034 | 2015-08-28 | [用 Kubernetes 命名空间管理多环境](2015/034-using-kubernetes-namespaces-to-manage.md) | Using Kubernetes Namespaces to Manage Environments |
| 035 | 2015-09-10 | [Kubernetes 的性能测量方法与路线图](2015/035-kubernetes-performance-measurements-and.md) | Kubernetes Performance Measurements and Roadmap |
| 036 | 2015-10-28 | [关于 kubectl，你可能不知道的九件事](2015/036-some-things-you-didnt-know-about-kubectl_28.md) | Some things you didn’t know about kubectl |
| 037 | 2015-11-25 | [搭一个跑 Kubernetes 的树莓派集群：采购清单（第一部分）](2015/037-creating-a-raspberry-pi-cluster-running-kubernetes-the-shopping-list-part-1.md) | Creating a Raspberry Pi cluster running Kubernetes, the shopping list (Part 1) |
| 038 | 2015-11-09 | [Kubernetes 1.1：性能提升、工具改进与不断壮大的社区](2015/038-kubernetes-1-1-performance-upgrades-improved-tooling-and-a-growing-community.md) | Kubernetes 1.1 Performance upgrades, improved tooling and a growing community |
| 039 | 2015-11-03 | [Kubernetes 作为云原生 PaaS 的基石](2015/039-kubernetes-as-foundation-for-cloud-native-paas.md) | Kubernetes as Foundation for Cloud Native PaaS |
| 040 | 2015-11-19 | [用 Sysdig 监控 Kubernetes](2015/040-monitoring-kubernetes-with-sysdig.md) | Monitoring Kubernetes with Sysdig |
| 041 | 2015-11-11 | [每秒一百万请求：大规模下可靠且动态的分布式系统](2015/041-one-million-requests-per-second-dependable-and-dynamic-distributed-systems-at-scale.md) | One million requests per second: Dependable and dynamic distributed systems at scale |
| 042 | 2015-12-22 | [搭建运行 Kubernetes 的树莓派集群：安装篇（第二部分）](2015/042-creating-raspberry-pi-cluster-running.md) | Creating a Raspberry Pi cluster running Kubernetes, the installation (Part 2) |
| 043 | 2015-12-12 | [Weave 如何用 Kubernetes 为 Scope 搭出多环境部署方案](2015/043-how-weave-built-a-multi-deployment-solution-for-scope-using-kubernetes.md) | How Weave built a multi-deployment solution for Scope using Kubernetes |
| 044 | 2015-12-17 | [用 Puppet 管理 Kubernetes 的 Pod、Service 与 Replication Controller](2015/044-managing-kubernetes-pods-services-and-replication-controllers-with-puppet.md) | Managing Kubernetes Pods, Services and Replication Controllers with Puppet |
| 045 | 2016-01-28 | [Kubernetes 社区会议纪要 - 20160114](2016/045-Kubernetes-Community-Meeting-Notes.md) | Kubernetes Community Meeting Notes - 20160114 |
| 046 | 2016-01-28 | [Kubernetes 社区会议纪要 - 20160121](2016/046-kubernetes-community-meeting-notes_28.md) | Kubernetes Community Meeting Notes - 20160121 |
| 047 | 2016-01-11 | [用 Kubernetes 和 Docker 做简单的 leader election](2016/047-simple-leader-election-with-kubernetes.md) | Simple leader election with Kubernetes and Docker |
| 048 | 2016-01-14 | [Kubernetes 为什么不用 libnetwork](2016/048-why-kubernetes-doesnt-use-libnetwork.md) | Why Kubernetes doesn’t use libnetwork |
| 049 | 2016-02-24 | [KubeCon EU 2016：伦敦的 Kubernetes 社区](2016/049-kubecon-eu-2016-kubernetes-community-in.md) | KubeCon EU 2016: Kubernetes Community in London |
| 050 | 2016-02-09 | [Kubernetes 社区会议纪要 - 20160204](2016/050-kubernetes-community-meeting-notes.md) | Kubernetes Community Meeting Notes - 20160204 |
| 051 | 2016-02-02 | [Kubernetes 社区会议纪要 - 20160128](2016/051-kubernetes-community-meeting-notes-20160128.md) | Kubernetes Community Meeting Notes - 20160128 |
| 052 | 2016-02-16 | [Kubernetes 社区会议纪要 - 20160211](2016/052-kubernetes-community-meeting-notes-20160211.md) | Kubernetes Community Meeting Notes - 20160211 |
| 053 | 2016-02-23 | [Kubernetes 社区会议纪要 - 20160218](2016/053-kubernetes-community-meeting-notes_23.md) | Kubernetes Community Meeting Notes - 20160218 |
| 054 | 2016-02-11 | [ShareThis：在生产环境运行 Kubernetes](2016/054-sharethis-kubernetes-in-production.md) | ShareThis: Kubernetes In Production |
| 055 | 2016-02-01 | [容器世界现状，2016 年 1 月](2016/055-state-of-container-world-january-2016.md) | State of the Container World, January 2016 |
| 056 | 2016-03-28 | [1000 节点及更远：Kubernetes 1.2 的性能与可扩展性进展](2016/056-1000-nodes-and-beyond-updates-to-kubernetes-performance-and-scalability-in-12.md) | 1000 nodes and beyond: updates to Kubernetes performance and scalability in 1.2 |
| 057 | 2016-03-29 | [AppFormix：帮企业把 Kubernetes 真正运维起来](2016/057-appformix-helping-enterprises.md) | AppFormix: Helping Enterprises Operationalize Kubernetes |
| 058 | 2016-03-29 | [用 Kubernetes 新的多 zone 集群（a.k.a.「Ubernetes Lite」）构建高可用应用](2016/058-building-highly-available-applications-using-kubernetes-new-multi-zone-clusters-aka-ubernetes-lite.md) | Building highly available applications using Kubernetes new multi-zone clusters (a.k.a. 'Ubernetes Lite') |
| 059 | 2016-03-11 | [ElasticBox 推出 ElasticKube，帮助企业在内部管理 Kubernetes](2016/059-elasticbox-introduces-elastickube-to.md) | ElasticBox introduces ElasticKube to help manage Kubernetes within the enterprise |
| 060 | 2016-03-28 | [Kubernetes 1.2 的五天](2016/060-five-days-of-kubernetes-12.md) | Five Days of Kubernetes 1.2 |
| 061 | 2016-03-28 | [容器元数据如何改变你看问题的方式](2016/061-how-container-metadata-changes-your-point-of-view.md) | How container metadata changes your point of view |
| 062 | 2016-03-31 | [Kubernetes 1.2 与用 Ingress 简化高级网络](2016/062-kubernetes-1-2-and-simplifying-advanced-networking-with-ingress.md) | Kubernetes 1.2 and simplifying advanced networking with Ingress |
| 063 | 2016-03-17 | [Kubernetes 1.2：又一次性能升级，以及更简单的应用部署与管理](2016/063-kubernetes-1-2-even-more-performance-upgrades-plus-easier-application-deployment-and-management.md) | Kubernetes 1.2: Even more performance upgrades, plus easier application deployment and management |
| 064 | 2016-03-01 | [Kubernetes 社区会议纪要 - 20160225](2016/064-kubernetes-community-meeting-notes.md) | Kubernetes Community Meeting Notes - 20160225 |
| 065 | 2016-03-11 | [富士通 Cloud Load Control：企业环境中的 Kubernetes](2016/065-kubernetes-in-enterprise-with-fujitsus.md) | Kubernetes in the Enterprise with Fujitsu’s Cloud Load Control |
| 066 | 2016-03-23 | [用 Kubernetes 与 TensorFlow Serving 扩展神经网络图像分类](2016/066-scaling-neural-network-image-classification-using-kubernetes-with-tensorflow-serving.md) | Scaling neural network image classification using Kubernetes with TensorFlow Serving |
| 067 | 2016-03-01 | [容器世界现状，2016 年 2 月](2016/067-state-of-container-world-february-2016.md) | State of the Container World, February 2016 |
| 068 | 2016-03-30 | [在 Kubernetes 1.2 上用 Spark 与 Zeppelin 处理大数据](2016/068-using-spark-and-zeppelin-to-process-big-data-on-kubernetes.md) | Using Spark and Zeppelin to process big data on Kubernetes 1.2 |
| 069 | 2016-04-08 | [在 Rancher 中加入 Kubernetes 支持](2016/069-adding-support-for-kubernetes-in-rancher.md) | Adding Support for Kubernetes in Rancher |
| 070 | 2016-04-20 | [SIG-UI：为 Kubernetes 打造优秀用户界面的地方](2016/070-building-awesome-user-interfaces-for-kubernetes.md) | SIG-UI: the place for building awesome user interfaces for Kubernetes |
| 071 | 2016-04-04 | [用容器做配置管理](2016/071-configuration-management-with-containers.md) | Configuration management with Containers |
| 072 | 2016-04-08 | [容器调查结果 —— 2016 年 3 月](2016/072-container-survey-results-march-2016.md) | Container survey results - March 2016 |
| 073 | 2016-04-22 | [认识 Kubernetes OpenStack Special Interest Group](2016/073-introducing-kubernetes-openstack-sig.md) | Introducing the Kubernetes OpenStack Special Interest Group |
| 074 | 2016-04-18 | [SIG-Networking：Kubernetes 网络策略 API 将在 1.3 登场](2016/074-kubernetes-network-policy-apis.md) | SIG-Networking: Kubernetes Network Policy APIs Coming in 1.3 |
| 075 | 2016-04-15 | [如何在 AWS 上部署安全、可审计、可复现的 Kubernetes 集群](2016/075-kubernetes-on-aws_15.md) | How to deploy secure, auditable, and reproducible Kubernetes clusters on AWS |
| 076 | 2016-04-19 | [SIG-ClusterOps：提升 Kubernetes 集群的可运维性与互操作性](2016/076-sig-clusterops-promote-operability-and-interoperability-of-k8s-clusters.md) | SIG-ClusterOps: Promote operability and interoperability of Kubernetes clusters |
| 077 | 2016-04-01 | [用 Kubernetes 1.2 的 Deployment 对象](2016/077-using-deployment-objects-with.md) | Using Deployment objects with Kubernetes 1.2 |
| 078 | 2016-05-03 | [CoreOS Fest 2016：CoreOS 与 Kubernetes 社区相聚柏林（及旧金山）](2016/078-coreosfest2016-kubernetes-community.md) | CoreOS Fest 2016: CoreOS and Kubernetes Community meet in Berlin (& San Francisco) |
| 079 | 2016-05-24 | [Hypernetes：为 Kubernetes 带来安全与多租户能力](2016/079-hypernetes-security-and-multi-tenancy-in-kubernetes.md) | Hypernetes: Bringing Security and Multi-tenancy to Kubernetes |
| 080 | 2016-06-06 | [把 Kubernetes 端到端测试带到 Azure（上）](2016/080-bringing-end-to-end-testing-to-azure.md) | Bringing End-to-End Kubernetes Testing to Azure (Part 1) |
| 081 | 2016-06-21 | [容器设计模式](2016/081-container-design-patterns.md) | Container Design Patterns |
| 082 | 2016-06-09 | [Kubernetes 绘本儿童指南](2016/082-illustrated-childrens-guide-to-kubernetes.md) | The Illustrated Children's Guide to Kubernetes |
| 083 | 2016-07-15 | [用 Kubernetes 驾驭 Wercker 的自动化平台](2016/083-automation-platform-at-wercker-with-kubernetes.md) | Steering an Automation Platform at Wercker with Kubernetes |
| 084 | 2016-07-12 | [Kubernetes 中的自动扩缩容](2016/084-autoscaling-in-kubernetes.md) | Autoscaling in Kubernetes |
| 085 | 2016-07-18 | [把 Kubernetes 端到端测试带到 Azure（第二部分）](2016/085-bringing-end-to-end-kubernetes-testing-to-azure-2.md) | Bringing End-to-End Kubernetes Testing to Azure (Part 2) |
| 086 | 2016-07-14 | [Citrix + Kubernetes = 一记全垒打](2016/086-citrix-netscaler-and-kubernetes.md) | Citrix + Kubernetes = A Home Run |
| 087 | 2016-07-14 | [跨集群服务：让 Kubernetes 应用获得更高可用性](2016/087-cross-cluster-services.md) | Cross Cluster Services - Achieving Higher Availability for your Kubernetes Applications |
| 088 | 2016-07-15 | [Dashboard：Kubernetes 的全功能 Web 界面](2016/088-dashboard-web-interface-for-kubernetes.md) | Dashboard - Full Featured Web Interface for Kubernetes |
| 089 | 2016-07-11 | [Kubernetes 1.3 的五天](2016/089-five-days-of-kubernetes-1-3.md) | Five Days of Kubernetes 1.3 |
| 090 | 2016-07-21 | [祝 Kubernetes 生日快乐](2016/090-happy-k8sbday-1.md) | A Very Happy Birthday Kubernetes |
| 091 | 2016-07-06 | [Kubernetes 1.3：打通云原生与企业级工作负载](2016/091-kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads.md) | Kubernetes 1.3: Bridging Cloud Native and Enterprise Workloads |
| 092 | 2016-07-12 | [Rancher 中的 Kubernetes：继续演进](2016/092-kubernetes-in-rancher-further-evolution.md) | Kubernetes in Rancher: the further evolution |
| 093 | 2016-07-11 | [Minikube：在本地轻松跑起 Kubernetes](2016/093-minikube-easily-run-kubernetes-locally.md) | Minikube: easily run Kubernetes locally |
| 094 | 2016-07-21 | [生日快乐，Kubernetes。哦，你要去的地方！](2016/094-oh-the-places-you-will-go.md) | Happy Birthday Kubernetes. Oh, the places you’ll go! |
| 095 | 2016-07-26 | [为什么 OpenStack 拥抱 Kubernetes 对两个社区都是好事](2016/095-openstack-kubernetes-communities.md) | Why OpenStack's embrace of Kubernetes is great for both communities |
| 096 | 2016-07-11 | [rktnetes：把 rkt 容器引擎带进 Kubernetes](2016/096-rktnetes-brings-rkt-container-engine-to-kubernetes.md) | rktnetes brings rkt container engine to Kubernetes |
| 097 | 2016-07-13 | [容器里跑有状态应用！？Kubernetes 1.3 说「可以！」](2016/097-stateful-applications-in-containers-kubernetes.md) | Stateful Applications in Containers!? Kubernetes 1.3 Says “Yes!” |
| 098 | 2016-07-21 | [押注 Kubernetes：来自 Red Hat 的视角](2016/098-the-bet-on-kubernetes.md) | The Bet on Kubernetes, a Red Hat Perspective |
| 099 | 2016-07-13 | [用 Kubernetes Pet Set 跑一千个 Cassandra 实例](2016/099-thousand-instances-of-cassandra-using-kubernetes-pet-set.md) | Thousand Instances of Cassandra using Kubernetes Pet Set |
| 100 | 2016-07-07 | [Kubernetes 1.3 的性能与可扩展性进展：2000 节点、60000 Pod](2016/100-update-on-kubernetes-for-windows-server-containers.md) | Updates to Performance and Scalability in Kubernetes 1.3 -- 2,000 node 60,000 pod clusters |
| 101 | 2016-08-02 | [远程托管的本地裸金属 Kubernetes 集群难在哪](2016/101-challenges-remotely-managed-onpremise-kubernetes-cluster.md) | Challenges of a Remotely Managed, On-Premises, Bare-Metal Kubernetes Cluster |
| 102 | 2016-08-15 | [用 Kubernetes 创建一个 Couchbase 集群](2016/102-create-couchbase-cluster-using-kubernetes.md) | Create a Couchbase cluster using Kubernetes |
| 103 | 2016-08-16 | [Kubernetes Namespace：用例与实践洞察](2016/103-kubernetes-namespaces-use-cases-insights.md) | Kubernetes Namespaces: use cases and insights |
| 104 | 2016-08-31 | [Kubernetes 部署的安全最佳实践](2016/104-security-best-practices-kubernetes-deployment.md) | Security Best Practices for Kubernetes Deployment |
| 105 | 2016-08-16 | [SIG Apps：在 Kubernetes 中构建应用并运营它们](2016/105-sig-apps-running-apps-in-kubernetes.md) | SIG Apps: build apps for and operate them in Kubernetes |
| 106 | 2016-08-29 | [用 Kubernetes PetSet 与 FlexVolume 配合 Datera Elastic Data Fabric 扩缩有状态应用](2016/106-stateful-applications-using-kubernetes-datera.md) | Scaling Stateful Applications using Kubernetes Pet Sets and FlexVolumes with Datera Elastic Data Fabric |
| 107 | 2016-09-01 | [云原生应用接口](2016/107-cloud-native-application-interfaces.md) | Cloud Native Application Interfaces |
| 108 | 2016-09-09 | [用 Helm 创建 PostgreSQL 集群](2016/108-creating-postgresql-cluster-using-helm.md) | Creating a PostgreSQL Cluster using Helm |
| 109 | 2016-09-06 | [用 kit 向多个 Kubernetes 集群部署](2016/109-deploying-to-multiple-kubernetes-with-kit.md) | Deploying to Multiple Kubernetes Clusters with kit |
| 110 | 2016-09-21 | [Kubernetes 集群中的高性能网络策略](2016/110-high-performance-network-policies-kubernetes.md) | High performance network policies in Kubernetes clusters |
| 111 | 2016-09-27 | [Qbox 如何用 Kubernetes 与 Supergiant 每月省下 50% 的 AWS 账单](2016/111-how-qbox-saved-50-percent-on-aws-bills.md) | How Qbox Saved 50% per Month on AWS Bills Using Kubernetes and Supergiant |
| 112 | 2016-09-28 | [我们如何让 Kubernetes 的安装变得极其简单](2016/112-how-we-made-kubernetes-easy-to-install.md) | How we made Kubernetes insanely easy to install |
| 113 | 2016-09-26 | [Kubernetes 1.4：让 Kubernetes 在任何地方都易于运行](2016/113-kubernetes-1-4-making-it-easy-to-run-on-kuberentes-anywhere.md) | Kubernetes 1.4: Making it easy to run on Kubernetes anywhere |
| 114 | 2016-10-07 | [Kubernetes 中的动态供给与存储类](2016/114-dynamic-provisioning-and-storage-in-kubernetes.md) | Dynamic Provisioning and Storage Classes in Kubernetes |
| 115 | 2016-10-14 | [用 Kubernetes 集群联邦构建全球分布式服务](2016/115-globally-distributed-services-kubernetes-cluster-federation.md) | Building Globally Distributed Services using Kubernetes Cluster Federation |
| 116 | 2016-10-10 | [Helm Charts：让 Kubernetes 上常见应用的打包与部署变简单](2016/116-helm-charts-making-it-simple-to-package-and-deploy-apps-on-kubernetes.md) | Helm Charts: making it simple to package and deploy common applications on Kubernetes |
| 117 | 2016-10-24 | [我们在 Yahoo! JAPAN 如何为 OpenStack 上的 Kubernetes 做架构与规模化运营](2016/117-kubernetes-and-openstack-at-yahoo-japan.md) | How We Architected and Run Kubernetes on OpenStack at Scale at Yahoo! JAPAN |
| 118 | 2016-10-31 | [推出 Kubernetes 服务合作伙伴计划，并重新设计合作伙伴页面](2016/118-kubernetes-service-technology-partners-program.md) | Introducing Kubernetes Service Partners program and a redesigned Partners page |
| 119 | 2016-10-03 | [为生产环境改进 Kubernetes Dashboard：1.4 版本 UI 做了什么](2016/119-production-kubernetes-dashboard-ui-1-4-improvements_3.md) | How we improved Kubernetes Dashboard UI in 1.4 for your production needs​ |
| 120 | 2016-10-31 | [用 Stern 同时 tail 多个 Kubernetes 日志流](2016/120-tail-kubernetes-with-stern.md) | Tail Kubernetes with Stern |
| 121 | 2016-11-07 | [把 Kubernetes 支持带进 Azure Container Service](2016/121-bringing-kubernetes-support-to-azure.md) | Bringing Kubernetes Support to Azure Container Service |
| 122 | 2016-11-22 | [Kompose：从 Docker Compose 走向 Kubernetes 的工具](2016/122-kompose-tool-go-from-docker-compose-to-kubernetes.md) | Kompose: a tool to go from Docker-compose to Kubernetes |
| 123 | 2016-11-08 | [CNCF 联合 Linux 基金会推出 Kubernetes 认证、培训与托管服务商计划](2016/123-kubernetes-certification-training-and-managed-service-provider-program.md) | CNCF Partners With The Linux Foundation To Launch New Kubernetes Certification, Training and Managed Service Provider Program |
| 124 | 2016-11-18 | [用 Sematext 做 Kubernetes 容器的日志与监控](2016/124-kubernetes-containers-logging-monitoring-with-sematext.md) | Kubernetes Containers Logging and Monitoring with Sematext |
| 125 | 2016-11-07 | [用 Kubernetes 现代化 Skytap Cloud 的微服务架构](2016/125-skytap-modernizing-microservice-architecture-with-kubernetes.md) | Modernizing the Skytap Cloud Micro-Service Architecture with Kubernetes |
| 126 | 2016-11-17 | [用 Node Dashboard 可视化 Kubelet 性能](2016/126-visualize-kubelet-performance-with-node-dashboard.md) | Visualize Kubelet Performance with Node Dashboard |
| 127 | 2016-12-22 | [Kubernetes 1.5 中的集群联邦](2016/127-cluster-federation-in-kubernetes-1-5.md) | Cluster Federation in Kubernetes 1.5 |
| 128 | 2016-12-19 | [在 Kubernetes 中引入容器运行时接口（CRI）](2016/128-container-runtime-interface-cri-in-kubernetes.md) | Introducing Container Runtime Interface (CRI) in Kubernetes |
| 129 | 2016-12-19 | [Kubernetes 1.5 五日谈](2016/129-five-days-of-kubernetes-1-5.md) | Five Days of Kubernetes 1.5 |
| 130 | 2016-12-08 | [从网络策略到安全策略](2016/130-from-network-policies-to-security-policies.md) | From Network Policies to Security Policies |
| 131 | 2016-12-13 | [Kubernetes 1.5：支撑生产工作负载](2016/131-kubernetes-1-5-supporting-production-workloads.md) | Kubernetes 1.5: Supporting Production Workloads |
| 132 | 2016-12-23 | [Kubernetes 支持 OpenAPI](2016/132-kubernetes-supports-openapi.md) | Kubernetes supports OpenAPI |
| 133 | 2016-12-20 | [StatefulSet：在 Kubernetes 中轻松运行与伸缩有状态应用](2016/133-statefulset-run-scale-stateful-applications-in-kubernetes.md) | StatefulSet: Run and Scale Stateful Applications Easily in Kubernetes |
| 134 | 2016-12-21 | [Windows Server 支持来到 Kubernetes](2016/134-windows-server-support-kubernetes.md) | Windows Server Support Comes to Kubernetes |
| 135 | 2017-01-30 | [Fission：为 Kubernetes 提供 Serverless 函数即服务](2017/135-fission-serverless-functions-as-service-for-kubernetes.md) | Fission: Serverless Functions as a Service for Kubernetes |
| 136 | 2017-01-20 | [我们如何在 Kubernetes 里运行 Kubernetes，也就是 Kubeception](2017/136-how-we-run-kubernetes-in-kubernetes-kubeception.md) | How we run Kubernetes in Kubernetes aka Kubeception |
| 137 | 2017-01-09 | [Kubernetes UX 调查信息图](2017/137-kubernetes-ux-survey-infographic.md) | Kubernetes UX Survey Infographic |
| 138 | 2017-01-30 | [用 StatefulSet 在 Kubernetes 上运行 MongoDB](2017/138-running-mongodb-on-kubernetes-with-statefulsets.md) | Running MongoDB on Kubernetes with StatefulSets |
| 139 | 2017-01-19 | [用基于策略的网络扩展 Kubernetes 部署](2017/139-scaling-kubernetes-deployments-with-policy-base-networking.md) | Scaling Kubernetes deployments with Policy-Based Networking |
| 140 | 2017-01-12 | [创建和管理 Kubernetes 集群的更坚实基础](2017/140-stronger-foundation-for-creating-and-managing-kubernetes-clusters.md) | A Stronger Foundation for Creating and Managing Kubernetes Clusters |
| 141 | 2017-02-21 | [容器即服务：下一代 PaaS 的基础](2017/141-caas-the-foundation-for-next-gen-paas.md) | Containers as a Service, the foundation for next generation PaaS |
| 142 | 2017-02-02 | [高可用的 Kubernetes 集群](2017/142-highly-available-kubernetes-clusters.md) | Highly Available Kubernetes Clusters |
| 143 | 2017-02-10 | [京东从 OpenStack 转向 Kubernetes 的历程](2017/143-inside-jd-com-shift-to-kubernetes-from-openstack.md) | Inside JD.com's Shift to Kubernetes from OpenStack |
| 144 | 2017-02-24 | [使用 StatefulSet 部署 PostgreSQL 集群](2017/144-postgresql-clusters-kubernetes-statefulsets.md) | Deploying PostgreSQL Clusters using StatefulSets |
| 145 | 2017-02-08 | [在 Kubernetes 上运行 PaddlePaddle 深度学习](2017/145-run-deep-learning-with-paddlepaddle-on-kubernetes.md) | Run Deep Learning with PaddlePaddle on Kubernetes |
| 146 | 2017-03-31 | [Kubernetes 中的高级调度](2017/146-advanced-scheduling-in-kubernetes.md) | Advanced Scheduling in Kubernetes |
| 147 | 2017-03-29 | [Kubernetes 中的动态供给与 StorageClass](2017/147-dynamic-provisioning-and-storage-classes-kubernetes.md) | Dynamic Provisioning and Storage Classes in Kubernetes |
| 148 | 2017-03-29 | [Kubernetes 1.6 的五天](2017/148-five-days-of-kubernetes-1-6.md) | Five Days of Kubernetes 1.6 |
| 149 | 2017-03-24 | [K8sPort：用一个活动一个活动地拉近 Kubernetes 社区](2017/149-k8sport-engaging-the-kubernetes-community.md) | The K8sPort: Engaging Kubernetes Community One Activity at a Time |
| 150 | 2017-03-28 | [Kubernetes 1.6：面向大规模的多用户、多工作负载](2017/150-kubernetes-1-6-multi-user-multi-workloads-at-scale.md) | Kubernetes 1.6: Multi-user, Multi-workloads at Scale |
| 151 | 2017-03-30 | [Kubernetes 1.6 的可伸缩性进展：5,000 节点、150,000 Pod 的集群](2017/151-scalability-updates-in-kubernetes-1-6.md) | Scalability updates in Kubernetes 1.6: 5,000 node and 150,000 pod clusters |
| 152 | 2017-04-04 | [在 Kubernetes 中配置私有 DNS 区域与上游 Nameserver](2017/152-configuring-private-dns-zones-upstream-nameservers-kubernetes.md) | Configuring Private DNS Zones and Upstream Nameservers in Kubernetes |
| 153 | 2017-04-21 | [Bitmovin 如何在云端与本地用 Kubernetes 做多阶段 Canary 部署](2017/153-multi-stage-canary-deployments-with-kubernetes-in-the-cloud-onprem.md) | How Bitmovin is Doing Multi-Stage Canary Deployments with Kubernetes in the Cloud and On-Prem |
| 154 | 2017-04-06 | [Kubernetes 中的 RBAC 支持](2017/154-rbac-support-in-kubernetes.md) | RBAC Support in Kubernetes |
| 155 | 2017-05-31 | [Draft：让 Kubernetes 上的容器开发变简单](2017/155-draft-kubernetes-container-development.md) | Draft: Kubernetes container development made easy |
| 156 | 2017-05-19 | [Kubernetes 监控指南：容器时代要重新想清楚的四层监控](2017/156-kubernetes-monitoring-guide.md) | Kubernetes: a monitoring guide |
| 157 | 2017-05-18 | [在火山口起舞：Kubernetes 安全流程详解](2017/157-kubernetes-security-process-explained.md) | Dancing at the Lip of a Volcano: The Kubernetes Security Process - Explained |
| 158 | 2017-05-19 | [Kubespray Ansible Playbooks 如何推动协作式的 Kubernetes 运维](2017/158-kubespray-ansible-collaborative-kubernetes-ops.md) | Kubespray Ansible Playbooks foster Collaborative Kubernetes Ops |
| 159 | 2017-05-31 | [用 Istio service mesh 管理微服务](2017/159-managing-microservices-with-istio-service-mesh.md) | Managing microservices with the Istio service mesh |
| 160 | 2017-06-30 | [Kubernetes 1.7：安全加固、有状态应用更新与可扩展性](2017/160-kubernetes-1-7-security-hardening-stateful-application-extensibility-updates.md) | Kubernetes 1.7: Security Hardening, Stateful Application Updates and Extensibility |
| 161 | 2017-07-28 | [Kubernetes 两岁生日快乐：一份回顾](2017/161-happy-second-birthday-kubernetes.md) | Happy Second Birthday: A Kubernetes Retrospective |
| 162 | 2017-07-14 | [Watson Health Cloud 如何用 Kubernetes 部署应用](2017/162-how-watson-health-cloud-deploys.md) | How Watson Health Cloud Deploys Applications with Kubernetes |
| 163 | 2017-08-11 | [在 EC2 虚拟私有云上实现高性能网络](2017/163-high-performance-networking-with-ec2.md) | High Performance Networking with EC2 Virtual Private Clouds |
| 164 | 2017-08-10 | [Kompose 帮助开发者把 Docker Compose 文件迁移到 Kubernetes](2017/164-kompose-helps-developers-move-docker.md) | Kompose Helps Developers Move Docker Compose Files to Kubernetes |
| 165 | 2017-08-22 | [当 Kubernetes 遇上高性能计算](2017/165-kubernetes-meets-high-performance.md) | Kubernetes Meets High-Performance Computing |
| 166 | 2017-09-21 | [资源管理（Resource Management）工作组介绍](2017/166-introducing-resource-management-working.md) | Introducing the Resource Management Working Group |
| 167 | 2017-09-29 | [Kubernetes 1.8：安全、工作负载与功能纵深](2017/167-kubernetes-18-security-workloads-and.md) | Kubernetes 1.8: Security, Workloads and Feature Depth |
| 168 | 2017-09-27 | [Kubernetes StatefulSet 与 DaemonSet 更新详解](2017/168-kubernetes-statefulsets-daemonsets.md) | Kubernetes StatefulSets & DaemonSets Updates |
| 169 | 2017-09-08 | [面向 Kubernetes 的 Windows 网络能力追平 Linux](2017/169-windows-networking-at-parity-with-linux.md) | Windows Networking at Parity with Linux for Kubernetes |
| 170 | 2017-10-30 | [在 Kubernetes 中实施网络策略](2017/170-enforcing-network-policies-in-kubernetes.md) | Enforcing Network Policies in Kubernetes |
| 171 | 2017-10-24 | [Kubernetes 1.8 的五天](2017/171-five-days-of-kubernetes-18.md) | Five Days of Kubernetes 1.8 |
| 172 | 2017-10-26 | [养育一个 Kubernetes 需要一整个村庄](2017/172-it-takes-village-to-raise-kubernetes.md) | It Takes a Village to Raise a Kubernetes |
| 173 | 2017-10-25 | [kubeadm v1.8 发布：为 Kubernetes 集群带来简便升级](2017/173-kubeadm-v18-released.md) | kubeadm v1.8 Released: Introducing Easy Upgrades for Kubernetes Clusters |
| 174 | 2017-10-05 | [Kubernetes 社区 Steering Committee 选举结果](2017/174-kubernetes-community-steering-committee-election-results.md) | Kubernetes Community Steering Committee Election Results |
| 175 | 2017-10-10 | [用 Istio service mesh 做请求路由与策略管理](2017/175-request-routing-and-policy-management.md) | Request Routing and Policy Management with the Istio Service Mesh |
| 176 | 2017-10-19 | [Kubernetes 软件认证计划登场](2017/176-software-conformance-certification.md) | Introducing Software Certification for Kubernetes |
| 177 | 2017-10-28 | [使用 RBAC：Kubernetes v1.8 中正式可用](2017/177-using-rbac-generally-available-18.md) | Using RBAC, Generally Available in Kubernetes v1.8 |
| 178 | 2017-11-17 | [Kubernetes 中的自动伸缩](2017/178-autoscaling-in-kubernetes.md) | Autoscaling in Kubernetes |
| 179 | 2017-11-16 | [Certified Kubernetes 一致性认证计划：发布庆祝汇总](2017/179-certified-kubernetes-conformance.md) | Certified Kubernetes Conformance Program: Launch Celebration Round Up |
| 180 | 2017-11-02 | [Containerd 为 Kubernetes 带来更多容器运行时选择](2017/180-containerd-container-runtime-options-kubernetes.md) | Containerd Brings More Container Runtime Options for Kubernetes |
| 181 | 2017-11-01 | [Kubernetes 的简单玩法](2017/181-kubernetes-easy-way.md) | Kubernetes the Easy Way |
| 182 | 2017-11-15 | [Kubernetes 对开发者来说依然很难](2017/182-kubernetes-is-still-hard-for-developers.md) | Kubernetes is Still Hard (for Developers) |
| 183 | 2017-11-03 | [用 Grafeas 保护软件供应链](2017/183-securing-software-supply-chain-grafeas.md) | Securing Software Supply Chain with Grafeas |
| 184 | 2017-12-21 | [Kubeflow 简介：为 Kubernetes 打造的可组合、可移植、可扩展的机器学习栈](2017/184-introducing-kubeflow-composable.md) | Introducing Kubeflow - A Composable, Portable, Scalable ML Stack Built for Kubernetes |
| 185 | 2017-12-15 | [Kubernetes 1.9：Apps Workloads 正式 GA，生态进一步扩展](2017/185-kubernetes-19-workloads-expanded-ecosystem.md) | Kubernetes 1.9: Apps Workloads GA and Expanded Ecosystem |
| 186 | 2017-12-06 | [PaddlePaddle Fluid：在 Kubernetes 上做弹性深度学习](2017/186-paddle-paddle-fluid-elastic-learning.md) | PaddlePaddle Fluid: Elastic Deep Learning on Kubernetes |
| 187 | 2017-12-07 | [在 Kubernetes 中使用 eBPF](2017/187-using-ebpf-in-kubernetes.md) | Using eBPF in Kubernetes |
| 188 | 2018-01-15 | [核心工作负载 API 正式 GA](2018/188-core-workloads-api-ga.md) | Core Workloads API GA |
| 189 | 2018-01-11 | [可扩展的准入控制进入 Beta](2018/189-extensible-admission-is-beta.md) | Extensible Admission is Beta |
| 190 | 2018-01-08 | [Kubernetes 1.9 的五天](2018/190-five-days-of-kubernetes-19.md) | Five Days of Kubernetes 1.9 |
| 191 | 2018-01-12 | [介绍 client-go 第 6 版：对齐 Kubernetes 1.9 的官方 Go 客户端](2018/191-introducing-client-go-version-6.md) | Introducing client-go version 6 |
| 192 | 2018-01-10 | [介绍 Kubernetes 的容器存储接口（CSI）Alpha 版](2018/192-introducing-container-storage-interface.md) | Introducing Container Storage Interface (CSI) Alpha for Kubernetes |
| 193 | 2018-01-09 | [Kubernetes v1.9 发布对 Windows Server 容器的 beta 支持](2018/193-kubernetes-v19-beta-windows-support.md) | Kubernetes v1.9 releases beta support for Windows Server Containers |
| 194 | 2018-01-25 | [用 Kubernetes Event 把控制面的错误上报给应用](2018/194-reporting-errors-using-kubernetes-events.md) | Reporting Errors from Control Plane to Applications Using Kubernetes Events |
| 195 | 2018-03-06 | [Apache Spark 2.3 原生支持 Kubernetes](2018/195-apache-spark-23-with-native-kubernetes.md) | Apache Spark 2.3 with Native Kubernetes Support |
| 196 | 2018-03-14 | [用 Office Hours 扩大用户支持](2018/196-expanding-user-support-with-office-hours.md) | Expanding User Support with Office Hours |
| 197 | 2018-03-02 | [Kubernetes 1.10 首个 beta 版本发布](2018/197-first-beta-version-of-kubernetes-1-10.md) | Kubernetes: First Beta Version of Kubernetes 1.10 is Here |
| 198 | 2018-03-13 | [如何在 Kubernetes 中为 TPR 集成 RollingUpdate 策略](2018/198-how-to-integrate-rollingupdate-strategy.md) | How to Integrate RollingUpdate Strategy for TPR in Kubernetes |
| 199 | 2018-03-15 | [基于容器的应用设计原则](2018/199-principles-of-container-app-design.md) | Principles of Container-based Application Design |
| 200 | 2018-03-26 | [Kubernetes 1.10：让存储、安全与网络更稳定](2018/200-kubernetes-1.10-stabilizing-storage-security-networking.md) | Kubernetes 1.10: Stabilizing Storage, Security, and Networking |
| 201 | 2018-04-04 | [修复 Kubernetes 中的 subpath 卷漏洞](2018/201-fixing-subpath-volume-vulnerability.md) | Fixing the Subpath Volume Vulnerability in Kubernetes |
| 202 | 2018-04-10 | [面向 Kubernetes 的容器存储接口（CSI）进入 Beta](2018/202-container-storage-interface-beta.md) | Container Storage Interface (CSI) for Kubernetes Goes Beta |
| 203 | 2018-04-11 | [Kubernetes 博客的迁移](2018/203-migrating-the-kubernetes-blog.md) | Migrating the Kubernetes Blog |
| 204 | 2018-04-13 | [Kubernetes 本地持久卷进入 Beta](2018/204-local-persistent-volumes-beta.md) | Local Persistent Volumes for Kubernetes Goes Beta |
| 205 | 2018-04-24 | [Kubernetes 应用调查 2018 结果公布](2018/205-kubernetes-application-survey-results-2018.md) | Kubernetes Application Survey 2018 Results |
| 206 | 2018-04-25 | [Kubernetes 社区：2017 年开源榜单上的头名](2018/206-open-source-charts-2017.md) | Kubernetes Community - Top of the Open Source Charts in 2017 |
| 207 | 2018-04-30 | [用 Jenkins 在 Kubernetes 上实现零停机部署](2018/207-zero-downtime-deployment-kubernetes-jenkins.md) | Zero-downtime Deployment in Kubernetes with Jenkins |
| 208 | 2018-05-01 | [在 Kubernetes 上做开发](2018/208-developing-on-kubernetes.md) | Developing on Kubernetes |
| 209 | 2018-05-02 | [Kubernetes 策略（Policy）的现状](2018/209-policy-in-kubernetes.md) | Current State of Policy in Kubernetes |
| 210 | 2018-05-04 | [宣布 Kubeflow 0.1](2018/210-announcing-kubeflow-0.1.md) | Announcing Kubeflow 0.1 |
| 211 | 2018-05-05 | [文档正从 Jekyll 迁移到 Hugo](2018/211-hugo-migration.md) | Docs are Migrating from Jekyll to Hugo |
| 212 | 2018-05-17 | [Gardener —— Kubernetes 的「植物学家」](2018/212-gardener.md) | Gardener - The Kubernetes Botanist |
| 213 | 2018-05-22 | [认识 KubeVirt](2018/213-getting-to-know-kubevirt.md) | Getting to Know Kubevirt |
| 214 | 2018-05-24 | [Kubernetes 的 containerd 集成正式 GA](2018/214-kubernetes-containerd-integration-goes-ga.md) | Kubernetes Containerd Integration Goes GA |
| 215 | 2018-05-29 | [kustomize 简介：无需模板的 Kubernetes 配置定制](2018/215-introducing-kustomize-template-free-configuration-customization-for-kubernetes.md) | Introducing kustomize; Template-free Configuration Customization for Kubernetes |
| 216 | 2018-05-30 | [向 Discuss Kubernetes 打个招呼](2018/216-say-hello-to-discuss-kubernetes.md) | Say Hello to Discuss Kubernetes |
| 217 | 2018-06-06 | [K8s 四年](2018/217-4-years-of-k8s.md) | 4 Years of K8s |
| 218 | 2018-06-07 | [Kubernetes 中的动态 Ingress](2018/218-dynamic-ingress-in-kubernetes.md) | Dynamic Ingress in Kubernetes |
| 219 | 2018-06-27 | [Kubernetes 1.11：集群内负载均衡与 CoreDNS 插件正式 GA](2018/219-kubernetes-1.11-release-announcement.md) | Kubernetes 1.11: In-Cluster Load Balancing and CoreDNS Plugin Graduate to General Availability |
| 220 | 2018-06-28 | [Kubernetes 上的 Airflow（一）：一种不同的 Operator](2018/220-airflow-on-kubernetes-part-1-a-different-kind-of-operator.md) | Airflow on Kubernetes (Part 1): A Different Kind of Operator |
| 221 | 2018-07-09 | [基于 IPVS 的集群内负载均衡深入解析](2018/221-ipvs-based-in-cluster-load-balancing-deep-dive.md) | IPVS-Based In-Cluster Load Balancing Deep Dive |
| 222 | 2018-07-10 | [Kubernetes 集群 DNS：CoreDNS 正式 GA](2018/222-coredns-ga-for-kubernetes-cluster-dns.md) | CoreDNS GA for Kubernetes Cluster DNS |
| 223 | 2018-07-10 | [认识我们的贡献者：每月直播的 YouTube 导师系列](2018/223-meet-our-contributors-monthly-streaming-youtube-mentoring-series.md) | Meet Our Contributors - Monthly Streaming YouTube Mentoring Series |
| 224 | 2018-07-11 | [动态 Kubelet 配置](2018/224-dynamic-kubelet-configuration.md) | Dynamic Kubelet Configuration |
| 225 | 2018-07-12 | [使用 Kubernetes 调整持久卷大小](2018/225-resizing-persistent-volumes-using-kubernetes.md) | Resizing Persistent Volumes using Kubernetes |
| 226 | 2018-07-16 | [香肠是怎么做出来的：Kubernetes 1.11 发布访谈，来自 Kubernetes Podcast](2018/226-how-the-sausage-is-made-the-kubernetes-1.11-release-interview-from-the-kubernetes-podcast.md) | How the sausage is made: the Kubernetes 1.11 release interview, from the Kubernetes Podcast |
| 227 | 2018-07-18 | [11 种方法：如何（不）被黑](2018/227-11-ways-not-to-get-hacked.md) | 11 Ways (Not) to Get Hacked |
| 228 | 2018-07-19 | [Kubernetes 荣获 2018 年 OSCON「最具影响力」奖](2018/228-kubernetes-wins-2018-oscon-most-impact-award.md) | Kubernetes Wins the 2018 OSCON Most Impact Award |
| 229 | 2018-07-20 | [Kubernetes 的历史，以及它背后的社区](2018/229-the-history-of-kubernetes-the-community-behind-it.md) | The History of Kubernetes & the Community Behind It |
| 230 | 2018-07-24 | [特性聚焦：CPU Manager](2018/230-feature-highlight-cpu-manager.md) | Feature Highlight: CPU Manager |
| 231 | 2018-07-27 | [KubeVirt：用 CRD 为虚拟化工作负载扩展 Kubernetes](2018/231-kubevirt-extending-kubernetes-with-crds-for-virtualized-workloads.md) | KubeVirt: Extending Kubernetes with CRDs for Virtualized Workloads |
| 232 | 2018-08-02 | [用 CSI 与 Kubernetes 动态扩容卷](2018/232-dynamically-expand-volume-with-csi-and-kubernetes.md) | Dynamically Expand Volume with CSI and Kubernetes |
| 233 | 2018-08-03 | [走出云端、落到地面：如何让 Kubernetes 在任何地方达到生产级](2018/233-out-of-the-clouds-onto-the-ground-how-to-make-kubernetes-production-grade-anywhere.md) | Out of the Clouds onto the Ground: How to Make Kubernetes Production Grade Anywhere |
| 234 | 2018-08-10 | [介绍 Kubebuilder：一个用 CRD 构建 Kubernetes API 的 SDK](2018/234-introducing-kubebuilder-an-sdk-for-building-kubernetes-apis-using-crds.md) | Introducing Kubebuilder: an SDK for building Kubernetes APIs using CRDs |
| 235 | 2018-08-29 | [机器可以干活：Kubernetes 测试、CI 与贡献者体验自动化的故事](2018/235-the-machines-can-do-the-work-a-story-of-kubernetes-testing-ci-and-automating-the-contributor-experience.md) | The Machines Can Do the Work, a Story of Kubernetes Testing, CI, and Automating the Contributor Experience |
| 236 | 2018-09-06 | [2018 届指导委员会选举启动](2018/236-2018-steering-committee-election-cycle-kicks-off.md) | 2018 Steering Committee Election Cycle Kicks Off |
| 237 | 2018-09-18 | [实战 Linkerd 2.0](2018/237-hands-on-with-linkerd-2.0.md) | Hands On With Linkerd 2.0 |
| 238 | 2018-09-27 | [Kubernetes 1.12：Kubelet TLS Bootstrap 与 Azure 虚拟机规模集（VMSS）正式可用](2018/238-kubernetes-1-12-release-announcement.md) | Kubernetes 1.12: Kubelet TLS Bootstrap and Azure Virtual Machine Scale Sets (VMSS) Move to General Availability |
| 239 | 2018-10-01 | [在 Kubernetes 上对 gRPC 服务做健康检查](2018/239-health-checking-grpc-servers-on-kubernetes.md) | Health checking gRPC servers on Kubernetes |
| 240 | 2018-10-02 | [用 LTSP 为 Kubernetes 搭建可网络启动的服务器集群](2018/240-building-a-network-bootable-server-farm-for-kubernetes-with-ltsp.md) | Building a Network Bootable Server Farm for Kubernetes with LTSP |
| 241 | 2018-10-03 | [KubeDirector：在 Kubernetes 上跑复杂有状态应用的简便方式](2018/241-kubedirector-the-easy-way-to-run-complex-stateful-applications-on-kubernetes.md) | KubeDirector: The easy way to run complex stateful applications on Kubernetes |
| 242 | 2018-10-04 | [介绍《非代码贡献者指南》](2018/242-introducing-the-non-code-contributors-guide.md) | Introducing the Non-Code Contributor’s Guide |
| 243 | 2018-10-08 | [Azure VMSS、Cluster Autoscaler 与 User Assigned Identity 支持](2018/243-support-for-azure-vmss-cluster-autoscaler-and-user-assigned-identity.md) | Support for Azure VMSS, Cluster-Autoscaler and User Assigned Identity |
| 244 | 2018-10-09 | [Kubernetes 卷快照 Alpha 版介绍](2018/244-introducing-volume-snapshot-alpha-for-kubernetes.md) | Introducing Volume Snapshot Alpha for Kubernetes |
| 245 | 2018-10-10 | [Kubernetes v1.12：认识 RuntimeClass](2018/245-kubernetes-v1.12-introducing-runtimeclass.md) | Kubernetes v1.12: Introducing RuntimeClass |
| 246 | 2018-10-11 | [Kubernetes 中的拓扑感知卷供给](2018/246-topology-aware-volume-provisioning-in-kubernetes.md) | Topology-Aware Volume Provisioning in Kubernetes |
| 247 | 2018-10-15 | [2018 年 Steering Committee 选举结果](2018/247-2018-steering-committee-election-results.md) | 2018 Steering Committee Election Results |
| 248 | 2018-10-16 | [Kubernetes 2018 北美贡献者峰会](2018/248-kubernetes-2018-north-american-contributor-summit.md) | Kubernetes 2018 North American Contributor Summit |
| 249 | 2018-10-18 | [首次 KubeCon 演讲的建议（上）](2018/249-tips-for-your-first-kubecon-presentation-part-1.md) | Tips for Your First Kubecon Presentation - Part 1 |
| 250 | 2018-10-26 | [首次 KubeCon 演讲的建议（下）](2018/250-tips-for-your-first-kubecon-presentation-part-2.md) | Tips for Your First Kubecon Presentation - Part 2 |
| 251 | 2018-11-07 | [在 Kubernetes 上无痛实现 gRPC 负载均衡](2018/251-grpc-load-balancing-on-kubernetes-without-tears.md) | gRPC Load Balancing on Kubernetes without Tears |
| 252 | 2018-11-08 | [Kubernetes 文档更新：国际化版](2018/252-kubernetes-docs-updates-international-edition.md) | Kubernetes Docs Updates, International Edition |
| 253 | 2018-12-03 | [Kubernetes 1.13：kubeadm 简化集群管理、Container Storage Interface（CSI）与 CoreDNS 成为默认 DNS 均已正式可用](2018/253-kubernetes-1-13-release-announcement.md) | Kubernetes 1.13: Simplified Cluster Management with Kubeadm, Container Storage Interface (CSI), and CoreDNS as Default DNS are Now Generally Available |
| 254 | 2018-12-04 | [用 kubeadm 创建生产级 Kubernetes 集群](2018/254-production-ready-kubernetes-cluster-creation-with-kubeadm.md) | Production-Ready Kubernetes Cluster Creation with kubeadm |
| 255 | 2018-12-05 | [上海新贡献者工作坊](2018/255-new-contributor-workshop-shanghai.md) | New Contributor Workshop Shanghai |
| 256 | 2018-12-11 | [etcd：现状与未来路线图](2018/256-etcd-current-status-and-future-roadmap.md) | etcd: Current status and future roadmap |
| 257 | 2018-12-12 | [Kubernetes Federation 的演进](2018/257-kubernetes-federation-evolution.md) | Kubernetes Federation Evolution |
| 258 | 2019-01-14 | [APIServer dry-run 与 kubectl diff](2019/258-apiserver-dry-run-and-kubectl-diff.md) | APIServer dry-run and kubectl diff |
| 259 | 2019-01-15 | [Kubernetes 的容器存储接口（CSI）正式 GA](2019/259-container-storage-interface-ga.md) | Container Storage Interface (CSI) for Kubernetes GA |
| 260 | 2019-01-17 | [Kubernetes 卷快照 Alpha 版进展更新](2019/260-update-on-volume-snapshot-alpha-for-kubernetes.md) | Update on Volume Snapshot Alpha for Kubernetes |
| 261 | 2019-02-06 | [Poseidon-Firmament 调度器：基于流网络图的调度](2019/261-poseidon-firmament-scheduler-flow-network-graph-based-scheduler.md) | Poseidon-Firmament Scheduler – Flow Network Graph Based Scheduler |
| 262 | 2019-02-11 | [runc 与 CVE-2019-5736](2019/262-runc-and-cve-2019-5736.md) | Runc and CVE-2019-5736 |
| 263 | 2019-02-12 | [为 Envoy v2 构建 Kubernetes 边缘（Ingress）控制平面](2019/263-building-a-kubernetes-edge-control-plane-for-envoy-v2.md) | Building a Kubernetes Edge (Ingress) Control Plane for Envoy v2 |
| 264 | 2019-02-28 | [用 OperatorHub.io 自动化集群运维](2019/264-automate-operations-on-your-cluster-with-operatorhub.io.md) | Automate Operations on your Cluster with OperatorHub.io |
| 265 | 2019-03-07 | [原始块设备卷（Raw Block Volume）进入 Beta](2019/265-raw-block-volume-support-to-beta.md) | Raw Block Volume support to Beta |
| 266 | 2019-03-15 | [使用 Ansible 和 Vagrant 搭建 Kubernetes 集群](2019/266-kubernetes-setup-using-ansible-and-vagrant.md) | Kubernetes Setup Using Ansible and Vagrant |
| 267 | 2019-03-19 | [KubeEdge：Kubernetes 原生边缘计算框架](2019/267-kubeedge-k8s-based-edge-intro.md) | KubeEdge, a Kubernetes Native Edge Computing Framework |
| 268 | 2019-03-20 | [Kubernetes Contributor Summit 回顾与展望](2019/268-a-look-back-and-whats-in-store-for-kubernetes-contributor-summits.md) | A Look Back and What's in Store for Kubernetes Contributor Summits |
| 269 | 2019-03-21 | [Kubernetes 准入控制器（Admission Controller）指南](2019/269-a-guide-to-kubernetes-admission-controllers.md) | A Guide to Kubernetes Admission Controllers |
| 270 | 2019-03-22 | [人人都能用的 Kubernetes 端到端测试](2019/270-kubernetes-end-to-end-testing-for-everyone.md) | Kubernetes End-to-end Testing for Everyone |
| 271 | 2019-03-25 | [Kubernetes 1.14：Windows 节点生产级支持、kubectl 更新、持久化本地卷 GA](2019/271-kubernetes-1-14-release-announcement.md) | Kubernetes 1.14: Production-level support for Windows Nodes, Kubectl Updates, Persistent Local Volumes GA |
| 272 | 2019-03-28 | [在 Linux 上用 Minikube 本地运行 Kubernetes——现已支持 Kubernetes 1.14](2019/272-running-kubernetes-locally-on-linux-with-minikube-now-with-kubernetes-1.14-support.md) | Running Kubernetes locally on Linux with Minikube - now with Kubernetes 1.14 support |
| 273 | 2019-03-29 | [kube-proxy 的微妙之处：排查一次间歇性连接重置](2019/273-kube-proxy-subtleties-debugging-an-intermittent-connection-reset.md) | kube-proxy Subtleties: Debugging an Intermittent Connection Reset |
| 274 | 2019-04-01 | [Kubernetes v1.14 为 Windows 节点与 Windows 容器带来生产级支持](2019/274-kubernetes-v1.14-delivers-production-level-support-for-windows-nodes-and-windows-containers.md) | Kubernetes v1.14 delivers production-level support for Windows nodes and Windows containers |
| 275 | 2019-04-04 | [Kubernetes 1.14：本地持久卷（Local Persistent Volumes）正式 GA](2019/275-kubernetes-1.14-local-persistent-volumes-ga.md) | Kubernetes 1.14: Local Persistent Volumes GA |
| 276 | 2019-04-15 | [Kubernetes 1.14 中为提升稳定性而引入的 PID 限制](2019/276-process-id-limiting-for-stability-improvements-in-kubernetes-1.14.md) | Process ID Limiting for Stability Improvements in Kubernetes 1.14 |
| 277 | 2019-04-16 | [Kubernetes 中的 Pod 优先级与抢占](2019/277-pod-priority-and-preemption-in-kubernetes.md) | Pod Priority and Preemption in Kubernetes |
| 278 | 2019-04-17 | [Kubernetes 中云厂商的未来](2019/278-the-future-of-cloud-providers-in-kubernetes.md) | The Future of Cloud Providers in Kubernetes |
| 279 | 2019-04-19 | [推出 kube-iptables-tailer：让 Kubernetes 集群的网络更可见](2019/279-introducing-kube-iptables-tailer.md) | Introducing kube-iptables-tailer: Better Networking Visibility in Kubernetes Clusters |
| 280 | 2019-04-24 | [使用 Kubernetes Device Plugin 与 RuntimeClass 在 Ingress Controller 中实现硬件加速的 SSL/TLS 终止](2019/280-hardware-accelerated-ssl-tls-termination-in-ingress-controllers-using-kubernetes-device-plugins-and-runtimeclass.md) | Hardware Accelerated SSL/TLS Termination in Ingress Controllers using Kubernetes Device Plugins and RuntimeClass |
| 281 | 2019-04-26 | [你可以如何帮助本地化 Kubernetes 文档](2019/281-how-you-can-help-localize-kubernetes-docs.md) | How You Can Help Localize Kubernetes Docs |
| 282 | 2019-05-02 | [一起参加 2019 KubeCon 多元化午餐与 Hack 活动](2019/282-kubecon-diversity-lunch-and-hack.md) | Join us for the 2019 KubeCon Diversity Lunch & Hack |
| 283 | 2019-05-13 | [猫咪 T 恤与《土拨鼠之日》：Kubernetes 1.14 发布访谈](2019/283-cat-shirts-and-groundhog-day-the-kubernetes-1.14-release-interview.md) | Cat shirts and Groundhog Day: the Kubernetes 1.14 release interview |
| 284 | 2019-05-14 | [扩展我们的贡献者工作坊](2019/284-expanding-our-contributor-workshops.md) | Expanding our Contributor Workshops |
| 285 | 2019-05-17 | [Kubernetes、云原生与软件的未来](2019/285-kubernetes-cloud-native-and-the-future-of-software.md) | Kubernetes, Cloud Native, and the Future of Software |
| 286 | 2019-05-23 | [Kyma —— 在 Kubernetes 上轻松扩展与构建](2019/286-kyma-extend-and-build-on-kubernetes-with-ease.md) | Kyma - extend and build on Kubernetes with ease |
| 287 | 2019-06-12 | [来参加上海贡献者峰会吧](2019/287-join-us-at-the-contributor-summit-in-shanghai.md) | Join us at the Contributor Summit in Shanghai |
| 288 | 2019-06-19 | [Kubernetes 1.15：可扩展性与持续改进](2019/288-kubernetes-1-15-release-announcement.md) | Kubernetes 1.15: Extensibility and Continuous Improvement |
| 289 | 2019-06-20 | [CRD 的未来：Structural Schema](2019/289-crd-structural-schema.md) | Future of CRDs: Structural Schemas |
| 290 | 2019-06-21 | [Kubernetes 卷克隆 Alpha 版介绍](2019/290-introducing-volume-cloning-alpha-for-kubernetes.md) | Introducing Volume Cloning Alpha for Kubernetes |
| 291 | 2019-06-24 | [kubeadm v1.15 中的自动化高可用：自带电池，也可替换](2019/291-automated-high-availability-in-kubeadm-v1.15-batteries-included-but-swappable.md) | Automated High Availability in kubeadm v1.15: Batteries Included But Swappable |
| 292 | 2019-06-25 | [Kubernetes 2019 巴塞罗那贡献者峰会回顾](2019/292-recap-of-kubernetes-contributor-summit-barcelona-2019.md) | Recap of Kubernetes Contributor Summit Barcelona 2019 |
| 293 | 2019-07-18 | [1.16 中移除的废弃 API：你需要知道的事](2019/293-api-deprecations-in-1-16.md) | Deprecated APIs Removed In 1.16: Here’s What You Need To Know |
| 294 | 2019-07-23 | [用 Python 上手 Kubernetes](2019/294-get-started-with-kubernetes-using-python.md) | Get started with Kubernetes (using Python) |
| 295 | 2019-08-06 | [OPA Gatekeeper：Kubernetes 的策略与治理](2019/295-opa-gatekeeper-policy-and-governance-for-kubernetes.md) | OPA Gatekeeper: Policy and Governance for Kubernetes |
| 296 | 2019-08-30 | [etcd 3.4 发布](2019/296-announcing-etcd-3-4.md) | Announcing etcd 3.4 |
| 297 | 2019-09-18 | [Kubernetes 1.16：自定义资源、重构的指标与卷扩展](2019/297-kubernetes-1-16-release-announcement.md) | Kubernetes 1.16: Custom Resources, Overhauled Metrics, and Volume Extensions |
| 298 | 2019-09-24 | [Contributor Summit 圣迭戈站报名开启！](2019/298-san-diego-contributor-summit.md) | Contributor Summit San Diego Registration Open! |
| 299 | 2019-10-03 | [2019 指导委员会选举结果公布](2019/299-2019-steering-committee-election-results.md) | 2019 Steering Committee Election Results |
| 300 | 2019-10-10 | [Contributor Summit 圣迭戈日程公布！](2019/300-contributor-summit-san-diego-schedule.md) | Contributor Summit San Diego Schedule Announced! |
| 301 | 2019-10-29 | [Kubernetes 文档用户调查：SIG Docs 首次调研的发现](2019/301-kubernetes-documentation-end-user-survey.md) | Kubernetes Documentation Survey |
| 302 | 2019-11-05 | [读懂文档这件小事：一位 SIG Docs 新贡献者的十条观察](2019/302-grokkin-the-docs.md) | Grokkin' the Docs |
| 303 | 2019-11-26 | [用 Java 开发 Kubernetes 控制器](2019/303-develop-a-kubernetes-controller-in-java.md) | Develop a Kubernetes controller in Java |
| 304 | 2019-11-26 | [在 Linux 上用 MicroK8s 本地运行 Kubernetes](2019/304-running-kubernetes-locally-on-linux-with-microk8s.md) | Running Kubernetes locally on Linux with Microk8s |
| 305 | 2019-12-02 | [Gardener 项目进展](2019/305-gardener-project-update.md) | Gardener Project Update |
| 306 | 2019-12-06 | [进了 release team，就是一家人：Kubernetes 1.16 发布访谈](2019/306-when-youre-in-the-release-team-youre-family-the-kubernetes-1.16-release-interview.md) | When you're in the release team, you're family: the Kubernetes 1.16 release interview |
| 307 | 2019-12-09 | [Kubernetes 1.17 特性：Kubernetes 卷快照晋升 Beta](2019/307-kubernetes-1-17-feature-cis-volume-snapshot-beta.md) | Kubernetes 1.17 Feature: Kubernetes Volume Snapshot Moves to Beta |
| 308 | 2019-12-09 | [Kubernetes 1.17 特性：Kubernetes in-tree 到 CSI 的卷迁移晋升 Beta](2019/308-kubernetes-1-17-feature-csi-migration-beta.md) | Kubernetes 1.17 Feature: Kubernetes In-Tree to CSI Volume Migration Moves to Beta |
| 309 | 2019-12-09 | [Kubernetes 1.17：稳定性](2019/309-kubernetes-1-17-release-announcement.md) | Kubernetes 1.17: Stability |
| 310 | 2020-01-08 | [CSI driver 的测试](2020/310-testing-of-csi-drivers.md) | Testing of CSI drivers |
| 311 | 2020-01-10 | [缅怀 Brad Childs](2020/311-remembering-brad-childs.md) | Remembering Brad Childs |
| 312 | 2020-01-14 | [Kubernetes 漏洞赏金计划正式启动](2020/312-kubernetes-bug-bounty-announcement.md) | Announcing the Kubernetes bug bounty program |
| 313 | 2020-01-15 | [MIPS 上的 Kubernetes](2020/313-kubernetes-on-mips.md) | Kubernetes on MIPS |
| 314 | 2020-01-21 | [CSI 临时内联卷](2020/314-csi-ephemeral-inline-volumes.md) | CSI Ephemeral Inline Volumes |
| 315 | 2020-01-21 | [回顾 2019 年的文档工作](2020/315-reviewing-2019-in-docs.md) | Reviewing 2019 in Docs |
| 316 | 2020-01-22 | [KubeInvaders——面向 Kubernetes 的游戏化混沌工程工具](2020/316-kubeinvaders-gamified-chaos-engineering-tool-for-kubernetes.md) | KubeInvaders - Gamified Chaos Engineering Tool for Kubernetes |
| 317 | 2020-02-07 | [用 kubeadm 部署外部 OpenStack Cloud Provider](2020/317-deploying-external-openstack-cloud-provider-with-kubeadm.md) | Deploying External OpenStack Cloud Provider with Kubeadm |
| 318 | 2020-02-18 | [Contributor Summit 阿姆斯特丹站日程公布](2020/318-contributor-summit-amsterdam-schedule-announced.md) | Contributor Summit Amsterdam Schedule Announced |
| 319 | 2020-02-28 | [借助 kubectl 插件，把你的想法带给全世界](2020/319-bring-your-ideas-to-the-world-with-kubectl-plugins.md) | Bring your ideas to the world with kubectl plugins |
| 320 | 2020-03-04 | [Contributor Summit 阿姆斯特丹站延期](2020/320-contributor-summit-delayed.md) | Contributor Summit Amsterdam Postponed |
| 321 | 2020-03-18 | [Kong Ingress Controller 与 Service Mesh：在 Kubernetes 上为 Istio 配置 Ingress](2020/321-kong-ingress-controller-and-istio-service-mesh.md) | Kong Ingress Controller and Service Mesh: Setting up Ingress to Istio on Kubernetes |
| 322 | 2020-03-19 | [加入 SIG Scalability，以最难的方式学 Kubernetes](2020/322-join-sig-scalability.md) | Join SIG Scalability and Learn Kubernetes the Hard Way |
| 323 | 2020-03-25 | [Kubernetes 1.18：打磨与收尾（Fit & Finish）](2020/323-kubernetes-1-18-release-announcement.md) | Kubernetes 1.18: Fit & Finish |
| 324 | 2020-04-22 | [用开源 Gloo 实现两阶段金丝雀发布](2020/324-Two-phased-Canary-Rollout-With-Gloo.md) | Two-phased Canary Rollout with Open Source Gloo |
| 325 | 2020-04-01 | [Kubernetes Topology Manager 进入 Beta——对齐起来！](2020/325-kubernetes-1-18-feature-topology-manager-beta.md) | Kubernetes Topology Manager Moves to Beta - Align Up! |
| 326 | 2020-04-01 | [Kubernetes 1.18 特性：Server-side Apply Beta 2](2020/326-kubernetes-1.18-feature-server-side-apply-beta-2.md) | Kubernetes 1.18 Feature Server-side Apply Beta 2 |
| 327 | 2020-04-02 | [Kubernetes 1.18 中 Ingress API 的改进](2020/327-improvements-to-the-ingress-api-in-kubernetes-1.18.md) | Improvements to the Ingress API in Kubernetes 1.18 |
| 328 | 2020-04-03 | [Kubernetes 的 Windows CSI 支持进入 Alpha](2020/328-kubernetes-1-18-feature-windows-csi-support-alpha.md) | Introducing Windows CSI support alpha for Kubernetes |
| 329 | 2020-04-06 | [API 优先级与公平性（API Priority and Fairness）进入 Alpha](2020/329-kubernetes-1-18-feature-api-priority-and-fairness-alpha.md) | API Priority and Fairness Alpha |
| 330 | 2020-04-21 | [Cluster API v1alpha3：新特性与更好的用户体验](2020/330-cluster-api-v1alpha3-delivers-new-features-and-an-improved-user-experience.md) | Cluster API v1alpha3 Delivers New Features and an Improved User Experience |
| 331 | 2020-04-21 | [Kubernetes 贡献者如何打造更好的沟通流程](2020/331-contributor-communication.md) | How Kubernetes contributors are building a better communication process |
| 332 | 2020-05-05 | [认识 PodTopologySpread](2020/332-Introducing-PodTopologySpread.md) | Introducing PodTopologySpread |
| 333 | 2020-05-28 | [我走进 Kubernetes 历史的这段奇妙旅程](2020/333-my-exciting-journey-into-kubernetes-history.md) | My exciting journey into Kubernetes’ history |
| 334 | 2020-05-06 | [文档如何处理第三方内容与双源内容](2020/334-third-party-dual-sourced-content.md) | How Docs Handle Third Party and Dual Sourced Content |
| 335 | 2020-05-21 | [WSL+Docker：在 Windows 桌面上跑 Kubernetes](2020/335-wsl-docker-kubernetes-on-the-windows-desktop.md) | WSL+Docker: Kubernetes on the Windows Desktop |
| 336 | 2020-05-27 | [K8s-Infrastructure 工作组介绍](2020/336-an-introduction-to-the-k8s-infrastructure-working-group.md) | An Introduction to the K8s-Infrastructure Working Group |
| 337 | 2020-05-29 | [用 Kuberhealthy 定义 K8s KPI](2020/337-k8s-kpis-with-kuberhealthy.md) | K8s KPIs with Kuberhealthy |
| 338 | 2020-06-15 | [用 Docsy 带来更好的文档体验](2020/338-better-docs-ux-with-docsy.md) | A Better Docs UX With Docsy |
| 339 | 2020-06-29 | [用 Terraform 管理 Kubernetes 资源](2020/339-working-with-terraform-and-kubernetes.md) | Working with Terraform and Kubernetes |
| 340 | 2020-06-05 | [在 Kubernetes 1.18 中支持不断演进的 Ingress 规范](2020/340-supporting-the-evolving-ingress-specification-in-kubernetes-1.18.md) | Supporting the Evolving Ingress Specification in Kubernetes 1.18 |
| 341 | 2020-06-30 | [SIG-Windows 聚焦](2020/341-sig-windows-spotlight-2020.md) | SIG-Windows Spotlight |
| 342 | 2020-07-27 | [音乐与数学：Kubernetes 1.17 发布访谈](2020/342-music-and-math-the-kubernetes-1.17-release-interview.md) | Music and math: the Kubernetes 1.17 release interview |
| 343 | 2020-08-03 | [物理、政治与 Pull Request：Kubernetes 1.18 发布团队负责人访谈](2020/343-physics-politics-and-pull-requests-the-kubernetes-1.18-release-interview.md) | Physics, politics and Pull Requests: the Kubernetes 1.18 release interview |
| 344 | 2020-08-14 | [认识层级命名空间（Hierarchical Namespaces）](2020/344-introducing-hierarchical-namespaces.md) | Introducing Hierarchical Namespaces |
| 345 | 2020-08-21 | [从 Beta 继续向前](2020/345-moving-forward-from-beta.md) | Moving Forward From Beta |
| 346 | 2020-08-26 | [Kubernetes 1.19：把「爪子」上的正能量放大](2020/346-kubernetes-release-1.19-accentuate-the-paw-sitive.md) | Kubernetes 1.19: Accentuate the Paw-sitive |
| 347 | 2020-08-31 | [把 Kubernetes 的支持窗口延长到一年](2020/347-kubernetes-1-19-feature-one-year-support.md) | Increasing the Kubernetes Support Window to One Year |
| 348 | 2020-09-01 | [带存储容量跟踪的临时卷：强化版 EmptyDir](2020/348-ephemeral-volumes-with-storage-capacity-tracking.md) | Ephemeral volumes with storage capacity tracking: EmptyDir on steroids |
| 349 | 2020-09-02 | [用 EndpointSlice 扩展 Kubernetes 网络](2020/349-scaling-kubernetes-networking-with-endpointslices.md) | Scaling Kubernetes Networking With EndpointSlices |
| 350 | 2020-09-03 | [警告：有用的警告来了](2020/350-warnings.md) | Warning: Helpful Warnings Ahead |
| 351 | 2020-09-04 | [引入结构化日志](2020/351-kubernetes-1-19-introducing-structured-logs.md) | Introducing Structured Logs |
| 352 | 2020-09-16 | [GSoC 2020：为集群 addon 构建 operator](2020/352-gsoc20-building-operators-for-cluster-addons.md) | GSoC 2020 - Building operators for cluster addons |
| 353 | 2020-10-01 | [参与开发指南的编写](2020/353-contributing-to-the-development-guide.md) | Contributing to the Development Guide |
| 354 | 2020-10-12 | [2020 年指导委员会选举结果公布](2020/354-steering-committee-results-2020.md) | Announcing the 2020 Steering Committee Election Results |
| 355 | 2020-11-02 | [缅怀 Dan Kohn](2020/355-remembering-dan-kohn.md) | Remembering Dan Kohn |
| 356 | 2020-11-18 | [为你的集群做云原生安全加固](2020/356-cloud-native-security-for-your-clusters.md) | Cloud native security for your clusters |
| 357 | 2020-12-02 | [Dockershim 弃用 FAQ](2020/357-dockershim-faq.md) | Dockershim Deprecation FAQ |
| 358 | 2020-12-02 | [别慌：Kubernetes 与 Docker](2020/358-dont-panic-kubernetes-and-docker.md) | Don't Panic: Kubernetes and Docker |
| 359 | 2020-12-04 | [GSoD 2020：改进 Kubernetes API 参考文档体验](2020/359-gsod-2020-improving-api-reference-experience.md) | GSoD 2020: Improving the API Reference Experience |
| 360 | 2020-12-08 | [Kubernetes 1.20：史上最 rad 的版本](2020/360-kubernetes-1-20-release-announcement.md) | Kubernetes 1.20: The Raddest Release |
| 361 | 2020-12-10 | [Kubernetes 1.20：卷快照（Volume Snapshot）转 GA](2020/361-kubernetes-1.20-volume-snapshot-moves-to-ga.md) | Kubernetes 1.20: Kubernetes Volume Snapshot Moves to GA |
| 362 | 2020-12-14 | [Kubernetes 1.20：更精细地控制卷权限变更](2020/362-kubernetes-release-1.20-fsgroupchangepolicy-fsgrouppolicy.md) | Kubernetes 1.20: Granular Control of Volume Permission Changes |
| 363 | 2020-12-16 | [第三方设备指标正式 GA](2020/363-third-party-device-metrics-reaches-ga.md) | Third Party Device Metrics Reaches GA |
| 364 | 2020-12-18 | [Kubernetes 1.20：CSI 驱动中的 Pod 身份模拟与短生命周期卷](2020/364-kubernetes-1.20-pod-impersonation-short-lived-volumes-in-csi.md) | Kubernetes 1.20: Pod Impersonation and Short-lived Volumes in CSI Drivers |
| 365 | 2020-12-21 | [编写自定义 Kubernetes 调度器，编排高可用应用](2020/365-writing-crl-scheduler.md) | A Custom Kubernetes Scheduler to Orchestrate Highly Available Applications |
| 366 | 2021-03-09 | [Kubernetes Dashboard 的演进之路](2021/366-the-evolution-of-kubernetes-dashboard.md) | The Evolution of Kubernetes Dashboard |
| 367 | 2021-04-06 | [PodSecurityPolicy 弃用：过去、现在与未来](2021/367-podsecuritypolicy-deprecation-past-present-and-future.md) | PodSecurityPolicy Deprecation: Past, Present, and Future |
| 368 | 2021-04-08 | [Kubernetes 1.21：把力量交给社区](2021/368-kubernetes-1-21-release-announcement.md) | Kubernetes 1.21: Power to the Community |
| 369 | 2021-04-09 | [Kubernetes 1.21：CronJob 正式 GA](2021/369-kubernetes-release-1.21-cronjob-ga.md) | Kubernetes 1.21: CronJob Reaches GA |
| 370 | 2021-04-12 | [认识挂起（Suspended）的 Job](2021/370-introducing-suspended-jobs.md) | Introducing Suspended Jobs |
| 371 | 2021-04-13 | [kube-state-metrics 迈入 v2.0](2021/371-kube-state-metrics-v-2-0.md) | kube-state-metrics goes v2.0 |
| 372 | 2021-04-14 | [本地存储：容量追踪、分布式供应与通用临时卷进入 Beta](2021/372-local-storage-features-go-beta.md) | Local Storage: Storage Capacity Tracking, Distributed Provisioning and Generic Ephemeral Volumes hit Beta |
| 373 | 2021-04-15 | [Kubernetes 的三种多租户模型](2021/373-three-tenancy-models-for-kubernetes.md) | Three Tenancy Models For Kubernetes |
| 374 | 2021-04-16 | [卷健康监控（Volume Health Monitoring）Alpha 更新](2021/374-volume-health-monitoring-alpha-update.md) | Volume Health Monitoring Alpha Update |
| 375 | 2021-04-19 | [引入 Indexed Jobs](2021/375-introducing-indexed-jobs.md) | Introducing Indexed Jobs |
| 376 | 2021-04-20 | [为人类标注 Kubernetes Service](2021/376-annotating-k8s-for-humans.md) | Annotating Kubernetes Services for Humans |
| 377 | 2021-04-20 | [为容器网络接口（CNI）提供方定义 NetworkPolicy 一致性](2021/377-defining-networkpolicy-conformance-cni-providers.md) | Defining Network Policy Conformance for Container Network Interface (CNI) providers |
| 378 | 2021-04-21 | [优雅节点关机进入 Beta](2021/378-graceful-node-shutdown-beta.md) | Graceful Node Shutdown Goes Beta |
| 379 | 2021-04-22 | [用 Gateway API 演进 Kubernetes 网络](2021/379-evolving-kubernetes-networking-with-the-gateway-api.md) | Evolving Kubernetes networking with the Gateway API |
| 380 | 2021-04-23 | [Kubernetes 1.21：Metrics 稳定性框架正式 GA](2021/380-kubernetes-release-1.21-metrics-stability-ga.md) | Kubernetes 1.21: Metrics Stability hits GA |
| 381 | 2021-05-14 | [用 Finalizer 控制删除](2021/381-using-finalizers-to-control-deletion.md) | Using Finalizers to Control Deletion |
| 382 | 2021-06-21 | [为 Pod 标签写一个控制器](2021/382-writing-a-controller-for-pod-labels.md) | Writing a Controller for Pod Labels |
| 383 | 2021-06-28 | [正式发布 Kubernetes 社区组年度报告](2021/383-announcing-kubernetes-community-group-annual-reports.md) | Announcing Kubernetes Community Group Annual Reports |
| 384 | 2021-07-14 | [Kubernetes 1.22 中的 API 与特性移除：你需要知道的事](2021/384-upcoming-changes-in-kubernetes-1-22.md) | Kubernetes API and Feature Removals In 1.22: Here’s What You Need To Know |
| 385 | 2021-07-15 | [聚焦 SIG Usability](2021/385-sig-usability-spotlight-2021.md) | Spotlight on SIG Usability |
| 386 | 2021-07-20 | [Kubernetes 发布节奏变更：你需要知道的事](2021/386-new-kubernetes-release-cadence.md) | Kubernetes Release Cadence Change: Here’s What You Need To Know |
| 387 | 2021-07-26 | [让 NGINX-Ingress 改用稳定的 Ingress API](2021/387-update-with-ingress-nginx.md) | Updating NGINX-Ingress to use the stable Ingress API |
| 388 | 2021-07-29 | [Roorkee 的机器人、发布与赛车：Kubernetes 1.21 发布负责人访谈](2021/388-roorkee-robots-releases-and-racing-the-kubernetes-1.21-release-interview.md) | Roorkee robots, releases and racing: the Kubernetes 1.21 release interview |
| 389 | 2021-08-04 | [Kubernetes 1.22：攀上新高](2021/389-kubernetes-1-22-release-announcement.md) | Kubernetes 1.22: Reaching New Peaks |
| 390 | 2021-08-06 | [Kubernetes 1.22：Server-side Apply 转为 GA](2021/390-server-side-apply-ga.md) | Kubernetes 1.22: Server Side Apply moves to GA |
| 391 | 2021-08-09 | [Kubernetes 1.22：Windows 上的 CSI 支持（借助 CSI Proxy）正式 GA](2021/391-csi-windows-support-with-csi-proxy-reaches-ga.md) | Kubernetes 1.22: CSI Windows Support (with CSI Proxy) reaches GA |
| 392 | 2021-08-09 | [Kubernetes v1.22 新特性：swap 内存的 alpha 支持](2021/392-run-nodes-with-swap-alpha.md) | New in Kubernetes v1.22: alpha support for using swap memory |
| 393 | 2021-08-11 | [Kubernetes Memory Manager 晋级 beta](2021/393-kubernetes-1-22-feature-memory-manager-moves-to-beta.md) | Kubernetes Memory Manager moves to beta |
| 394 | 2021-08-16 | [v1.22 alpha：Windows HostProcess 容器](2021/394-windows-hostprocess-containers.md) | Alpha in v1.22: Windows HostProcess Containers |
| 395 | 2021-08-25 | [用 v1.22 的新 alpha 特性为所有工作负载启用 seccomp](2021/395-seccomp-default.md) | Enable seccomp for all workloads with a new v1.22 alpha feature |
| 396 | 2021-08-27 | [StatefulSet 的最小就绪秒数（minReadySeconds）](2021/396-minreadyseconds-statefulsets.md) | Minimum Ready Seconds for StatefulSets |
| 397 | 2021-08-30 | [Kubernetes 1.22：Volume Populator 的全新设计](2021/397-volume-populators-redesigned.md) | Kubernetes 1.22: A New Design for Volume Populators |
| 398 | 2021-09-03 | [Kubernetes v1.22 中的 Alpha 特性：API Server Tracing](2021/398-api-server-tracing.md) | Alpha in Kubernetes v1.22: API Server Tracing |
| 399 | 2021-09-13 | [PersistentVolume 的单 Pod 访问模式 ReadWriteOncePod 进入 Alpha](2021/399-read-write-once-pod-access-mode-alpha.md) | Introducing Single Pod Access Mode for PersistentVolumes |
| 400 | 2021-09-27 | [SIG Node 聚焦：Kubernetes 里最贴近机器的那层抽象](2021/400-sig-node-spotlight-2021.md) | Spotlight on SIG Node |
| 401 | 2021-09-29 | [在数据密集型 Kubernetes 环境中处理数据重复问题](2021/401-how-to-handle-data-duplication-in-data-heavy-kubernetes-environments.md) | How to Handle Data Duplication in Data-Heavy Kubernetes Environments |
| 402 | 2021-10-05 | [深入解读 NSA/CISA 的 Kubernetes 加固指南](2021/402-nsa-cisa-kubernetes-hardening-guidance.md) | A Closer Look at NSA/CISA Kubernetes Hardening Guidance |
| 403 | 2021-10-08 | [Cluster API 引入 ClusterClass 与托管拓扑](2021/403-capi-clusterclass-and-managed-topologies.md) | Introducing ClusterClass and Managed Topologies in Cluster API |
| 404 | 2021-10-18 | [用 KPNG 编写专用的 kube-proxy](2021/404-use-kpng-to-write-specialized-kube-proxiers.md) | Use KPNG to Write Specialized kube-proxiers |
| 405 | 2021-11-08 | [公布 2021 年指导委员会选举结果](2021/405-steering-committee-results-2021.md) | Announcing the 2021 Steering Committee Election Results |
| 406 | 2021-11-09 | [非 root 容器与设备](2021/406-non-root-containers-and-devices.md) | Non-root Containers And Devices |
| 407 | 2021-11-12 | [Dockershim 即将移除，你准备好了吗？](2021/407-are-you-ready-for-dockershim-removal.md) | Dockershim removal is coming. Are you ready? |
| 408 | 2021-11-26 | [内存资源的服务质量（QoS）](2021/408-qos-memory-resources.md) | Quality-of-Service for Memory Resources |
| 409 | 2021-12-01 | [贡献、容器与板球：Kubernetes 1.22 发布访谈](2021/409-contribution-containers-and-cricket-the-kubernetes-1.22-release-interview.md) | Contribution, containers and cricket: the Kubernetes 1.22 release interview |
| 410 | 2021-12-07 | [Kubernetes 1.23：下一片边疆](2021/410-kubernetes-1-23-release-announcement.md) | Kubernetes 1.23: The Next Frontier |
| 411 | 2021-12-08 | [Kubernetes 1.23：双栈 IPv4/IPv6 网络正式 GA](2021/411-dual-stack-networking-ga.md) | Kubernetes 1.23: Dual-stack IPv4/IPv6 Networking Reaches GA |
| 412 | 2021-12-09 | [Kubernetes 1.23：Pod Security 准入控制晋级 Beta](2021/412-pod-security-admission-beta.md) | Kubernetes 1.23: Pod Security Graduates to Beta |
| 413 | 2021-12-10 | [Kubernetes 1.23：in-tree 到 CSI 卷迁移状态更新](2021/413-storage-in-tree-to-csi-migration-status-update.md) | Kubernetes 1.23: Kubernetes In-Tree to CSI Volume Migration Status Update |
| 414 | 2021-12-15 | [Kubernetes 1.23：乱序删除时如何避免 PersistentVolume 泄漏](2021/414-kubernetes-1-23-prevent-persistentvolume-leaks-when-deleting-out-of-order.md) | Kubernetes 1.23: Prevent PersistentVolume leaks when deleting out of order |
| 415 | 2021-12-16 | [Kubernetes 1.23：StatefulSet 的 PVC 自动删除（Alpha）](2021/415-kubernetes-1-23-statefulset-pvc-auto-deletion.md) | Kubernetes 1.23: StatefulSet PVC Auto-Deletion (alpha) |
| 416 | 2021-12-17 | [Security Profiles Operator v0.4.0 有哪些新东西](2021/416-security-profiles-operator.md) | What's new in Security Profiles Operator v0.4.0 |
| 417 | 2021-12-21 | [用准入控制器在运行时检测容器漂移](2021/417-admission-controllers-for-container-drift.md) | Using Admission Controllers to Detect Container Drift at Runtime |
| 418 | 2021-12-22 | [Kubernetes-in-Kubernetes 与 WEDOS 的 PXE 可引导服务器集群](2021/418-kubernetes-in-kubernetes-and-pxe-bootable-server-farm.md) | Kubernetes-in-Kubernetes and the WEDOS PXE bootable server farm |
| 419 | 2022-01-07 | [Kubernetes 告别 dockershim：承诺与后续步骤](2022/419-kubernetes-is-moving-on-from-dockershim.md) | Kubernetes is Moving on From Dockershim: Commitments and Next Steps |
| 420 | 2022-01-10 | [走近贡献者——APAC（印度地区）第一辑](2022/420-meet-our-contributors-india-ep-01.md) | Meet Our Contributors - APAC (India region) |
| 421 | 2022-01-19 | [加固准入控制器](2022/421-secure-your-admission-controllers-and-webhooks.md) | Securing Admission Controllers |
| 422 | 2022-02-07 | [聚焦 SIG Multicluster](2022/422-sig-multicluster-spotlight-2022.md) | Spotlight on SIG Multicluster |
| 423 | 2022-02-16 | [SIG Node CI 子项目：两年测试改进之路](2022/423-sig-node-ci-subproject-celebrates.md) | SIG Node CI Subproject Celebrates Two Years of Test Improvements |
| 424 | 2022-02-17 | [更新版：Dockershim 移除常见问题](2022/424-dockershim-faq.md) | Updated: Dockershim Removal FAQ |
| 425 | 2022-03-16 | [走近贡献者：APAC 地区（澳新地区）](2022/425-meet-our-contributors-au-nz-ep-02.md) | Meet Our Contributors - APAC (Aus-NZ region) |
| 426 | 2022-03-31 | [你的集群准备好迎接 v1.24 了吗？](2022/426-ready-for-dockershim-removal.md) | Is Your Cluster Ready for v1.24? |
| 427 | 2022-04-07 | [Kubernetes 1.24 中的移除与弃用项](2022/427-upcoming-changes-in-kubernetes-1-24.md) | Kubernetes Removals and Deprecations In 1.24 |
| 428 | 2022-04-28 | [Ingress-NGINX v1.2.0：把安全基线抬高](2022/428-ingress-nginx-1-2-0.md) | Increasing the security bar in Ingress-NGINX v1.2.0 |
| 429 | 2022-05-03 | [Dockershim：一段历史背景](2022/429-dockershim-historical-context.md) | Dockershim: The Historical Context |
| 430 | 2022-05-03 | [Kubernetes 1.24：观星者（Stargazer）](2022/430-kubernetes-1-24-release-announcement.md) | Kubernetes 1.24: Stargazer |
| 431 | 2022-05-05 | [Kubernetes 1.24：卷扩容正式 GA](2022/431-volume-expansion-ga.md) | Kubernetes 1.24: Volume Expansion Now A Stable Feature |
| 432 | 2022-05-06 | [Kubernetes 1.24：存储容量跟踪正式 GA](2022/432-storage-capacity-ga.md) | Kubernetes 1.24: Storage Capacity Tracking Now Generally Available |
| 433 | 2022-05-13 | [Kubernetes 1.24：gRPC 容器探针进入 beta](2022/433-grpc-probes-now-in-beta.md) | Kubernetes 1.24: gRPC container probes in beta |
| 434 | 2022-05-16 | [Kubernetes 1.24：Volume Populator 晋级 beta](2022/434-volume-populators-beta.md) | Kubernetes 1.24: Volume Populators Graduate to Beta |
| 435 | 2022-05-18 | [Kubernetes 1.24：阻止未授权的卷模式转换](2022/435-prevent-unauthorised-volume-mode-conversion-alpha.md) | Kubernetes 1.24: Prevent unauthorised volume mode conversion |
| 436 | 2022-05-20 | [Kubernetes 1.24：引入非优雅节点关机（Alpha）](2022/436-kubernetes-1-24-non-graceful-node-shutdown-alpha.md) | Kubernetes 1.24: Introducing Non-Graceful Node Shutdown Alpha |
| 437 | 2022-05-23 | [Kubernetes 1.24：避免 Service IP 地址分配冲突](2022/437-service-ip-dynamic-and-static-allocation.md) | Kubernetes 1.24: Avoid Collisions Assigning IP Addresses to Services |
| 438 | 2022-05-25 | [Kubernetes 1.24 中的上下文日志](2022/438-contextual-logging.md) | Contextual Logging in Kubernetes 1.24 |
| 439 | 2022-05-27 | [Kubernetes 1.24：StatefulSet 支持设定最大不可用副本数](2022/439-maxunavailable-for-statefulset.md) | Kubernetes 1.24: Maximum Unavailable Replicas for StatefulSet |
| 440 | 2022-06-01 | [2021 年度报告摘要](2022/440-annual-report-summary-2021.md) | Annual Report Summary 2021 |
| 441 | 2022-07-13 | [Kubernetes Gateway API 晋升 Beta](2022/441-gateway-api-graduates-to-beta.md) | Kubernetes Gateway API Graduates to Beta |
| 442 | 2022-08-02 | [聚焦 SIG Docs：文档小组在做什么、新人怎么加入](2022/442-sig-docs-spotlight-2022.md) | Spotlight on SIG Docs |
| 443 | 2022-08-04 | [Kubernetes 1.25 的移除项与重大变更](2022/443-upcoming-changes-in-kubernetes-1-25.md) | Kubernetes Removals and Major Changes In 1.25 |
| 444 | 2022-08-11 | [一次一个 KEP，持续改进 Kubernetes](2022/444-enhancing-kubernetes-one-kep-at-a-time.md) | Enhancing Kubernetes one KEP at a Time |
| 445 | 2022-08-15 | [认识我们的贡献者——APAC（中国区）第三期](2022/445-meet-our-contributors-china-ep-03.md) | Meet Our Contributors - APAC (China region) |
| 446 | 2022-08-22 | [聚焦 SIG Storage：持久化存储、CSI 与正在进行的迁移](2022/446-sig-storage-spotlight.md) | Spotlight on SIG Storage |
| 447 | 2022-08-23 | [Kubernetes v1.25：组合者（Combiner）](2022/447-kubernetes-v1-25-release.md) | Kubernetes v1.25: Combiner |
| 448 | 2022-08-23 | [PodSecurityPolicy：历史背景](2022/448-podsecuritypolicy-the-historical-context.md) | PodSecurityPolicy: The Historical Context |
| 449 | 2022-08-25 | [Kubernetes v1.25：Pod Security Admission 控制器转为 Stable](2022/449-pod-security-admission-stable.md) | Kubernetes v1.25: Pod Security Admission Controller in Stable |
| 450 | 2022-08-29 | [Kubernetes 1.25：CSI 内联卷转为 GA](2022/450-csi-inline-volumes-ga.md) | Kubernetes 1.25: CSI Inline Volumes have graduated to GA |
| 451 | 2022-08-31 | [Kubernetes 1.25：cgroup v2 正式 GA](2022/451-cgroupv2-ga-1-25.md) | Kubernetes 1.25: cgroup v2 graduates to GA |
| 452 | 2022-09-02 | [初识 COSI：用 Kubernetes API 管理对象存储](2022/452-cosi-kubernetes-object-storage-management.md) | Introducing COSI: Object Storage Management using Kubernetes APIs |
| 453 | 2022-09-07 | [Kubernetes 的 iptables 链不是 API](2022/453-iptables-chains-not-api.md) | Kubernetes's IPTables Chains Are Not API |
| 454 | 2022-09-09 | [Kubernetes 1.25：KMS V2 的改进](2022/454-kms-v2-improvements.md) | Kubernetes 1.25: KMS V2 Improvements |
| 455 | 2022-09-12 | [宣布自动刷新的 Kubernetes 官方 CVE Feed](2022/455-k8s-cve-feed-alpha.md) | Announcing the Auto-refreshing Official Kubernetes CVE Feed |
| 456 | 2022-09-14 | [Kubernetes 1.25：Pod 的 PodHasNetwork 状况](2022/456-pod-has-network-condition.md) | Kubernetes 1.25: PodHasNetwork Condition for Pods |
| 457 | 2022-09-15 | [Kubernetes 1.25：滚动发布的两项应用特性转为 Stable](2022/457-app-rollout-features-reach-stable.md) | Kubernetes 1.25: Two Features for Apps Rollouts Graduate to Stable |
| 458 | 2022-09-19 | [Kubernetes 1.25：本地存储容量隔离转为 GA](2022/458-local-storage-capacity-isolation-ga.md) | Kubernetes 1.25: Local Storage Capacity Isolation Reaches GA |
| 459 | 2022-09-21 | [Kubernetes 1.25：在节点侧扩容 CSI 卷时使用 Secret（Alpha）](2022/459-kubernetes-1-25-use-secrets-while-expanding-csi-volumes-on-node-alpha.md) | Kubernetes 1.25: Use Secrets for Node-Driven Expansion of CSI Volumes |
| 460 | 2022-09-23 | [Kubernetes 1.25：CustomResourceDefinition 校验规则升级为 Beta](2022/460-crd-validation-rules-beta.md) | Kubernetes 1.25: CustomResourceDefinition Validation Rules Graduate to Beta |
| 461 | 2022-09-26 | [Kubernetes 1.25：In-Tree 到 CSI 卷迁移状态更新](2022/461-storage-in-tree-to-csi-migration-status-update-1.25.md) | Kubernetes 1.25: Kubernetes In-Tree to CSI Volume Migration Status Update |
| 462 | 2022-09-29 | [用 CEL 转换规则强制 CRD 不可变性](2022/462-enforce-immutability-using-cel.md) | Enforce CRD Immutability with CEL Transition Rules |
| 463 | 2022-10-03 | [Kubernetes 1.25：以 Alpha 支持运行使用用户命名空间的 Pod](2022/463-userns-alpha.md) | Kubernetes 1.25: alpha support for running Pods with user namespaces |
| 464 | 2022-10-04 | [初识 Kueue](2022/464-introducing-kueue.md) | Introducing Kueue |
| 465 | 2022-10-05 | [现状盘点：Kubernetes 2019 年第三方安全审计](2022/465-current-state-2019-third-party-audit.md) | Current State: 2019 Third Party Security Audit of Kubernetes |
| 466 | 2022-10-20 | [Server-Side Apply 很好用，你应该用起来](2022/466-advanced-server-side-apply.md) | Server Side Apply Is Great And You Should Be Using It |
| 467 | 2022-11-04 | [与 Server-Side Apply 共存共生：Kluctl 的字段级冲突解决](2022/467-live-and-let-live-with-kluctl-and-ssa.md) | Live and let live with Kluctl and Server Side Apply |
| 468 | 2022-11-18 | [Kubernetes 1.26 的移除、弃用与重大变更](2022/468-upcoming-changes-in-kubernetes-1-26.md) | Kubernetes Removals, Deprecations, and Major Changes in 1.26 |
| 469 | 2022-11-28 | [registry.k8s.io：更快、更省，且已正式可用（GA）](2022/469-registry-k8s-io-faster-cheaper-ga.md) | registry.k8s.io: faster, cheaper and Generally Available (GA) |
| 470 | 2022-12-01 | [用 OpenTelemetry 增强 Kubernetes 容器运行时的可观测性](2022/470-runtime-observability-opentelemetry.md) | Boosting Kubernetes container runtime observability with OpenTelemetry |
| 471 | 2022-12-02 | [用 seccomp notifier 发现可疑的系统调用](2022/471-seccomp-notifier.md) | Finding suspicious syscalls with the seccomp notifier |
| 472 | 2022-12-05 | [Kubernetes 中的取证式容器检查点](2022/472-forensic-container-checkpointing-alpha.md) | Forensic container checkpointing in Kubernetes |
| 473 | 2022-12-09 | [Kubernetes v1.26：电光火石（Electrifying）](2022/473-kubernetes-v1-26-release.md) | Kubernetes v1.26: Electrifying |
| 474 | 2022-12-12 | [Kubernetes 1.26：我们开始为二进制发布产物签名了！](2022/474-kubernetes-release-artifact-signing.md) | Kubernetes 1.26: We're now signing our binary release artifacts! |
| 475 | 2022-12-13 | [Kubernetes 1.26：Windows HostProcess 容器正式 GA](2022/475-windows-host-process-containers-ga.md) | Kubernetes 1.26: Windows HostProcess Containers Are Generally Available |
| 476 | 2022-12-15 | [Kubernetes 1.26：动态资源分配（DRA）的 Alpha API](2022/476-dynamic-resource-allocation.md) | Kubernetes 1.26: Alpha API For Dynamic Resource Allocation |
| 477 | 2022-12-16 | [Kubernetes 1.26：非优雅节点关机进入 Beta](2022/477-kubernetes-1-26-non-graceful-node-shutdown-beta.md) | Kubernetes 1.26: Non-Graceful Node Shutdown Moves to Beta |
| 478 | 2022-12-19 | [Kubernetes 1.26：Device Manager 正式 GA](2022/478-devicemanager-ga.md) | Kubernetes 1.26: Device Manager graduates to GA |
| 479 | 2022-12-20 | [Kubernetes 1.26：引入验证型准入策略](2022/479-validating-admission-policies-alpha.md) | Kubernetes 1.26: Introducing Validating Admission Policies |
| 480 | 2022-12-22 | [Kubernetes v1.26：Kubelet 凭据提供者正式 GA](2022/480-kubelet-credential-providers.md) | Kubernetes v1.26: GA Support for Kubelet Credential Providers |
| 481 | 2022-12-23 | [Kubernetes 1.26：在挂载阶段把 Pod 的 fsGroup 传递给 CSI 驱动](2022/481-kubernetes-12-06-fsgroup-on-mount.md) | Kubernetes 1.26: Support for Passing Pod fsGroup to CSI Drivers At Mount Time |
| 482 | 2022-12-26 | [Kubernetes 1.26：Pod 调度就绪](2022/482-pod-scheduling-readiness-alpha.md) | Kubernetes 1.26: Pod Scheduling Readiness |
| 483 | 2022-12-27 | [Kubernetes v1.26：CPU Manager 正式可用（GA）](2022/483-cpumanager-ga.md) | Kubernetes v1.26: CPUManager goes GA |
| 484 | 2022-12-29 | [Kubernetes 1.26：Job 跟踪机制正式可用，支撑大规模并行批处理负载](2022/484-scalable-job-tracking-ga.md) | Kubernetes 1.26: Job Tracking, to Support Massively Parallel Batch Workloads, Is Generally Available |
| 485 | 2022-12-30 | [Kubernetes v1.26：流量工程的三项进展](2022/485-advancements-in-kubernetes-traffic-engineering.md) | Kubernetes v1.26: Advancements in Kubernetes Traffic Engineering |
| 486 | 2023-01-02 | [Kubernetes v1.26：跨命名空间存储数据源进入 Alpha](2023/486-cross-namespace-data-sources-alpha.md) | Kubernetes v1.26: Alpha support for cross-namespace storage data sources |
| 487 | 2023-01-05 | [Kubernetes v1.26：追溯生效的默认 StorageClass](2023/487-retroactive-default-storage-class.md) | Kubernetes v1.26: Retroactive Default StorageClass |
| 488 | 2023-01-06 | [Kubernetes 1.26：PodDisruptionBudget 保护下的不健康 Pod 驱逐策略](2023/488-unhealthy-pod-eviction-policy-for-pdbs.md) | Kubernetes 1.26: Eviction policy for unhealthy pods guarded by PodDisruptionBudgets |
| 489 | 2023-01-12 | [用 PriorityClass 保护你的关键业务 Pod 不被驱逐](2023/489-protect-mission-critical-pods-priorityclass.md) | Protect Your Mission-Critical Pods From Eviction With PriorityClass |
| 490 | 2023-01-20 | [假设所有微服务都有漏洞——然后监控它们的行为](2023/490-security-behavior-analysis.md) | Consider All Microservices Vulnerable — And Monitor Their Behavior |
| 491 | 2023-02-03 | [SIG Instrumentation 聚焦访谈：为 Kubernetes 打造可观测性的横向 SIG](2023/491-sig-instrumentation-spotlight-2023.md) | Spotlight on SIG Instrumentation |
| 492 | 2023-02-06 | [k8s.gcr.io 镜像仓库将于 2023 年 4 月 3 日起冻结](2023/492-k8s-gcr-io-freeze-announcement.md) | k8s.gcr.io Image Registry Will Be Frozen From the 3rd of April 2023 |
| 493 | 2023-02-14 | [免费的 Katacoda Kubernetes 教程将停止服务](2023/493-kubernetes-katacoda-tutorials-stop-from-2023-03-31.md) | Free Katacoda Kubernetes Tutorials Are Shutting Down |
| 494 | 2023-03-01 | [认识 KWOK：Kubernetes WithOut Kubelet](2023/494-introducing-kwok.md) | Introducing KWOK: Kubernetes WithOut Kubelet |
| 495 | 2023-03-10 | [容器取证分析：从 checkpoint 归档里挖出进程状态与内存](2023/495-forensic-container-analysis.md) | Forensic container analysis |
| 496 | 2023-03-10 | [k8s.gcr.io 重定向到 registry.k8s.io：你需要知道的一切](2023/496-image-registry-redirect.md) | k8s.gcr.io Redirect to registry.k8s.io - What You Need to Know |
| 497 | 2023-03-17 | [Kubernetes v1.27 中的移除项与重大变更](2023/497-upcoming-changes-in-kubernetes-v1-27.md) | Kubernetes Removals and Major Changes In v1.27 |
| 498 | 2023-03-30 | [Kubernetes Validating Admission Policy 实战：把 Kubescape 的合规控制搬到 CEL](2023/498-kubescape-validating-admission-policy-library.md) | Kubernetes Validating Admission Policies: A Practical Example |
| 499 | 2023-04-06 | [用更新的 Go 版本保持 Kubernetes 安全](2023/499-keeping-kubernetes-secure-with-updated-go-versions.md) | Keeping Kubernetes Secure with Updated Go Versions |
| 500 | 2023-04-11 | [Kubernetes v1.27：Chill Vibes](2023/500-kubernetes-v1-27-release.md) | Kubernetes v1.27: Chill Vibes |
| 501 | 2023-04-17 | [Kubernetes 1.27：更细粒度的 Pod 拓扑分布策略进入 Beta](2023/501-fine-grained-pod-topology-spread-features-beta.md) | Kubernetes 1.27: More fine-grained pod topology spread policies reached beta |
| 502 | 2023-04-18 | [Kubernetes 1.27：高效的 SELinux 卷重打标签（Beta）](2023/502-kubernetes-1-27-efficient-selinux-relabeling-beta.md) | Kubernetes 1.27: Efficient SELinux volume relabeling (Beta) |
| 503 | 2023-04-20 | [Kubernetes 1.27：PersistentVolume 单 Pod 访问模式进入 Beta](2023/503-read-write-once-pod-access-mode-beta.md) | Kubernetes 1.27: Single Pod Access Mode for PersistentVolumes Graduates to Beta |
| 504 | 2023-04-21 | [Kubernetes 1.27：使用 Kubelet API 查询节点日志](2023/504-node-log-query-alpha.md) | Kubernetes 1.27: Query Node Logs Using The Kubelet API |
| 505 | 2023-04-24 | [Kubernetes 1.27：服务端字段校验与 OpenAPI v3 正式 GA](2023/505-openapi-v3-field-validation-ga.md) | Kubernetes 1.27: Server Side Field Validation and OpenAPI V3 move to GA |
| 506 | 2023-04-25 | [自动刷新的官方 CVE Feed 迎来更新](2023/506-k8s-cve-feed-beta.md) | Updates to the Auto-refreshing Official CVE Feed |
| 507 | 2023-04-28 | [Kubernetes 1.27：StatefulSet 起始序号让迁移更简单](2023/507-statefulset-start-ordinal.md) | Kubernetes 1.27: StatefulSet Start Ordinal Simplifies Migration |
| 508 | 2023-05-02 | [Kubernetes 1.27：HorizontalPodAutoscaler 的 ContainerResource 类型指标晋升 Beta](2023/508-hpa-container-resource-metric.md) | Kubernetes 1.27: HorizontalPodAutoscaler ContainerResource type metric moves to beta |
| 509 | 2023-05-04 | [Kubernetes 1.27：StatefulSet 的 PVC 自动删除（Beta）](2023/509-kubernetes-1-27-statefulset-pvc-auto-deletion-beta.md) | Kubernetes 1.27: StatefulSet PVC Auto-Deletion (beta) |
| 510 | 2023-05-05 | [Kubernetes 1.27：内存资源的服务质量（QoS）（Alpha）](2023/510-qos-memory-resources.md) | Kubernetes 1.27: Quality-of-Service for Memory Resources (alpha) |
| 511 | 2023-05-08 | [Kubernetes 1.27：卷组快照 API 初探](2023/511-kubernetes-1-27-volume-group-snapshot-alpha.md) | Kubernetes 1.27: Introducing An API For Volume Group Snapshots |
| 512 | 2023-05-09 | [Kubernetes 1.27：更安全、更高性能的 kubectl apply 裁剪](2023/512-introducing-kubectl-applyset-pruning.md) | Kubernetes 1.27: Safer, More Performant Pruning in kubectl apply |
| 513 | 2023-05-11 | [Kubernetes 1.27：为 NodePort Service 分配端口时避免冲突](2023/513-nodeport-dynamic-and-static-allocation.md) | Kubernetes 1.27: Avoid Collisions Assigning Ports to NodePort Services |
| 514 | 2023-05-12 | [Kubernetes 1.27：Pod 资源的原地调整（Alpha）](2023/514-in-place-pod-resize-alpha.md) | Kubernetes 1.27: In-place Resource Resize for Kubernetes Pods (alpha) |
| 515 | 2023-05-15 | [Kubernetes 1.27：加速 Pod 启动的若干更新](2023/515-speed-up-pod-startup.md) | Kubernetes 1.27: updates on speeding up Pod startup |
| 516 | 2023-05-16 | [Kubernetes 1.27：KMS v2 进入 Beta](2023/516-kms-v2-moves-to-beta.md) | Kubernetes 1.27: KMS V2 Moves to Beta |
| 517 | 2023-05-18 | [在边缘设备上玩转 seccomp profile](2023/517-seccomp-profiles-edge.md) | Having fun with seccomp profiles on the edge |
| 518 | 2023-05-24 | [用 OCI artifact 分发 seccomp、SELinux 与 AppArmor 安全配置](2023/518-oci-security-profiles.md) | Using OCI artifacts to distribute security profiles for seccomp, SELinux and AppArmor |
| 519 | 2023-06-09 | [dl.k8s.io 将启用内容分发网络](2023/519-dl-adopt-cdn.md) | dl.k8s.io to adopt a Content Delivery Network |
| 520 | 2023-06-29 | [在 CRI 运行时内部校验容器镜像签名](2023/520-container-image-signature-verification.md) | Verifying Container Image Signatures Within CRI Runtimes |
| 521 | 2023-07-06 | [机密 Kubernetes：用机密虚拟机与 enclave 提升集群安全性](2023/521-confidential-kubernetes.md) | Confidential Kubernetes: Use Confidential Virtual Machines and Enclaves to improve your cluster security |
| 522 | 2023-07-20 | [聚焦 SIG CLI](2023/522-sig-cli-spotlight-2023.md) | Spotlight on SIG CLI |
| 523 | 2023-08-14 | [聚焦 SIG ContribEx](2023/523-sig-contribex-spotlight-2023.md) | Spotlight on SIG ContribEx |
| 524 | 2023-08-15 | [Kubernetes v1.28：Planternetes](2023/524-kubernetes-v1-28-release.md) | Kubernetes v1.28: Planternetes |
| 525 | 2023-08-15 | [pkgs.k8s.io：Kubernetes 社区自有的软件包仓库简介](2023/525-pkgs-k8s-io-introduction.md) | pkgs.k8s.io: Introducing Kubernetes Community-Owned Package Repositories |
| 526 | 2023-08-16 | [Kubernetes 1.28：非优雅节点关机进入 GA](2023/526-kubernetes-1-28-non-graceful-node-shutdown-ga.md) | Kubernetes 1.28: Non-Graceful Node Shutdown Moves to GA |
| 527 | 2023-08-18 | [Kubernetes v1.28：默认 StorageClass 追溯分配能力正式 GA](2023/527-retroactive-default-storage-class-ga.md) | Kubernetes v1.28: Retroactive Default StorageClass move to GA |
| 528 | 2023-08-21 | [Kubernetes 1.28：Job 失败处理的改进](2023/528-kubernetes-1-28-jobapi-update.md) | Kubernetes 1.28: Improved failure handling for Jobs |
| 529 | 2023-08-23 | [Kubernetes 1.28：节点 podresources API 晋级 GA](2023/529-kubelet-podresources-api-ga.md) | Kubernetes 1.28: Node podresources API Graduates to GA |
| 530 | 2023-08-24 | [Kubernetes 1.28：Linux 节点上的 swap 支持进入 Beta](2023/530-swap-linux-beta.md) | Kubernetes 1.28: Beta support for using swap on Linux |
| 531 | 2023-08-25 | [Kubernetes v1.28：引入原生 sidecar 容器](2023/531-native-sidecar-containers.md) | Kubernetes v1.28: Introducing native sidecar containers |
| 532 | 2023-08-28 | [Kubernetes 1.28：让集群升级更安全的新（Alpha）机制](2023/532-kubernetes-1-28-feature-mixed-version-proxy-alpha.md) | Kubernetes 1.28: A New (alpha) Mechanism For Safer Cluster Upgrades |
| 533 | 2023-08-29 | [Gateway API v0.8.0：引入服务网格支持](2023/533-gateway-api-v0-8.md) | Gateway API v0.8.0: Introducing Service Mesh Support |
| 534 | 2023-08-31 | [Kubernetes 旧版软件包仓库将于 2023 年 9 月 13 日冻结](2023/534-legacy-package-repository-deprecation.md) | Kubernetes Legacy Package Repositories Will Be Frozen On September 13, 2023 |
| 535 | 2023-09-12 | [对比本地 Kubernetes 开发工具：Telepresence、Gefyra 与 mirrord](2023/535-local-k8s-development-tools.md) | Comparing Local Kubernetes Development Tools: Telepresence, Gefyra, and mirrord |
| 536 | 2023-09-13 | [User Namespace：现在支持运行有状态 Pod（Alpha）](2023/536-userns-alpha.md) | User Namespaces: Now Supports Running Stateful Pods in Alpha! |
| 537 | 2023-09-25 | [kubeadm：使用 etcd learner 模式安全地加入控制平面节点](2023/537-kubeadm-use-etcd-learner-mode.md) | kubeadm: Use etcd Learner to Join a Control Plane Node Safely |
| 538 | 2023-09-26 | [kubeadm 七岁生日快乐！](2023/538-happy-7th-birthday-kubeadm.md) | Happy 7th Birthday kubeadm! |
| 539 | 2023-10-02 | [2023 年 Kubernetes Steering Committee 选举结果公布](2023/539-steering-committee-results-2023.md) | Announcing the 2023 Steering Committee Election Results |
| 540 | 2023-10-05 | [SIG Architecture 聚焦：Conformance（一致性）](2023/540-sig-architecture-conformance-spotlight-2023.md) | Spotlight on SIG Architecture: Conformance |
| 541 | 2023-10-10 | [CRI-O 正在迁移到 pkgs.k8s.io](2023/541-cri-o-community-package-infrastructure.md) | CRI-O is moving towards pkgs.k8s.io |
| 542 | 2023-10-12 | [用 kubeadm 引导一个气隙（Air Gap）集群](2023/542-bootstrap-an-air-gapped-cluster-with-kubeadm.md) | Bootstrap an Air Gapped Cluster With Kubeadm |
| 543 | 2023-10-20 | [2023 中国 Kubernetes 贡献者峰会小记](2023/543-kcs-shanghai.md) | A Quick Recap of 2023 China Kubernetes Contributor Summit |
| 544 | 2023-10-23 | [Kubernetes 中的 PersistentVolume 最后阶段转换时间](2023/544-persistent-volume-last-phase-transition-time.md) | PersistentVolume Last Phase Transition Time in Kubernetes |
| 545 | 2023-10-24 | [植物、流程与派对：Kubernetes 1.28 发布访谈](2023/545-plants-process-and-parties-the-kubernetes-1.28-release-interview.md) | Plants, process and parties: the Kubernetes 1.28 release interview |
| 546 | 2023-10-25 | [介绍 ingress2gateway：简化向 Gateway API 的升级](2023/546-introducing-ingress2gateway.md) | Introducing ingress2gateway; Simplifying Upgrades to Gateway API |
| 547 | 2023-10-31 | [Gateway API v1.0：正式发布（GA）](2023/547-gateway-api-ga.md) | Gateway API v1.0: GA Release |
| 548 | 2023-11-02 | [聚焦 SIG Architecture：生产就绪（Production Readiness）](2023/548-sig-architecture-production-readiness-spotlight-2023.md) | Spotlight on SIG Architecture: Production Readiness |
| 549 | 2023-11-03 | [Kubernetes Contributor Summit：幕后故事](2023/549-k8s-contributor-summit-behind-the-scenes.md) | Kubernetes Contributor Summit: Behind-the-scenes |
| 550 | 2023-11-07 | [介绍 SIG etcd](2023/550-introducing-sig-etcd.md) | Introducing SIG etcd |
| 551 | 2023-11-16 | [Kubernetes 1.29 中的移除、弃用与重大变更](2023/551-kubernetes-1-29-upcoming-changes.md) | Kubernetes Removals, Deprecations, and Major Changes in Kubernetes 1.29 |
| 552 | 2023-11-16 | [为 Kubernetes 资源限制正名：可预测性与效率之争](2023/552-the-case-for-kubernetes-resource-limits.md) | The Case for Kubernetes Resource Limits: Predictability vs. Efficiency |
| 553 | 2023-11-24 | [聚焦 SIG Testing](2023/553-sig-testing-spotlight-2023.md) | Spotlight on SIG Testing |
| 554 | 2023-11-28 | [Gateway API v1.0 中的新实验特性](2023/554-gateway-api-ga.md) | New Experimental Features in Gateway API v1.0 |
| 555 | 2023-12-13 | [Kubernetes v1.29：Mandala](2023/555-kubernetes-v1-29-release.md) | Kubernetes v1.29: Mandala |
| 556 | 2023-12-14 | [Kubernetes 1.29：云厂商集成现在已是独立组件](2023/556-cloud-provider-integration-changes.md) | Kubernetes 1.29: Cloud Provider Integrations Are Now Separate Components |
| 557 | 2023-12-15 | [Kubernetes 1.29：CSI 存储扩容支持认证，并正式可用](2023/557-csi-node-expand-secret-support-ga.md) | Kubernetes 1.29: CSI Storage Resizing Authenticated and Generally Available in v1.29 |
| 558 | 2023-12-15 | [Kubernetes 1.29：用 VolumeAttributesClass 修改卷属性](2023/558-kubernetes-1-29-volume-attributes-class.md) | Kubernetes 1.29: VolumeAttributesClass for Volume Modification |
| 559 | 2023-12-18 | [Kubernetes 1.29：Service 的负载均衡器 IP 模式（Alpha）](2023/559-kubernetes-1-29-feature-loadbalancer-ip-mode-alpha.md) | Kubernetes 1.29: New (alpha) Feature, Load Balancer IP Mode for Services |
| 560 | 2023-12-18 | [Kubernetes 1.29：PersistentVolume 的单 Pod 访问模式晋升为稳定版](2023/560-read-write-once-pod-access-mode-ga.md) | Kubernetes 1.29: Single Pod Access Mode for PersistentVolumes Graduates to Stable |
| 561 | 2023-12-19 | [Kubernetes 1.29：把 taint manager 从 node lifecycle controller 中解耦](2023/561-kubernetes-1-29-taint-eviction-controller.md) | Kubernetes 1.29: Decoupling taint manager from node lifecycle controller |
| 562 | 2023-12-19 | [Kubernetes 1.29：PodReadyToStartContainers 状况进入 Beta](2023/562-pod-ready-to-start-containers-condition-now-in-beta.md) | Kubernetes 1.29: PodReadyToStartContainers Condition Moves to Beta |
| 563 | 2023-12-20 | [Kubernetes 1.29 中的上下文日志：更高效的排障与更丰富的日志](2023/563-contextual-logging-in-kubernetes-1-29.md) | Contextual logging in Kubernetes 1.29: Better troubleshooting and enhanced logging |
| 564 | 2024-01-15 | [走近 SIG Release（Release Team 子项目）](2024/564-sig-release-spotlight-2023.md) | Spotlight on SIG Release (Release Team Subproject) |
| 565 | 2024-01-23 | [Image Filesystem：把容器存储配置到独立文件系统上](2024/565-kubernetes-separate-image-filesystem.md) | Image Filesystem: Configuring Kubernetes to store containers on a separate filesystem |
| 566 | 2024-02-22 | [走进 Kubernetes Book Club](2024/566-k8s-book-club.md) | A look into the Kubernetes Book Club |
| 567 | 2024-03-01 | [聚焦 SIG Cloud Provider：把云厂商集成移出 Kubernetes 主仓库](2024/567-sig-cloud-provider-spotlight-2024.md) | Spotlight on SIG Cloud Provider |
| 568 | 2024-03-07 | [CRI-O：从 OCI 仓库直接应用 seccomp 配置文件](2024/568-cri-o-seccomp-oci-artifacts.md) | CRI-O: Applying seccomp profiles from OCI registries |
| 569 | 2024-03-12 | [提前看 Kubernetes v1.30 有哪些变化](2024/569-kubernetes-1-30-upcoming-changes.md) | A Peek at Kubernetes v1.30 |
| 570 | 2024-04-03 | [介绍 Windows 运维就绪度规范](2024/570-intro-windows-ops-readiness.md) | Introducing the Windows Operational Readiness Specification |
| 571 | 2024-04-05 | [DIY：用 Kubernetes 打造你自己的云（第一部分）](2024/571-diy-create-your-own-cloud-with-kubernetes-part-1.md) | DIY: Create Your Own Cloud with Kubernetes (Part 1) |
| 572 | 2024-04-05 | [DIY：用 Kubernetes 打造你自己的云（第二部分）](2024/572-diy-create-your-own-cloud-with-kubernetes-part-2.md) | DIY: Create Your Own Cloud with Kubernetes (Part 2) |
| 573 | 2024-04-05 | [DIY：用 Kubernetes 打造你自己的云（第三部分）](2024/573-diy-create-your-own-cloud-with-kubernetes-part-3.md) | DIY: Create Your Own Cloud with Kubernetes (Part 3) |
| 574 | 2024-04-11 | [聚焦 SIG Architecture：代码组织](2024/574-sig-architecture-code-spotlight-2024.md) | Spotlight on SIG Architecture: Code Organization |
| 575 | 2024-04-17 | [Kubernetes v1.30：Uwubernetes](2024/575-kubernetes-v1-30-release.md) | Kubernetes v1.30: Uwubernetes |
| 576 | 2024-04-22 | [Kubernetes 1.30：Pod 用户命名空间支持进入 Beta](2024/576-userns-beta.md) | Kubernetes 1.30: Beta Support For Pods With User Namespaces |
| 577 | 2024-04-23 | [Kubernetes 1.30：只读卷挂载终于可以真正做到只读](2024/577-recursive-read-only-mounts.md) | Kubernetes 1.30: Read-only volume mounts can be finally literally read-only |
| 578 | 2024-04-24 | [Kubernetes 1.30：ValidatingAdmissionPolicy 正式可用](2024/578-validating-admission-policy-ga.md) | Kubernetes 1.30: Validating Admission Policy Is Generally Available |
| 579 | 2024-04-25 | [Kubernetes 1.30：结构化认证配置进入 Beta](2024/579-structured-authentication-moves-to-beta.md) | Kubernetes 1.30: Structured Authentication Configuration Moves to Beta |
| 580 | 2024-04-26 | [Kubernetes 1.30：多 Webhook 与模块化鉴权变得容易多了](2024/580-multi-webhook-and-modular-authorization-made-much-easier.md) | Kubernetes 1.30: Multi-Webhook and Modular Authorization Made Much Easier |
| 581 | 2024-04-30 | [Kubernetes 1.30：阻止未授权的卷模式转换正式可用](2024/581-prevent-unauthorized-volume-mode-conversion-ga.md) | Kubernetes 1.30: Preventing unauthorized volume mode conversion moves to GA |
| 582 | 2024-05-01 | [Container Runtime Interface 的流式接口详解](2024/582-cri-streaming-explained.md) | Container Runtime Interface streaming explained |
| 583 | 2024-05-09 | [Gateway API v1.1：服务网格、GRPCRoute，还有更多](2024/583-gateway-api-v1-1.md) | Gateway API v1.1: Service mesh, GRPCRoute, and a whole lot more |
| 584 | 2024-05-20 | [完成 Kubernetes 历史上规模最大的一次迁移](2024/584-completing-cloud-provider-migration.md) | Completing the largest migration in Kubernetes history |
| 585 | 2024-06-06 | [Kubernetes 十年](2024/585-10-years-of-kubernetes.md) | 10 Years of Kubernetes |
| 586 | 2024-06-20 | [聚焦 SIG Node](2024/586-sig-node-spotlight-2024.md) | Spotlight on SIG Node |
| 587 | 2024-07-19 | [Kubernetes v1.31 中的移除与重大变更](2024/587-kubernetes-1-31-upcoming-changes.md) | Kubernetes Removals and Major Changes In v1.31 |
| 588 | 2024-08-07 | [聚焦 SIG API Machinery](2024/588-sig-api-machinery-spotlight-2024.md) | Spotlight on SIG API Machinery |
| 589 | 2024-08-12 | [为 client-go 引入特性门控：更强的灵活性与控制力](2024/589-feature-gates-in-client-go.md) | Introducing Feature Gates to Client-Go: Enhancing Flexibility and Control |
| 590 | 2024-08-13 | [Kubernetes v1.31：Elli](2024/590-kubernetes-v1-31-release.md) | Kubernetes v1.31: Elli |
| 591 | 2024-08-14 | [Kubernetes 1.31：cgroup v1 支持转入维护模式](2024/591-kubernetes-1-31-moving-cgroup-v1-support-maintenance-mode.md) | Kubernetes 1.31: Moving cgroup v1 Support into Maintenance Mode |
| 592 | 2024-08-14 | [Kubernetes v1.31：PersistentVolume 的 Last Phase Transition Time 晋级 GA](2024/592-last-phase-transition-time-ga.md) | Kubernetes v1.31: PersistentVolume Last Phase Transition Time Moves to GA |
| 593 | 2024-08-15 | [Kubernetes v1.31：用「从缓存一致读」加速集群性能](2024/593-consistent-read-from-cache-beta.md) | Kubernetes v1.31: Accelerating Cluster Performance with Consistent Reads from Cache |
| 594 | 2024-08-15 | [Kubernetes 1.31：用于修改卷的 VolumeAttributesClass 进入 Beta](2024/594-kubernetes-1-31-volume-attributes-class.md) | Kubernetes 1.31: VolumeAttributesClass for Volume Modification Beta |
| 595 | 2024-08-16 | [Kubernetes 1.31：基于 OCI 制品的只读卷（alpha）](2024/595-kubernetes-1-31-image-volume-source.md) | Kubernetes 1.31: Read Only Volumes Based On OCI Artifacts (alpha) |
| 596 | 2024-08-16 | [Kubernetes 1.31：乱序删除 PersistentVolume 时不再泄漏后端存储](2024/596-kubernetes-1-31-prevent-persistentvolume-leaks-when-deleting-out-of-order.md) | Kubernetes 1.31: Prevent PersistentVolume Leaks When Deleting out of Order |
| 597 | 2024-08-16 | [Kubernetes 1.31：PodAffinity 的 MatchLabelKeys 进入 Beta](2024/597-matchlabelkeys-podaffinity.md) | Kubernetes 1.31: MatchLabelKeys in PodAffinity graduates to beta |
| 598 | 2024-08-19 | [Kubernetes 1.31：Job 的 Pod 失败策略正式 GA](2024/598-kubernetes-1-31-pod-failure-policy-for-jobs-goes-ga.md) | Kubernetes 1.31: Pod Failure Policy for Jobs Goes GA |
| 599 | 2024-08-20 | [Kubernetes 1.31：流式连接从 SPDY 迁移到 WebSockets](2024/599-websockets-transition.md) | Kubernetes 1.31: Streaming Transitions from SPDY to WebSockets |
| 600 | 2024-08-21 | [Kubernetes 1.31：节点 cgroup 驱动的自动配置（beta）](2024/600-cri-cgroup-driver-lookup-now-beta.md) | Kubernetes 1.31: Autoconfiguration For Node Cgroup Driver (beta) |
| 601 | 2024-08-22 | [Kubernetes v1.31：CPUManager static policy 新选项，把 CPU 分散到多个物理核](2024/601-cpumanager-static-policy-distributed-cpu-across-cores.md) | Kubernetes v1.31: New Kubernetes CPUManager Static Policy: Distribute CPUs Across Cores |
| 602 | 2024-08-22 | [Kubernetes 1.31：细粒度的 SupplementalGroups 控制](2024/602-fine-grained-supplementalgroups-control.md) | Kubernetes 1.31: Fine-grained SupplementalGroups control |
| 603 | 2024-08-22 | [Kubernetes 1.31：kubectl debug 支持自定义 profile，进入 beta](2024/603-kubernetes-1-31-custom-profiling-kubectl-debug.md) | Kubernetes 1.31: Custom Profiling in Kubectl Debug Graduates to Beta |
| 604 | 2024-08-23 | [Kubernetes v1.31：kubeadm v1beta4](2024/604-kubernetes-1-31-kubeadm-v1beta4.md) | Kubernetes v1.31: kubeadm v1beta4 |
| 605 | 2024-09-24 | [聚焦 SIG Scheduling](2024/605-sig-scheduling-spotlight-2024.md) | Spotlight on SIG Scheduling |
| 606 | 2024-09-30 | [聚焦 CNCF 听障与重听工作组（DHHWG）](2024/606-cncf-deaf-and-hard-of-hearing-working-group-spotlight.md) | Spotlight on CNCF Deaf and Hard-of-hearing Working Group (DHHWG) |
| 607 | 2024-10-02 | [2024 年 Kubernetes 指导委员会选举结果公布](2024/607-steering-committee-results-2024.md) | Announcing the 2024 Steering Committee Election Results |
| 608 | 2024-10-28 | [聚焦日本 Kubernetes Upstream Training](2024/608-k8s-upstream-training-japan-spotlight.md) | Spotlight on Kubernetes Upstream Training in Japan |
| 609 | 2024-11-08 | [Kubernetes v1.32 抢先看](2024/609-kubernetes-1-32-upcoming-changes.md) | Kubernetes v1.32 sneak peek |
| 610 | 2024-11-21 | [我们如何在 Cozystack 中为 API 聚合层构建一个动态 Kubernetes API Server](2024/610-dynamic-kubernetes-api-server-for-cozystack.md) | How we built a dynamic Kubernetes API Server for the API Aggregation Layer in Cozystack |
| 611 | 2024-11-21 | [Gateway API v1.2：WebSocket、超时、重试，还有更多](2024/611-gateway-api-v1-2.md) | Gateway API v1.2: WebSockets, Timeouts, Retries, and More |
| 612 | 2024-12-11 | [Kubernetes v1.32：Penelope](2024/612-kubernetes-v1-32-release.md) | Kubernetes v1.32: Penelope |
| 613 | 2024-12-12 | [Kubernetes v1.32：QueueingHint 为优化 Pod 调度带来新的可能](2024/613-scheduler-queueinghint.md) | Kubernetes v1.32: QueueingHint Brings a New Possibility to Optimize Pod Scheduling |
| 614 | 2024-12-13 | [Kubernetes v1.32：Memory Manager 正式 GA](2024/614-memory-manager-goes-ga.md) | Kubernetes v1.32: Memory Manager Goes GA |
| 615 | 2024-12-16 | [Kubernetes v1.32：为 CPU Manager static policy 新增严格 CPU 保留选项](2024/615-cpumanager-strict-cpu-reservation.md) | Kubernetes v1.32 Adds A New CPU Manager Static Policy Option For Strict CPU Reservation |
| 616 | 2024-12-17 | [用 API Streaming 提升 Kubernetes API Server 的效率](2024/616-kube-apiserver-api-streaming.md) | Enhancing Kubernetes API Server Efficiency with API Streaming |
| 617 | 2024-12-18 | [Kubernetes 1.32：卷组快照（Volume Group Snapshot）进入 Beta](2024/617-kubernetes-1-32-volume-group-snapshot-beta.md) | Kubernetes 1.32: Moving Volume Group Snapshots to Beta |
| 618 | 2025-01-21 | [聚焦 SIG Architecture：Enhancements 子项目](2025/618-sig-architecture-enhancements.md) | Spotlight on SIG Architecture: Enhancements |
| 619 | 2025-02-14 | [Cloud Controller Manager 的先有鸡还是先有蛋问题](2025/619-cloud-controller-manager-chicken-egg-problem.md) | The Cloud Controller Manager Chicken and Egg Problem |
| 620 | 2025-02-28 | [kube-proxy 的 nftables 模式](2025/620-nftables-kube-proxy.md) | NFTables mode for kube-proxy |
| 621 | 2025-03-04 | [SIG etcd 聚焦：数据存储为何需要一个独立的 SIG](2025/621-sig-etcd-spotlight.md) | Spotlight on SIG etcd |
| 622 | 2025-03-12 | [SIG Apps 聚焦：谁在为「应用」这一层负责](2025/622-sig-apps-spotlight-2025.md) | Spotlight on SIG Apps |
| 623 | 2025-03-23 | [认识 JobSet：面向分布式训练与 HPC 的统一作业 API](2025/623-introducing-jobset.md) | Introducing JobSet |
| 624 | 2025-03-24 | [Ingress-nginx CVE-2025-1974：你需要知道什么](2025/624-ingress-nginx-cve-2025-1974.md) | Ingress-nginx CVE-2025-1974: What You Need to Know |
| 625 | 2025-03-25 | [Kubernetes 1.32 为 Linux 用户带来的 Swap 新特性](2025/625-swap-linux-improvements.md) | Fresh Swap Features for Linux Users in Kubernetes 1.32 |
| 626 | 2025-03-26 | [Kubernetes v1.33 前瞻：弃用、移除与重点增强](2025/626-kubernetes-v1-33-upcoming-changes.md) | Kubernetes v1.33 sneak peek |
| 627 | 2025-04-07 | [认识 kube-scheduler-simulator](2025/627-introducing-kube-scheduler-simulator.md) | Introducing kube-scheduler-simulator |
| 628 | 2025-04-22 | [Kubernetes 多容器 Pod 概览](2025/628-multi-container-pods-overview.md) | Kubernetes Multicontainer Pods: An Overview |
| 629 | 2025-04-23 | [Kubernetes v1.33：Octarine](2025/629-kubernetes-v1-33-release.md) | Kubernetes v1.33: Octarine |
| 630 | 2025-04-24 | [Kubernetes v1.33：继续从 Endpoints 向 EndpointSlices 迁移](2025/630-endpoints-deprecation.md) | Kubernetes v1.33: Continuing the transition from Endpoints to EndpointSlices |
| 631 | 2025-04-25 | [Kubernetes v1.33：user namespace 默认启用！](2025/631-userns-enabled-by-default.md) | Kubernetes v1.33: User Namespaces enabled by default! |
| 632 | 2025-04-28 | [Kubernetes v1.33：HorizontalPodAutoscaler 的可配置容差](2025/632-kubernetes-v1-33-hpa-configurable-tolerance.md) | Kubernetes v1.33: HorizontalPodAutoscaler Configurable Tolerance |
| 633 | 2025-04-29 | [Kubernetes v1.33：Image Volume 晋级 Beta！](2025/633-kubernetes-v1-33-image-volume-beta.md) | Kubernetes v1.33: Image Volumes graduate to beta! |
| 634 | 2025-04-30 | [Kubernetes v1.33：为动态供应按节点存储容量打分（Alpha）](2025/634-kubernetes-v1-33-storage-capacity-scoring-feature.md) | Kubernetes v1.33: Storage Capacity Scoring of Nodes for Dynamic Provisioning (alpha) |
| 635 | 2025-05-01 | [Kubernetes v1.33：Dynamic Resource Allocation 的新特性](2025/635-kubernetes-v1-33-dra-updates.md) | Kubernetes v1.33: New features in DRA |
| 636 | 2025-05-02 | [Kubernetes v1.33：可变 CSI 节点可分配卷数量](2025/636-kubernetes-1-33-mutable-csi-node-allocatable-count.md) | Kubernetes v1.33: Mutable CSI Node Allocatable Count |
| 637 | 2025-05-05 | [Kubernetes v1.33：乱序删除导致的 PersistentVolume 泄漏问题正式 GA](2025/637-kubernetes-v1-33-prevent-persistentvolume-leaks-when-deleting-out-of-order-graduate-to-ga.md) | Kubernetes v1.33: Prevent PersistentVolume Leaks When Deleting out of Order graduates to GA |
| 638 | 2025-05-06 | [Kubernetes v1.33：细粒度 SupplementalGroups 控制晋级 Beta](2025/638-kubernetes-v1-33-fine-grained-supplementalgroups-control-beta.md) | Kubernetes v1.33: Fine-grained SupplementalGroups Control Graduates to Beta |
| 639 | 2025-05-07 | [Kubernetes v1.33：从 Secret 到 ServiceAccount，镜像拉取鉴权的演进](2025/639-kubernetes-v1-33-wi-for-image-pulls.md) | Kubernetes v1.33: From Secrets to Service Accounts: Kubernetes Image Pulls Evolved |
| 640 | 2025-05-08 | [Kubernetes 1.33：Volume Populator 正式可用（GA）](2025/640-kubernetes-v1-33-volume-populators-ga.md) | Kubernetes 1.33: Volume Populators Graduate to GA |
| 641 | 2025-05-09 | [Kubernetes v1.33：List 响应改为流式编码](2025/641-kubernetes-v1-33-streaming-list-responses.md) | Kubernetes v1.33: Streaming List responses |
| 642 | 2025-05-12 | [Kubernetes v1.33：镜像拉取策略终于变成你一直以为的样子](2025/642-kubernetes-v1-33-ensure-secret-pulled-images-alpha.md) | Kubernetes v1.33: Image Pull Policy the way you always thought it worked! |
| 643 | 2025-05-13 | [Kubernetes v1.33：Job 的按 Index 退避上限正式 GA](2025/643-kubernetes-v1-33-jobs-backoff-limit-per-index-goes-ga.md) | Kubernetes v1.33: Job's Backoff Limit Per Index Goes GA |
| 644 | 2025-05-14 | [Kubernetes v1.33：容器生命周期的若干更新](2025/644-kubernetes-v1-33-updates-to-container-lifecycle.md) | Kubernetes v1.33: Updates to Container Lifecycle |
| 645 | 2025-05-15 | [宣布 etcd v3.6.0 发布](2025/645-announcing-etcd-3.6.md) | Announcing etcd v3.6.0 |
| 646 | 2025-05-15 | [Kubernetes 1.33：Job 的 SuccessPolicy 正式 GA](2025/646-kubernetes-1-33-jobs-success-policy-goes-ga.md) | Kubernetes 1.33: Job's SuccessPolicy Goes GA |
| 647 | 2025-05-16 | [Kubernetes v1.33：就地调整 Pod 资源（In-Place Pod Resize）晋升 Beta](2025/647-kubernetes-v1-33-in-place-pod-resize-beta.md) | Kubernetes v1.33: In-Place Pod Resize Graduated to Beta |
| 648 | 2025-06-02 | [Gateway API v1.3.0：请求镜像、CORS、Gateway 合并与重试预算的新进展](2025/648-gateway-api-v1-3.md) | Gateway API v1.3.0: Advancements in Request Mirroring, CORS, Gateway Merging, and Retry Budgets |
| 649 | 2025-06-03 | [先启动 Sidecar：如何避开那些坑](2025/649-start-sidecar-first.md) | Start Sidecar First: How To Avoid Snags |
| 650 | 2025-06-05 | [认识 Gateway API Inference Extension](2025/650-introducing-gateway-api-inference-extension.md) | Introducing Gateway API Inference Extension |
| 651 | 2025-06-10 | [用自定义聚合增强 Kubernetes 事件管理](2025/651-enhancing-kubernetes-event-management-custom-aggregation.md) | Enhancing Kubernetes Event Management with Custom Aggregation |
| 652 | 2025-06-16 | [Kubernetes Slack 之变](2025/652-changes-to-kubernetes-slack.md) | Changes to Kubernetes Slack |
| 653 | 2025-06-25 | [云原生环境中的镜像兼容性](2025/653-image-compatibility-in-cloud-native-environments.md) | Image Compatibility In Cloud Native Environments |
| 654 | 2025-07-03 | [带设备 Pod 的故障应对指南](2025/654-navigating-failures-in-pods-with-devices.md) | Navigating Failures in Pods With Devices |
| 655 | 2025-07-18 | [Kubernetes 中的后量子密码学](2025/655-pqc-in-k8s.md) | Post-Quantum Cryptography in Kubernetes |
| 656 | 2025-07-28 | [Kubernetes v1.34 抢先看](2025/656-kubernetes-v1-34-sneak-peek.md) | Kubernetes v1.34 Sneak Peek |
| 657 | 2025-08-07 | [认识 Headlamp AI Assistant](2025/657-introducing-headlamp-ai-assistant.md) | Introducing Headlamp AI Assistant |
| 658 | 2025-08-19 | [为 Kubernetes 调优 Linux Swap：深入解析](2025/658-tuning-linux-swap-for-kubernetes-a-deep-dive.md) | Tuning Linux Swap for Kubernetes: A Deep Dive |
| 659 | 2025-08-27 | [Kubernetes v1.34：风与意志（Of Wind & Will）](2025/659-kubernetes-v1-34-release.md) | Kubernetes v1.34: Of Wind & Will (O' WaW) |
| 660 | 2025-08-28 | [Kubernetes v1.34：kubectl 1.34 开始可以试用用户偏好（kuberc）](2025/660-kubernetes-v1-34-kubectl-kuberc-beta.md) | Kubernetes v1.34: User preferences (kuberc) are available for testing in kubectl 1.34 |
| 661 | 2025-08-29 | [Kubernetes v1.34：对容器重启的更细粒度控制](2025/661-kubernetes-v1-34-per-container-restart-policy.md) | Kubernetes v1.34: Finer-Grained Control Over Container Restarts |
| 662 | 2025-09-01 | [Kubernetes v1.34：DRA 正式晋级 GA](2025/662-kubernetes-v1-34-dra-updates.md) | Kubernetes v1.34: DRA has graduated to GA |
| 663 | 2025-09-02 | [Kubernetes v1.34：为 Uncore Cache 对齐新增 CPU Manager 静态策略选项](2025/663-kubernetes-v1-34-prefer-align-by-uncore-cache-cpumanager-static-policy-optimization.md) | Kubernetes v1.34: Introducing CPU Manager Static Policy Option for Uncore Cache Alignment |
| 664 | 2025-09-03 | [Kubernetes v1.34：镜像拉取的 Service Account Token 集成晋升 Beta](2025/664-kubernetes-v1-34-sa-tokens-image-pulls-beta.md) | Kubernetes v1.34: Service Account Token Integration for Image Pulls Graduates to Beta |
| 665 | 2025-09-04 | [Kubernetes v1.34：Kubernetes 的 PSI 指标晋升 Beta](2025/665-kubernetes-v1-34-introducing-psi-metrics-beta.md) | Kubernetes v1.34: PSI Metrics for Kubernetes Graduates to Beta |
| 666 | 2025-09-05 | [Kubernetes v1.34：Job 的 Pod 替换策略正式 GA](2025/666-kubernetes-v1-34-pod-replacement-policy-for-jobs-goes-ga.md) | Kubernetes v1.34: Pod Replacement Policy for Jobs Goes GA |
| 667 | 2025-09-08 | [Kubernetes v1.34：VolumeAttributesClass 让卷修改正式 GA](2025/667-kubernetes-v1-34-volume-attributes-class.md) | Kubernetes v1.34: VolumeAttributesClass for Volume Modification GA |
| 668 | 2025-09-09 | [Kubernetes v1.34：可快照的 API server 缓存](2025/668-kubernetes-v1-34-snapshottable-api-server-cache.md) | Kubernetes v1.34: Snapshottable API server cache |
| 669 | 2025-09-10 | [Kubernetes v1.34：用 Init Container 定义应用环境变量](2025/669-kubernetes-v1-34-env-files.md) | Kubernetes v1.34: Use An Init Container To Define App Environment Variables |
| 670 | 2025-09-11 | [Kubernetes v1.34：可变的 CSI 节点可分配卷数量晋级 Beta](2025/670-kubernetes-v1-34-mutable-csi-node-allocatable-count.md) | Kubernetes v1.34: Mutable CSI Node Allocatable Graduates to Beta |
| 671 | 2025-09-12 | [Kubernetes v1.34：节点 Cgroup Driver 自动配置正式 GA](2025/671-kubernetes-v1-34-cri-cgroup-driver-lookup-now-ga.md) | Kubernetes v1.34: Autoconfiguration for Node Cgroup Driver Goes GA |
| 672 | 2025-09-15 | [Kubernetes v1.34：解耦的污点管理器转为稳定版](2025/672-kubernetes-v1-34-decoupled-taint-manager-is-now-stable.md) | Kubernetes v1.34: Decoupled Taint Manager Is Now Stable |
| 673 | 2025-09-16 | [Kubernetes v1.34：卷组快照迁移到 v1beta2](2025/673-kubernetes-v1-34-volume-group-snapshot-beta-2.md) | Kubernetes v1.34: Moving Volume Group Snapshots to v1beta2 |
| 674 | 2025-09-17 | [Kubernetes v1.34：Pod 可上报 DRA 资源健康状态](2025/674-kubernetes-v1-34-pods-report-dra-resource-health.md) | Kubernetes v1.34: Pods Report DRA Resource Health |
| 675 | 2025-09-18 | [Kubernetes v1.34：DRA 可消费容量](2025/675-kubernetes-v1-34-dra-consumable-capacity.md) | Kubernetes v1.34: DRA Consumable Capacity |
| 676 | 2025-09-19 | [Kubernetes v1.34：从存储卷扩容失败中恢复（GA）](2025/676-kubernetes-v1-34-recover-expansion-failure.md) | Kubernetes v1.34: Recovery From Volume Expansion Failure (GA) |
| 677 | 2025-09-22 | [Kubernetes v1.34：Pod 级资源晋升 Beta](2025/677-kubernetes-v1-34-pod-level-resources.md) | Kubernetes v1.34: Pod Level Resources Graduated to Beta |
| 678 | 2025-09-25 | [Changed Block Tracking API 支持正式公布（alpha）](2025/678-csi-changed-block-tracking.md) | Announcing Changed Block Tracking API support (alpha) |
| 679 | 2025-10-06 | [Headlamp Karpenter 插件发布：扩缩容与可视化](2025/679-introducing-headlamp-plugin-for-karpenter.md) | Introducing Headlamp Plugin for Karpenter - Scaling and Visibility |
| 680 | 2025-10-18 | [聚焦 Policy 工作组](2025/680-wg-policy-spotlight-2025.md) | Spotlight on Policy Working Group |
| 681 | 2025-10-20 | [7 个常见的 Kubernetes 坑（以及我是怎么学会避开的）](2025/681-seven-kubernetes-pitfalls-and-how-to-avoid.md) | 7 Common Kubernetes Pitfalls (and How I Learned to Avoid Them) |
| 682 | 2025-11-06 | [Gateway API 1.4：新特性一览](2025/682-gateway-api-v1-4.md) | Gateway API 1.4: New Features |
| 683 | 2025-11-09 | [2025 年 Kubernetes 指导委员会选举结果公布](2025/683-steering-committee-results-2025.md) | Announcing the 2025 Steering Committee Election Results |
| 684 | 2025-11-11 | [Ingress NGINX 正式退休：你需要知道的一切](2025/684-ingress-nginx-retirement.md) | Ingress NGINX Retirement: What You Need to Know |
| 685 | 2025-11-25 | [Kubernetes 配置良好实践](2025/685-configuration-good-practices.md) | Kubernetes Configuration Good Practices |
| 686 | 2025-11-26 | [Kubernetes v1.35 抢先看](2025/686-kubernetes-v1-35-sneak-peek.md) | Kubernetes v1.35 Sneak Peek |
| 687 | 2025-12-17 | [Kubernetes v1.35：Timbernetes（世界树版本）](2025/687-kubernetes-v1-35-release.md) | Kubernetes v1.35: Timbernetes (The World Tree Release) |
| 688 | 2025-12-18 | [Kubernetes v1.35：Job 的 managed-by 机制正式 GA](2025/688-kubernetes-v1-35-job-managedby-for-jobs-goes-ga.md) | Kubernetes v1.35: Job Managed By Goes GA |
| 689 | 2025-12-19 | [Kubernetes 1.35：原地调整 Pod 资源晋级 Stable](2025/689-kubernetes-v1-35-in-place-pod-resize-ga.md) | Kubernetes 1.35: In-Place Pod Resize Graduates to Stable |
| 690 | 2025-12-21 | [升级到 etcd v3.6 时如何避免「僵尸成员」](2025/690-preventing-etcd-zombies.md) | Avoiding Zombie Cluster Members When Upgrading to etcd v3.6 |
| 691 | 2025-12-22 | [Kubernetes v1.35：kubelet 配置 drop-in 目录正式 GA](2025/691-kubernetes-v1-35-kubelet-config-drop-in-directory-ga.md) | Kubernetes v1.35: Kubelet Configuration Drop-in Directory Graduates to GA |
| 692 | 2025-12-23 | [Kubernetes v1.35：细粒度 supplemental groups 控制正式 GA](2025/692-kubernetes-v1-35-fine-grained-supplementalgroups-control-ga.md) | Kubernetes v1.35: Fine-grained Supplemental Groups Control Graduates to GA |
| 693 | 2025-12-29 | [Kubernetes v1.35：Workload Aware Scheduling 初探](2025/693-kubernetes-v1-35-introducing-workload-aware-scheduling.md) | Kubernetes v1.35: Introducing Workload Aware Scheduling |
| 694 | 2025-12-30 | [Kubernetes v1.35：Cloud Controller Manager 中基于 watch 的路由协调](2025/694-kubernetes-v1-35-watch-based-route-reconciliation-in-ccm.md) | Kubernetes v1.35: Watch Based Route Reconciliation in the Cloud Controller Manager |
| 695 | 2025-12-31 | [Kubernetes 1.35：z-pages 端点支持版本化 API 的结构化输出](2025/695-kubernetes-v1-35-structured-zpages.md) | Kubernetes 1.35: Enhanced Debugging with Versioned z-pages APIs |
| 696 | 2026-01-02 | [Kubernetes v1.35：用原地 Pod 重启换来新的效率水平](2026/696-kubernetes-v1-35-restart-all-containers.md) | Kubernetes v1.35: New level of efficiency with in-place Pod restart |
| 697 | 2026-01-05 | [Kubernetes v1.35：Toleration 运算符扩展出数值比较能力（Alpha）](2026/697-kubernetes-v1-35-numeric-toleration-operators.md) | Kubernetes v1.35: Extended Toleration Operators to Support Numeric Comparisons (Alpha) |
| 698 | 2026-01-07 | [Kubernetes v1.35：向 CSI 驱动传递 Service Account Token 的更优方式](2026/698-kubernetes-v1-35-csi-sa-tokens-secrets-field-beta.md) | Kubernetes v1.35: A Better Way to Pass Service Account Tokens to CSI Drivers |
| 699 | 2026-01-08 | [Kubernetes v1.35：可变 PersistentVolume Node Affinity（alpha）](2026/699-kubernetes-v1-35-mutable-pv-nodeaffinity.md) | Kubernetes v1.35: Mutable PersistentVolume Node Affinity (alpha) |
| 700 | 2026-01-09 | [Kubernetes v1.35：通过 kuberc 新增的 exec 插件 allowList 限制 kubeconfig 能调起的可执行文件](2026/700-kubernetes-v1-35-kuberc-credential-plugin-allowlist.md) | Kubernetes v1.35: Restricting executables invoked by kubeconfigs via exec plugin allowList added to kuberc |
| 701 | 2026-01-19 | [用 clientcmd 统一访问 API server](2026/701-clientcmd-apiserver-access.md) | Uniform API server access using clientcmd |
| 702 | 2026-01-21 | [宣布成立 Checkpoint/Restore 工作组](2026/702-introducing-checkpoint-restore-wg.md) | Announcing the Checkpoint/Restore Working Group |
| 703 | 2026-01-22 | [Headlamp 2025 年度回顾：项目亮点](2026/703-headlamp-in-2025-project-highlights.md) | Headlamp in 2025: Project Highlights |
| 704 | 2026-01-27 | [Cluster API v1.12：引入原地更新与链式升级](2026/704-cluster-api-v1-12-release.md) | Cluster API v1.12: Introducing In-place Updates and Chained Upgrades |
| 705 | 2026-01-28 | [用 kind 动手试验 Gateway API](2026/705-experimenting-gateway-api-with-kind.md) | Experimenting with Gateway API using kind |
| 706 | 2026-01-29 | [Ingress NGINX：Kubernetes 指导委员会与安全响应委员会的声明](2026/706-ingress-nginx-statement.md) | Ingress NGINX: Statement from the Kubernetes Steering and Security Response Committees |
| 707 | 2026-01-30 | [cgroup v1 CPU shares 到 v2 CPU weight：全新的换算公式](2026/707-new-cgroup-v1-to-v2-cpu-conversion-formula.md) | New Conversion from cgroup v1 CPU Shares to v2 CPU Weight |
| 708 | 2026-02-03 | [认识 Node Readiness Controller](2026/708-introducing-node-readiness-controller.md) | Introducing Node Readiness Controller |
| 709 | 2026-02-12 | [聚焦 SIG Architecture：API 治理](2026/709-sig-architecture-api-spotlight.md) | Spotlight on SIG Architecture: API Governance |
| 710 | 2026-02-27 | [迁移之前：Ingress-NGINX 五个出人意料的行为](2026/710-ingress-nginx-before-you-migrate.md) | Before You Migrate: Five Surprising Ingress-NGINX Behaviors You Need to Know |
| 711 | 2026-03-09 | [宣布 AI Gateway 工作组正式成立](2026/711-announcing-ai-gateway-wg.md) | Announcing the AI Gateway Working Group |
| 712 | 2026-03-17 | [一次「看不见」的重写：Kubernetes 镜像提升器的现代化](2026/712-image-promoter-rewrite.md) | The Invisible Rewrite: Modernizing the Kubernetes Image Promoter |
| 713 | 2026-03-18 | [在生产环境中安全地做 Kubernetes 调试](2026/713-securing-production-debugging-in-kubernetes.md) | Securing Production Debugging in Kubernetes |
| 714 | 2026-03-20 | [宣布 Ingress2Gateway 1.0：通往 Gateway API 的路径](2026/714-ingress2gateway-1-0-release.md) | Announcing Ingress2Gateway 1.0: Your Path to Gateway API |
| 715 | 2026-03-20 | [用 Agent Sandbox 在 Kubernetes 上运行 AI Agent](2026/715-running-agents-on-kubernetes-with-agent-sandbox.md) | Running Agents on Kubernetes with Agent Sandbox |
| 716 | 2026-03-30 | [Kubernetes v1.36 抢先看](2026/716-kubernetes-v1-36-sneak-peek.md) | Kubernetes v1.36 Sneak Peek |
| 717 | 2026-04-21 | [Gateway API v1.5：把特性推向 Stable](2026/717-gateway-api-v1-5.md) | Gateway API v1.5: Moving features to Stable |
| 718 | 2026-04-22 | [SELinux 卷标签变更转 GA（以及对 v1.37 的可能影响）](2026/718-breaking-changes-in-selinux-volume-labeling.md) | SELinux Volume Label Changes goes GA (and likely implications in v1.37) |
| 719 | 2026-04-22 | [Kubernetes v1.36：ハル（Haru）](2026/719-kubernetes-v1-36-release.md) | Kubernetes v1.36: ハル (Haru) |
| 720 | 2026-04-23 | [Kubernetes v1.36：User Namespaces 终于 GA](2026/720-kubernetes-v1-36-userns-ga.md) | Kubernetes v1.36: User Namespaces in Kubernetes are finally GA |
| 721 | 2026-04-24 | [Kubernetes v1.36：细粒度 Kubelet API 授权晋级 GA](2026/721-kubernetes-v1-36-fine-grained-kubelet-authorization-ga.md) | Kubernetes v1.36: Fine-Grained Kubelet API Authorization Graduates to GA |
| 722 | 2026-04-27 | [Kubernetes v1.36：挂起的 Job 支持可变 Pod 资源（Beta）](2026/722-kubernetes-v1-36-mutable-pod-resources-for-suspended-jobs.md) | Kubernetes v1.36: Mutable Pod Resources for Suspended Jobs (beta) |
| 723 | 2026-04-28 | [Kubernetes v1.36：控制器的陈旧状态缓解与可观测性](2026/723-kubernetes-v1-36-staleness-mitigation-for-controllers.md) | Kubernetes v1.36: Staleness Mitigation and Observability for Controllers |
| 724 | 2026-04-29 | [Kubernetes v1.36：Memory QoS 的分层内存保护](2026/724-kubernetes-v1-36-memory-qos-tiered-protection.md) | Kubernetes v1.36: Tiered Memory Protection with Memory QoS |
| 725 | 2026-04-30 | [Kubernetes v1.36：Pod 级资源的原地垂直扩缩容晋升 Beta](2026/725-kubernetes-v1-36-inplace-pod-level-resources-beta.md) | Kubernetes v1.36: In-Place Vertical Scaling for Pod-Level Resources Graduates to Beta |
| 726 | 2026-05-01 | [Kubernetes v1.36：Pod 级资源管理器（Alpha）](2026/726-kubernetes-v1-36-feature-pod-level-resource-managers-alpha.md) | Kubernetes v1.36: Pod-Level Resource Managers (Alpha) |
| 727 | 2026-05-04 | [Kubernetes v1.36：删不掉的准入策略](2026/727-kubernetes-v1-36-manifest-based-admission-control.md) | Kubernetes v1.36: Admission Policies That Can't Be Deleted |
| 728 | 2026-05-05 | [Kubernetes v1.36：声明式校验（Declarative Validation）正式 GA](2026/728-kubernetes-v1-36-declarative-validation-ga.md) | Kubernetes v1.36: Declarative Validation Graduates to GA |
| 729 | 2026-05-06 | [Kubernetes v1.36：服务端分片的 List 与 Watch](2026/729-kubernetes-v1-36-server-side-sharded-list-and-watch.md) | Kubernetes v1.36: Server-Side Sharded List and Watch |
| 730 | 2026-05-07 | [Kubernetes v1.36：更多驱动、更多新特性，DRA 的下一阶段](2026/730-kubernetes-v1-36-dra-136-updates.md) | Kubernetes v1.36: More Drivers, New Features, and the Next Era of DRA |
| 731 | 2026-05-08 | [Kubernetes v1.36：卷组快照晋升 GA](2026/731-kubernetes-v1-36-volume-group-snapshot-ga.md) | Kubernetes v1.36: Moving Volume Group Snapshots to GA |
| 732 | 2026-05-12 | [Kubernetes v1.36：PSI 指标晋升 GA](2026/732-kubernetes-v1-36-psi-metrics-ga.md) | Kubernetes v1.36: PSI Metrics for Kubernetes Graduates to GA |
| 733 | 2026-05-13 | [Kubernetes v1.36：工作负载感知调度的进展](2026/733-kubernetes-v1-36-advancing-workload-aware-scheduling.md) | Kubernetes v1.36: Advancing Workload-Aware Scheduling |
| 734 | 2026-05-14 | [Kubernetes v1.36：Service ExternalIPs 的废弃与移除](2026/734-kubernetes-v1-36-deprecation-and-removal-of-service-externalips.md) | Kubernetes v1.36: Deprecation and removal of Service ExternalIPs |
| 735 | 2026-05-15 | [Kubernetes v1.36：Cloud Controller Manager 新增路由同步指标](2026/735-ccm-new-metric-route-sync-total.md) | Kubernetes v1.36: New Metric for Route Sync in the Cloud Controller Manager |
| 736 | 2026-05-15 | [Kubernetes v1.36：混合版本代理（Mixed Version Proxy）晋级 Beta](2026/736-kubernetes-1-36-feature-mixed-version-proxy-beta.md) | Kubernetes v1.36: Mixed Version Proxy Graduates to Beta |
| 737 | 2026-05-20 | [etcd 3.7.0-beta.0 发布](2026/737-etcd-370-beta.md) | Announcing etcd 3.7.0-beta.0 |
| 738 | 2026-05-26 | [厘清历史：修正未修复 Kubernetes CVE 的记录](2026/738-reconciling-unfixed-kubernetes-cves.md) | Reconciling the Past: Correcting Records for Unfixed Kubernetes CVEs |
| 739 | 2026-06-01 | [从 Kubernetes Dashboard 到 Headlamp：理解这次交接](2026/739-dashboard-to-headlamp.md) | From Kubernetes Dashboard to Headlamp: Understanding the Transition |
| 740 | 2026-06-15 | [聚焦 SIG Storage](2026/740-sig-storage-spotlight-2026.md) | Spotlight on SIG Storage |
| 741 | 2026-06-24 | [聚焦 WG Device Management](2026/741-wg-device-management-spotlight-2026.md) | Spotlight on WG Device Management |
| 742 | 2026-06-25 | [介绍 Headlamp 的 Cluster API 插件](2026/742-headlamp-cluster-api-plugin.md) | Introducing the Cluster API plugin for Headlamp |
| 743 | 2026-06-25 | [看见你的 Serverless：Headlamp 的 Knative 插件](2026/743-headlamp-knative-plugin.md) | See your serverless: introducing the Headlamp plugin for Knative |
| 744 | 2026-06-25 | [用 Headlamp 更快地查看 Volcano 工作负载](2026/744-visual-context-volcano-headlamp-plugin.md) | Inspect Volcano workloads faster with Headlamp |
| 745 | 2026-06-26 | [AI 时代的开源维护者工作](2026/745-open-source-maintainership-in-the-age-of-ai.md) | Open source maintainership in the age of AI |
| 746 | 2026-07-08 | [发布 etcd v3.7.0](2026/746-announcing-etcd-3.7.md) | Announcing etcd v3.7.0 |
| 747 | 2026-07-13 | [在 Kubernetes 上运行 AI/ML 工作负载：Kubeflow 的 Headlamp 插件](2026/747-introducing-headlamp-plugin-for-kubeflow.md) | Operating AI/ML Workloads on Kubernetes: A Headlamp Plugin for Kubeflow |
| 748 | 2026-07-13 | [从 Kubernetes Dashboard 迁移到 Headlamp：分步指南](2026/748-kubernetes-dashboard-to-headlamp.md) | Kubernetes Dashboard to Headlamp: A Step-by-Step Guide |
| 749 | 2026-07-14 | [为 Kubernetes 构建自定义指标 exporter](2026/749-custom-metrics-exporter-kubernetes.md) | Building a Custom Metrics Exporter for Kubernetes |
| 750 | 2026-07-29 | [controller-runtime 的 cache 究竟如何工作，以及为什么你的控制器不会压垮 API server](2026/750-controller-runtime-cache-explained.md) | How the controller-runtime Cache Actually Works, and Why Your Controller Does Not Crash the API Server |
| 751 | 2026-07-31 | [Kubernetes v1.37 前瞻](2026/751-kubernetes-v1-37-sneak-peek.md) | Kubernetes v1.37 Sneak Peek |
| 752 | 2026-08-03 | [Gateway API v1.6：TCPRoute 与 UDPRoute 转为 Standard](2026/752-gateway-api-v1-6-release.md) | Gateway API v1.6: TCPRoute and UDPRoute Graduate to Standard |
| 753 | 2026-08-11 | [如何把 Kubernetes YAML 格式化成 KYAML，以及为什么要这么做](2026/753-how-to-pretty-print-kubernetes-yaml-as-kyaml.md) | How to Pretty-Print Your Kubernetes YAML as KYAML and Why You'd Want To |
| 754 | 2026-08-26 | [Kubernetes v1.37：Garhwal](2026/754-kubernetes-v1-37-release.md) | Kubernetes v1.37: Garhwal |
| 755 | 2026-08-27 | [Kubernetes v1.37：Metrics API 晋升 stable](2026/755-kubernetes-v1-37-metrics-api-ga.md) | Kubernetes v1.37: Metrics API graduates to stable |
| 756 | 2026-08-28 | [Kubernetes v1.37：Pod Certificates 与 Cluster Trust Bundles](2026/756-kubernetes-v1-37-pod-certificates-and-cluster-trust-bundles.md) | Kubernetes v1.37: Pod Certificates and Cluster Trust Bundles |
| 757 | 2026-08-31 | [Kubernetes v1.37：Storage Version Migration 默认启用](2026/757-kubernetes-v1-37-storage-version-migration-ga.md) | Kubernetes v1.37: Storage Version Migration Enabled by Default |
| 758 | 2026-09-01 | [Kubernetes v1.37：etcd RangeStream 降低大集合读取的内存占用](2026/758-kubernetes-v1-37-etcd-range-stream.md) | Kubernetes v1.37: etcd RangeStream Cuts Memory Use on Large List Reads |
| 759 | 2026-09-02 | [Kubernetes v1.37：用 HorizontalPodAutoscaler 把工作负载缩到零](2026/759-kubernetes-v1-37-hpa-scale-to-zero-beta.md) | Kubernetes v1.37: Scale Workloads to Zero with HorizontalPodAutoscaler |
| 760 | 2026-09-03 | [Kubernetes v1.37：DRA 更新](2026/760-kubernetes-v1-37-dra-updates.md) | Kubernetes v1.37: DRA Updates |
| 761 | 2026-09-04 | [Kubernetes v1.37：KubeletInUserNamespace（又称 Rootless 模式）晋升 Beta](2026/761-kubernetes-v1-37-rootless-beta.md) | Kubernetes v1.37: KubeletInUserNamespace (aka Rootless mode) Graduates to Beta |
| 762 | 2026-09-08 | [Kubernetes v1.37：工作负载感知调度的进展](2026/762-kubernetes-v1-37-advancing-workload-aware-scheduling.md) | Kubernetes v1.37: Advancing Workload-Aware Scheduling |
| 763 | 2026-09-09 | [Kubernetes v1.37：引入 Node 生命周期条件](2026/763-kubernetes-v1-37-node-lifecycle-conditions.md) | Kubernetes v1.37: Introducing Node Lifecycle Conditions |
| 764 | 2026-09-10 | [Kubernetes v1.37：原地 Pod 扩缩容的调度器抢占（Alpha）](2026/764-kubernetes-v1-37-scheduler-preemption-for-in-place-pod-resize-alpha.md) | Kubernetes v1.37: Scheduler Preemption for In-Place Pod Resize (Alpha) |
| 765 | 2026-09-11 | [Kubernetes v1.37：Native Histogram 晋升 Beta](2026/765-kubernetes-v1-37-native-histograms-beta.md) | Kubernetes v1.37: Native Histograms Graduates to Beta |
| 766 | 2026-09-14 | [Kubernetes Changed Block Tracking API：Beta 阶段有哪些不同](2026/766-csi-changed-block-tracking-beta.md) | Kubernetes Changed Block Tracking API - Beta Differences |
| 767 | 2026-09-14 | [Kubernetes v1.37：Memory QoS 晋升 Beta](2026/767-kubernetes-v1-37-memory-qos-graduates-to-beta.md) | Kubernetes v1.37: Memory QoS Graduates to Beta |
| 768 | 2026-09-15 | [Kubernetes v1.37：Pod 级资源管理器晋升 Beta](2026/768-kubernetes-v1-37-pod-level-resource-managers-beta.md) | Kubernetes v1.37: Pod-Level Resource Managers graduated to Beta |
| 769 | 2026-09-16 | [Kubernetes v1.37：用 bind mount 选项与 EmptyDir 权限加固容器存储](2026/769-kubernetes-v1-37-hardening-container-storage.md) | Kubernetes v1.37: Hardening Container Storage with Bind Mount Options and EmptyDir Permissions |
| 770 | 2026-09-21 | [Kubernetes v1.37：追踪 PersistentVolumeClaim 最后一次被使用的时间（Beta）](2026/770-kubernetes-v1-37-pvc-last-used-time.md) | Kubernetes v1.37: Tracking When a PersistentVolumeClaim Was Last Used (Beta) |
| 771 | 2026-09-22 | [SIG Apps 聚焦：从 Deployment 到 Agent Sandbox，工作负载 API 如何演进](2026/771-sig-apps-spotlight.md) | Spotlight on SIG Apps |
| 772 | 2026-10-05 | [用 Node Swap 提升 Kubernetes 工作负载密度](2026/772-scaling-kubernetes-workloads-with-node-swap.md) | Scaling Kubernetes Workloads with Node Swap |
| 773 | 2026-10-06 | [Kubernetes 转向 cgroup v2：你需要知道的事](2026/773-kubernetes-cgroups-v2-shift.md) | The Shift to cgroup v2 in Kubernetes: What You Need to Know |
| 774 | 2026-10-14 | [我的 Kubernetes Job 为什么还在 Pending？用 Headlamp 追 Kueue 准入](2026/774-tracing-kueue-admission-with-headlamp.md) | Why Is My Kubernetes Job Still Pending? Tracing Kueue Admission with Headlamp |
| 775 | 2026-10-27 | [宣布成立 Workload Conformance 工作组](2026/775-announcing-workload-conformance-wg.md) | Announcing the Workload Conformance Working Group |
| 776 | 2026-10-29 | [从工作组到 SIG Architecture：聚焦 AI Conformance](2026/776-sig-arch-ai-conformance-2026.md) | From Working Group to SIG Architecture: spotlight on AI Conformance |
| 777 | 2026-11-16 | [安排 kube-proxy IPVS 后端的移除](2026/777-ipvs-removal.md) | Scheduling the removal of the kube-proxy IPVS backend |
| 778 | 2026-11-23 | [Kubernetes v1.38 前瞻](2026/778-kubernetes-v1-38-sneak-peek.md) | Kubernetes v1.38 Sneak Peek |

<!-- ARTICLES:END -->

_最后更新：2026-11-24（自动生成，勿手改篇目表）_
