# 本地环境即代码：现在可行了吗？

> 原文标题：Local Env as Code: Is it possible yet
> 原文链接：https://www.cncf.io/blog/2022/06/02/local-env-as-code-is-it-possible-yet/
> 发布日期：2022-06-02

---

## 核心要点

- 本地开发环境有五层（个人设置、项目库、系统包、操作系统、硬件），每层都依赖下层，因此上层做无状态自动化会被下层的有状态混乱反噬。
- 个人设置层已被 dotfile manager（chezmoi、Dotbot、yadm）解决；项目库层在几乎所有语言里都早已「即代码」。
- 系统包层的无状态答案是 Nix：为每个包安装一个或多个不可变版本，并把直接与间接依赖显式翻译成 DAG。
- 操作系统层无法无状态配置，实际做法是用 Docker 跑容器化 guest OS；构建是 stateful，但构建出的镜像是不可变制品。
- 完整的自动化方案是「构建时有状态、运行时无状态」：镜像 + Nix + 语言包管理器 + chezmoi 四层叠加。
- 单人可用 VS Code Remote、code-server、JetBrains Projector、selkies-gstreamer；要服务中型团队则要跨过 Kubernetes 编排与网络这道门槛。

## 导读

这篇文章问的是一个很实际的问题：GitOps 那套「声明式配置 + 版本控制 + 无状态自动化」能不能用到开发者自己的笔记本上？作者的答案是「能，但不是全部」——他从最上层的 dotfile 一路往下剥到操作系统和硬件，逐层判断哪些已经可无状态配置、哪些必须留一个有状态的构建步骤。读完你能拿到一个具体的分层方案（Docker 构建 + Nix 系统包 + 语言包管理器 + chezmoi），也知道为什么「一次性把整个环境声明化」目前还做不到。

---

