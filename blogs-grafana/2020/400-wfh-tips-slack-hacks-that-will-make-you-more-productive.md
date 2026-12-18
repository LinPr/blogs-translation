# 远程办公技巧：让你更高效的 Slack 使用习惯

> 原文标题：WFH tips: Slack hacks that will make you more productive
> 原文链接：https://grafana.com/blog/wfh-tips-slack-hacks-that-will-make-you-more-productive/
> 发布日期：2020-04-28

---

## 核心要点

- 远程环境下文字沟通取代了走到工位和当面会议，因此「把消息写清楚」从软技能变成硬约束。
- 把 Enter 改成换行（设置里勾选 **Show send button**）能强制多一步确认，避免匆忙发出半截消息。
- `/remind` 可以在任意频道直接创建提醒，把「me」换成频道名或用户名就能提醒别人，默认时间单位可用 `30 minutes`、`tomorrow` 这类自然语言。
- 用 Starring + muting 把频道分成三档（置顶 / 常规 / 静音），再配合「按优先级排序」，侧边栏就变成了待办队列。
- 延迟处理消息有三条路径：标记未读、消息提醒（进 Slackbot 频道）、Saved items（个人收藏，旧称 Starred messages）。

## 导读

这篇文章回答的是「同样是 Slack，为什么远程办公时它变得难以驾驭」。核心结论是：问题不在消息太多，而在缺少通道隔离——全部频道默认同等重要、全部通知默认即时响应，注意力就被摊平了。Grafana Labs 的解法是一条从「写」到「读」再到「管」的流水线：先把消息写清楚、发得慢一点，再用提醒和收藏把消息延后到能专注的时刻，最后用置顶/静音的分档把频道本身排出优先级。读完你可以直接照着设置项改一遍，并把侧边栏训练成从下往上扫的待办列表。

---

