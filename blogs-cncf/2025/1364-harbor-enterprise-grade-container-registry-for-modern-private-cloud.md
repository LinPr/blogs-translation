# Harbor：面向现代私有云的企业级容器镜像仓库

> 原文标题：Harbor: Enterprise-grade container registry for modern private cloud
> 原文链接：https://www.cncf.io/blog/2025/12/08/harbor-enterprise-grade-container-registry-for-modern-private-cloud/
> 发布日期：2025-12-08

---

## 核心要点

- 公共镜像仓库在规模化使用 Kubernetes 后会撞上三重墙：**拉取限流、成本上涨、敏感镜像不可控**，Harbor 用「私有化部署 + 企业级治理」补上这块空缺。
- Harbor 2016 年开源，2018-07-31 加入 CNCF，2020-06-15 毕业，是 CNCF **第 11 个毕业项目**。
- 近期版本的关键增量：v2.13 接入 **CloudNativeAI（CNAI）** 做 AI 模型管理、扩展审计日志、OIDC 支持 PKCE；v2.12 支持 ACR / ACR EE Registry；v2.11 原生 SBOM 生成与管理。
- 最低可用规格是 **2 vCPU / 4GB RAM / 40GB 存储**的 Linux VM，装好 Docker Engine 与 Docker Compose，并准备 FQDN 与证书。
- `install.sh --with-trivy` 会在拉起 docker compose 服务栈的同时装上 Trivy 扫描器，漏洞扫描与 SBOM 生成随后由镜像推送自动触发。
- 一个项目（project）就是一条团队隔离边界，配合 RBAC 与复制策略，可在多实例间做灾备与内容分发。

## 导读

当 Kubernetes 成为默认部署形态之后，「镜像从哪来」这个问题会从运维细节升级成治理问题：Docker Hub 的拉取限流会直接卡住节点扩容，跨地域拉取会吃掉带宽预算，而带密钥或内部代码的镜像放在公共仓库里本身就是风险。这篇来自 Broadcom 的文章把 Harbor 定位成这个问题的解法，并且给了一条可复现的最小路径：在 VMware vSphere 上开一台 Ubuntu VM，用离线安装包加 `harbor.yml` 配好主机名与证书，一条 `install.sh --with-trivy` 就能拿到带漏洞扫描的私有 registry，然后 `docker login` / `docker push` 验证闭环。它同时也梳理了 Harbor 的毕业历程与最近三个版本的功能增量，适合作为团队自建镜像仓库的第一份落地清单。

---

在应用部署形态的持续演进中，以 Kubernetes（K8s）为代表的容器化已成新标准。当组织规模化采用 Kubernetes 之后，公共镜像仓库往往会带来新的麻烦——从拉取限流、成本攀升，到对敏感数据缺乏控制。

