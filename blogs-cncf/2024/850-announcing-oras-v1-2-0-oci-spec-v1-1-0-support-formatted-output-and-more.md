# ORAS v1.2.0 发布——支持 OCI Spec v1.1.0、结构化输出等

> 原文标题：Announcing ORAS v1.2.0 – OCI Spec v1.1.0 support, formatted output, and more!
> 原文链接：https://www.cncf.io/blog/2024/06/18/announcing-oras-v1-2-0-oci-spec-v1-1-0-support-formatted-output-and-more/
> 发布日期：2024-06-18
> 原文作者：Feynman Zhou

---

## 核心要点

- ORAS CLI **v1.2.0** 与 ORAS-go **v2.5.0** 同时发布，均已达到生产可用状态，核心变化是对齐 OCI **image-spec v1.1.0** 与 **distribution-spec v1.1.0**。
- 对齐 OCI Spec v1.1.0 解锁三项能力：分发非容器制品（Helm Chart、Kubernetes manifest）、在制品之间建立关联（SBOM/签名/漏洞扫描报告挂到镜像上）、以及通过 referrers API 反查制品关系图。
- 新增 `--format json` 与 `--format go-template='...'`，让 ORAS 的输出可以直接进入脚本与 CI/CD 流水线做过滤、排序与链式处理（该功能仍处 Experimental 阶段）。
- 终端新增进度条，实时显示 manifest 内容的 pull / push / transfer 状态，对大体量制品尤其有用。
- 其他改进包括：`--cert-file`/`--key-file` 支持 X.509 mTLS、OCI image layout 下可删除 manifest 与 blob、`oras attach` 新增 `--platform`、新增 `oras resolve`；v1.3.0 会把重点放在 verbose 日志、multi-arch 的 image index 与注解体验上。

## 导读

ORAS（OCI Registry As Storage）是把 OCI registry 当成通用制品仓库来用的工具，而它这一版的核心意义在于：OCI 规范终于把「非容器制品」和「制品之间的引用关系」正式写进了标准，ORAS 作为客户端把这两件事变成了可用命令。文章按功能分块介绍 v1.2.0 的三个主要变化——规范对齐、结构化输出、进度条——再补上 mTLS、`oras resolve` 等细节改进，最后给出 v1.3.0 的方向。对正在设计供应链元数据（SBOM、签名、扫描报告）存放方案的人来说，`--format json` 和 referrers 这两项的实用价值最高。

---

