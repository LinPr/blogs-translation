# 如何用代码管理 Grafana 配置

> 原文标题：How to configure Grafana as code
> 原文链接：https://grafana.com/blog/how-to-configure-grafana-as-code/
> 发布日期：2020-02-27

---

## 核心要点

- 仪表盘多到一定数量后，维护成本会反超收益：配色不统一、改一个特性要动 50 个面板、每个人对同一张图的读法都不一样。
- Grafana 提供四条创建仪表盘的路径：UI、REST API、Terraform provider、以及直接写数据库；2020 年时还支持开箱即用的 file provisioning。
- file provisioning 是「代码化」的落点：让 Grafana 监视某个目录下的 JSON 文件，文件更新就自动加载为新版仪表盘，无需重启。
- JSON 本身不适合做模板，所以社区用 Jsonnet（JSON 的超集，输出仍是 JSON）来生成，代表性库是 Grafonnet。
- Jsonnet 真正好用的三个特性是函数、patch（在函数返回值上追加字段覆盖）和 import（拆文件、可配合 jsonnet-bundler 像 Go vendoring 一样拉库）。

## 导读

这篇是 FOSDEM 2020 一场演讲的整理稿，回答的问题是「仪表盘已经能画得很好看了，为什么还要把它当代码管」。两位讲者从痛点讲起——数量膨胀、风格分裂、批量改造困难——再落到 2020 年可用的工具链：Grafana 的 file provisioning 负责「文件即仪表盘」，Jsonnet 负责「生成 JSON 而不手写 JSON」，Grafonnet 提供可复用的构件。读完你会清楚这套组合各层负责什么、为什么单纯用 JSON 模板会卡住，以及演示里「两张仪表盘复用 99% 代码」是怎么做到的。

---

Grafana 的仪表盘能做很多事，但你知道把它当作代码来配置，还能多拿到多少东西吗？