*COVID-19 疫情迫使许多公司要求员工居家办公。对很多人来说这是新的常态，但在 Grafana Labs，我们的[团队](https://grafana.com/about/team/?pg=wfh-tips-slack-hacks-that-will-make-you-more-productive&plcmt=in-text)一直是以 remote-first 文化来[招聘](https://grafana.com/about/careers/?pg=wfh-tips-slack-hacks-that-will-make-you-more-productive&plcmt=in-text)和运作的。为了帮助大家过渡到[居家办公](https://grafana.com/blog/2019/07/03/inside-grafana-labs-our-workspaces-revealed/?pg=wfh-tips-slack-hacks-that-will-make-you-more-productive&plcmt=in-text)环境，我们推出了一个 WFH 系列，由 Grafana 团队成员分享他们在[保持高效](https://grafana.com/blog/2020/03/12/how-to-work-from-home-effectively-tips-from-the-remote-first-grafana-labs-team/?pg=wfh-tips-slack-hacks-that-will-make-you-more-productive&plcmt=in-text)方面的最佳建议——即使身边还有[孩子](https://grafana.com/blog/2020/03/17/how-to-work-from-home-with-kids-more-tips-from-the-remote-first-grafana-labs-team/?pg=wfh-tips-slack-hacks-that-will-make-you-more-productive&plcmt=in-text)也一样。*

随着居家办公文化持续重塑许多人的生活，Grafana Labs 团队一直在分享我们作为一家 remote-first 公司学到的技巧、窍门和习惯。

Slack 是支撑我们内部沟通与团队建设的关键工具之一。如果你以前只在办公室里用 Slack，那么远程场景下的 Slack 可能会是一种全新的体验。

下面是我们为了让沟通顺畅、并且真正把活干完而在 Slack 上采用的一些最佳实践。

## 写消息

远程办公时，你高度依赖书面沟通。当你不再能走到同事工位前，也无法在会议或[视频通话](https://grafana.com/blog/2020/03/30/wfh-tips-a-technical-guide-to-video-conference-calls/?pg=wfh-tips-slack-hacks-that-will-make-you-more-productive&plcmt=in-text)里借助语气和肢体语言时，「把话讲清楚」的能力就变得更加重要。

以下是我们关于「给团队写更好的消息」的一些最佳建议。

### 让 Enter/Return 变成换行

很多人已经知道可以用 Shift+Enter 在消息里换行。但除了用 Enter 直接发送消息，Slack 也允许你把 Enter 配置成换行。

**要让 Enter 换行：**

1. 点击你的名字，然后点击 **Preferences**。
2. 点击 **Advanced**，找到 **Input options**。
3. 勾选 **Show send button**。

除了降低「匆忙之中误发半截或前言不搭后语的消息」的风险，用 Enter 换行还有另一个好处：它多引入了一步，让你避免随手发消息。明确地去点 **Send** 或按 Ctrl+Enter 发送，会促使你花更多时间把消息写好（并复查一遍）。

### 用标记语法格式化消息

不久前 Slack 引入了所见即所得（WYSIWYG）编辑器。虽然它让预览消息外观更容易，但我们 Grafana Labs 的很多人仍然更喜欢自己写标记语法。

**开启标记格式化：**

1. 点击你的名字，然后点击 **Preferences**。
2. 点击 **Advanced**，找到 **Input options**。
3. 勾选 **Format messages with markup**。

## 发送提醒

Slack 的实时性会制造一种虚假的紧迫感，进而让人以为每收到一条新通知都必须立刻回复或处理。如果你不这么做，任务、指派和消息就可能永远淹没在源源不断的新对话里。

不过 Slack 允许你在任意频道里、直接在消息输入框创建提醒。

```
/remind me to eat lunch in 30 minutes
```

你也可以把提醒发给某个频道或同事，只需把 "me" 换成目标频道名或用户名。

```
/remind @Caroline Can you take a look at my latest PR? tomorrow
/remind #team Last day before that important deadline on June 6
```

> 💡 **译注**：`/remind` 的价值在于把「稍后处理」这件事从脑子里搬到频道里。远程办公时没有「等一下回来再说」这种可能——你没有可以走回去的工位，也没有路过时顺口提醒你的同事，唯一可靠的记忆载体就是一条会自己重现的消息。把提醒发给频道而不是自己还有个额外好处：它把承诺变成了公开可见的，责任人是谁、截止到哪天，都留在了同一处上下文里。

## 标记重要消息

你不可能无时无刻回复所有消息——尤其是远程办公环境里频道会忙得多。

好在有几个技巧可以帮你在侧边栏标出重要消息，或把消息推迟到你能专注处理的时间。

为了跟踪优先消息，我们发现下面三个功能非常有用：

### 标记为未读

即使你已经读过某条消息，仍然可以把它标记为未读，用来提醒自己回头再看。这样这条消息和所属频道会保持高亮。

操作方法：按住 **Alt** 并点击该消息，即可标记为未读。

这个方法唯一的缺点是：那条优先消息可能混在其他未读消息里，在比较活跃的频道里尤其难找。

### 设置消息提醒

另一种提醒未来的自己的方式，是设置*消息提醒*（message reminder）。

为某条消息创建提醒：

1. 把光标悬停在该消息上，然后点击 **More actions**（三个竖点）。
2. 把光标悬停在 **Remind me about this** 上，然后选择你想回到这条消息的时间。

消息提醒的一大优势是：它们会被发送到 Slackbot 频道，因此比标记未读更容易找到。

### 收藏（Saved items）

不要和*置顶消息*（pinned messages）混淆——置顶对所有人都可见，而 saved items 是私人的，你可以用消息拼出自己的待办清单。

- 要收藏一条消息，把光标悬停在消息上，然后点击右侧的书签图标。
- 要查看这些消息，点击侧边栏里的 **Saved items**。

注意：Saved items 以前叫 Starred messages，但用法完全一样。

## 管理你的频道

我们想分享一套频道管理方法，帮你在工作日里保持更高的效率。

### 把频道分档

首先，用 Slack 的两个功能来整理你的工作区：*Starring*（置顶）和 *muting*（静音）频道。

- 置顶的频道会单独出现在频道列表**顶部**的 **Starred** 分区。
- 静音的频道不再给你发任何通知。静音频道会变灰并排到频道列表**底部**。

通过置顶和静音，你可以把频道分成三类：

1. **Starred channels**：需要你在一天中持续跟进的关键讨论。
2. **Regular channels**：你仍然想留意的非关键讨论，比如其他团队的频道（或者那个 #gaming 频道）。
3. **Muted channels**：偶尔想问个问题、或时不时进去打个招呼，但不需要频繁查看的频道。

整理好频道之后，你就能先把注意力放在重要对话上，而不是一上来就被其他讨论绊住。

静音频道是一种有意识的决定：主动从一天里清掉一些噪音。另外，也不必害怕彻底退出你不活跃的频道——你随时可以再加回来。

### 按优先级排序频道

默认情况下 Slack 按字母顺序排列频道。但你知道可以按使用频率来排吗？

**按优先级排序频道：**

1. 点击你的名字，然后点击 **Preferences**。
2. 点击 **Sidebar**，在 **Sort all conversations…** 下选择 **By priority**，即可根据你的使用历史重排频道。

把这个功能和上面的三档分类结合起来，你的侧边栏就会在每个分类内部按优先级排列。这样你很快会养成从上往下扫频道的习惯，优先处理真正需要你注意的消息。

## 最后

切换到远程办公环境后，会有更多对话搬到 Slack 上。这不可避免地带来更多需要管理（也可能被漏掉）的消息。希望这些技巧能帮你更有效、更有意识地使用 Slack。

另外请记住：无论你发展出什么系统来管理和排序 Slack 对话，有时候提高效率最好的办法，是直接关掉通知、退出 Slack，放点好音乐。

---

## 总结

- **先改发送行为，再谈工具技巧**：Enter 换行 + 显式点 Send 这一条投入最小、收益最大，它直接减少了「半成品消息」造成的往返。
- **`/remind` 是异步协作的基础设施**：远程环境下「稍后再说」必须落成一条会重现的消息，否则就等于忘掉。
- **三档频道分类要配合排序才有用**：只置顶不排序，侧边栏依旧混乱；两者结合后它才变成从下往上扫的待办队列。
- **三种延后手段各有边界**：标记未读易被淹没、始终留在未读里；消息提醒进 Slackbot 更好找；Saved items 适合当成个人待办，但对别人不可见，别用它当承诺。
- **容易踩的坑**：把静音当免打扰——静音频道不会再通知你，如果对方在静音频道里 @你并等你回复，责任仍在你，需要主动定期巡视。
- 一句话：Slack 的效率问题不是消息太多，而是缺少分档与延后机制。
