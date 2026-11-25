# 云原生少年：用 Kid's Day 点燃下一代对技术的兴趣

> 原文标题：Cloud native youth: encouraging the next generation of technologies with Kid’s Day
> 原文链接：https://www.cncf.io/blog/2023/03/22/cloud-native-youth-encouraging-the-next-generation-of-technologies-with-kids-day/
> 发布日期：2023-03-22
> 原文作者：Eric Han、Arun Gupta

---

## 核心要点

- 首届 CNCF Kids Day 在 KubeCon + CloudNativeCon 北美站前一天于底特律举办，**20 多名**本地中小学生参加了两场动手工作坊。
- 两门课程分别是 Minecraft Modding 与「Raspberry Pi + Java 抓宝可梦」：前者教孩子改游戏逻辑，后者用树莓派、3D 打印精灵球和 Java 完成一个可运行的实体交互项目。
- 课程由本地讲师与 CNCF 志愿者带领，笔记本电脑预装了 Eclipse IDE、Java 与 Minecraft Forge，孩子按 Devoxx4Kids 的公开说明逐步操作。
- 阿姆斯特丹站将扩充课程：Minecraft Modding 与树莓派抓宝可梦保留（主角换成 Phippy），并新增第三场 Scratch 工作坊，面向年龄更小的孩子。
- 组织方与荷兰的 Devoxx4Kids Netherlands 合作，并由其本地分支 LITTIL 提供志愿者与荷兰语翻译支持。

## 导读

这是一篇社区活动复盘，讲的是一个想法怎么从 KubeCon 大巴上的一段闲聊，变成一场有 20 多个孩子参加、有完整课程与硬件准备的工作坊，再扩展成欧洲站的更大规模。它不涉及技术架构，但回答了一个社区运营里常被忽略的问题：把「技术布道」做成孩子能上手的两小时课程，需要哪些具体的准备工作——预装环境、公开的课程说明、可带走的硬件、以及能讲当地语言的志愿者。如果你所在的社区想办类似活动，文末的资源清单可以直接拿去用。

---

每个孩子都爱 Minecraft！在瓦伦西亚（Valencia）举办的 KubeCon + CloudNativeCon 上，我们一群人在同一辆大巴上聊起各自的孩子有多沉迷 Minecraft——不管是玩游戏、聊游戏，还是反复穿着印有游戏 logo 的睡衣。那一刻我们这群人聚在一起学习和庆祝开源技术，却远离自己的孩子，也从没想过把这两件事联系起来。

而 KubeCon + CloudNativeCon 的举办地遍布全球，把专家和技术爱好者带到西班牙瓦伦西亚、美国密歇根州底特律、荷兰阿姆斯特丹（下一站）这样的地方，于是很快就显而易见：找到一种把技术人和孩子连接起来的方式，或许能培育出未来的技术人。就在那趟大巴上，第一届 CNCF Kids Day 的种子被种下了——目标是让孩子感受到技术的力量与创造潜力，并与他们分享我们对技术的热情，尤其是那些来自资源匮乏社区的孩子。

第一届 CNCF Kids Day 在底特律举办，时间是 KubeCon + CloudNativeCon 北美站的前一天，有 20 多名来自当地的中小学生参加。本地讲师与 CNCF 志愿者开设了两场工作坊，配着充足的含糖零食，教孩子们做 Minecraft 模组（modding），以及用树莓派（Raspberry Pi）搭一个宝可梦游戏。