[Harbor](https://goharbor.io/) 正填补这块空白：它是一个开源、企业级的容器镜像仓库，为镜像管理带来安全性、性能与数据主权。它能无缝融入既有的运维范式，为现代容器镜像管理需求提供一套健壮的方案。

Harbor 于 2016 年开源，2018 年 7 月 31 日加入[云原生计算基金会（CNCF）](https://www.cncf.io/)，并于 2020 年 6 月 15 日毕业，成为 CNCF 第 11 个毕业项目——这个里程碑既印证了它的成熟度，也印证了它活跃的社区。

今天，Harbor 仍是混合云与私有云环境下做安全镜像管理时采用最广泛的 CNCF 项目之一。活跃的社区驱动着持续创新，每个版本都会增添新的集成、安全能力与性能改进，让 Harbor 与企业云原生的需求同步演进。

近期的亮点包括：

- v2.13：与 CloudNativeAI（CNAI）集成以支持 AI 模型管理，扩展审计日志，OIDC 增强支持 PKCE
- v2.12：支持 ACR 与 ACR EE Registry 集成
- v2.11：原生 SBOM 生成与管理

## Harbor 是什么？

从核心上看，Harbor 提供一个集中式的仓库来管理容器镜像。你可以把它理解成组织内部的私有 registry，功能丰富，并且内置了健壮的安全与管理能力。关键特性包括：

- **安全**：镜像漏洞扫描、内容信任（content trust）、基于角色的访问控制。
- **复制**：在多个 Harbor 实例之间复制镜像，用于灾备与内容分发。
- **可扩展**：可与 LDAP/AD 集成做用户管理，并支持多种存储后端。
- **管理**：友好的 UI，用于管理项目、用户与镜像。

对于那些既要部署以 VM 为中心的负载、又要跑 Kubernetes 的组织，Harbor 提供了熟悉的掌控感与企业就绪度，能够与既有的运维范式良好对齐。

## 部署 Harbor

我们来走一遍 Harbor 的部署过程，重点放在把它部署到 VM 上。这个例子里，我们使用 [VMware vSphere](https://www.vmware.com/products/cloud-infrastructure/vsphere) 环境，把 Harbor 部署在一台虚拟机上。

### 前置条件

开始之前，请确认你已具备：

- 一台 Linux VM（建议 Ubuntu 或 CentOS），至少 2 vCPU、4GB 内存、40GB 存储。
- VM 上已装好 Docker Engine 与 Docker Compose。
- 为 Harbor 实例准备一个全限定域名（FQDN），例如 `harbor.yourdomain.com`。
- 为该 FQDN 准备 SSL 证书（测试场景也可以生成自签名证书）。

### 在 VM 上部署 Harbor

我们已经创建好一台 Ubuntu VM 并接入网络，也为这个新的 Harbor 实例添加了 DNS 记录：

1. **下载 Harbor 安装包：**

```
wget https://github.com/goharbor/harbor/releases/download/v2.x.x/harbor-offline-installer-v2.x.x.tgz

tar xvf harbor-offline-installer-v2.x.x.tgz

cd harbor
```

*注意：把* *v2.x.x* *替换成 Harbor 最新的稳定版本。*

2. **为启用 HTTPS 准备证书**

若要让 Harbor 使用 HTTPS，请按这份[指南](https://goharbor.io/docs/2.14.0/install-config/configure-https/)配置 SSL 证书：

3. **配置 Harbor：**

进入解压后的 `harbor` 目录，把 `harbor.yml.tmpl` 复制为 `harbor.yml`，然后编辑 `harbor.yml` 来配置你的 Harbor 实例。需要重点调整的参数包括：

- `hostname`：Harbor 的 FQDN。
- `http_port / https_port`：HTTP/HTTPS 的标准端口。
- `harbor_admin_password`：为 admin 用户设置一个强密码。
- `data_volume`：Harbor 存放数据的目录。
- **SSL 配置**：如果使用自定义证书，更新证书与 `private_key` 的路径。

```
# Example for harbor.yml

hostname: harbor.yourdomain.com

https:

  port: 443

  certificate: /etc/harbor/certs/harbor.yourdomain.com.crt

  private_key: /etc/harbor/certs/harbor.yourdomain.com.key

harbor_admin_password: your_secure_password

data_volume: /data/harbor
```

以上是我们在本次部署中更新过的参数：

4. **安装 Harbor：**运行 `install.sh` 脚本。Harbor 提供了 `--with-trivy` 参数，用来安装内置的安全扫描器 [Trivy](https://trivy.dev/)。

`sudo ./install.sh --with-trivy`

5. 该脚本会初始化 Docker Compose、拉取所有必需的 Docker 镜像，并启动 Harbor 的各个服务。

6. **访问 Harbor UI：**安装完成后，你就可以在浏览器里通过 `https://harbor.yourdomain.com` 打开 Harbor UI。用 admin 用户和你设置的密码登录。

## 把 Harbor 当作镜像仓库使用

登录 Harbor 后，默认落地页就是 Projects 页面。你可以在 Harbor 中创建多个项目，把企业内部不同团队或子组织存放的制品隔离开。

我们直接使用默认项目 `library` 来托管一个容器镜像。进入 `library` 项目，就能看到用 Docker 命令打标签并推送镜像的示例命令。

首先，必须用 Docker CLI 登录 Harbor。

`docker login harbor.yourdomain.com -u <username> -p <password>`

我们拿一个在部署 Harbor 时已经拉取过的现成 Docker 镜像，把它重新打标签指向新的 Harbor registry：

`docker tag SOURCE_IMAGE[:TAG] harbor.yourdomain.com/library/REPOSITORY[:TAG]`

`docker push harbor.yourdomain.com/library/REPOSITORY[:TAG]`

再回到 Harbor UI，就能看到 nginx 镜像已经躺在 Harbor 里，组织内的开发者可以直接用它部署 nginx。

{{< figure src="/images/posts/cncf/1364-harbor-enterprise-grade-container-registry-for-modern-private-cloud/01-harbor-architecture.svg"
    caption="一次 docker push 在 Harbor 里的路径：nginx 终结 TLS，core 做鉴权并签发 token，registry 校验 token 后把 OCI 制品落到 data_volume 或对象存储。" >}}

> 💡 **译注**：为什么 Harbor 的 push 必须经过 `core` 和 `registry` 两个服务，而不是直接写存储？因为镜像仓库的权限模型和对象存储的权限模型是两套东西：`registry`（distribution）只认 token，不认「谁是谁」；`core` 才持有 project、成员、RBAC 和复制策略。所以一次 `docker push` 实际是「core 鉴权并签发 scoped token → registry 校验 token 再落盘」，这也是为什么 Harbor 出问题时要先分辨是 `core` 挂了还是 `registry` 挂了。

## 结语

Harbor 的 CNCF 毕业，印证了企业对开源基础设施所期待的成熟度与透明度；而 OCI artifact 支持、SBOM 管理、CI/CD 集成等持续创新仍在推进。想了解更多，可以到 [GitHub](https://github.com/goharbor/harbor) 加入社区。

---

## 总结

- **它解决的是治理问题而非存储问题**：镜像仓库的技术门槛不高，难的是在多团队、多集群、混合云条件下把权限、复制、审计、漏洞扫描统一起来。
- **最小可用部署很轻**：2 vCPU / 4GB RAM / 40GB 存储的单机就能跑起来，`harbor.yml` 里真正必须改的只有 `hostname`、端口、admin 密码、`data_volume` 和证书路径。
- **Trivy 要在安装时选择**：`--with-trivy` 决定扫描能力是否启用，事后补装的成本高于一开始就带上；漏洞数据与 SBOM 都依赖它。
- **project 是隔离的原语**：团队边界、配额、复制规则、保留策略都挂在 project 上，先设计好项目划分再谈 RBAC 细节。
- **不要忽略版本差异**：v2.11 才有原生 SBOM，v2.12 才接 ACR，v2.13 才有 OIDC PKCE——跨版本评估集成方案时先确认目标版本。
- **私有 registry 不是一次性工程**：证书轮换、`data_volume` 备份、多实例复制与升级路径才是长期成本所在。
