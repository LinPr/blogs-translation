# 为 Kubecolor 添加色盲主题，让 Kubernetes 更包容

> 原文标题：Adding color-blind themes to Kubecolor to make Kubernetes more inclusive
> 原文链接：https://www.cncf.io/blog/2024/05/06/adding-color-blind-themes-to-kubecolor-to-make-kubernetes-more-inclusive/
> 发布日期：2024-05-06
> 原文作者：Sebastian "Prune" Thomas

---

## 核心要点

- `kubecolor` **v0.3.0** 起支持自定义配色方案与主题，可完全重写每一个字段的颜色、背景与修饰符。
- 新增 6 个色盲主题：`protanopia` / `deuteranopia` / `tritanopia` 各配 `dark` 与 `light` 两套，开箱即用。
- 平均 **每 12 名男性中就有 1 人**、**每 200 名女性中就有 1 人**存在某种形式的色盲，比例远高于开发者通常的估计。
- 原有 `dark` 主题只用了 6 种颜色，色盲用户在其中会丢失大部分颜色信息，甚至不如用原生 `kubectl`。
- 优化思路不是「换一套更好看的颜色」，而是提高**对比度**、加 `bold`、把 `error` 反转成红底白字，让颜色不再是唯一的信息通道。
- 主题可直接用 `KUBECOLOR_PRESET` 环境变量或 `~/.kube/color.yaml` 配置文件启用。

## 导读

这是一篇工具作者的第一人称记录：为什么要在 `kubecolor` 里专门做一套色盲主题，以及这套主题是怎么被「设计」出来的。作者并非色盲人士，他的方法是借色觉模拟工具（Cromatic Vision Simulator）观察现有配色在三种色盲类型下的样子，发现原本靠红绿区分成功与失败的方案几乎完全失效，于是改用高对比度与文字修饰符来补足。文中还顺带把 `kubecolor` 的主题机制讲清楚了——环境变量、配置文件、字段路径三者的对应关系。读完你会知道怎么给自己（或同事）选一套主题，也知道哪些「无障碍」细节是纯颜色无法解决的。

---