这是 Grafana Labs 软件开发者 Malcolm Holmes 与 Inuits 开源顾问 Julien Pivotto 在最近 FOSDEM 2020 演讲中的主题。在演讲里，两人讨论了 [Grafonnet](https://github.com/grafana/grafonnet)（一个用来生成 Grafana 仪表盘的 [Jsonnet](http://jsonnet.org/) 库），分享了高效使用它的技巧，并讲解了如何用代码完全管理你的 Grafana 实例。

## 太多太多仪表盘了

Pivotto 开场先肯定了 [Grafana](https://grafana.com/oss/) 丰富的 UI——它让创建好看的仪表盘变得很容易。也正因为容易，你最终会想创建很多很多仪表盘；而仪表盘越多，你越能快速看懂基础设施里发生了什么。

他说，这一切看着都很美好，直到时间流逝，你要为偏好和目标互相冲突的一群人维护一套仪表盘；或者你陷入混乱，因为一张图用某种颜色表示错误，而新做的一张用了另一种颜色；又或者 Grafana 出了个新特性，你需要改 50 张仪表盘才能用上它。结果就是，确保仪表盘既能用又好看，不再是一件简单的事。

「这就是为什么你会想把仪表盘当作代码来用。」他说，并强调这件事对所有人都很重要——从开发者到运维——大家看同一张仪表盘时应该看到同样的东西、读出同样的含义、并且完全按你理解的方式去理解它。「而这非常难做到。」

Grafana 仪表盘可以[用很多种方式创建](https://grafana.com/blog/2020/08/25/3-tips-to-improve-your-grafana-dashboard-design/)：通过 Grafana UI、通过 Grafana 的 REST API、通过 Terraform provider，甚至直接写进 Grafana 数据库。

「但不止于此，如今 Grafana 开箱即支持 file provisioning。」Pivotto 解释道，「意思是你可以对 Grafana 说：'嘿，请去某个特定目录，把里面所有 JSON 文件都当作仪表盘加载进来。'而当你更新那些文件时，Grafana 会自动拾取并直接更新你的仪表盘——当你想用代码写仪表盘、并让它们与文件内容保持一致时，这真的很好用。」

由于 Grafana 仪表盘面板里的一切都是 JSON，这件事相当容易。但 Pivotto 说 JSON 本身「毫无乐趣」，因为用传统模板系统去做模板化非常困难。

> 💡 **译注**：这里说的「JSON 不好模板化」不是口味问题，而是结构问题：JSON 没有变量、没有函数、没有 import，想复用一段面板定义只能靠字符串拼接或者外部脚本。而仪表盘恰恰是高度重复的——同一类面板在几十张图里出现，只有查询和数据源不同。Jsonnet 的定位就是补上这一层：它本身是 JSON 的超集，所以任何合法 JSON 都是合法的 Jsonnet，迁移可以从「原样贴进去」开始，而不是推倒重写。

## Jsonnet 登场

Holmes 以自己的部分开场，抛出一个问题：「我们能对此做点什么？」

接着他提出了一种更好的处理 JSON 的方式：用一种叫 Jsonnet 的语言，它是 JSON 的超集（也被用来向 Kubernetes 部署资源）。执行 Jsonnet 脚本的最终结果就是 JSON。

「Jsonnet 有很多很多语言特性，让人用起来很愉快，生成 JSON、和别人协作生成 JSON 都很顺手。」他说。

```jsonnet
// Line comment
/* Block comment */

// a local variable (not exported)
local greeting = "hello world!";

// the exported/returned object
{
  foo: "bar", // string
  bar: 5, // int
  baz: false, // bool
  list: [1,2,3], // array
  // object
  dict: {
    nested: greeting, // using the local
  },
  hidden:: "incognito!" // an unexported field
}
```

用上面的例子，他指出：

- 你定义了一个局部变量，之后可以引用同一个局部变量。
- 你能享受「好用的语法糖」，不必到处写引号。
- 双冒号语法表示 `hidden` 在程序的其他地方仍可用，但不会出现在最终 JSON 输出里。

## 这门语言的几个侧面

Holmes 着重讲了 Jsonnet 三个让它与众不同的侧面。

### 函数

他说，在这个被截断、简化过的例子里，你定义了一个新函数 `dashboard()`，带 `title` 和 `uid` 两个参数。「所以你可以想象，如果这个 dashboard JSON 长得多，我们就有可能把全部内容封装进一条非常非常简单的命令里。」

```jsonnet
dashboard: new(title, uid):: {
  title: title,
  [if uid != '' then 'uid']: uid,
  panels: [],
  schemaVersion:20,
},
```

调用它并求值，得到的是：

```jsonnet
dashboard.new('super dash', 'my-dash');
```

```json
{
  "title": "super dash",
  "uid": "my-dash",
  "Panels": [],
  "schemaVersion":20
}
```

问题在于，上面的例子里 `schemaVersion` 是硬编码的。所以如果你想创建一个用 `schemaVersion:22` 而不是 `schemaVersion:20` 的仪表盘，`dashboard` 函数并没有把这一点暴露出来。

### Patch

为了解决这个问题，Jsonnet 提供了 patch 的概念。你调用自己的 Jsonnet 函数，然后在其后追加一段 JSON，它就简单地加上——或者说覆盖——`schemaVersion`，像这样：

```jsonnet
dashboard: {
  new(title, uid): { ... }
}

dashboard.new( ... ) + {
  schemaVersion: 22,
}
```

```json
{
  "title": "super dash",
  "uid": "my-dash",
  "Panels": [],
  "schemaVersion":22
}
```

Holmes 说这一小段代码「极其强大」。「它让你可以拥有一个函数，说'这是我们觉得你会需要的东西。哦，但如果有我们没想到的东西，嘿，没关系，你仍然可以扩展它。'」

### Import

你不仅能创建函数，还能把这些函数放进文件里。

在上面的例子里，Holmes 演示了把一个新函数放进名为 `dashboard.libsonnet` 的文件。然后在 `main.jsonnet` 里，他把这个 dashboard 文件加载进一个名为 `dashboard` 的局部变量，并调用它的 `new()` 方法。最后他加上 `schemaVersion: 22`，得到了完全相同的最终 JSON。

```jsonnet
// dashboard.libsonnet
{
  new(title, uid):: {
    title: title,
    [if uid != '' then 'uid']: uid,
    panels: [],
    schemaVersion:20,
  },
}

// main.jsonnet
local dashboard = import 'dashboard.libsonnet';
deployment.new( ... ) + {
  schemaVersion: 22,
}
```

「所以现在我们把脚本拆成了多个文件。」他说，「既然我们有了创建仪表盘的能力，可能会发现——我们可能有上百个这样的脚本来生成我们那许许多多的仪表盘。」

再进一步，Jsonnet 有一个叫 Jsonnet bundler 的工具，Holmes 说它「有点像 golang 里的 vendoring。它能从 GitHub 或类似地方把一个 Jsonnet 库拉下来，这样你就能公开地和其他人围绕你的仪表盘和资源协作，协作效率会高很多。」

### 开箱可用的库

有两个现成好用的库：

- <https://github.com/grafana/grafonnet>
- <https://github.com/grafana/jsonnet-libs/tree/master/grafana-builder>

其中最知名的是 Grafonnet（Holmes 和 Pivotto 在演示里用的就是它），它是一个非常简单的库，提供最基础的东西：创建仪表盘、创建面板、创建 single stat 面板，等等。

## 演示

两人接着做了一次快速演示。

在演示里，他们创建了两张非常简单、可复用的仪表盘，以及可复用的面板和可复用的 override——而且它们看起来完全一样。

「两张仪表盘之间我们复用了 99% 的代码。」Pivotto 说，「所以如果你设计一次、想让多个团队复用它，即使你开始加颜色——比如我想用红色表示已用空间、绿色表示空闲空间——你也可以套用到任何类型的指标上，以完全一致的方式展示同样的东西。」

![代码化链路：Jsonnet/Grafonnet 源码经 jsonnet 求值成 JSON，写进 Grafana 的 provisioning 目录，由 file provisioning 自动加载为仪表盘——更新文件即更新仪表盘，无需重启。](/images/posts/grafana/356-how-to-configure-grafana-as-code/01-jsonnet-flow.svg)

## 未来

Holmes 说，Grafana Labs 内部有过不少关于如何把 Grafana 实例的代码化管理做得更好的讨论。他们相信这里面潜力很大，讨论也催生了很多想法，比如：如果 Grafana 本身具备原生 Jsonnet 能力，你就不需要先跑 Jsonnet 生成 JSON，而是直接把 Jsonnet 交给它，会怎样？

「围绕这能怎么交互，有各种各样有意思的想法。」他解释道——而且可能真的很简单。你的应用本来就在源码控制里，这样一来，我们就可以有预打包的应用，把代码、仪表盘和监控配置都嵌在一起。这样仪表盘（以及随之而来的一切）就会和你的其他代码以同样的方式流转。这一点尤其有用，因为人们喜欢把仪表盘放在版本控制里，并像其他代码一样把集成放进 CI/CD pipeline。

Grafonnet 是一个开源项目，Holmes 说在未来一年左右，他预计这个库的发展会加速。

*[Grafana Cloud](https://grafana.com/products/cloud/)* *是上手仪表盘、指标、日志和链路追踪最简单的方式。我们有慷慨的永久免费方案，也有适配各种使用场景的付费方案。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user)!*

## 总结

- **「仪表盘即代码」解决的是规模化后的三个病**：风格漂移、批量改造、以及「同一张图不同人读出不同含义」。这三件事在只有五张图时不成立，在五十张时就成了日常。
- **file provisioning 是这套方案的地基**：它把「仪表盘」和「磁盘上的 JSON 文件」绑定，文件更新即生效。没有它，Jsonnet 生成的 JSON 还得靠 API 或 UI 手工导入，CI/CD 就断了。
- **JSON 负责存储形态，Jsonnet 负责表达**：前者是 Grafana 能吃的格式，后者提供变量、函数、import、patch 这些让复用成为可能的东西。理解这个分层，就不会纠结「为什么不能直接写 JSON」。
- **patch（`+:` 与函数返回值叠加）是最容易被低估的特性**：它让「库提供 90% 的默认值、使用方补 10% 的差异」这种模式成立，而不需要把库改成参数爆炸的样子。
- **注意时间边界**：这是 2020 年的实践，当时 Terraform provider 与 file provisioning 并存，Jsonnet 原生支持还只是设想；今天选型时要把 Grafana 官方的 as-code 生态（Terraform、Grafana Foundation SDK 等）一并纳入比较。
- 一句话：把仪表盘从「在 UI 里点出来的产物」变成「可 review、可复用、可回滚的源码」，是这套工具链唯一真正想卖的东西。
