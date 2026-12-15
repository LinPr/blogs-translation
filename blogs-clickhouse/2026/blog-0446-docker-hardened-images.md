# 在 Docker Hardened Images 上运行 ClickHouse

> 原文标题：ClickHouse on Docker Hardened Images
> 原文链接：https://clickhouse.com/blog/docker-hardened-images
> 发布日期：2026-07-10

---

## 核心要点

- ClickHouse 现已进入 [Docker Hardened Images](https://hub.docker.com/hardened-images/catalog?search=clickhouse) 目录：server 镜像、ClickHouse Keeper、Kubernetes Operator 及其 Helm chart、metrics exporter 全部有加固版本。
- 标准镜像的漏洞来自 Ubuntu 基座里 ClickHouse 从不加载的包（如 wget），不是 ClickHouse 自身；DHI 直接把这些包删掉，而不是打补丁。
- 同一份对比里，标准镜像在 111 个包上带 8 个 medium + 11 个 low 发现项，DHI 镜像为 0 个 medium、14 个 low，且剩余项全落在 glibc、openssl 这类任何发行版都无修复的核心库上。
- DHI 镜像以非 root 运行、不含包管理器与 wget/curl、带 SLSA Level 3 构建溯源，由 Docker 安全团队维护并主动打补丁。
- 迁移只改一行镜像名（如 `dhi.io/clickhouse-server:26.2-debian13`），volume 挂载与配置文件原样沿用；但 `CLICKHOUSE_PASSWORD` 必须设置，否则 `default` 用户只能从 localhost 访问。
- 调试能力不是被牺牲掉的：DHI 提供带工具的 dev 变体，`docker debug` 也能临时给加固镜像挂上完整工具集，不需要重建。

## 导读

这篇回答的是一个很具体的企业落地问题：为什么一堆团队在本地跑得好好的 ClickHouse，一进带 Trivy / Grype / ECR 扫描的流水线就被卡住。作者的判断很干脆——被扫描器报出来的 CVE 基本都在 Ubuntu 基座的冗余包里，与数据库本身无关，所以正确做法不是逐个写风险豁免，而是换一个「只装该装的」镜像。文章给出了可复现的扫描对比数字、一行迁移的写法，以及一个常被误认为取舍的点：加固与可调试性其实并不冲突。读完之后你能判断自己的阻塞到底该用换镜像、还是用换部署形态来解决。

---

## TL;DR {#tldr}

*ClickHouse 现在可以在 [Docker Hardened Images](https://hub.docker.com/hardened-images/catalog?search=clickhouse) 上获得：这是 ClickHouse 整套组件经过裁剪与安全加固的构建，包括 server 镜像、ClickHouse Keeper、Kubernetes Operator 及其 Helm chart，以及 metrics exporter——它们只打包各组件运行所需的东西，从而通过企业安全扫描。ClickHouse 的运行方式一切照旧，变的只是它外面的打包形式。*

## 把 ClickHouse 部署到任何地方 {#deploying-clickhouse-anywhere}

对数百万开发者来说，试用 ClickHouse 的最快方式是一条命令：

```bash
docker run -d --name my-clickhouse-server \
  --ulimit nofile=262144:262144 \
  clickhouse/clickhouse-server
```

这样你就有了一个正在运行的列式数据库，能实时聚合数十亿行。这个低门槛是有意为之的，而 [clickhouse/clickhouse-server 镜像](https://hub.docker.com/r/clickhouse/clickhouse-server)在 Docker Hub 上的拉取量已经超过 1 亿次。

对我们社区中很大一部分人来说，那第一次 `docker run` 就是他们接触 ClickHouse 的入口，而「上手」恰恰是最容易的部分。摩擦出现在之后：一旦你走过试验阶段和小负载阶段，那条在你笔记本上跑通的命令就必须能在企业级规模下运行——跑在流水线里、隔着安全团队、并且有漏洞扫描器盯着一切。

本文要讲的是：为什么标准的 ClickHouse Docker 镜像会在这些扫描里被标记（这些发现项来自 Ubuntu 基座里未被使用的包，而不是来自 ClickHouse），以及 Docker Hardened Image 如何在运行完全相同的数据库的同时通过扫描。

## 从第一条查询到生产环境 {#from-first-query-to-production}

每个容器镜像实际上都是两个组件叠在一起：你想要的应用，以及它运行于其上的基础操作系统层。在撰写本文时，标准 ClickHouse 镜像构建在 [Ubuntu 22.04](https://github.com/ClickHouse/ClickHouse/blob/master/docker/server/Dockerfile.ubuntu) 之上。这个基座带来了便利、熟悉的环境、shell 和调试工具，但它同时也带来了几十个 ClickHouse 根本用不到的包：Perl、wget、apt 自身，以及一长串传递依赖——这些依赖之所以存在，只是因为 Ubuntu 默认就装了它们。

![](https://clickhouse.com/uploads/dhi_jul2026_image2_59f522a402.png)
*CVE 住在基础镜像里，不在 ClickHouse 里。*

在企业流水线里这一点非常关键，因为 Trivy、Grype、以及 AWS ECR 内置扫描器这类安全扫描器会清点镜像里的每一个包，不管应用是否加载它。那些 Ubuntu 包中有一些带着已知 CVE 且上游没有修复。例如 wget 自 2021 年起就一直带着未修复的 [CVE-2021-31879](https://ubuntu.com/security/CVE-2021-31879)。扫描器报出发现项，安全团队阻断发布，而他们的做法是对的：漏洞是真实存在的，即使那些有漏洞的工具从来不会被执行。

结果就是一个许多团队都熟悉的、令人沮丧的循环：数据库本身工作正常，但部署照样被卡住。几天时间花在调查发现项、为 ClickHouse 从不触碰的包写风险豁免上，而这些豁免往往最终还是被驳回。

> 💡 **译注**：为什么「换镜像」比「写豁免」更划算？因为扫描器看的是镜像里**存在**的包清单，而不是**被加载**的包清单——它是一个静态清点工具，无法理解「这个 Perl 解释器永远不会被拉起」。所以只要包在层里，豁免流程每来一个新的 CVE 就要重跑一遍，且每次都要说服安全团队接受一个他们无法验证的前提。删掉包则把这类讨论整体消掉：没有包就没有发现项，也就不需要豁免。代价是容器里少了一个 shell 和一堆排障工具，这是下一节要处理的问题。

## 企业负载中的顺畅开发者体验 {#a-smooth-developer-experience-in-enterprise-workloads}

2026 年 4 月，Docker 把 clickhouse-server 加入了它的 [Hardened Images 目录](https://hub.docker.com/hardened-images/catalog?search=clickhouse)。Docker Hardened Images（DHI）从一个不同的问题出发：ClickHouse 到底需要什么才能跑起来？

DHI 的 clickhouse-server 镜像只带一个极简基座，没有包管理器，也没有 wget、curl 这类网络工具，开箱即以非 root 用户运行，并带有 SLSA Level 3 构建溯源——对构建过程中放入了什么的密码学证明。它由 Docker 的安全团队维护，并主动修补 CVE。DHI 并没有去修补 wget 的漏洞，而是把 wget 整个删掉了。

![](https://clickhouse.com/uploads/dhi_jul2026_image3_4eb4b5deab.png)
![](https://clickhouse.com/uploads/dhi_jul2026_image4_ee8f0f180f.png)

差异直接体现在扫描结果上。Docker 自家的 [Scout](https://docs.docker.com/scout/) 对比发现，标准镜像在 111 个包上带 8 个 medium 和 11 个 low 严重级别的发现项；DHI 镜像则是 0 个 medium、14 个 low，且剩余每一个发现项都落在 glibc、openssl 这类在任何发行版上都没有修复的核心库里。那些会阻断发布的发现项——落在无关工具里的那些——消失了，因为工具本身消失了。

从 ClickHouse 的角度看，什么都没变。你的 volume 挂载和配置文件原样沿用。切换到加固镜像只需要改一行：

```bash
# 标准镜像
docker run -d --ulimit nofile=262144:262144 \
  clickhouse/clickhouse-server

# 加固镜像
docker run -d --ulimit nofile=262144:262144 \
  -e CLICKHOUSE_PASSWORD=mysecretpassword \
  dhi.io/clickhouse-server:26.2-debian13
```

*注意：`CLICKHOUSE_PASSWORD` 是让 ClickHouse 能被网络访问的那个设置。不设它，`default` 用户会被限制在 localhost。*

伴随重大安全改进而来的是小小的不便：DHI 镜像位于独立的 registry，所以你需要先把镜像同步到你组织的 Docker Hub 命名空间一次，并向 dhi.io 认证。

完整的操作步骤——包括 Kubernetes 配置、metrics exporter、在没有惯用工具的情况下如何调试，以及一份迁移检查清单——请阅读 Docker 的配套文章：[From Security Blocked to Prod Ready: ClickHouse on Docker Hardened Images](https://www.docker.com/blog/from-security-blocked-to-prod-ready-clickhouse-on-docker-hardened-images/)。

## 开发者体验与安全不是取舍关系 {#developer-experience-and-security-are-not-a-tradeoff}

乍看之下这像是一个取舍：保留 shell、包管理器和网络工具，容器就好调试但更难加固；把它们剥掉，反过来。但这种张力只在「一切都必须发生在同一个镜像里」时才存在，而事实并非如此。本地开发与调试时，Docker Hardened Images（DHI）提供带额外工具的 dev 变体，而 `docker debug` 可以临时把一整套工具挂到加固镜像上，不需要重建它。因为你加固的是**发到生产的东西**，而不是在笔记本上跑的东西，所以你既在开发环境保留了调试工具，又在生产环境保住了更小的攻击面。

回报是与安全团队的沟通变短了。与其花几天去论证每个被标记的 CVE 都落在一个 ClickHouse 从不加载的包里，你直接部署一个这些包压根不存在的镜像，并带上构建溯源作为背书。数据库本身没有任何变化。你当初选择 ClickHouse 的那些理由——速度、规模、成本效率——全部沿用，变简单的只是安全审批。

Docker Hardened Images（DHI）是开源 clickhouse-server 镜像的加固构建，面向自行管理 ClickHouse 并自己负责容器安全的团队。如果你跑在 Kubernetes 上，[ClickHouse Kubernetes Operator](https://clickhouse.com/docs/products/kubernetes-operator/overview) 可以自动完成部署与管理，而它在 DHI 目录里同样以加固镜像与 Helm chart 的形式提供，与 ClickHouse Keeper、metrics exporter 并列。

如果你不想自己运维基础设施，ClickHouse 也提供[托管与自部署两类选项](https://clickhouse.com/docs/products/cloud/features/infrastructure/deployment-options)：ClickHouse Cloud 帮你跑好一切，Bring Your Own Cloud 把这套托管服务放进你自己的云账号里，ClickHouse Private 与 ClickHouse Government 则是自部署构建，带 FIPS 140-3 与进一步的加固，面向最严格的合规环境。无论选哪个，底下的东西都是 ClickHouse。不同的是你留下多少运维工作、又交出去多少。

## 自己动手试试 {#try-it-out-yourself}

无论你是在敲下第一条 `docker run`，还是在往一个被锁死的企业流水线里发布，总有一个 ClickHouse 镜像适合你。

在 [Docker Hardened Images 目录](https://hub.docker.com/hardened-images/catalog?search=clickhouse)里找到 clickhouse-server，并阅读 [Docker 的完整指南](https://www.docker.com/blog/from-security-blocked-to-prod-ready-clickhouse-on-docker-hardened-images/)了解配置细节。你也可以在两分钟内自己复现那份扫描对比：

```bash
docker scout quickview clickhouse/clickhouse-server:latest
docker scout quickview dhi.io/clickhouse-server:26.2-debian13
```

如果你压根不想操心镜像的选择，[ClickHouse Cloud](https://clickhouse.com/cloud) 会帮你跑好一切。

---

## 立即开始

想在你自己数据上看看 ClickHouse 的表现吗？几分钟内就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1271-get-started-today-sign-up&utm_blogctaid=1271)

---

## 总结

- **被扫描器拦住的东西大多不在 ClickHouse 里**：标准镜像的 medium 级发现项集中在 Ubuntu 基座里应用从不加载的包（wget 的 CVE-2021-31879 自 2021 年起未修复），所以它是「打包问题」而不是「数据库问题」。
- **删包比补洞更彻底**：DHI 没有给 wget 打补丁，而是不给 wget；medium 发现项从 8 降到 0，剩余的 low 级发现项全在 glibc、openssl 这类无解的核心库上。
- **迁移成本是一行**：`clickhouse/clickhouse-server` → `dhi.io/clickhouse-server:26.2-debian13`，volume 与配置不动；唯一的必改项是显式设置 `CLICKHOUSE_PASSWORD`，否则 `default` 用户只剩 localhost 访问权限。
- **加固与可调试性的矛盾只存在于单镜像假设下**：dev 变体与 `docker debug` 覆盖本地排障，生产镜像保持极简，两者可以并存。
- **镜像只是一层，部署形态是另一层**：自管容器的团队用 DHI；跑 Kubernetes 的用 Operator 的加固镜像与 Helm chart；不想自建基础设施的走 ClickHouse Cloud、BYOC 或 Private / Government。选哪个，底下都是同一套 ClickHouse，差别是你保留多少运维工作。
