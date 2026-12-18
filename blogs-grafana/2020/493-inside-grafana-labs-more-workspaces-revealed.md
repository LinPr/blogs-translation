# Grafana Labs 内部：更多工位揭秘

> 原文标题：Inside Grafana Labs: More workspaces revealed
> 原文链接：https://grafana.com/blog/inside-grafana-labs-more-workspaces-revealed/
> 发布日期：2020-09-05

---

## 核心要点

- 这是 2019 年 7 月那篇工位探访的续篇：一年多过去，团队扩张、新家庭办公室落成，于是再拍一轮。
- 出镜 7 人：VP Product Tom Wilkie、SRE Chris Trott、SRE Jeroen Op 't Eynde、Senior Community Manager Sam Coren、VP Solutions Engineering Dave Russell、UX Designer Oana Mangiurea、Engineering Manager Justin Hunthrop。
- Grafana Labs 是 remote-first 公司，文中所有工位都是自家住宅里的一角，不是办公室隔间。
- 硬件选择高度个人化：从 13" MacBook Pro 到 Ryzen 7 3800X 自装机、从 ThinkPad 跑 Arch Linux 到三台 4K 输出的 Linux 主机。
- 一个明显的共性：几乎每个人都把外接显示器和音视频质量当回事，因为协作全靠线上。

## 导读

这篇不是技术文，而是 Grafana Labs 的 remote-first 文化侧写：远程员工的工位到底长什么样、钱花在哪里、为什么这么花。七个不同职能的人各讲了一遍自己的桌面，结论很一致——远程办公的投入产出比集中在两块：显示面积和音视频链路，剩下的都可以将就。读完你能看到一家全员分布式的公司在 2020 年的真实工作形态，也能对照出自己远程工位缺的是什么。

---

