# 管理软件依赖，我们是否已经越过了不可回头的临界点？

> 原文标题：Have we reached a point of no return on managing software dependencies?
> 原文链接：https://www.cncf.io/blog/2023/08/07/have-we-reached-a-point-of-no-return-on-managing-software-dependencies/
> 发布日期：2023-08-07
> 原文作者：Paolo Mainardi（Sparkfabrik 创始人兼 CTO）

---

## 核心要点

- 供应链攻击年均增长 **742%**（Sonatype《State of Software Supply Chain》），GitHub 上 JavaScript 项目传递依赖数的中位数是 **683** 个。
- 一个默认配置的 NextJS 应用，只为打印 Hello World 就要引入 **298 个依赖**，且安装完成时已经带着 **5 个中危漏洞**。
- 打成 OCI 镜像后：NextJS + Alpine 共 **282 个包 / 1 个中危漏洞**；Django + Alpine 共 **46 个包 / 2 个漏洞**；Django + PyTorch（必须换 Debian 基底）暴涨到 **455 个包 / 678 个漏洞**，按原文表格的口径（`> medium`）有 **152 个**。
- GCP 的 Online Boutique 微服务演示项目（11 个服务、5 种语言）合计 **2059 个包**、**158 个 high/critical 漏洞**；Node.js 服务包数最多（626 / 649），Python 服务漏洞最多，C# 服务最少（25 个包、0 漏洞）。
- 作者的结论是“是的，已经过了临界点”——但这不必然是坏事；真正的问题是从“拿一个依赖成本极低”变成了“你无法确认这堆代码里哪一段被动过手脚”。
- 给出 8 条可执行动作：克制引入、SLSA 分级、RenovateBot 自动更新、Sigstore 签名、SBOM、Grype 扫漏洞、distroless/Chainguard 小镜像。

## 导读

这篇文章问了一个不新但很少被量化回答的问题：我们对第三方依赖的依赖，到底到了什么程度？作者没有停在观点层面，而是用 Syft + Grype 实测了三种典型技术栈，把“包数量”和“已知漏洞数量”变成可比的数字——其中一个数字很有说服力：仅仅为了用上 PyTorch，就必须从 Alpine 换成 Debian 基底，漏洞数从 2 个变成 678 个。文章后半段回到 Dijkstra 和 Ken Thompson 的经典论述，说明这不是工具问题而是信任模型问题，最后落到 8 条实践建议。适合拿去做团队内部“要不要收紧依赖策略”的说服材料。

---