过去十年里，我们见证了「即代码」（as code）的兴起、标准化以及梗化：Infrastructure as Code、Monitoring as Code、Policy as Code，很快也许还有 [Data as Code](https://thenewstack.io/the-coming-era-of-data-as-code/)。本质上，「某物即代码」（Stuff as Code）是这样一种实践：通过受版本控制的声明式配置文件，无状态地自动化管理「某物」。因此值得一问：同一套 DevOps 实践能不能有效地应用到一组比后端更贴近开发者、也更不稳定的资源上——他们本地的编码环境？

开发者环境配置漂移这个常见问题，在回看旧项目或照着过时教程操作时只是小麻烦，但对专业开发者来说，可能每个月都要花掉几天时间去恢复/更新自己的环境，在一个技术栈多样的团队里尤其如此。不幸的是，Terraform 救不了我们脱离[本地依赖地狱](https://xkcd.com/1987/)，Kubernetes 也没法帮 Windows 和 macOS 笔记本在同一份代码库上协作……[对吧](https://xkcd.com/934/)？有没有可能用声明式配置文件、版本控制和无状态自动化来解决这些本地环境问题？

让我们先列全一个人写代码时依赖的所有「本地」东西：

- 集成开发环境（IDE）
- 个人设置
- 项目专属的库
- 系统级软件包
- 操作系统（OS）
- 计算机硬件
- 互联网连接
- 电力
- 键盘旁边那杯水

本地环境之所以难以配置化，一个原因是这些层各自依赖它下面的层，因此任何对上层做无状态自动化的认真努力，都会被下层的有状态混乱所破坏。例如，一个 Python 项目的依赖可以在声明式的 requirements.txt 里定义，但每次执行的结果都会随设置了哪些环境变量、安装了哪些 OS 包而变化。VS Code 支持容器化环境是重大进步，但它依赖于对一个 Docker 安装的手工维护（以及一个兼容的 OS 和[订阅](https://thenewstack.io/the-time-to-decide-on-docker-desktop-has-arrived)，否则 Docker 根本跑不起来）。

那么，无状态地自动化一个完整的本地环境是不可能的吗？不。

下图是这些层自下而上的依赖关系，以及各层当前的可配置程度：

{{< figure src="/images/posts/cncf/218-local-env-as-code-is-it-possible-yet/01-layers.svg"
    caption="本地环境的五层堆叠：只有上面三层可以用声明式配置无状态管理，操作系统与硬件层必须靠容器化来隔离。" >}}

## 配置一个环境

我们最近在那些混乱的中间层的无状态可配置性上取得了显著进展，开发者的工作流也在随之演进。让我们逐层评估本地环境里每个「软件可定义」层当前的可配置程度：

### 个人设置

在 IDE 之下，最高层的配置是**个性化**。它由覆盖应用与工具默认设置的配置文件构成，例如……

- IDE：settings.json、options/\*.xml、.vimrc、.editorconfig 等
- 终端：.bashrc、.zshrc、.tmux.conf 等
- 其他：.gitconfig、psqlrc 等

*有趣的事实：这些文件名很多以点开头（因而被称为「dotfiles」），原因是*[*1997 年「隐藏文件」被意外发明*](https://linux-audit.com/linux-history-how-dot-files-became-hidden-files/)*。*

IDE 依赖个性化来实现快捷键、键位绑定、无障碍、布局与美观。这些文件在不同开发者之间本就应该不同，因为每个人有自己独特的需求和习惯。那么，我们如何跨设备、跨环境自动管理个性化，又不把开发者当成同质的群体？

最流行的答案是使用「dotfile manager」，比如 [chezmoi](https://www.chezmoi.io/what-does-chezmoi-do/)、[Dotbot](https://github.com/anishathalye/dotbot)、[yadm](https://yadm.io/) 等。各个 dotfile manager [特性不同](https://www.chezmoi.io/comparison-table/)，但它们都自动化了「把个性化文件更新到一个期望的、受版本控制的状态」这个过程。有些甚至使用声明式配置文件！

看起来「个性化即代码」已经是个被解决的问题。虽然 dotfile manager 还不算主流，但对在多设备或多账号上工作的专业开发者来说，强烈推荐使用——它会在环境搭建、上下文切换和调试上省下大量时间。

### 项目库

从 Java 到 Rust，几乎每个软件项目都会引入第三方库，而这一层已经被「即代码」地管理了。库依赖的声明式配置文件通常随项目源码一起进入版本控制：

- 用 Maven 的 Java：[pom.xml](https://maven.apache.org/guides/introduction/introduction-to-the-pom.html)
- Python：[requirements.txt](https://pip.pypa.io/en/stable/user_guide/#requirements-files)
- Node.js：[package.json](https://docs.npmjs.com/cli/v7/configuring-npm/package-json)
- Rust：[Cargo.toml](https://doc.rust-lang.org/cargo/guide/dependencies.html)

这份清单还长，几乎每种编程语言都有行业标准协议。

*有趣的事实：多年来这个趋势的主要例外是 C 和 C++，原因在于它们与系统包独特的集成方式（见下一节），以及（据推测）遗留工作流的惯性。不过今天*[*Conan*](https://conan.io/) *和*[*vcpkg*](https://vcpkg.io/) *似乎都很流行且在成长。*

IDE 常常依赖这些库来格式化、分析并执行源码，因此这些配置文件随源码分发对开发者体验是件好事。事实上，「库依赖即代码」被解决得如此彻底、如此之久，以至于……

- 几乎每个项目从第一天起就无状态地管理它的库依赖。
- 几乎每种编程语言都被期望有库管理协议。
- 它成了一个没人使用的短语，因为它看起来就像常识。
- 大多数开发者把它当成理所当然，直到有人在讨论「其他东西即代码」时指出它的无所不在。

### 系统包

与项目专属的库不同，系统级（以及按用户）的包会被一个开发者的多个/所有项目共用，并且因 OS 而异。它们包括：

- 编译器和解释器，如 gcc 和 python
- 客户端与服务端，如 curl 和 apache
- 终端 shell 与 GUI，如 xterm 和 gnome

除了自身就是包之外，IDE 还依赖其他包来渲染视图、连接服务、分析/执行代码。每个项目依赖一组独特的包，因此每个开发者都会在自己的 OS 上安装一组独特的包。然而，通常同一时刻只能安装某个包的一个版本，而且有时不同的包互不兼容或互相竞争。这导致环境之间（以及环境内部）令人沮丧的依赖不匹配。那么，有没有办法跨设备、跨环境自动管理一个项目的包依赖，同时不破坏另一个项目的包依赖？

过去几十年里，一种有状态的方案很流行：用 [APT](https://en.wikipedia.org/wiki/APT_(software))、[pacman](https://wiki.archlinux.org/title/pacman)、[Homebrew](https://brew.sh/) 或 [Chocolatey](https://chocolatey.org/) 这类包管理器逐个安装特定版本的包。这些工具能实现强大的安装脚本，配上容器化的隔离性与短暂性（下一节会详谈）会更可靠、更易维护。不幸的是，没有容器化的话，有状态配置在可扩展性上天生不如无状态配置——后者可以在未来任意时刻知道自己是否已经失效/冲突，然后高效地自我修复；去问问那些因此选择 Terraform 式 Infrastructure as Code 的人就知道了！

这就是为什么看到 [Nix](https://github.com/NixOS/nix) 慢慢[变得](https://shopify.engineering/shipit-presents-how-shopify-uses-nix)[越来越](https://blog.replit.com/nix)[流行](https://medium.com/att-israel/how-nix-shell-saved-our-teams-sanity-a22fe6668d0e)很令人兴奋，因为 Nix 是同一个问题的无状态解法。通过为每个包安装一个或多个不可变版本，并把包依赖（直接的与间接的）显式翻译成一个 DAG，Nix 能让环境对未来大多数形式的「位腐坏」（bit rot）免疫，并极大简化使用不同 OS 的开发者之间的协作。任何正在经历 OS 级依赖地狱的开发者，都应该装上 Nix，看看 nix-shell 能不能点亮一整周。

> 💡 **译注**：Nix 能在这一层胜出，关键在于它把「安装」从「往系统里叠加状态」变成了「在 store 里选取一个不可变路径」。`/nix/store/<hash>-python-3.9.13` 这类路径由输入（源码、编译选项、全部依赖）的哈希决定，因此同一个包的多个版本可以并存、互不覆盖。这正是无状态配置的前提：所谓「切换版本」不是修改系统状态，而是换一个符号链接指向哪条路径。代价是 Nix 的学习曲线与生态覆盖——很多工具需要额外打包才能在 Nix 下正常工作，这也是作者在系统包层推荐 Nix、却没建议把操作系统也换成 NixOS 的原因。

### 操作系统

每个开发者软件栈的最底层是**操作系统**（OS），它包含若干子系统：

- 应用平台
- 文件管理
- 驱动
- 资源（处理器、内存等）管理

无状态地配置大多数开发者电脑上已安装的 OS 是不可能的，因此管理这一层最流行的做法是改用容器化的 guest OS 来托管开发环境。就本文而言，「guest OS」意味着每个环境彼此隔离，「容器化」意味着每个环境的规格说明可以被版本控制。

*有趣的事实：其实确实存在几个无状态 OS，只是还（尚）不流行。*[*NixOS*](https://nixos.org/guides/how-nix-works.html#nixos) *是一个完全由 Nix 包管理器管理的无状态 OS，而*[*Guix System*](https://guix.gnu.org/en/about/) *是 NixOS 的自由软件仿制品。爱冒险的开发者可能会爱上 NixOS，但它可能还（尚）不支持他们所有的开发工具开箱即用，主要原因是它的设计截然不同。*

[Docker](https://docs.docker.com/get-started/overview/) 一直是用来定义、构建和运行容器的最佳平台，自它发明了大部分容器概念与术语以来就是如此。虽然它用一个有状态的系统来描述构建步骤，但构建出的容器镜像是一个不可变制品，可以被声明式配置文件引用。

### 推荐做法

虽然让每一层都无状态自动化是最理想的，但你可以逐个引入新的自动化工具，渐进地升级你的环境。光 Nix 一项就是对项目的强力补充，光 chezmoi 一项也是开发者的友好助手。

另一方面，如果你想直接跳到完全自动化的环境，搭建并维护一个完全自动化的本地环境的最佳做法是这样：

- 构建环境时
  - 用 Docker 有状态地配置一个 guest OS
  - 用你 OS 的包管理器有状态地配置一些系统包
- 运行环境时
  - 用构建好的容器镜像无状态地配置一个容器
  - 用 Nix 无状态地配置大部分系统包
  - 用你所用语言的工具无状态地配置项目库
  - 用 chezmoi 无状态地配置个人设置

取决于你的用例，你可能想把其中一部分或全部无状态配置步骤挪进构建过程，把结果缓存到容器镜像层里。

下图把这个「构建时有状态、运行时无状态」的分界画在一起：

{{< figure src="/images/posts/cncf/218-local-env-as-code-is-it-possible-yet/02-build-vs-run.svg"
    caption="分界线左边是有状态的一次性构建动作（Docker、OS 包管理器），右边是每次启动时无状态重建的四层配置。" >}}

## 运行一个 IDE

有了上面这些工具，我们有多种方式可靠且可复现地配置本地环境。这个环境可以是一个最小且高性能的日常主力，同时与个人文件、消息应用、其他环境以及 Docker 本身隔离。但如何与跑在容器里的 IDE 交互并不那么显然，而这是必要的下一步（除非你选了 NixOS，它不需要容器）。

本地安装的 IDE 可以在本地使用，因为 IDE 本身就是自己的客户端；但大多数容器化 IDE 需要一个与 IDE 服务端分离的 IDE 客户端，以便在 OS 之间通信。这里有一些值得注意的 IDE 客户端，包括基于 Web 的（「在线 IDE」）和原生的（「混合 IDE」）：

### VS Code

VS Code 是一个流行的 IDE，也是第一个同时提供混合和在线方案的。

[Remote Development](https://code.visualstudio.com/docs/remote/remote-overview) 是一组第一方 VS Code 扩展，它（除其他功能外）允许把已有的 VS Code 安装当作混合 IDE 使用，连接到运行在某处的 VS Code 服务端。这个方案配置简单，但要求用户要么在容器里配置一个 VS Code 服务端，要么使用[容器扩展](https://code.visualstudio.com/docs/remote/containers)来托管整个开发环境。这是给那些想用本地 VS Code 当 IDE 客户端的独立开发者的工具。

另一种选择，[code-server](https://github.com/coder/code-server) 是一个第三方的 VS Code Web 服务端，它把 VS Code 客户端渲染成 Web 应用，作为在线 IDE 连接到 VS Code 服务端。这是一个灵活的在线方案，需要进阶的网站托管技能，但它不支持微软市场里的扩展。这是给那些想非本地使用 VS Code 的独立开发者的工具。

### JetBrains 系列 IDE

[Projector](https://lp.jetbrains.com/projector/) 是 JetBrains 系列 IDE（PyCharm、IntelliJ IDEA、PhpStorm 等）的第一方容器化方案。它允许你把任意 JetBrains IDE 当作在线 IDE 来运行，但由于 Projector 为 IDE 基于 Swing 的 GUI 实现了 HTML5 连接器，其 UX 与原生的应用不一致。

### 其他 IDE

[selkies-gstreamer](https://github.com/selkies-project/selkies-gstreamer) 是一个 DIY 容器化方案，用于在容器里运行任意兼容 Linux 的 IDE/GUI，并提供基于浏览器的界面。我们会在后面的章节讨论更宏观的 [Selkies](https://selkies.io/) 平台，因为它是一个很独特的方案；但这个独立组件对那些想运行某个没有自家容器化工具或 Web 前端的 IDE/GUI 的独立开发者来说是个强力工具。

### 规模化问题

这些方案都需要一点 Docker 折腾，但对独立开发者来说很棒。然而，要把它们部署并扩展去服务一个中型开发团队，就需要容器编排与网络方面的专业技能。为了按用户分配应用流式会话，配置一个性能良好、可扩展维护的 Kubernetes 集群并非易事；而分布式/远程团队可能需要在多个大洲上部署多个集群，这又增加了维护复杂度的维度。

## 扩展到服务你的团队

我们 [itopia](https://itopia.com/) 觉得这类自动化挑战对远程工作站团队来说比普通开发团队更有趣，因为大多数团队有比维护一个工作站集群更高的优先级。itopia 管理远程企业工作站已经将近十年，所以我们对于大型团队如何采用、扩展并维护以生产力为目标的环境有一些洞察。

### 面向大型团队的设计

关于远程工作站，大型团队有以下偏好：

- 可移植性：[基于浏览器的 IDE 客户端比 OS 原生 IDE 客户端更方便](https://thenewstack.io/are-cloud-based-ides-the-future-of-software-engineering/)。
- 性能：Web 应用应该把繁重的计算和网络都放在云端，而不是放在浏览器里，以避免资源瓶颈。
- 灵活性：所有 IDE 都应以与本地安装一致的 UX 被支持，以最小化迁移成本、最大化开发者效率。
- 安全：高安全性的终端对保护知识产权至关重要。
- 维护：对企业来说，全托管服务通常比自托管更务实，因为自托管需要细致入微的维护。
- 透明：开源技术比闭源技术更灵活、更安全、更可审计，这对 CTO 和系统管理员都重要。

我们惊讶地发现并不存在满足上述所有偏好的方案，这意味着团队不得不在某些方面妥协。浏览器渲染与原生 IDE 客户端（两者合起来覆盖了大多数方案）都需要把源码流式传输到所有开发者设备，对知识产权外泄几乎没有防护。像 [GitHub Codespaces](https://github.com/features/codespaces) 这样有明确主张的服务则不够灵活，只支持一种 IDE 和一套版本控制系统。有些方案把自托管作为安全与灵活性的升级，但那增加了维护劳动。

itopia Spaces 为团队和企业满足了所有这些条件；这里有一个免费的[试用](https://test-drive.itopia.space/)来证明这一点。可以看[我们开源的 itopia 托管镜像目录](https://github.com/itopia-inc/spaces-images)，既能了解可能性，也能作为你自定义镜像的起点。

核心技术是公开的，所以也请看看 [Selkies](https://selkies.io/)——我们[与 Google 合作](https://github.com/GoogleCloudPlatform/selkies)创建的[开源](https://github.com/selkies-project)云原生流式平台。如果你喜欢今天看到的东西，[加入我们的社区](https://discord.gg/byveDRm3Wv)，告诉我们你明天想看到什么！我们很喜欢看到有人在 Selkies 上构建，也希望一起培育出一个高质量的远程应用流式新标准。

看到最近在改善开发者环境方面取得了这么多进展，令人满足；想到几年后写代码的过程会是什么样，令人兴奋。但至少，开发者将能够可靠地配置符合自己需求的环境，而不必在每次项目变化——或者键盘旁边那杯水的角度变化——时，花一周时间手工敲命令、改文件。

---

## 总结

- **分层的可配置性不均衡，这是问题的根源。** 个人设置与项目库早已「即代码」，系统包靠 Nix 补上，操作系统层则必须靠容器化隔离；理解这条边界，比记某个工具的名字更重要。
- **有状态构建 + 无状态运行是最务实的折中。** Docker 构建与 OS 包安装是一次性的有状态动作，构建产物是镜像；运行时四层（镜像、Nix、语言包管理器、chezmoi）都可以无状态重建。想让结果更快，就把无状态步骤挪进构建阶段缓存成镜像层。
- **单人方案与团队方案的差距不在工具，在运维。** VS Code Remote、code-server、Projector、selkies-gstreamer 单人用都够了，但要服务中型团队就得维护多集群、按用户分流会话，还要解决源码始终要流到终端设备这个 IP 暴露面。
- **容易踩的坑：以为「声明式」等于「可复现」。** requirements.txt 是声明式的，但执行结果仍取决于环境变量与 OS 包；真正的可复现性来自「所有输入都被固定」，这也是 Nix 用哈希路径而不是版本号来标识包的原因。
- **一句话概括：** 「本地环境即代码」今天已经可以做到八成，剩下的两成是操作系统与硬件——而容器化就是用一层隔离把它们挡在声明式世界之外的办法。