[Kubecolor](https://github.com/kubecolor/kubecolor) 是 `kubectl` 命令之上的一层薄封装，为输出加上颜色。

2022 年原作者不再活跃时，我克隆了这个项目并开始维护它。

KubeColor 能重排大多数 `kubectl` 命令的输出，加上颜色和层次。它让输出变得*好读太多*了，以至于我至今不明白为什么它没有被更广泛地使用。我其实在巴黎举办的 KubeCon Cloud Native Reject Europe 2024 上[做过一个闪电演讲](https://www.youtube.com/live/PWZJzjB7vso?si=CvfnmmdSZP3txENZ&t=32723)介绍它，如果你想看视频版的话。

社区里呼声最高、在之前的项目中也讨论过很久的功能之一，就是能够自定义 KubeColor 使用的配色主题。

实际上，我最初克隆这个项目时，就应用过一个补丁，全局地更换了颜色，让整体不那么花哨、更接近标准配色，并限制在一个更小的颜色集合里。有人立刻开始抱怨，但人们反正总是会抱怨的。

从 **0.3.0 版本**起，`kubecolor` 支持自定义配色方案和主题了，这要归功于另一位主要贡献者 [AppleJag](https://github.com/applejag)，一位非常有才华的（Go）开发者。Jag，这个项目上你给的帮助我怎么感谢都不够。

## 问题在哪？

默认情况下 `kubecolor` 使用你终端配置里的那套颜色，所以它一直是可以配置的。只要换掉终端的主题，就能把颜色调成你需要的样子！

但除了默认颜色之外，有些人还想把某些特定字段用不同的方式着色，或者用更多颜色来进一步区分不同的东西。

## 但还有更多……

根据[这篇文章](https://enchroma.com/blogs/beyond-color/interesting-facts-about-color-blindness)的说法，**每 12 名男性中就有 1 人**存在某种形式的**色盲**（或色觉障碍）。女性的比例稍低，大约是每 200 人中有 1 人，但这仍然是个很大的数字！（不同网站给出的数字可能不一样……）

想了解更多可以看[维基百科](https://en.wikipedia.org/wiki/Color_blindness)页面，关于这个话题还有大量其他站点。然而，这通常不是我们会立刻想到的事情。

举个例子，看看[我的博客](https://piratemakers.ca/posts/)，那种低对比度的灰色配色，你就会明白色盲当时并不是我主要关心的事。

而且，当我们想到包容性时，通常想到的是性别和肤色；当我们想到无障碍时，通常想到的是行动障碍、听障和视障。

**色盲**通常不会被提及，也不会被照顾到。[CNCF 网站本身](https://contribute.cncf.io/accessibility/)也没有直接提到它。`Accessibility` 分区里唯一的 TAG（Technical Advisory Group，技术咨询组）[关注的是听力问题](https://contribute.cncf.io/accessibility/deaf-and-hard-of-hearing/)。

也许是因为带着色盲生活相对容易一些，也许是因为人们出于羞耻而不谈它，但它仍然是一个真实的问题，而且涉及的人数远超我一直以来的想象。

请注意，我不是在把这些议题互相比较高低，也不是要代替受影响的人发声。我自己并没有相关障碍，我只是想给包容性多打一束光。

## 那该怎么办？

`kubecolor` 一有了主题功能，我就开始考虑为不同类型的色盲添加一个或多个配色主题。

我脑子里冒出的第一个问题是：

> 用 `green` 表示好的事情（成功）、用 `red` 表示坏的事情（错误）是相当普遍的惯例。但对色盲人士来说，有没有对应的通用模式？

嗯，到现在我也没有答案。但在寻找答案的过程中，我学到了几件事：

- 颜色很重要，但 `contrast`（对比度）同样重要
- 还有 **bold** 和 *italic* 这类修饰符，可以帮助更好地区分不同的东西
- 通常更好的做法是加上文字说明状态，而不是只依赖颜色。这一点我们这里不成问题，因为我们是在一段本就有表达力的文本*之上*加颜色。
- 也许我根本不该提供主题，让每个人自己搭自己的

## 理解 KubeColor 的主题

多亏了 Jag，`kubecolor` 现在可以处理[多种定义颜色的方式](https://github.com/kubecolor/kubecolor/blob/main/README.md#color-theme)。

简而言之：

- 使用普通的**颜色名**（比如 red、blue）会沿用你 `terminal` 应用主题里定义的颜色。`white` 可能是白色，也可能不是，但*如果*你已经有一套为色盲准备的主题，那你可能什么都不用改。
- 使用 HEX、RGB 等其他定义方式，就可以用上终端主题之外的自定义颜色。
- 使用 `bg=` 或 `fg=` 可以改变背景色或前景（文字）色。
- 可以使用任意 `modifiers`，比如 **bold**、*italic* 等，进一步调节每个字段的可见性。
- 借助各种 `KUBECOLOR_THEME_*` 环境变量，可以针对「每一个」字段完全自定义输出，取决于你调用 `kubectl` 时用的原始命令（比如 `get` 或 `describe`）。
- 可以把主题写成文件，从而也便于分享：创建 `~/.kube/color.yaml` 即可（在 OSX 和 Linux 上是这个路径，Windows 上可能不同）。格式后面再讲，继续往下读。
- `kubecolor` 内置了默认主题，深浅两套都有：
  - dark
  - light
  - pre-0.0.21-dark：原项目使用的旧配色方案
  - pre-0.0.21-light

每个基础主题的内容可以在代码里的 [config/theme.go](https://github.com/kubecolor/kubecolor/blob/main/config/theme.go#L15) 文件里看到。

下图是 `kubecolor` 的处理链路：它并不改变 `kubectl` 的输出内容，只是在文本之上叠加一层「字段 → 颜色」的映射，因此换主题只是换映射表，与命令本身无关。

{{< figure src="/images/posts/cncf/808-adding-color-blind-themes-to-kubecolor-to-make-kubernetes-more-inclusive/01-color-pipeline.svg"
    caption="kubecolor 的着色链路：kubectl 的纯文本输出被识别成字段，主题把字段映射成 ANSI 转义序列，最终由终端渲染。色盲主题改的只是中间这张映射表。" >}}

## 如何构建主题

前面说过，你可以用 `KUBECOLOR_THEME_*` 环境变量，或者在 `~/.kube/color.yaml` 文件里创建自己的主题。

### 使用环境变量

最简单的做法是看文档 <https://github.com/kubecolor/kubecolor/blob/main/README.md#color-theme>，然后动手试。

无论哪种方式，你都得先通过 `KUBECOLOR_PRESET` 选一个 `base` 主题，再覆盖其中一些颜色。例如，你可以把所有 `running` 状态的 Pod 改成蓝色：

```bash
KUBECOLOR_THEME_BASE_SUCCESS=blue KUBECOLOR_PRESET=dark kubecolor get pods -o wide
```

### 使用配置文件

创建 `~/.kube/color.yaml` 文件，写入类似这样的内容：

```yaml
preset: dark
theme:
  table:
    header: fg=red:bold:bg=blue
```

所以基本规律是：把环境变量名最后那部分拿出来，嵌进配置层级里。

以 `KUBECOLOR_THEME_STATUS_ERROR` 为例，去掉 `KUBECOLOR` 部分，最终路径就是 `theme.status.error`，于是要把出错的 Pod 显示成粉色，可以这样写：

```yaml
preset: dark
theme:
  table:
    header: fg=red:bold:bg=blue
  status:
    error: pink
```

## 色盲主题

首先我要明确声明：我本人没有任何色觉障碍，我在这里尝试做的事情基于我读到的文章，以及与一些色盲人士的交流。我这边没有任何科学性的工作。

这个想法是提供一个开箱即用的方案，去帮助有色盲的人。结果也许并不完美，甚至未必有用，我不承担任何责任。这是尽力而为的成果，是开源的。请多包涵。

做了一些调研之后，我找到了 [Cromatic Vision Simulator 网站](https://asada.website/webCVS/index.html)，它允许你载入一张图片，然后用四联视图看到不同色盲类型的人可能会看到什么。

简单来说，如果我上传一张前面截取的 `k get pods -o wide` 命令输出图，就能检查它在 `dark` 主题下的观感：

- 正常视图
- Protanopia（红色盲）视图
- deuteranopia（绿色盲）视图
- tritanopia（蓝色盲）视图

现在我想大家都理解了 `dark` 主题当前配色方案的问题：任何有障碍的人都会丢失大部分颜色信息。到这一步，还不如直接用朴素的 `kubectl` 命令……

于是我测试了一些色相上的渐变序列，想找出一个至少在大多数情况下都能用的调色板：

色盲并不只是看不见绿色或红色，感知到的色相范围也受到相当大的限制。所以对红色盲来说，从绿到红这整段——在正常人眼里颜色是缓慢变化的——在他们看来几乎是同一种棕黄色。

我的最终结论是：似乎可以做出一个主题，帮助更好地分辨内容。我们这里需要的是不同的色相，用来区分（主要是）好与坏两种处境，以及在表格里做颜色循环。

借助 [Observable HQ 网站](https://observablehq.com/@d3/color-schemes)，我用 `discrete 10` 方案把彩虹切成 10 种可用颜色：

- `#23171b`
- `#4860e6`
- `#2aabee`
- `#2ee5ae`
- `#6afd6a`
- `#c0ee3d`
- `#feb927`
- `#fe6e1a`
- `#c2270a`
- `#900c00`

渲染出来是这样：

`dark` 主题只用了 6 种颜色（其实是 5 种，其中一种是深色主题下的默认白色，浅色主题下则是黑色）。于是我的选择是：

| 终端颜色 | 匹配颜色 | protanopia | deuteranopia | tritanopia |
| --- | --- | --- | --- | --- |
| `yellow` | `#feb927` | `#f9bb27` | `#fbbc23` | `#ffacb6` |
| `magenta` | `#4860e6` | `#a77fe5` | `#888ee4` | `#257e7d` |
| `green` | `#6afd6a` | `#fee16c` | `#fee16c` | `#fee16c` |
| `red` | `#c2270a` | `#bb8b16` | `#936a15` | `#ff6579` |
| `cyan` | `#2aabee` | `#34adee` | `#22afef` | `#34b4b5` |
| Null color（偏白） | `#2ee5ae` | `#e8d0b0` | `#c6beb3` | `#4ddfe0` |

我还给 `success` 用了 `bold`，并实际把 `error` 反转了，让背景变成 `red`、文字变成白色。在可用颜色受限的情况下，高对比度通常是个好帮手。

结果看起来在各种情况下都能基本正常工作：

### 使用这些主题

最后，除了前面提到的那 4 个主题之外，如果你受色盲影响，现在还可以使用这些新主题：

- protanopia-dark
- protanopia-light
- deuteranopia-dark
- deuteranopia-light
- tritanopia-dark
- tritanopia-light

只要像这样设置环境变量：

```bash
KUBECOLOR_PRESET=protanopia-dark kubecolor get pods
```

或者：

```bash
export KUBECOLOR_PRESET=protanopia-dark
kubecolor get pods
```

也可以在配置文件 `~/.kube/color.yaml` 里设置：

```yaml
preset: protanopia-dark
```

### 更新主题

这些主题基本上还是第一版，仍在打磨中，如果你觉得现有主题可以改进，欢迎留言并[提 issue](https://github.com/kubecolor/kubecolor/issues)。

另外，你也可以从修改现有主题开始创建自己的主题，然后通过 `issue` 或 `Pull Request` 分享出来。

从原始主题文件出发，往 `~/.kube/color.yaml` 里加更多定制即可：

```yaml
preset: protanopia-dark
theme:
  base:
    key:
       - fg=#feb927
       - fg=white
    info:
    primary: fg=#4860e6
    secondary: fg=#2aabee
    success: fg=#6afd6a:bold
    warning: fg=#feb927
    danger: fg=white:bg=#c2270a
    muted: fg=#feb927
  options:
    flag: fg=#feb927
  table:
    header: fg=white:bold:bg=#2aabee
  status:
    error: fg=white:bg=#c2270a
```

注意，目前 protanopia、deuteranopia、tritanopia 三套主题是完全一样的。所以在你反馈时，请说明你的具体情况，这样我们才能把主题按不同人群分别调整，更好地适配各种不同的处境。

我建议你按自己的障碍类型设置默认主题，这样能享受到后续的改进。

> 💡 **译注**：这里的关键取舍是「一种颜色能不能承载两种含义」。默认主题把「红 = 失败、绿 = 成功」当作唯一信号，一旦用户的视锥细胞缺失对应通道，这条信息就整个消失了；而 `bold`、`bg=` 反转、以及 `describe` 里本就存在的文字状态是**冗余通道**，色觉受损时依然可读。这也是无障碍设计里常说的「不要用颜色作为唯一的信息载体」——不是不用颜色，而是不要只靠颜色。

## 小结

下次你看到同事的屏幕上是些奇怪的颜色，别笑也别拿来开玩笑，这个人很可能正受某种色盲困扰。不如直接告诉他，KubeColor 现在可以是他的朋友。

更糟的是，下次你看到有人还在用单色的 `kubectl`，*一定*要劝他去看看 [Kubecolor](https://github.com/kubecolor/kubecolor)！

我们在这个功能上投入了很多精力。我们真心希望它能帮到一些人，让 Kubernetes 更包容。如果没帮上，那至少也是一段不错的旅程。

该功能已在 [Kubecolor v0.3.0](https://github.com/kubecolor/kubecolor/releases/tag/v0.3.0) 中提供，现在就可以用！

---

## 总结

- **问题不是审美，是通道缺失**：默认主题把语义全压在红/绿两个色相上，色觉障碍用户直接丢失「成功 / 失败」这条主信息，此时花哨的着色反而是负收益。
- **解决手段是冗余编码**：提高对比度、`success` 加 `bold`、`error` 改为红底白字，让状态在颜色之外还有第二种可读特征。
- **主题机制很轻**：`KUBECOLOR_PRESET` 选基底，`KUBECOLOR_THEME_*` 环境变量或 `~/.kube/color.yaml` 覆盖单个字段，配置文件路径就是把 `KUBECOLOR_THEME_` 之后的部分按小写嵌进 `theme:` 层级。
- **颜色名与字面值的区别要记住**：写 `blue` 是「用终端主题里的 blue」，写 `#4860e6` 才是「用这个确切颜色」。想让主题脱离终端配置独立成立，就得用字面值。
- **边界要诚实**：作者明确说明这套主题基于阅读与他人反馈、没有科学验证，三套色盲主题当前内容相同，需要按用户实际类型继续分化和调整。

一句话概括：给终端加上「不只靠颜色」的表达能力，比换一套更好看的配色更重要。