[ORAS](https://oras.land/) 项目的维护者很自豪地宣布 ORAS CLI v1.2.0 与 ORAS-go v2.5.0 发布。这两个版本已可用于生产环境。ORAS CLI v1.2.0 带来了 OCI Spec v1.1.0 支持、结构化输出、带进度条的全新终端体验，以及更多改进！本文会带你逐一了解这些值得关注的功能，以及这些增强如何让 ORAS 用户和云原生生态受益。

## ORAS v1.2.0 有哪些新东西

### 支持 OCI Spec v1.1.0

ORAS CLI v1.2.0 与 ORAS-go v2.5.0 现在符合 OCI [image-spec v1.1.0](https://github.com/opencontainers/image-spec/blob/v1.1.0) 与 [distribution-spec v1.1.0](https://github.com/opencontainers/distribution-spec/tree/v1.1.0)。随着越来越多 OCI registry 实现 OCI Spec v1.1.0、并且 ORAS 客户端正式提供支持，以下重要能力对用户正式开放：

- 能够创建、存储和分发非容器制品，例如 Helm Chart、Kubernetes manifest 文件。详见 [OCI Artifact 概念](https://oras.land/docs/concepts/artifact)。
- 能够在不同制品之间建立关联。这让用户可以把 SBOM、签名、漏洞扫描报告等供应链制品与镜像关联起来。详见 [The Art of Associating Artifacts](https://oras.land/docs/concepts/reftypes#the-art-of-associating-artifacts)。
- 能够发现并查询制品之间的关系，能够在不同 registry 之间分发一张制品图。详见 [Listing Referrers 概念](https://oras.land/docs/concepts/reftypes#listing-referrers)。

> 💡 **译注**：OCI Spec v1.1.0 之前，registry 里「只能放镜像」是个长期的心智障碍——虽然实践中大家早就在往 registry 塞各种 JSON。v1.1.0 补上的关键字段是 `subject`：附属制品在 manifest 里声明自己「关于哪个 digest」，registry 由此可以提供 referrers API 反向列出所有指向某个镜像的附属物。这一步之所以重要，是因为 SBOM、签名、扫描报告的价值在于「能被找到」——如果必须靠约定好的 tag 命名去猜，供应链安全就无从自动化。

{{< figure src="/images/posts/cncf/850-announcing-oras-v1-2-0-oci-spec-v1-1-0-support-formatted-output-and-more/01-referrers.svg"
    caption="OCI Spec v1.1.0 的 referrers 关系：SBOM、签名、扫描报告通过 subject 字段指向主制品 digest，registry 据此反查出以镜像为根的制品图；Helm Chart 这类独立制品不需要 subject。" >}}

### 结构化输出

ORAS CLI 原本只有非常基础的输出，用来向人展示命令执行结果。而在机器处理场景——尤其是脚本和 CI/CD 流水线这类自动化场景——开发者可能想用 ORAS 做批量操作、把不同命令串起来，以及基于 ORAS 的输出去过滤、修改和排序对象。开发者期望 ORAS 的输出能以机器可读的文本形式给出，从而用于进一步的数据处理。

有了 ORAS v1.2.0 的结构化输出支持，用户可以用 `--format` 把元数据输出格式化成结构化数据（例如 JSON），并可选地用 `--template` 配合 [Go template](https://pkg.go.dev/text/template) 来操作输出数据。

例如，把一个文件和两个 tag 推到某个仓库，并以格式化 JSON 展示 image manifest 的 descriptor：

```
oras push $REGISTRY/$REPO:$TAG1,$TAG2 sbom.spdx vul-scan.json --format json
```

```
{  
  "reference": "$REGISTRY/$REPO@sha256:4a5b8c83d153f52afdfcb422db56c2349aae3bd5ecf8338a58353b5eb6681c45",  
  "mediaType": "application/vnd.oci.image.manifest.v1+json",  
  "digest": "sha256:4a5b8c83d153f52afdfcb422db56c2349aae3bd5ecf8338a58353b5eb6681c45",  
  "size": 820,  
  "annotations": {  
    "org.opencontainers.image.created": "2023-12-15T09:41:54Z"  
  },  
  "artifactType": "json/example",  
  "referenceByTags": [  
    "$REGISTRY/$REPO:$TAG1",  
    "$REGISTRY/$REPO:$TAG2"  
  ]  
}
```

更进一步，如果你想在标准输出里只过滤出被推送制品的 reference 与 media type 值，可以这样使用 Go template 函数：

```
oras push $REGISTRY/$REPO:$TAG1,$TAG2 sbom.spdx vul-scan.json --format go-template='{{.reference}}, {{.mediaType}}'
```

```
$REGISTRY/$REPO@sha256:4a5b8c83d153f52afdfcb422db56c2349aae3bd5ecf8338a58353b5eb6681c45, application/vnd.oci.image.manifest.v1+json
```

该功能仍处于「Experimental」阶段，欢迎反馈与贡献，帮助它走向成熟。

### 用进度输出展示实时状态

跟踪 manifest 内容的下载与上传从未如此直观。有了进度输出，用户可以实时看到 manifest 内容在 pull、push 和 transfer 时的状态。在从 registry 拉取或向 registry 推送大体积内容时，这一点尤其有用、有效。

### 其他增强

- 通过在若干 ORAS 命令中引入 `--cert-file` 与 `--key-file`，支持与 OCI registry 之间的 X.509 mTLS 身份认证
- 支持在 OCI image layout 中删除 manifest 与 blob
- 为 `oras attach` 引入 `--platform`，改善 multi-arch 下的 attach 体验，允许把 referrer 制品挂到某个特定的子平台
- 引入 `oras resolve`，用于获取某个制品的 digest

此外，本次发布还提升了整体用户体验与性能：

- 减少若干 ORAS 命令的鉴权请求次数，并在 `oras copy` 中支持同一 registry 内跨仓库的 blob 挂载
- 依据 [ORAS CLI 错误处理指南](https://github.com/oras-project/oras/blob/v1.2.0/docs/proposals/error-handling-guideline.md)改进错误信息

本次发布还包含若干缺陷修复与一项弃用特性。具体变更日志请见 [ORAS CLI v1.2.0 Release Notes](https://github.com/oras-project/oras/releases/tag/v1.2.0)。

### 在终端、Docker 容器与 CI/CD 流水线中使用 ORAS CLI

ORAS 的安装包已可在 Winget、Homebrew、Snap、GitHub 与 Docker 容器镜像中获取，一条简单命令即可安装。请按你的环境查看安装指南。

[ORAS GitHub Actions](https://github.com/marketplace/actions/setup-oras) 已升级到 ORAS CLI v1.2.0。ORAS CLI 也已作为预装软件集成进 GitHub Actions 与 Azure DevOps 的托管 runner 机器（[Ubuntu 22.04](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2204-Readme.md#cli-tools) 与 [Ubuntu 20.04](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2004-Readme.md#cli-tools)）。这为在 CI/CD 流水线中使用 ORAS 提供了开箱即用的体验。

## ORAS 的下一步

ORAS CLI v1.3.0 将聚焦于改进 verbose 日志以获得更好的排障体验、用于 multi-arch 镜像管理的 image index，以及改进注解体验。详见 [ORAS v1.3.0 里程碑](https://github.com/oras-project/oras/discussions/1311)。欢迎任何反馈！

## 加入 ORAS 社区

- [在 X 上关注 ORAS](https://x.com/intent/follow?screen_name=orasproject)
- [加入 CNCF 的 Slack](https://slack.cncf.io/)，在 **oras** 频道找到我们

---

## 总结

- **规范对齐是主线**：v1.2.0 的价值主要来自 OCI Spec v1.1.0 的 `subject`/referrers 能力，而不是 ORAS 自己新增的命令；registry 端支持程度决定了这套能力在真实环境里能不能用。
- **结构化输出改变使用方式**：`--format json` 与 `--format go-template` 让 ORAS 从「给人看的 CLI」变成「能进流水线的构件」，但官方明确标注 Experimental，生产脚本要预留兼容性缓冲。
- **供应链场景的最佳落点**：把 SBOM、签名、漏洞扫描报告以 referrer 方式挂到镜像 digest 上，是这条链路里最容易见效的用法，因为它解决了「怎么找到镜像的附属物」这个长期靠 tag 约定硬扛的问题。
- **易用性补齐**：进度条、mTLS 凭据参数、`oras resolve`、跨仓库 blob 挂载都属于日常高频但以往要绕路的操作。
- 一句话：这一版把 OCI registry 从「镜像仓库」正式推进到「制品仓库」，而 ORAS 是第一个把这套规范做成顺手命令的客户端。
