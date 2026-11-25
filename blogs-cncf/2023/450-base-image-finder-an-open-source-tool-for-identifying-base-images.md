# Base Image Finder：一个识别基础镜像的开源工具

> 原文标题：Base Image Finder, an open source tool for identifying base images
> 原文链接：https://www.cncf.io/blog/2023/07/11/base-image-finder-an-open-source-tool-for-identifying-base-images/
> 发布日期：2023-07-11
> 原文作者：Andy Suderman

---

## 核心要点

- 容器漏洞扫描器给出的 CVE 清单又长又难排序，真正卡住修复的问题不是「有哪些 CVE」，而是「某个 CVE 是通过基础镜像、安装的包，还是你自己下载的库引进来的」。
- Base Image Finder（简称 BIF）通过比对镜像的 layer digest，反查出这个容器是用哪个热门基础镜像构建的，从而不必拿到 Dockerfile 也能定位漏洞来源。
- BIF 会同时给出「该基础镜像是否有新版本」以及「新版本是否修复了原镜像中的 CVE」，输出的表格包含 BASE IMAGE / LAST SCAN / CVE / SEVERITY / CVSS / FIXED IN 六列。
- 按示例，`polaris:7.0.0` 用的是 `alpine:3.16.0`，其中 7 个 CVE（含 1 个 CRITICAL 9.8 分）在 `3.17.3` / `3.16.5` 中全部修复——只改一行 FROM 就能消掉。
- 使用方式有两种：`bif find --image <ref>` 直接查，或用 Skopeo 抽出 layer digest 后 `bif find --image-layers` 查。
- 需要 API token（`bif request-token` 申请，存为 `INSIGHTS_OSS_TOKEN`），API 每月 1000 次以内免费。

## 导读

这篇文章要解决的是一个很实际的排序问题：扫出几百个 CVE 之后，先修哪个？作者的思路是把「漏洞来源」这件事单独拎出来——如果大部分高危 CVE 都来自那层 `alpine` 基础镜像，那么更新一行 `FROM` 就比逐个打补丁划算得多。BIF 就是这个思路的工具化：拿镜像的 layer 指纹去反查基础镜像，再对比新版本里的修复情况。文中给了完整命令行示例和真实输出表格，可以直接照抄验证。

下图是 BIF 的查询链路：

{{< figure src="/images/posts/cncf/450-base-image-finder-an-open-source-tool-for-identifying-base-images/01-bif-flow.svg"
    caption="BIF 的两种入口共用同一条链路：直接传镜像引用由 BIF 自行解析，或用 Skopeo 抽出 layer digest 后传入；服务端拿指纹比对基础镜像库并关联 CVE 数据，最后给出「换到哪个版本能消掉哪些 CVE」。" >}}

---

