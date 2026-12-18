# OpenStack 上的 Kubernetes

> 原文标题：Kubernetes on OpenStack
> 原文链接：https://kubernetes.io/blog/2015/05/kubernetes-on-openstack/
> 发布日期：2015-05-00

---

## 核心要点

- OpenStack 基金会把 Kubernetes 收进 Community App Catalog，在 OpenStack 云上部署容器集群从手工流程变成目录里的一次点选。
- OpenStack Summit 温哥华站的主题演讲现场演示了整套流程：借助云里已有的计算、存储、网络与身份系统，数秒内拉起一个 Kubernetes 集群。
- 目录里不止集群本身，还包括 14 个跑在 Kubernetes 管理的容器里的应用，从 Nginx、Tomcat、Jenkins 到 MySQL、Redis、MongoDB。
- 当时 Kubernetes 在 GitHub 上已有超过 11,000 次提交与 7,648 个 star，支持者从 Red Hat、Intel 一直到 CoreOS 与 Box.net。

## 导读

这篇公告讲的是 Kubernetes 第一次被"目录化"：OpenStack 基金会把它放进 Community App Catalog，用户不再需要照着文档一步步搭集群，而是在云控制台里选一个条目，几秒钟后拿到一个可用的 Kubernetes 集群。文章短，但信息密度不低——它列出了随集群一起交付的 14 个应用、指向了描述安装流程的 Murano YAML，还给出了当时的社区规模数据。读完之后你能理解 2015 年 PaaS/IaaS 交界处的分工思路：OpenStack 提供基础设施与身份，Kubernetes 提供容器编排，两者通过一个可复用的应用包（Murano package）粘在一起。

---

本文原文发表于 2015 年，已超过一年，内容可能已过时。请在阅读时确认页面信息是否仍然正确。

> 原文作者：Martin Buhr（独立开发者）
> 原文日期：2015 年 5 月 19 日，星期二

![](https://3.bp.blogspot.com/-EOrCHChZJZE/VVZzq43g6CI/AAAAAAAAF-E/JUilRHk369E/s1600/Untitled%2Bdrawing.jpg)

今天，[OpenStack 基金会](https://www.openstack.org/foundation/)让在 OpenStack 云上部署与管理 Docker 容器集群变得更简单了：它把 Kubernetes 收进了 [Community App Catalog](http://apps.openstack.org/)。在今天于温哥华举行的 OpenStack Summit 主题演讲中，OpenStack 基金会 COO Mark Collier 与 [Mirantis](https://www.mirantis.com/) 产品线经理 Craig Peters 演示了 Community App Catalog 的工作流——利用 OpenStack 云里已有的计算、存储、网络与身份系统，在几秒钟之内启动了一个 Kubernetes 集群。

目录中的条目不仅包含[启动一个 Kubernetes 集群](http://apps.openstack.org/#tab=murano-apps&asset=Kubernetes%20Cluster)的能力，还包含一系列部署在由 Kubernetes 管理的 Docker 容器里的应用。这些应用包括：

- Apache web server
- Nginx web server
- Crate - The Distributed Database for Docker
- GlassFish - Java EE 7 Application Server
- Tomcat - An open-source web server and servlet container
- InfluxDB - An open-source, distributed, time series database
- Grafana - Metrics dashboard for InfluxDB
- Jenkins - An extensible open source continuous integration server
- MariaDB database
- MySql database
- Redis - Key-value cache and store
- PostgreSQL database
- MongoDB NoSQL database
- Zend Server - The Complete PHP Application Platform

这份列表还会增长，并在[这里](https://opendev.org/x/k8s-docker-suite-app-murano/src/branch/master/Kubernetes)维护。你可以查看（并向其贡献）那份告诉 Murano 如何安装和启动 Kubernetes 集群的 YAML 文件，地址在[这里](https://opendev.org/x/k8s-docker-suite-app-murano/src/branch/master/Kubernetes/KubernetesCluster/package/Classes/KubernetesCluster.yaml)。

[Kubernetes 开源项目](https://github.com/GoogleCloudPlatform/kubernetes)持续获得惊人的社区采用与不断增长的势头，GitHub 上已有超过 11,000 次提交和 7,648 个 star。支持者从 Red Hat、Intel 到 CoreOS 和 Box.net，它所代表的客户兴趣横跨企业 IT 与前沿创业公司。我们鼓励你试一试、把反馈告诉我们，并加入我们这个不断壮大的社区。

下图示意这次集成中各方的分工——OpenStack 交出基础设施与身份，Kubernetes 交出编排，Murano 负责把两者装配起来：

![Community App Catalog 里的一个条目就是一个 Murano package：它声明需要哪些 OpenStack 资源，并在这些资源上安装 Kubernetes 集群与一组示例应用。](/images/posts/kubernetes/017-kubernetes-on-openstack/01-murano-stack.svg)

> 💡 **译注**：为什么"把 Kubernetes 放进应用目录"在当时算一件大事？因为 2015 年的 OpenStack 用户要跑容器，得自己在 Nova 虚机上装 Docker、装 etcd、配 flannel、拉 kubelet 证书，任何一步错都得从头排查。Community App Catalog 用的是 Murano——OpenStack 的应用编排服务，它把"装一套软件需要哪些资源、按什么顺序执行"写成一个可发布的 package。于是"搭一个 Kubernetes 集群"从一份几十页的文档，变成了目录里一个带版本的条目，可复用、可审计、可撤销。这也是后来 Helm chart 与 Operator 思路的先声：把运维知识打包成可分发制品。

- [←上一篇](https://kubernetes.io/blog/2015/05/docker-and-kubernetes-and-appc/)
- [下一篇→](https://kubernetes.io/blog/2015/06/Weekly-Kubernetes-Community-Hangout/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **交付形态的改变比功能本身更重要**。同一个 Kubernetes，从"照文档手装"变成"目录里点一下"，采用的是完全不同的用户群。
- **基础设施与编排的分工被明确了一次**。OpenStack 提供计算、存储、网络、身份，Kubernetes 只负责容器编排，两者通过 Murano package 声明式地粘合。
- **"集群 + 应用"一起交付**是这份目录的实用之处：14 个常见应用预先跑通，等于给用户一份可运行的最小验证集。
- **当时的数字只反映 2015 年的状态**（11,000+ commits、7,648 stars），引用时要注意时效；Murano 这类"应用包"思路后来被 Helm chart 与 Operator 接管。
