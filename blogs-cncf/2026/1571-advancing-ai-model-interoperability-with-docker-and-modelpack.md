# Docker 与 ModelPack 如何推进 AI 模型互操作

> 原文标题：Advancing AI model interoperability with Docker and ModelPack
> 原文链接：https://www.cncf.io/blog/2026/08/12/advancing-ai-model-interoperability-with-docker-and-modelpack/
> 发布日期：2026-08-12
> 原文作者：Andrew Block（Red Hat）

---

## 核心要点

- AI 模型管理的核心痛点不是「缺工具」，而是**工具与模型管理方式紧耦合**：换框架就得重新打包，模型也很难跨组织分发。
- ModelPack 的做法是用一份[开放标准](https://github.com/modelpack/model-spec)定义模型该怎么组织，并**以 OCI artifact 作为打包与分发载体**，从而把格式与运行时解耦。
- Docker Model Runner（DMR）与 ModelPack 各用一套 media type：DMR 用 `application/vnd.docker.ai.model.config.v0.1+json`，ModelPack 用 `application/vnd.cncf.model.manifest.v1+json`。
- 由于两者都遵循 OCI artifact 规范，Docker Hub、Quay 这类 registry 无需改动即可存放任一格式——障碍只在**工具是否认识该格式**。
- 现在可以用 `docker model package --format=cncf` 直接产出 ModelPack 格式的 OCI artifact，模型随后可推送到任意 OCI registry 供兼容的 serving 框架消费。
- ModelPack 由 Nutanix、Ant、Jozu、Red Hat 等组织的人共同维护；它的价值来自社区协作带来的规格收敛，而 Docker 的支持则扩大了项目的可见度与贡献者入口。

## 导读

模型打包格式为什么值得标准化，标准化之后又能多做什么？答案分两层：先看约束来自哪里——模型自身支持的格式、存放它的后端支持的格式；再看统一的抓手——把模型按一份开放规范组织成 OCI artifact。落地结果只是一个可执行命令：`docker model package --format=cncf`。文中那两张 media type 对照表值得存下来，尤其是你需要在几个模型 registry 之间搬模型、或者在 Kubernetes 上跑推理服务的时候。

---

可用于创建和运行 AI 内容的工具越来越多，这降低了入门门槛，也让人们可以为特定用例灵活选择合适的方案。然而随之浮现的一个挑战——尤其在 AI 模型管理领域——是**工具与它管理模型的方式之间往往紧密耦合**，这可能限制在不同框架之间迁移的灵活性，也限制了把内容更广泛地分发出去。这些关切正是 [ModelPack](https://modelpack.org/) 项目的核心关注点之一。

## AI 模型管理的挑战

对一个只在本地机器上工作的单用户来说，「该不该考虑模型怎么管理」可能并不在优先事项里。但正如我们此前在容器上看到的那样，个体通常不会只和自己的内容打交道。他们要么想要、要么需要利用别人产出的资产，要么需要把自己的工作分发出去，使它不只留在本地机器上。这件事怎么实现，主要取决于所用的工具或框架。常见的选项包括：

**打包（Packaging）**

|  |  |
| --- | --- |
| **名称** | **说明** |
| 压缩归档（Compressed Archive） | 一个包含全部模型相关资产的单一制品 |
| 容器镜像（Container Image） | 把全部模型相关资产组装进一个标准容器镜像 |
| 包装格式（Wrapper） | 用一套专有的元数据/结构组装内容 |

**存储（Storage）**

|  |  |
| --- | --- |
| **名称** | **说明** |
| 对象存储（Object Storage） | 本地部署或云端基于对象的方案 |
| Git LFS | 借助 Git 版本控制系统对大文件的扩展支持 |
| 自建模型 registry（Custom Model Registries） | 与具体实现绑定的模型相关资产存储 |

归根结底，选择支持某个工具或框架而非另一个，通常受限于**模型自身支持的格式**以及**存放它们的后端**。

## 标准化一种 AI 模型格式

应对大多数模型管理与运行时工具固有的这些局限，是 ModelPack 项目的首要目标。通过制定一份定义 AI 模型应如何构造的[开放标准](https://github.com/modelpack/model-spec)，并借助 OCI artifact 作为模型组装与分发的框架，开发与运行 AI 模型的整体负担得以降低。OCI artifact 在 AI 领域正变得越来越流行，越来越多的组件开始利用这个蓬勃发展的方案生态。ModelPack 只是又一个利用 OCI 基础优势的项目。

在[这里](https://github.com/modelpack/model-spec/blob/main/docs/spec.md)可以了解更多 ModelPack 技术规范。

## 与 Docker 合作，扩大模型互操作性

ModelPack 项目包含来自多个组织的 maintainer 与贡献者，包括 Nutanix、Ant、Jozu 和 Red Hat。Docker 的几位成员找到了 ModelPack 社区，谈到他们开发的一个工具 [Docker Model Runner（DMR）](https://docs.docker.com/ai/model-runner/)——它同样以 OCI artifact 作为打包与分发方式。

在 DMR 的情形里，模型使用 OCI media type `application/vnd.docker.ai.model.config.v0.1+json` 打包，另有一系列额外 media type 表示打包在制品内部（作为 OCI layer）的内容。ModelPack 则使用 `application/vnd.cncf.model.manifest.v1+json`。下表对比了两种格式间最常见的 media type：

|  |  |  |
| --- | --- | --- |
| 资源 | ModelPack | Docker 模型格式 |
| 配置描述符（Config descriptor） | application/vnd.cncf.model.config.v1+json | application/vnd.docker.ai.model.config.v0.1+json |
| 制品类型（Artifact Type） | application/vnd.cncf.model.manifest.v1+json | 无（N/A） |
| 许可证（License） | application/vnd.cncf.model.doc.v1.tar（也可以包含其他文档，例如 [README.md](http://readme.md/) 文件。通过某个受支持的后缀类型，也可以支持压缩归档） | application/vnd.docker.ai.license |

关于 Docker 模型格式以及 Docker 为什么选择 OCI artifact 作为打包与分发方式，可以读这篇[博客](https://www.docker.com/blog/oci-artifacts-for-ai-model-packaging/)。

虽然使用 OCI artifact 对认识 Docker Model Runner 格式的工具来说体验很好，但它可能限制打包后的模型能在哪里、以什么方式使用。好在由于 Docker Models 依然遵循 OCI artifact 的[规范指引](https://github.com/opencontainers/image-spec/blob/main/manifest.md#guidelines-for-artifact-usage)，像 Docker Hub 和 Quay 这样的 OCI registry 无论制品类型如何都仍然可用。为了克服这些限制、扩大 DMR 内容的使用范围，Docker 的同仁开始与 ModelPack 社区成员合作，看双方如何通过增强各自项目的能力而共同受益。除了社区协作之外，两个项目内部也都做了更新，使用户视角下生产和消费 AI 模型都更容易。

对 ModelPack 用户来说，规范被加固了，确保它对任何想标准化 AI 模型打包方式的人都是一个可行方案。在 Docker Model Runner 一侧，用户现在可以把产出的模型格式化为 ModelPack 格式，从而实现真正的模型互操作这一目标。只要在 `docker model package` 命令中指定 `--format=cncf` 选项，产出的模型就会被构造成 ModelPack 格式的 OCI artifact。

```
docker model package --format=cncf
```

模型产出之后，得到的制品可以发布到 OCI registry，供个人和兼容的 serving 框架消费。

{{< figure src="/images/posts/cncf/1571-advancing-ai-model-interoperability-with-docker-and-modelpack/01-modelpack-flow.svg"
    caption="ModelPack 把模型变成 OCI artifact：权重按 model-spec 组织成 manifest + layers，push 进普通 OCI registry，再由任意兼容的 serving 框架 pull 下来运行。" >}}

> 💡 **译注**：为什么「用 OCI artifact 装模型」比「自定义模型 registry」更值钱？因为 OCI 分发规范已经把认证、分块上传、内容寻址、镜像层去重、GC、镜像代理与缓存这一整套基础设施都定好了，registry 厂商也早已实现。自建模型 registry 意味着重新解决这些问题，而且每换一个平台就要再搬一次。用 OCI artifact，模型就能搭上 Docker Hub / Quay / Harbor 现成的分发与缓存链路——这也是为什么 ModelPack 只需定义「manifest 里放什么」，而不必定义「怎么传输」。

## 协作带来的价值

Docker 与 ModelPack 的合作，是开源原则下的社区协作如何产生收益的又一个例子。通过分享 Docker 在客户和用户那里看到、听到的各类挑战，ModelPack 项目精炼并加固了 ModelPack 规范及相关工具。而得益于 Docker 在技术行业中的影响力，把 ModelPack 作为受支持格式纳入进来，提升了项目的可见度，也为未来的贡献者提供了进一步壮大项目的入口。

- 了解更多 [ModelPack 项目](https://modelpack.org/)
- 在 [CNCF Slack](https://join.slack.com/t/cloud-native/shared_invite/zt-fyy3b8up-qHeDNVqbz1j8HDY6g1cY4w) 的 [#modelpack](https://cloud-native.slack.com/archives/C07T0V480LF) 频道加入讨论
- 了解更多 [Docker Model Runner](https://docs.docker.com/ai/model-runner/) 以及如何上手

## 总结

- **约束来自两端**：能不能自由换工具，取决于「模型支持的格式」和「存储后端支持的格式」。标准化要同时松掉这两处，只改打包不改分发不够。
- **OCI artifact 是杠杆**：复用现成的认证、内容寻址、分层去重、缓存与 registry 生态，比自建模型存储省掉的远不止打包代码。
- **两台格式的差异其实很小**：核心区别在 config descriptor、artifact type 和 license 三类 media type，这也解释了为什么互转是一件工程量可控的事。
- **对使用者的实际意义**：`docker model package --format=cncf` 之后，模型可以推到任意 OCI registry，被任何兼容 ModelPack 的 serving 框架消费——不再被 DMR 单一工具绑定。
- **边界要清楚**：registry 本身不感知模型类型，互操作成立的前提是**消费端工具认识该格式**；所以标准化真正要推动的是工具侧的采纳，而不只是规范本身。
- **一句话**：ModelPack 做的事，本质上是把「模型怎么打包」从厂商私有约定里拿出来，交给一个所有 registry 都已经支持的通用容器分发层。