任何用容器工作的人都遇到过同一个麻烦：担心通用漏洞与披露（CVE）让应用和服务面临被攻击的风险。显而易见的解法是扫描容器，而市面上有大量优秀工具——开源的、商业的——都做得很好。问题在于，当你开始用漏洞扫描器扫描容器时，会得到**海量**信息。每一个容器的每一个版本——也许除了你 10 分钟前刚构建的那个——都包含[已知 CVE](https://twitter.com/CVEnew?ref_src=twsrc%5Etfw%7Ctwcamp%5Eembeddedtimeline%7Ctwterm%5Escreen-name%3ACVEnew%7Ctwcon%5Es2)。

要理清[这些漏洞](https://www.fairwinds.com/blog/how-to-meet-fedramps-requirements-for-container-vulnerability-scanning)的优先级相当困难。通常第一步是按严重程度排序，先处理 critical 与 high 级别的漏洞——也就是对你应用与服务风险最大的那些。但你还需要知道如何修补这些高危漏洞。要做到这一点，了解漏洞是怎么进入代码库的会非常有帮助。例如，它来自基础操作系统、某个被安装的包，还是你运行的应用代码里的某个库？

很多时候，更新容器的基础镜像（也就是 `FROM` 语句）就能修掉大量已知 CVE。然而在更新基础镜像时，你通常并不知道能修掉多少漏洞，也不知道基础镜像是否有新版本可用。如果拿不到容器的源代码，可能就无法确定这些必要（且有用）的信息。

## 介绍 Base Image Finder

这就是我们做 Base Image Finder（昵称 BIF）的原因。它是一个开源工具，可以检测众多热门基础镜像中**哪一个**被用来构建了这个容器。该工具会显示容器是否有新版本可用，以及新版本是否包含针对原容器中某些 CVE 的补丁。BIF 会针对更新、漏洞更少的基础镜像给出升级建议，让你选择最适合自己部署的版本。你无需查看 Dockerfile 就能做出知情决策。BIF API 提供对持续更新的基础镜像与 CVE 信息数据库的访问，该 API 每月 1000 次以内免费。

如果你想用 BIF，现在就可以[安装 Base Image Finder](https://github.com/FairwindsOps/bif)。想了解更多，我带你走一遍上手流程。

## 开始使用 Base Image Finder

要开始使用 BIF，你需要申请一个 API token。可以通过命令行界面（CLI）完成：

```
bif request-token

# Follow the prompt to enter your email address
```

token 会通过邮件发给你。为了让 BIF 自动使用该 token，把它导出为环境变量 `INSIGHTS_OSS_TOKEN`。

用 BIF 查找基础镜像有两种方式。

### 用 Skopeo 抽取 layer

用 [Skopeo](https://github.com/containers/skopeo) 抽出镜像层，像这样：

```
bif find --image-layers $(skopeo inspect docker://us-docker.pkg.dev/fairwinds-ops/oss/polaris:7.0.0 | jq .Layers[] -rc)

Input:  [sha256:2408cc74d12b6cd092bb8b516ba7d5e290f485d3eb9672efc00f0583730179e8]

   BASE IMAGE   | LAST SCAN  |      CVE       | SEVERITY | CVSS |    FIXED IN
----------------+------------+----------------+----------+------+-----------------
  alpine:3.16.0 | 2023-02-28 | CVE-2022-2097  | MEDIUM   | 5.30 | 3.17.3, 3.16.5
                |            | CVE-2022-30065 | HIGH     | 7.80 | 3.17.3, 3.16.5
                |            | CVE-2022-37434 | CRITICAL | 9.80 | 3.17.3, 3.16.5
                |            | CVE-2022-4304  | MEDIUM   | 5.90 | 3.17.3, 3.16.5
                |            | CVE-2022-4450  | HIGH     | 7.50 | 3.17.3, 3.16.5
                |            | CVE-2023-0215  | HIGH     | 7.50 | 3.17.3, 3.16.5
                |            | CVE-2023-0286  | HIGH     | 7.40 | 3.17.3, 3.16.5
```

### 对公开镜像使用 BIF

这个例子里我们用的是 [Polaris](https://www.fairwinds.com/polaris)，我们为 Kubernetes 写的开源策略引擎。你的结果会大致如下（取决于执行时间和版本号）。

```
bif find --image us-docker.pkg.dev/fairwinds-ops/oss/polaris:7.0.0

Input: us-docker.pkg.dev/fairwinds-ops/oss/polaris 7.0.0

   BASE IMAGE   | LAST SCAN  |      CVE       | SEVERITY | CVSS |    FIXED IN
----------------+------------+----------------+----------+------+-----------------
  alpine:3.16.0 | 2023-02-28 | CVE-2022-2097  | MEDIUM   | 5.30 | 3.17.3, 3.16.5
                |            | CVE-2022-30065 | HIGH     | 7.80 | 3.17.3, 3.16.5
                |            | CVE-2022-37434 | CRITICAL | 9.80 | 3.17.3, 3.16.5
                |            | CVE-2022-4304  | MEDIUM   | 5.90 | 3.17.3, 3.16.5
                |            | CVE-2022-4450  | HIGH     | 7.50 | 3.17.3, 3.16.5
                |            | CVE-2023-0215  | HIGH     | 7.50 | 3.17.3, 3.16.5
                |            | CVE-2023-0286  | HIGH     | 7.40 | 3.17.3, 3.16.5
```

> 💡 **译注**：BIF 判定「这是哪个基础镜像」靠的是 **layer diff**，而不是读 Dockerfile 或镜像 label。容器镜像的每一层都是只读文件系统快照，热门基础镜像（如 `alpine:3.16.0`）的底层 layer digest 在所有使用它的镜像里完全相同。因此只要把待查镜像的 layer 列表与基础镜像库比对，就能反推出 FROM 是谁——这也解释了为什么两种用法都要求传入 layer 信息，而不是镜像名字。

### 排查问题

如果遇到问题，试着加上 `--debug` 参数打开调试日志。如果还是没解决，到我们的 [Community Slack 频道](https://fairwindscommunity.slack.com/)找我们，或者提一个 [GitHub issue](https://github.com/FairwindsOps/bif/issues)。

## 加快漏洞修复

BIF 说不定会成为你的 BFF，因为它能帮你弄清楚漏洞是在容器的哪个环节被引进来的。快速识别基础镜像能让你升级更快，从一长串各不相同的 CVE 里迅速解决掉一批原本很难追查和处理的漏洞。我们很乐意听到你的问题与建议，欢迎联系我们，帮我们确保这个项目能真正帮你提升容器化环境的安全性。

---

## 总结

- **排序之前先归因**：BIF 的价值不在「多扫一个漏洞」，而在把 CVE 归因到基础镜像，从而把几百个待修项收敛成「更新一行 FROM」这一个动作。
- **layer digest 是可靠的指纹**：同一基础镜像在所有下游镜像里的底层 layer digest 一致，因此不读 Dockerfile 也能反查来源；代价是必须能拿到 layer 列表。
- **输出直接可决策**：六列里 SEVERITY / CVSS 决定修不修，FIXED IN 决定升到哪个版本——示例中 `alpine:3.16.0` 的 7 个 CVE 在 `3.17.3` 与 `3.16.5` 里全部修复。
- **免费额度按调用计**：API 每月 1000 次以内免费，批量扫描镜像仓库前要按镜像数量估算调用次数。
- 边界提醒：BIF 只解决「基础镜像引进来的 CVE」，你自己 COPY 进去的依赖仍然需要常规扫描与依赖升级来兜底。