Grafana Labs 是一家 remote-first 公司，我们的[团队成员](https://grafana.com/about/team/?pg=inside-grafana-labs-more-workspaces-revealed&plcmt=in-text)一直是[在家办公](https://grafana.com/blog/2020/03/12/how-to-work-from-home-effectively-tips-from-the-remote-first-grafana-labs-team/?pg=inside-grafana-labs-more-workspaces-revealed&plcmt=in-text)的老手。而我们对待个人空间的认真程度，和对待[自定义 Grafana dashboard](https://grafana.com/blog/2020/08/25/3-tips-to-improve-your-grafana-dashboard-design/?pg=inside-grafana-labs-more-workspaces-revealed&plcmt=in-text) 一样。

距离我们第一次[偷看](https://grafana.com/blog/2019/07/03/inside-grafana-labs-our-workspaces-revealed/?pg=inside-grafana-labs-more-workspaces-revealed&plcmt=in-text)几个开发 Grafana 版本和[产品](https://grafana.com/grafana/?pg=inside-grafana-labs-more-workspaces-revealed&plcmt=in-text)的工位，已经过去一年多了。这期间团队长大了（我们还在[招人](https://grafana.com/about/careers/?pg=inside-grafana-labs-more-workspaces-revealed&plcmt=in-text)！），新的家庭办公室也设计好了——是时候再来看一眼 Grafana Labs 的魔法是在哪儿发生的了。

## Tom Wilkie，产品副总裁

这是我的地下室办公室。网络摄像头是一台 Sony 单反，麦克风是 Blue Snowball——反正我整天都在开会。电脑是藏在架子上的一台 13" Mac Pro，显示器是 5K 的 LG（有点拉胯）。椅子是 Herman Miller Aeron。

我还有两台 3D 打印机：一台 Prusa Mini 克隆机，一台 Prusa MK3s。另外我觉得台式电源插座对做电子活儿特别友好——插烙铁、充电什么的。

> 💡 **译注**：把单反当摄像头、再配一支独立麦克风，是远程-first 团队里最常见的一笔「隐形投资」。笔记本内置摄像头和阵列麦在多人会议里几乎必然糊掉声画，而一次沟通不畅就要多开一轮会、多写一份文档去补——在全员分布式的公司里，这笔返工成本远高于一套几百美元的采集设备。所以这里的选择不是发烧友趣味，而是把「会议质量」当成协作基础设施来买。

## Chris Trott，站点可靠性工程师

工作站：13" MacBook Pro、LG UltraFine 4K Display、Magic keyboard + trackpad

桌子：两张 Gladiator 可调工作台，Pork Pie Percussion 鼓凳

拍这张照片时我刚拿到外接显示器。在那之前的差不多五年里，我一直只用 13" MBP 的屏幕，因为常年到处跑，不想被外接屏惯坏。但时代确实变了。选这一台主要是因为它走 Thunderbolt 3，对我来说布线非常干净。

你可能还注意到了一些乐器。我的主乐器是吉他，所以有几把。我也很喜欢模块合成器——不借助数字计算机就能做电子音乐，这种感觉很好，毕竟我在计算机前待的时间已经够长了。最新的模块是 Instruō øchd，能为八路独立 LFO 产生电压。另一个在用的是 Mordax DATA，它能干很多事，但最常被当作示波器用。哪天我想照着它做一个 Grafana 插件。

## Jeroen Op 't Eynde，站点可靠性工程师

硬件方面，我的主力机是第七代 ThinkPad Carbon X1（跑 Arch Linux），放在一个带风扇的支架上。左边是 2015 款 MacBook Pro（跑 macOS）——这是最好那一代 MacBook 的最后一批。贴纸涵盖了我就职过的公司和我常用的软件。

Grafana 那张贴纸两者都算。

桌子旁边（没入镜）还有一台台式机——Arch Linux / Windows 双系统——用来干重活：今年早些时候它直播了 [GrafanaCONline](https://grafana.com/about/events/grafanacon/2020/?pg=inside-grafana-labs-more-workspaces-revealed&plcmt=in-text)。业余时间我用它打游戏，偶尔玩玩 3D 开发工具。

外设方面，我用一把很现代的 Apple Keyboard 和一只非常老派的 Microsoft「Wheel Mouse Optical」（还在 USB 1.1 上）。后者在我桌上待了快二十年。你还会看到一只 Logitech M570 轨迹球，我用它做更依赖鼠标的操作（读作：3D）。

我面前是一台 27" 的 4K LG 显示器。我很喜欢它的高像素密度（跑原生分辨率，不缩放）。照片里的耳麦其实很少用——我一般用外置音箱（也很老，我打赌它放过 Windows 98 的开机音），开会时用 PulseAudio 把反馈回路滤掉。那个圆垫是给手机「无线」充电的。

桌子是一张「皮面 pedestal secretary desk」🤯。写这段之前我都不知道它叫这个——听起来很特别，但大概并不特别。🙂

我最近买了一把宜家 JÄRVFJÄLLET 办公椅，用得很开心。

中午之前我会喝两杯咖啡，豆子自己磨，用 Bodum Caffettiera 冲。其余时间喝自来水。

最妙的是同事 Malcolm Holmes 送我的 3D 打印 Grafana logo。💛

## Sam Coren，高级社区经理

我的家庭办公室兼当家庭音乐工作室，桌子是最近添置的。之前那张用了 10 多年，真的是散架了，全职远程之后急需升级。

找一张合适的桌子并不容易。我需要同时并排放下两台 27" 显示器，还得留够空间给音频设备和乐器。

我还在学直播，也在练视频剪辑，为的是帮团队做教学内容。再加上额外的视频制作需求，要找到一张既够大、又能塞进这个角落的桌子就更难了。（如果你好奇，它是 [Output Platform](https://output.com/products/platform)。）

我对结果挺满意，也很庆幸在 COVID 封锁期间每天能有这么一块好地方干活。

## Dave Russell，解决方案工程副总裁

我们一年多前搬的家，家庭办公室是第一个被彻底拆空重装的地方。

我试过用 Thunderbolt dock 从笔记本驱动所有屏幕，但最后发现，一台配置很朴素的 Linux 台式机加三路 4K 输出才是最可靠的方案。

视频会议我总放在墙上那台 42" 显示器上。正前方 28" 的显示器是我处理「需要专注」的内容（文档、邮件、网页等）的地方；右边 22" 那台用来聊天，开会时可能再放一份文档——这样我能一边看着文档，一边给别人全部的注意力。

我背后还有一套游戏 / 播客 / 视频剪辑的设备，不过那是另一篇博客的事了。

这是从办公室窗户看出去的景色……

## Oana Mangiurea，UX 设计师

在沙发上工作了一年半之后，我终于幸运地有了自己的办公空间。

我造了一个放松的暗色空间（我叫它「我的女性洞穴」），在里面既能专注工作，也能享受一段读书的休息时间。

你看不到，但它还有一张舒服的沙发，很适合邀请其他设计师来头脑风暴——或者只是我老公睡觉用 😄。

## Justin Hunthrop，工程经理

我的办公室是一堆杂物的集合，这相当准确地代表了我的性格。

我们从左往右看，先是我桌子左边的土星五号火箭。它对我有几重象征意义：第一，在首飞 50 多年后，它仍然是人类造过的最强大的机器；第二，它是一个绝好的象征——当一群人相信同一个梦想并锲而不舍地追求时，能做成什么样的事；第三点很简单：我是个太空迷。

接下来是我和妻子几年前在 Royals 比赛上的合影。我们在堪萨斯城住了大约 5 年，至今仍把它当作第二故乡。再往后是我家狗 Champ 和 Baxter 的照片，是在公园拍的，那时 Champ 还是只小狗。我很喜欢这张照片，因为抓拍时机完美——Champ 正在舔自己的鼻子。

然后是那块 Etch-a-Sketch，我的「思考」神器。如果卡住了、需要让脑子松一会儿，我会在上面随手画点东西，把注意力挪开，答案往往就自己冒出来了。再往下是一个木制万年历，看着很酷，实用价值不大。我的爱好之一是收藏机械表，所以它里面的齿轮结构吸引了我。

桌上最后一件东西是一棵假橘子树，除了我妻子说「你办公室需要多点颜色」之外没有别的意义。她一如既往是对的。照片背景里你能看到一套高尔夫球杆。我打高尔夫本来是为了多晒点太阳补充维生素 D，后来就爱上这项运动了。在高水平上打球是我遇到过最折磨人的心理挑战之一：在四小时里、18 个洞、72 杆（视球场而定）中，你必须做到完美。照片里还能看到电钻和工具箱。我在阿肯色州南部一个非常偏远的农场长大，业余时间很喜欢动手干活，这让我踏实，也让我和自己的根保持连接。

技术上，我用一台 UltraWide 显示器做主工作区，另一台竖屏的做副屏专放 Slack。台式机是 Ryzen 7 3800X、32 GB 内存、PCIE 4 NVME 硬盘，显卡是稍老的 Vega 56。谢谢你花时间读我的办公室介绍！

## 总结

- **远程-first 不是「在家凑合」**：七个人给出的配置差异极大，但都在显示面积和音视频链路上花了钱，这是分布式协作真正的瓶颈所在。
- **工位是个人化投资，不是公司统一采购**：从 20 年的老鼠标到自装 Ryzen 主机，标准只有「你自己顺手」，公司提供的是带宽和会议文化，不是桌子。
- **别把「设备」当重点读**：这篇的价值在于看到 2020 年一家全员远程公司的真实形态——直播、播客、教学内容这些输出，都是从住宅一角做出来的。
- 一句话：工位照片看着像闲聊，实际暴露的是一家公司对「线上协作质量」的重视程度。