**软件供应链安全**问题正在重击整个开源生态；[几乎每一天都有安全事件](https://www.sonatype.com/resources/vulnerability-timeline)流入野环境，影响那些毫不知情的用户，以及那些用**超组合（ultra composability）**这一现代模式构建软件的公司——这种模式的特征是层层叠加、数量密集的外部依赖。

根据 Sonatype 的年度研究[《State of Software Supply Chain》](https://www.sonatype.com/state-of-the-software-supply-chain/open-source-supply-demand-security)，供应链攻击平均每年增长 **742%**。

背后原因有好几个，比如各行各业对软件的市场需求上升，以及开源模式的巨大增长；[据估算有 90%](https://octoverse.github.com/)的公司使用开源。

支撑这一局面的另一个方面，是专门针对供应链的攻击手法被发现并不断演化，例如 Dependency Confusion、Typosquatting 及其近亲 Brandjacking、恶意代码注入，以及 Protestware。

根据[行业数据](https://www.truesec.com/hub/blog/secure-your-software-supply-chain-trusting-3rd-parties)，GitHub 上一个 JavaScript 项目的传递（间接）依赖数中位数是 **683**。

依赖仍然是创建和分发恶意包的首选机制之一，而伪造依赖至今仍然相对容易。

> 2022 年 2 月，GitHub **[对前 100 名 npm 维护者强制启用双因素认证](https://github.blog/2022-02-01-top-100-npm-package-maintainers-require-2fa-additional-security/)**，**[PyPA 正在努力减少对 setup.py 的依赖](https://setuptools.pypa.io/en/latest/userguide/development_mode.html)**——setup.py 正是这类攻击得以发动的一个关键环节——同时通过**[公开看板推动 2FA 的采用](https://p.datadoghq.com/sb/7dc8b3250-389f47d638b967dbb8f7edfd4c46acb1?from_ts=1662301978564&to_ts=1662388378564&live=true)**（来源：<https://www.sonatype.com/state-of-the-software-supply-chain/open-source-supply-demand-security>）

为了看看这些数字到底意味着什么，我们会实测 2022 年最常用的两门语言——JavaScript 和 Python——最后再看一个由多种语言构成的微服务项目。

## JavaScript

先来搭一个**纯**的 **JavaScript NextJS 代码库**，使用官方默认设置：

```
❯ npx create-next-app@latest
✔ What is your project named? … supply-chain
✔ Would you like to use TypeScript with this project? … No / Yes
✔ Would you like to use ESLint with this project? … No / Yes
✔ Would you like to use Tailwind CSS with this project? … No / Yes
✔ Would you like to use `src/` directory with this project? … No / Yes
✔ Use App Router (recommended)? … No / Yes
✔ Would you like to customize the default import alias? … No / Yes
Creating a new Next.js app in /Users/paolomainardi/temp/supply-chain.

Using npm.

Initializing project with template: app-tw

Installing dependencies:
- react
- react-dom
- next
- typescript
- @types/react
- @types/node
- @types/react-dom
- tailwindcss
- postcss
- autoprefixer
- eslint
- eslint-config-next

added 344 packages, and audited 345 packages in 4s

127 packages are looking for funding
  run `npm fund` for details

5 moderate severity vulnerabilities

To address all issues, run:
  npm audit fix

Run `npm audit` for details.
Initialized a git repository.

Success! Created supply-chain at /dev/supply-chain
```

有一点值得注意：一个刚装好的应用**已经带着 5 个中危漏洞**。这种提示方式是有风险的，因为它会在不知不觉中训练我们的大脑去忽略这些提示，不管它们是否有用。下一次再出现这类警告，可能就没人看见了。我们在呈现这类信息的方式上应该做得更好。

现在来数一下依赖数：

```
❯ tree -d supply-chain/node_modules -L 1 | tail -n 1
298 directories
```

为了用 NextJS 打印一个 Hello World，我们需要带上 **298 个依赖**和 **5 个已知漏洞**。

接下来按[官方文档里的说明](https://github.com/vercel/next.js/blob/canary/examples/with-docker/Dockerfile)把应用打进 OCI 容器：

```
❯ curl -Lo Dockerfile https://raw.githubusercontent.com/vercel/next.js/canary/examples/with-docker/Dockerfile

❯ # Edit this file according to the documentation to produce a standalone build.
// next.config.js
module.exports = {
  // ... rest of the configuration.
  output: 'standalone',
}

❯ docker build -t supply-chain-next-docker .
[+] Building 33.0s (19/19) FINISHED
=> => naming to docker.io/library/supply-chain-next-docker                                  0.0s

❯ syft supply-chain-next-docker > deps
 ✔ Loaded image
 ✔ Parsed image
 ✔ Cataloged packages      [282 packages]

❯ grep apk deps | wc -l
17

❯ grep npm deps | wc -l
249

# Scan for known vulnerabilities.
❯ grype supply-chain-next-docker
 ✔ Loaded image
 ✔ Parsed image
 ✔ Cataloged packages      [282 packages]
 ✔ Scanning image...       [1 vulnerabilities]
   ├── 0 critical, 0 high, 1 medium, 0 low, 0 negligible
   └── 1 fixed
NAME    INSTALLED  FIXED-IN  TYPE  VULNERABILITY        SEVERITY
semver  7.3.8      7.5.2     npm   GHSA-c2qf-rxjj-qqgw  Medium
```

在这个例子里，[NextJS](https://nextjs.org/) 产出的构建在包数量上小了一些（[因为用了 standalone 模式](https://nextjs.org/docs/app/api-reference/next-config-js/output)），而 Alpine 基础镜像目前只额外带来 17 个包，且没有已知漏洞。

这是一个可以直接上生产的镜像，在我们自己什么都没改的情况下，它就有 **282 个包（NPM + Alpine）**；这还只是框架本身。

NodeJS 里包体积普遍偏大，主要原因是 JavaScript 标准库相对小，以及 NodeJS 背后那套受 Unix 启发的哲学，详见[这篇博客](https://blog.izs.me/2013/04/unix-philosophy-and-nodejs/)。

上述哲学有时也会导致畸变，比如 “left-pad” 这样的包成为许多包的一部分（甚至是传递依赖）。当作者因为命名争议决定移除它时，几乎导致[互联网崩溃](https://blog.npmjs.org/post/141577284765/kik-left-pad-and-npm)。你可以在这里读到更多细节。

我猜这件事也启发了这张著名的 [xkcd](https://xkcd.com/) 梗图：

## Python

Python 是使用量第二、增长最快的语言，同比增长超过 22%（来源：<https://github.blog/2023-03-02-why-python-keeps-growing-explained/>）。

为了和 JavaScript 对比，我用 Django 作为测试用例。

```
❯ cat app/requirements.txt
Django==4.2.2

❯ cat app/Dockerfile
FROM python:3.10-alpine
EXPOSE 8000
WORKDIR /app
COPY requirements.txt /app
RUN pip3 install -r requirements.txt --no-cache-dir
COPY . /app
ENTRYPOINT ["python3"]
CMD ["manage.py", "runserver", "0.0.0.0:8000"]

❯ syft django-web
 ✔ Loaded image
 ✔ Parsed image
 ✔ Cataloged packages      [46 packages]

❯ grep apk deps | wc -l
 38
❯ grep python deps | wc -l
 8
❯ grep binary deps | wc -l
 2

# Scan for known vulnerabilities.
❯ grype django-web
 ✔ Vulnerability DB        [no update available]
 ✔ Loaded image
 ✔ Parsed image
 ✔ Cataloged packages      [46 packages]
 ✔ Scanning image...       [2 vulnerabilities]
   ├── 0 critical, 1 high, 1 medium, 0 low, 0 negligible
   └── 0 fixed

NAME    INSTALLED  FIXED-IN  TYPE    VULNERABILITY   SEVERITY
pip     23.1.2               python  CVE-2018-20225  High
python  3.11.4               binary  CVE-2007-4559   Medium
```

这里情况好一些：Django 只有 8 个依赖（至少是 [Syft](https://github.com/anchore/syft) 能发现的那些）。

由于 Python 是 AI 领域最好用的语言，我想试试把 [PyTorch](https://pytorch.org/) 加为项目依赖：

```
❯ cat app/requirements.txt
Django==4.2.2
--extra-index-url https://download.pytorch.org/whl/cpu
torch
torchvision
torchaudio

# We need a glibc base image to install pytorch.
❯ cat app/Dockerfile
FROM python:3.11.4
...

❯ grep binary deps | wc -l
 2
❯ grep python deps | wc -l
 35
❯ grep deb deps | wc -l
 429

❯ grype django-web
 ✔ Vulnerability DB        [no update available]
 ✔ Loaded image
 ✔ Parsed image
 ✔ Cataloged packages      [455 packages]
 ✔ Scanning image...       [678 vulnerabilities]
   ├── 1 critical, 41 high, 111 medium, 30 low, 464 negligible (31 unknown)
   └── 3 fixed
```

即使算上 PyTorch 及其依赖，Python 包的数量仍然相对少，只有 35 个；真正大幅增长的是从 Debian 基础镜像带进来的包——因为用 PyTorch 就不能用 Alpine 了——准确说是 **429 个包**，外加**多到离谱的已知漏洞数**，尽管这个镜像已经是最新的稳定版 [Python 3.11 发布](https://hub.docker.com/layers/library/python/3.11.4/images/sha256-35483f08b07e42d712ba92576c0d09e7a077d33677855d3276190b65dc4aec30?context=explore)。

### 测试结果

汇总结果如下：

|  | 语言 | 容器 | 漏洞数（> medium） |
| --- | --- | --- | --- |
| NextJS（JavaScript + Alpine） | 282 | 17 | 1 |
| Django（Python + Alpine） | 8 | 38 | 2 |
| Django + PyTorch（Python + Debian） | 35 | 429 | 152 |

JavaScript 的包数量远多于 Python，这并不意外。这是 JavaScript 的本性决定的：它的库小而垂直，一个库只干一件特定的事。

另一个有意思的数据——可能也不那么令人意外——纯 Debian 基础的容器体积大、已知漏洞多，哪怕它们是官方镜像。

把上面三组数字按来源拆开，暴露面的构成是这样的：

{{< figure src="/images/posts/cncf/478-have-we-reached-a-point-of-no-return-on-managing-software-dependencies/01-dependency-layers.svg"
    caption="同一份应用代码在不同基底上的暴露面对比：写进 requirements.txt 的应用依赖只有个位数，真正把漏洞数量推上去的是被一并带进来的系统包。" >}}

> CVE 漏洞要谨慎解读；其中有很多误报，也不是每个都能被利用。这正是 Chainguard 和业内的关键玩家创建 [OpenVex](https://www.chainguard.dev/unchained/accelerate-vex-adoption-through-openvex) 的原因：简单说，它是一个“否定式”漏洞数据库，可以随制品一起分发，告诉消费者哪些才是真正可被利用的威胁。

现在我们对两门最常用语言的生态有了整体认识，接下来看看把这些数字放到一个微服务项目上会是什么效果。

## 微服务架构与依赖

这次测试我用了 GCP 一个很好的项目：[Online Boutique 是一个云原生微服务演示应用](https://github.com/GoogleCloudPlatform/microservices-demo)，主要用来演示 Kubernetes、GKE、Istio、Stackdriver 和 gRPC 等技术的用法，它由 **11 个微服务**组成，用了 **5 种不同语言**：Go、Node.js、Python、Java、C#。

- 这里还有一个重要前提：这个项目由于它的定位，在云相关的部分优化得比开发侧（比如依赖）更好。

```
# Calculate packages and vulnerabilities for each microservice.

DOCKER_IMAGES="gcr.io/google-samples/microservices-demo/emailservice:v0.8.0,
gcr.io/google-samples/microservices-demo/checkoutservice:v0.8.0,
gcr.io/google-samples/microservices-demo/recommendationservice:v0.8.0,
gcr.io/google-samples/microservices-demo/frontend:v0.8.0,
gcr.io/google-samples/microservices-demo/paymentservice:v0.8.0,
gcr.io/google-samples/microservices-demo/productcatalogservice:v0.8.0,
gcr.io/google-samples/microservices-demo/cartservice:v0.8.0,
gcr.io/google-samples/microservices-demo/loadgenerator:v0.8.0,
gcr.io/google-samples/microservices-demo/currencyservice:v0.8.0,
gcr.io/google-samples/microservices-demo/shippingservice:v0.8.0,
gcr.io/google-samples/microservices-demo/adservice:v0.8.0"

for image in $(echo $DOCKER_IMAGES | sed "s/,/ /g")
do
  echo "Scanning image: $image"
  syft $image > /dev/null
  grype $image > /dev/null
done%
```

我们把低于 high 的漏洞剔除，把数据整理成表格：

| 微服务 | 语言 | 包数 | ≥ High 漏洞数 |
| --- | --- | --- | --- |
| emailservice | Python | 152 | 39 |
| checkoutservice | Go | 52 | 2 |
| recommendationservice | Python | 147 | 39 |
| frontend | Go | 71 | 8 |
| paymentservice | Node.js | 626 | 5 |
| productcatalogservice | Go | 51 | 5 |
| cartservice | C# | 25 | 0 |
| loadgenerator | Python/Locust | 137 | 33 |
| currencyservice | Node.js | 649 | 5 |
| shippingservice | Go | 37 | 3 |
| adservice | Java | 112 | 19 |
| 合计 |  | **2059** | **158** |

这里能看到这个微服务应用的全部暴露面：一堆编程语言依赖和操作系统依赖的聚合体，共 **2095 个包**（译注：原文正文此处写作 2095，而上表合计为 2059，原文自身存在这一处不一致，两者均按原文保留），其中 **158 个** high 与 critical 级别的已知漏洞，数字很大。

Node.js 再次成为最“吃依赖”的语言。Python 依赖更少，但公开漏洞更多；Java 的数字很接近 Python。

这个场景里明显的赢家是 C#：只聚合了 25 个库，0 个漏洞。

> 💡 **译注**：为什么“包数多”和“漏洞数多”经常不是同一批服务？关键在于**基础镜像**而非应用依赖。上面的对比里，Python 服务的漏洞主要来自 Debian/Alpine 基础镜像里的系统库（429 个 deb 包那一档），而 Node.js 服务虽然包数爆炸，但基本都是 npm 里的纯 JS 包，没有原生代码、没有系统库依赖，能出的 CVE 反而少。所以“换一个更小的基础镜像”往往比“少装几个库”的收益大得多——这也是作者在建议里把 distroless / Chainguard 单列一条的原因。

## 收尾思考

Sonatype 很好地总结了 OSS 生态不可阻挡的增长：

数据显示：

1. 开源开发比以往任何时候都更繁荣；**开源赢了**。
2. 增长分布在所有最大的生态里，这对整个行业都很好；不存在垄断者。
3. 一个平均生态有 **330 万个项目**，每个项目平均每年发布 **14 个版本**——这是好事，因为项目在被维护；也是坏事，因为维护需要成本。

今天我们面对的，是被极其强大的工具掩盖起来的高度复杂性。

拿一个新依赖是一件成本极低的事；用现代包管理器，只需一两条简单命令，我们就能组装出整个操作系统和由数十万个外部依赖构成的应用。这既强大得令人惊叹，也令人恐惧。

1984 年，Edsger Wybe Dijkstra 在《[On the nature of Computing Science](https://www.cs.utexas.edu/users/EWD/transcriptions/EWD08xx/EWD896.html)》一文中写道：*“简单是一种伟大的美德，但实现它需要艰苦的工作，欣赏它需要修养。更糟的是：复杂性更好卖。”*

以我本人在这个行业多年的经验，这个行业最大的敌人之一，就是那些号称能在任何上下文、任何问题复杂度下神奇地解决并修复一切问题的“一刀切”方案。事实从来不是这样，更好的做法是聚焦于问题本身的复杂度。

举例来说，如果我要发布一个只有一堆 HTML 和 CSS 的静态网站，我永远不会有把它部署到 Kubernetes 集群上的需求，我需要的只是一个不那么花哨的 Web 服务器。

微服务也是一样，即使场景看起来在暗示应该用它，它也未必是合适的解法。有不少重要案例，比如 [Istio](https://www.computer.org/csdl/magazine/so/2021/05/09520758/1wiMujJmZ3i) 或 [Amazon Prime Video](https://www.primevideotech.com/video-streaming/scaling-up-the-prime-video-audio-video-monitoring-service-and-reducing-costs-by-90?utm_source=thenewstack&utm_medium=website&utm_content=inline-mention&utm_campaign=platform)（它们后来都做了反向调整）。

**现在回到本文的问题。**

**答案是肯定的**，我们已经越过了不可回头的临界点，而这未必是坏事；相反，我认为我们正处在这个行业的黄金时代，作为专业人士或科研工作者，我们拥有的机会比以往任何时候都多。

但这同时意味着，大多数项目都依赖于大量可能带有漏洞或恶意的代码。这给开发者带来压力，也给整个行业带来显著风险。某些情况下它甚至能危及国家安全，正如 [Solarwinds 事件](https://www.solarwinds.com/sa-overview/securityadvisory)所展示的那样。

今天创建一个新的软件产品，应该先问几个根本性的问题，比如：

- 我们凭什么相信，与我们不同的人始终会扮演“好人”？
- 我们如何确定所依赖的全部代码，都只是为了做它声称要做的事而存在？
- 我们如何确定软件没有在[供应链](https://slsa.dev/spec/v1.0/threats-overview)的某个环节被篡改？

1984 年，Ken Thompson 在著名论文《[Reflections on Trusting Trust](https://www.cs.cmu.edu/~rdriley/487/papers/Thompson_1984_ReflectionsonTrustingTrust.pdf)》里问的基本上是同样的问题，而其中的寓意——我认为至今仍然成立——是：

- *“你不能信任不是你自己完全创造的代码。任何程度的源码级验证或审查，都无法保护你不去使用受信任的代码。一个人应当在多大程度上相信'某程序不含木马'这种断言？也许更重要的是信任写软件的人。”*

虽说过去还有可能见到那些创建并使用第三方库的开发者，但今天参与者数量暴增，这已经不太可行了。此外，[Protestware 攻击](https://about.gitlab.com/blog/2023/05/09/rise-of-protestware/)构成的威胁很难被轻易反制。

## 要点

那么，这里有 **8 条实践任务**：

1. 不要掉进使用过多外部库的陷阱，想清楚你是否真的需要它；犹豫的时候，想想 [left-pad](https://qz.com/646467/how-one-programmer-broke-the-internet-by-deleting-a-tiny-piece-of-code) 灾难。
2. [微服务 vs 单体](https://blog.sparkfabrik.com/en/microservices-and-cloud-native-applications-vs-monolithic-applications)不是“好与坏”的选择，聚焦问题本身，越简单越好。
3. 用 [SLSA](https://slsa.dev/spec/v1.0/threats-overview) 框架去理解现代软件供应链威胁，并逐步采用它定义的安全等级，一次一步。
4. 用开源工具自动管理依赖，比如 [RenovateBot](https://github.com/renovatebot/renovate)，它很好用，也容易集成。
5. 拥抱制品签名的新时代，用 [Sigstore](https://www.sigstore.dev/) 和 [SLSA attestations](https://slsa.dev/attestation-model) 产出你的制品，并以此作为选择第三方软件的依据。
6. 始终为制品生成软件物料清单（SBOM），并且要求你的供应商也提供（[SPDX](https://spdx.dev/) 与 [CycloneDX](https://cyclonedx.org/) 标准）。
7. 自动化扫描你全部依赖中的已知漏洞；把制品标准化为 OCI 容器之后这件事很容易做，可以用 [Grype](https://github.com/anchore/grype) 这样的工具。
8. 尽可能使用更小的 Docker 镜像，比如 [Distroless](https://github.com/GoogleContainerTools/distroless) 或 [Chainguard](https://www.chainguard.dev/chainguard-images)。

感谢阅读。如果你发现错误，或希望进一步讨论这些话题，可以通过[常用渠道](https://www.paolomainardi.com/about)联系我。你也可以在这个 [GitHub discussion 帖子](https://github.com/paolomainardi/paolomainardi.github.io/discussions/23)里参与讨论。

---

## 总结

- **依赖数是一个可测量、可比较的指标**：同一个“Hello World”，NextJS 298 个依赖，Django 8 个；同一份 Grype 扫描口径下，这两种技术栈的暴露面差距是几十倍而不是几倍。
- **基础镜像比应用依赖更能决定漏洞量**：为了 PyTorch 从 Alpine 换到 Debian，应用包只从 8 涨到 35，但系统包从 38 涨到 429，漏洞从 2 个涨到 678 个。选基底镜像是一个比选库更重要的决策。
- **“已经有漏洞警告”会钝化判断**：`create-next-app` 装完就报 5 个中危，这种默认噪音会训练开发者忽略告警——所以第五条建议里作者把 VEX（`OpenVEX`）单独提出来，因为“哪些 CVE 真的可利用”才是可行动的信号。
- **问题不在工具而在信任模型**：Ken Thompson 四十年前的结论仍然成立——不能信任不是自己完全创造的代码。SLSA 等级、Sigstore 签名、SBOM 本质上都是在无法“认识作者”的前提下重建信任的替代手段。
- **作者的答案是否定的反面**：已经过了临界点，但不是灾难。真正要警惕的是“一刀切”方案思维——静态站点不需要 Kubernetes，微服务也不总是答案，先把问题本身的复杂度降下来，再谈治理工具。