**[Minecraft Modding](http://minecraftmodding.org)**

*每个孩子都爱 Minecraft。给 Minecraft [做模组（modding）](https://github.com/devoxx4kids/materials/blob/master/workshops/minecraft/readme.asciidoc)需要一些基础计算机技能，但一旦上手就能释放他们的创造力。通过模组，孩子可以创造角色、特效，把自己想象的东西带进一个他们本来就爱玩的游戏。课程结束后，参与者会学到基础计算机技能、发挥创造力，并且希望他们能被技术所启发，也被技术人所听见。*

**树莓派与 Java 宝可梦训练**

*宝可梦从实验室里逃出来了，正在到处乱跑！用一台微型树莓派计算机、一个 3D 打印的精灵球和 Java 编程语言，你可以抓住所有逃跑的宝可梦，把它们送回教授那里。本工作坊会提供硬件，但我们建议你自己买一台树莓派，好在家里继续抓宝可梦！*

> 💡 **译注**：为什么选 Minecraft 做入口，而不是 Scratch 或刷题网站？因为 Minecraft 的模组是**真实项目**的缩影——有依赖（Forge）、有构建（Java 编译）、有 API 边界，改一行代码就能立刻在游戏里看到结果。孩子先拿到「我改的东西生效了」的反馈，才愿意接受后面那堆工程概念；这正是 KubeCon 现场那句「先给一个土豆，再教他生成无限土豆」的潜台词。

由于笔记本电脑已经预装好 Eclipse IDE、Java 和用于做模组的 Minecraft Forge，孩子们在志愿者讲师的协助下，按照 Devoxx4Kids 工作坊的[说明](https://github.com/devoxx4kids/materials/blob/master/workshops/minecraft/readme-forge.asciidoc)一步步操作。一个基础模组的例子是让玩家一次能烤 64 个土豆，而不是只烤一个。而从这里到成为一名 k8s maintainer 的距离并不算远，这条[推文](https://twitter.com/KubeCon_/status/1584248820048666624)就说得很到位。

> 给一个孩子在 Minecraft 里一个土豆，他能吃一天。教一个孩子改游戏、生成无限土豆，他大概有一天会成为 Kubernetes 的 maintainer ⛏⛏⛏[#Minecraft](https://twitter.com/hashtag/Minecraft?src=hash&ref_src=twsrc%5Etfw) [#KidsDay](https://twitter.com/hashtag/KidsDay?src=hash&ref_src=twsrc%5Etfw) [#KubeCon](https://twitter.com/hashtag/KubeCon?src=hash&ref_src=twsrc%5Etfw) [#CloudNativeCon](https://twitter.com/hashtag/CloudNativeCon?src=hash&ref_src=twsrc%5Etfw) [#Cloud](https://twitter.com/hashtag/Cloud?src=hash&ref_src=twsrc%5Etfw) [#Kubernetes](https://twitter.com/hashtag/Kubernetes?src=hash&ref_src=twsrc%5Etfw) [#K8s](https://twitter.com/hashtag/K8s?src=hash&ref_src=twsrc%5Etfw) [pic.twitter.com/eLqSsbIClA](https://t.co/eLqSsbIClA)
>
> — Kubecon\_ (@KubeCon\_) [2022 年 10 月 23 日](https://twitter.com/KubeCon_/status/1584248820048666624?ref_src=twsrc%5Etfw)

孩子们最喜欢的模组之一，是把雪球从无害的投掷物变成会爆炸的 TNT 炸弹。有小女孩说「我以前真的没写过程序，这有点让人兴奋」——正是这类反馈让这场工作坊格外有价值。

修改 Minecraft 里的箭，就能造出会爆炸的雪球！

从那趟瓦伦西亚大巴上的对话，到底特律的第一届 Kids Day，我们期待在阿姆斯特丹办一场规模更大的 Kids Day。CNCF [Kids Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/program/kids-day/) 将为阿姆斯特丹站扩充课程！基于这次经验，我们保留了 Minecraft Modding，树莓派抓宝可梦游戏也做了更新，主角换成大家喜爱的 [Phippy](https://www.cncf.io/phippy/)。我们也很高兴与 [Devoxx4Kids Netherlands](https://www.devoxx4kids.org/nederland/) 合作，他们将开设第三场工作坊，教 Scratch——让年龄最小的孩子也能体验编程。特别感谢 Devoxx4Kids Netherlands，他们还会通过本地分支 [LITTIL](https://www.littil.org/) 提供大量志愿者与荷兰语翻译支持。

作为 CNCF 社区，看到孩子们在动手学习技术、做实验中找到乐趣，我们每个人都能从中感到欣慰。我们希望在阿姆斯特丹触达更多小小技术人，也触达当地社区的孩子。如果你要参会，可以考虑报名成为志愿者讲师；如果你就在当地，我们鼓励你为孩子[报名阿姆斯特丹站](https://linuxfoundation.surveymonkey.com/r/F3BBQQ9)，让他们在一个充实且有支持的环境里体验技术。期待在下一届 KubeCon + CloudNativeCon 见到大家！

## 特别感谢

感谢 Iman Homko、Amy Benson、Vanessa Heric 以及 CNCF 团队的支持与筹备。

来自世界各地的讲师与志愿者：

- Cassandra Chin
- Stephen Chin
- Thomas Di Giacomo 与 Simon Di Giacomo
- Arun Gupta
- Eric Han
- Brad McCoy
- Andrea Terse

## 资源

- Minecraft Modding 工作坊[说明](https://github.com/devoxx4kids/materials/blob/master/workshops/minecraft/readme-forge.asciidoc)与[幻灯片](https://docs.google.com/presentation/d/1OAAzkvgHObHHadB3QEBohZiHJ9AXh9OsKVSobyq17k0/edit#slide=id.g1718a0a0e9d_0_223)
- 树莓派工作坊与幻灯片
- [相册](https://www.amazon.com/photos/shared/HDatNIsGQ2yYoX4rGKWJig.eF1PD7UR9mQRpQjcDjjr0X)

---

## 总结

- 这场活动的起点是一次偶然的大巴闲聊，而不是自上而下的社区计划——可复制的是**执行细节**，不是灵感的来源。
- 两门课的共同设计是「先给结果，再讲原理」：孩子先看到土豆变 64 个、雪球变 TNT，才有动力去理解那一行 Java 代码改了什么。
- 环境预装是这类工作坊能不能跑起来的关键：Eclipse IDE、Java、Minecraft Forge 全部提前配好，把课堂上最容易失控的环节（装环境）挪到课前。
- 硬件可带走（树莓派 + 3D 打印精灵球）把两小时的课程延伸成了家里的长期项目，这是「一次性活动」和「持续兴趣」的分界。
- 阿姆斯特丹站的三点变化值得注意：加入 Scratch 覆盖更小的年龄段、主角换成 Phippy 建立 CNCF 自己的符号、以及本地组织提供母语支持——这三条都是社区活动本地化的通用做法。
