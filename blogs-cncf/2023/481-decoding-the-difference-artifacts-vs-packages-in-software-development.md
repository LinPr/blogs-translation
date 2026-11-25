# 辨析：软件开发中的 artifact 与 package

> 原文标题：Decoding the difference: artifacts vs packages in software development
> 原文链接：https://www.cncf.io/blog/2023/08/10/decoding-the-difference-artifacts-vs-packages-in-software-development/
> 发布日期：2023-08-10
> 原文作者：Andrea Saez

---

## 核心要点

- **所有 package 都是 artifact，但并非所有 artifact 都是 package**——这是区分两者的唯一判据，其余差异都由它派生。
- artifact 指开发流程中任何一步产出的文件或文件集合，编译器吐出的二进制、构建出的 Docker 镜像、一份 PDF 都算。
- package 是 artifact 的一个**子集**，额外带上了「解析依赖 + 正确安装」所需的元数据，通常还有版本号，因此可以作为一个单位分发。
- 区分二者的实际价值在于管理策略：你可以把所有 artifact 都存进仓库留存，但只把其中的 package 分发给用户和开发者。
- 工具选型也取决于这个区分：有些工具面向通用 artifact 管理，有些专门面向 package 管理，混用会白费力气。

## 导读

「artifact」和「package」在日常交流中经常被当成同义词，但它们的边界其实很清晰，而且这个边界会直接影响你怎么设计制品管理流程和选工具。Andrea Saez 用很短的篇幅把这件事讲透：先分别定义两者并各举三类实例（库、编译产物、Docker 镜像 vs JAR、Wheel/Gem/NPM/NuGet），再用「所有 package 都是 artifact，反之不然」这条包含关系收束，最后说明这个区分对存储与分发策略、工具选型意味着什么。文章来自 Cloudsmith（一家制品管理厂商）的博客，末尾带了一段自家产品的说明，读的时候注意区分客观结论与厂商立场。

---

「Artifact」和「package」经常被混用，但两者有明确的区别。理解它们各自扮演的角色，通过实际例子掌握区别，并弄清为什么这个区分对有效的软件管理与分发至关重要。

