# 走进 Grafana Labs 技术文档工程师的日常

> 原文标题：An Inside Look at the Life of a Technical Writer at Grafana Labs
> 原文链接：https://grafana.com/blog/an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs/
> 发布日期：2020-02-21

---

## 核心要点

- 一次「顺手验证一下插件安装」的简单任务，在 Windows 上暴露出两个真实的文档缺口：安装插件需要管理员权限的 PowerShell，以及安装输出里给的 `service grafana-server restart` 是 Linux 命令。
- Windows 上直接运行安装会报 `Failed to extract plugin archive ... Permission denied`；同一份命令用管理员身份打开 PowerShell 才成功。
- `grafana-cli` 的插件安装文档里塞了大量 reference 性质的 CLI 命令，而它本该是一篇 task 文档。
- 顺藤摸瓜发现 `grafana-cli --help` 输出里的 Global Options 等若干命令根本没有文档。
- 所有修补最终落在 [PR #21179](https://github.com/grafana/grafana/pull/21179)；安装输出给出错误平台命令的问题由 [issue #20983](https://github.com/grafana/grafana/issues/20983) 跟踪，预计在 Grafana 6.7 修正。

## 导读

这是一篇第一人称的文档工程师工作手记，讲的是「验证文档」如何从五分钟的小事变成一场考古。作者本来只想在 Windows 和 Linux 上各装一个插件，结果连撞两堵墙：权限问题（文档没写）和平台命令问题（安装程序自己给错了）。更麻烦的是，等她回去补文档时，发现那一页本身就放错了内容类型。这篇的价值不在技术细节，而在于它展示了文档缺陷是怎么被真实用户撞出来的——以及一个文档工程师面对「顺手就能修」和「根子上的分类错了」时的实际选择。

---

人们总觉得技术文档很无聊，但有时候[给软件写文档](https://grafana.com/blog/2020/01/15/everything-you-need-to-know-about-the-grafana-prometheus-gitlab-integration/?pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text)本身就是一场冒险。

这不是「哇，拿到我的剑和盾，冒险开始！」那种冒险。不，它更像是沿着一条小路悠闲地走向一个陌生又熟悉的目的地，然后脚下的地面突然裂开。当你往深处坠落时，才意识到自己即将经历一场冒险。

我是 Grafana Labs 的一名技术文档工程师。写、编辑、以及总体上改进[技术文档](https://grafana.com/docs/grafana/latest/?pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text)就是我的谋生方式。（不过写点刻薄的博客算是个有趣的爱好。）

所以当时的我，正在自己的 [Windows 机器](https://grafana.com/docs/grafana/latest/installation/windows/?pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text)和 [Linux 虚拟机](https://grafana.com/docs/grafana/latest/installation/debian/?pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text)上测试 [Grafana](https://grafana.com/grafana/?pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text) 的安装文档。在进入下一个任务之前，我决定在两台机器上做一件轻松简单的事。一件非常 Grafana 的事，简单到不可能出任何问题。

一句忠告：永远别说这种话。哪怕只是在自己脑子里说。

我决定装一个[插件](https://grafana.com/grafana/plugins?orderBy=weight&direction=asc&pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text)。

Linux 上没问题。

Windows 上嘛……

```
Error: ✗ Failed to extract plugin archive: Could not create ../data/plugins/sidewinder-datasource. Permission denied. Make sure you have write access to plugindir
```

「没问题」，我想，「也许得在 PowerShell 里跑。」

结果一样。

我瞪着电脑，然后想起还有「以管理员身份运行 PowerShell」这回事。在 Windows 10 上搞清楚怎么做没花多少时间，还好，这次成功了。

在等安装完成的时候，我跟我的笔记本进行了一次严肃的谈话。「你只有一个用户：我。按定义，我就是管理员。也就是说，我在你上面运行的*一切*都是以管理员身份运行的。我*拥有*你！」

电脑的反应跟预期的一样。

`Installation complete`

我松了口气，输入 Grafana CLI 在末尾打印的那条命令：`service grafana-server restart`。

回应是：

```
.\service : The term '.\service' is not recognized as the name of a cmdlet, function, script file, or operable
program. Check the spelling of the name, or if a path was included, verify that the path is correct and try again.
At line:1 char:1
+ .\service grafana-server restart
```

问了几位开发同事之后，我才知道这是条 Linux 命令，在 Windows 上得用另一条命令。这一点有望在 Grafana 6.7 里修正，见 [issue #20983](https://github.com/grafana/grafana/issues/20983)。

「必须以管理员身份运行 PowerShell」这个要求，看上去是我们文档里一个相当大的缺口，所以身为一个勤快的文档工作者，我决定补上几段来说明它。

我打开 [Install Plugins](https://grafana.com/docs/grafana/latest/plugins/installation/?pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text)，迎面而来的是一整串 Grafana CLI 的插件命令。

哦，*绝对*不行。

给不熟悉主题类型（topic types）的人解释一下：我们做技术传播的人会尽量把内容分成概念（concept）、任务（task）和参考（reference）三类。而这里，本该是一篇任务文档的地方，塞进了一大块参考内容。

> 💡 **译注**：这三类主题的区分不是为了好看，而是对应三种阅读方式。概念类回答「它是什么、为什么这样设计」，读者是来建立理解的；任务类回答「我要做成一件事，按什么步骤走」，读者是边看边操作；参考类是全量清单，读者是来查某一条的。混在一起的实际后果是：想装插件的人被一堆「这个命令还有哪些参数」淹没，找不到那三步操作；而这类页面的失效方式也很隐蔽——命令清单会随版本不断增补，任务步骤却被挤得没人维护。

「没问题」，我想，「我把那块内容复制粘贴到 [Grafana CLI](https://grafana.com/docs/grafana/latest/administration/cli/?pg=an-inside-look-at-the-life-of-a-technical-writer-at-grafana-labs&plcmt=in-text) 里它该待的地方，然后写一篇真正的安装插件任务文档。」

我搬完内容，然后跑了一遍 `grafana-cli --help`，确认从上次更新 Grafana CLI 文档以来没有东西变过。

在那面列着各种选项、命令和其他有用信息的文字墙里，有一处格外扎眼。

*「什么叫 Global Options？」*

Global Options——以及 Grafana CLI 帮助输出里列出的另外几个命令——压根就没有文档。

当然，我本可以回到插件文档那边去，但这种文档缺口就像一道痒。一旦你知道它在那儿，它就一直烦你、缠着你。

我没法就这么走开。除了钻进 Grafana CLI 的肚子里、再去掏开发者的脑子来干掉这头怪兽，别无他法。

长话短说（或者说，在目前这个进度下我能做到的最短版本）：[PR #21179](https://github.com/grafana/grafana/pull/21179) 把所有更新都落上了。

希望你喜欢这次对「软件文档之地」的小小一瞥。如果你觉得文档里还有哪部分该由我去啃，欢迎告诉我们。我随时准备再来一场冒险！

---

## 总结

- **文档缺口通常是被「顺手一测」撞出来的**：作者本来只是验证一个插件的安装步骤，结果连撞权限和平台命令两个坑，两个坑都在文档里没有痕迹。
- **安装程序的输出也算文档**：`service grafana-server restart` 是程序自己打印的，用户会照着执行；打印一条在目标平台上不存在的命令，比文档漏写更伤。
- **内容类型放错位置，比写得不全更难发现**：任务页里塞满参考清单时，页面看起来「内容很丰富」，实际上却没人能照着完成操作。
- **容易踩的坑是「只补眼前这一段」**：如果当时只加了「需要管理员 PowerShell」那几段，`grafana-cli --help` 里没有文档的 Global Options 就会被继续埋着。
- 一句话：文档质量靠的是有人愿意在「这本来不归我管」的时候继续往下追一层。