在软件开发的语境里，「[artifact](https://cloudsmith.com/blog/ten-awesome-benefits-of-package-management-and-why-you-need-it/)」（产物）和「[package](https://cloudsmith.com/blog/private-package-repositories-part-1/)」（包）这两个词经常被互换使用，尽管它们确实含义不同。这两个词常常造成困惑，但理解它们的差异能让你更有效地管理软件开发流程，并在工具和流程上做出更明智的决策。

## 什么是 artifact？

Artifact 是一个宽泛的术语，指任何作为某个流程的结果而产生的文件或文件集合。可以把 artifact 理解为软件开发生命周期中**摸得着的产出**。它们的形态极其多样：编译后的源代码、库、可执行文件、配置文件等等。

Artifact 是软件项目的构建块。它们是开发流程中每一步的具象结果，每一个都在最终产品中扮演关键角色。没有这些 artifact，你的工作就没有任何记录，追踪进度、排查问题、有效协作都会变得困难。

Artifact 的几种典型类型：

- **库（Libraries）**：库被设计为由其他程序使用，在程序运行时被加载进来。它们让代码可以模块化、可复用、高效。开发者不必为每个新项目从零重写相同的代码，而是可以用库来复用那些完成通用任务的代码。
- **编译后的二进制（Compiled Binaries）**：源代码写完之后，通常会被编译成机器可以读取和执行的格式。这些编译产物又叫二进制文件，是很多编程语言里至关重要的 artifact 类型。例如在 Java 中，源文件（`.java`）被编译成字节码文件（`.class`），由 Java 虚拟机（JVM）执行；在 C++ 中，源文件（`.cpp`）被编译成可执行文件（Windows 上是 `.exe`，Unix/Linux 上没有扩展名），可以直接在对应的操作系统上运行。
- **Docker 镜像（Docker Images）**：在容器化的世界里，Docker 镜像已经成为非常重要的一类 artifact。Docker 镜像是一个轻量级的可执行单元，包含运行某段软件所需的全部组件。Docker 镜像由 Dockerfile 和一个「上下文」（context，即提供应用源代码与其他资源的一组文件）构建而成。构建完成后，Docker 镜像存放在 Docker registry 中，可以被任何装有 Docker 的主机拉取并运行。这让 Docker 镜像成为一类极其灵活、可移植的 artifact，在不同环境和平台之间保持一致的行为。

## 什么是 package？

现在说说 package。Package 是 artifact 中一个特定的类型，它除了代码之外，还包含「解析依赖并正确安装」所需的元数据。Package 就像一个包装妥当的礼盒，里面既有你需要的东西（编译后的代码），也有一张说明书（元数据）告诉你如何使用。

Package 的例子包括 Java 的 JAR 文件、Python 的 Wheel 或 Egg 文件、Ruby 的 Gem、Node.js 的 NPM 包，以及 .NET 的 NuGet 包。Package 通常带版本号，可以作为一个单位分发，这让它成为软件分发与部署必不可少的工具。

> 💡 **译注**：为什么「元数据」是这两者的分水岭？因为安装一个 package 是一个**求解过程**：包管理器要读出依赖清单，在同一版本约束下算出一组可共存的版本，再从仓库里把这一组都拉下来。裸 artifact（比如一个 `.class` 文件或一份 PDF）不携带任何约束信息，包管理器无从下手，只能由人手工摆放——这正是「能分发」与「能自动安装」的区别所在。

## Artifact 与 Package 的区别

那么 artifact 和 package 到底差在哪？关键在于：**所有 package 都是 artifact，但并非所有 artifact 都是 package。**

可以这样理解：artifact 是软件开发流程的任何产出，这是一个宽泛的说法，涵盖你工作的全部具象产品。而 package 是 artifact 中一个为**分发**而设计的特定类型。它像是 artifact 的一个子集，外加一些额外特性，使它适合被共享和部署。

Package 不仅包含代码（代码本身也是一种 artifact），还包含描述「如何安装与使用」的元数据。这些元数据可以包括该包的依赖信息、版本，以及其他有助于管理其安装与使用的细节。

换句话说，package 是 artifact 的一种更专门化的形态：它是一个被「打包」（packaged，名字由此而来）过的 artifact，附带了分发与部署所需的全部信息。

{{< figure src="/images/posts/cncf/481-decoding-the-difference-artifacts-vs-packages-in-software-development/01-artifact-vs-package.svg"
    caption="Artifact 是全集，package 是其子集：判据不是「是不是构建产物」，而是「是否自带依赖与安装元数据、能否作为单位分发」。" >}}

## 为什么理解这个区别很重要

理解 artifact 与 package 的区别不只是语义问题，它对「如何管理和分发软件」有实际影响。

当我们明白「所有 package 都是 artifact，但并非所有 artifact 都是 package」之后，就能对如何管理开发流程做出更明智的决策。例如，我们可以决定把所有 artifact 都存进仓库留存，但只把其中的一部分（也就是 package）分发给用户或其他开发者。

更进一步，理解这个区别能帮我们为任务选对工具。有些工具面向通用 artifact 管理，另一些则专门为 package 管理而设计。搞清楚手上的东西是 artifact 还是 package，我们才能选出最合适的工具并有效使用它。

Cloudsmith 同时支持 artifact 和 package，包括 RAW 文件、zip、PDF 以及开源 package。上传到 Cloudsmith 之后，我们再控制向开发者、服务器或外部客户的分发。我们的首要使命是让用户的软件及相关数据 100% 收敛在 Cloudsmith 之内，保障所有人安全。

## 结论

Artifact 与 package 之间的区别看起来很小，但它对我们管理和分发软件的方式可能有重大影响。理解这些细微之处，我们才能把工具和流程用到极致，最终交付更好的软件。

请记住：artifact 是软件开发流程的任何产出，而 package 是为分发而设计的一类特定 artifact。所有 package 都是 artifact，但并非所有 artifact 都是 package。这个区分对有效的软件管理与分发至关重要。

在你继续软件开发之旅时，把这个区分放在心上。用它来指导你的决策，帮你选出符合需求的工具。并且记住，理解术语只是第一步，真正的魔力发生在你把这份认知投入实践的时候。Happy coding！

## 总结

1. **判据只有一条：** 是否为分发而设计、是否自带依赖与安装元数据。满足就是 package，不满足就是普通 artifact。
2. **包含关系不要记反：** artifact ⊃ package。把两者当成对立概念是最常见的误读。
3. **管理策略可以分层：** 所有 artifact 都留存（便于追溯与排障），只有 package 对外分发。
4. **工具选型跟着走：** 通用 artifact 仓库与 package 仓库的能力侧重点不同，先分类再选型。
5. **留意立场：** 本文出自制品管理厂商，结论（包含关系、分层管理）是通用的，末段产品说明则属于厂商自我介绍。
