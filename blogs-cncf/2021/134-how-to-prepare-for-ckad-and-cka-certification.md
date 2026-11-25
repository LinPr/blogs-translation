# 如何准备 CKAD 与 CKA 认证考试

> 原文标题：How to prepare for CKAD and CKA certification
> 原文链接：https://www.cncf.io/blog/2021/07/13/how-to-prepare-for-ckad-and-cka-certification/
> 发布日期：2021-07-13
> 原文作者：InfraCloud Team

---

## 核心要点

- CKAD 面向应用的设计与构建，CKA 面向集群基础设施的建设与管理；两者都是 2 小时、约 17–19 道实操题，单题权重从 2% 到 13% 不等。
- InfraCloud 内部约 50% 的开发者已拿到 CKA 与 CKAD，他们的经验是：先考 CKAD 再考 CKA，因为 CKAD 大致是 CKA 的子集，且能先把 `kubectl` 的肌肉记忆练出来。
- 最核心的方法只有一个：大量练习。实验（lab）和模拟考一个都不能跳，模拟考至少重复做三遍，并且要在 40–45 分钟内做完一套才算准备好。
- 考试环境多为 Ubuntu + `kubeadm` 搭的集群，建议用 `vi`/`vim` 而非 `nano`；自动补全用 `source <(kubectl completion bash)`，但不要给所有命令都绑 `alias`。
- 五个高频错误：过早报名六个月后的考位、学习不连贯、跳过 lab、把模拟考拖到最后、拖到代金券有效期最后一天才考（失败就没有重考机会）。
- 成绩通常在考后 24 小时出，个别延到 36 小时；断网时作答会自动保存，考官会暂停计时。

## 导读

这篇是 InfraCloud 五位刚通过认证的工程师合写的一份备考指南，回答的是「第一次考 Kubernetes 认证，该先考哪个、看什么资料、哪些坑必须避开」。它给出的路线很明确：先补 Kubernetes 基础，再考 CKAD 练手速，最后考 CKA；中间靠 lab 和模拟考反复打磨。读完你能拿到一份可以直接照做的清单——学习材料、五条 Do's、五条 Don'ts、考试当天的注意事项，以及 14 个考生最常问的问题（双屏、书签、成绩时间、重考等）。

---

在准备 CNCF 的 CKAD 或 CKA 认证时，你可能会有无数疑问：先考哪一个？该参考哪些资料？有哪些常见错误要避开？尤其是当你此前没有 Kubernetes 的知识或实践经验时，处境会更难。在 InfraCloud，我们非常鼓励工程师去参加这些考试并取得认证。这篇博客是几位刚通过认证的 Infranaut 的协作成果，分享从「报名之前」到「通过考试之后下一步」的全部心得。

我们这里约 50% 的开发者已通过 CKA 和 CKAD 认证，因此我们把考试经验、学习材料、Do's 与 Don'ts、FAQ 等都分享出来。如果你想开启 Kubernetes 之旅并目标拿到认证，这篇博客会对你有帮助。

那我们开始吧？

## CKA vs CKAD：先考哪一个？

先说最重要的：在考虑 CKA 还是 CKAD 之前，掌握 Kubernetes 基础至关重要。如果你是彻底的新手，完全不知道 Kubernetes 是什么，强烈建议你先熟悉 Kubernetes 的基本概念，再去预约考试日期。

如果你刚开始进入云原生和 Kubernetes 世界，可以选 [Kubernetes For The Absolute Beginner – Hands On by Mumshad Mannambeth](https://kodekloud.com/p/kubernetes-for-the-absolute-beginners-hands-on) 这门课，先让自己对 Kubernetes 基础感到舒适。

不过，人还是会纠结：先考 CKA 还是 CKAD？CKA 比 CKAD 难吗？两者在考试大纲和难度上到底差在哪？简单来说，可以这样看：

- **CKAD** 面向那些对用 Kubernetes 设计、构建和配置云原生应用感兴趣的人。
- **CKA** 考试主要面向想构建和管理 Kubernetes 基础设施的人。

我们中有些人上网深挖，最后发现 CKAD 大致是 CKA 的一个子集。有几位 Infranaut 决定先准备 CKAD 再准备 CKA，因为他们最终想获得 Kubernetes 周边尽可能完整的知识。结果证明这个决定是对的：CKAD 也帮他们提升了 Kubernetes 命令的速度和肌肉记忆，而这在两种考试里都很关键。这在 CKA 考试中帮了大忙——我们大多数人能在还剩 20–30 分钟时做完几乎所有题目，把时间留给那两三道被标记跳过、留到后面解决的复杂题。

{{< figure src="/images/posts/cncf/134-how-to-prepare-for-ckad-and-cka-certification/01-ckad-vs-cka.svg"
    caption="CKAD 与 CKA 的定位差异：前者考应用侧的构建与配置，后者考集群侧的建设与管理，范围上 CKAD 大致被 CKA 覆盖。" >}}

## 学习材料

很多 Infranaut 上过 Mumshad Mannambeth 在 Udemy 上的 [CKAD 课程](https://www.udemy.com/course/certified-kubernetes-application-developer/)。用那门课通过 CKAD 之后，有些人又选了他的另一门 [CKA 课程](https://www.udemy.com/course/certified-kubernetes-administrator-with-practice-tests/)来准备 CKA 认证。选这些课的主要原因是社区里推荐的人多。少数已认证的 Infranaut 也在 YouTube 上看过他的几个视频，一直觉得好懂。所以，是的，对任何打算考 CKA / CKAD 的人，这些课都强烈推荐。

你可能也猜到了，市面上不只这一门课，还有很多。学习材料也有其他形式，比如博客、GitHub 仓库、YouTube 视频，包含各种场景化的练习题与答案。你可以按自己的意愿选，比如有些人准备 CKAD 时跟的是 [Medium](https://medium.com/) 上[这一份](https://medium.com/bb-tutorials-and-thoughts/practice-enough-with-these-questions-for-the-ckad-exam-2f42d1228552)。你也应该看看 YouTube 上 [Harshit Singhvi 关于考试经历与技巧](https://www.youtube.com/watch?v=FZ3VQC-aRmI)的视频。

归根结底，最重要的是你在**练习**不同场景上花了多少时间。lab 的重要性怎么强调都不过分。不管你选哪门课，它们都有 lab 和模拟测试，一个都别跳，它们同等重要。

## 需要避免的错误

- 不要掉进「提前六个月报名、然后才开始真正学习」的陷阱。如果临近考试日期你还没准备好，就可能紧张，想再推迟考试去多学一点，这个循环永远不会结束。
- 即使起步晚，也不要学习不连贯——学一天、歇两天。别这样，要保持一致，坚持按计划走。
- **不要**跳过 lab。有人会想「先把所有课程一口气看完，再回头做 lab」，这是个陷阱。不行，这不是好主意！
- 完成一门课是一回事，但只有做了模拟考，你才知道自己理解到什么程度。所以别拖到只剩三四天才去做。
- 不要把考试拖到你那张考试代金券有效期的最后一天。如果你拖到最后一天，而第一次又没通过，就**没有重考**机会了。所以，准备、练习，至少在截止日期前一周去考。

## CKA 与 CKAD 认证的 Do's

- 最显然的一条——***练习***、***练习***，再***练习***。
- 养成「看完一节课就做对应的 lab」的习惯。
- 如果可能，先把课程学完，觉得自己准备好考试了，再去申请认证。这样你会在**完成课程之后**还有一年时间，足够用来检验自己的技能。
- KodeKloud CKA / CKAD 群组 Slack 论坛里的讨论，也帮我们在备考期间尝试各种不同类型的问题与场景。所以多留意那里；有疑问也尽管在论坛里求助。
- 用完整命令练习，而不是把一切都绑成 `alias`。
- 每次模拟考都争取提前 15 分钟完成，这样你有时间回头检查题目。
- 练习时监控自己的用时。
- lab 和模拟考要反复做（至少三遍）。找出是什么拖慢了你的速度，然后据此制定计划。
- 考试当天，务必清理桌面，除了一个透明水瓶之外不要放任何东西。
- 考试当天准备一个备用网络，以防 Wi-Fi 断掉（相信我，这发生的频率比你以为的高）。
- 考试中，如果你判断某道题要花超过 6–7 分钟，就把它标记下来留到后面，先把其余的做完再回来。

## CKA 与 CKAD 认证的 Don'ts

- 不要给所有东西都绑 `alias`，把自己搞晕。
- 卡住了不要慌，直接标记那道题然后继续，你随时可以回来。
- 不要在最后一天才考（很多人这么干）。
- 考试时，除了你的电脑，桌上什么都不要放。
- 除非你有时间，否则不要用 Kubernetes the Hard Way 把自己折腾过头。
- 不要忽略考生手册，去读它并照着做。

## 最后的技巧与窍门

- 考试集群大多是在 Ubuntu 环境里用 `kubeadm` 搭的。
- 一定要看 [CKA 和 CKAD 环境](https://docs.linuxfoundation.org/tc-docs/certification/tips-cka-and-ckad)的说明，并据此练习。
- 运行 Kubernetes 命令时尽量使用自动补全，这在考试里会非常有帮助、非常高效。
- 下面是设置自动补全的方式：

```bash
$ alias k='kubectl'
$ source <(kubectl completion bash)
$ echo "source <(kubectl completion bash)" >> ~/.bashrc
$ complete -F __start_kubectl k
```

- 上面这些命令可以在 [kubectl cheat sheet](https://kubernetes.io/docs/reference/kubectl/cheatsheet/) 里找到。而且，**是的**，你可以在考试里用它们（我们中有些人自己就用了），因为它们就列在官方文档里。
- 做 lab 的时候，你一定要去搜文档，尤其是 PV、PVC、Ingress、RBAC 这类资源。
- 这会训练你的大脑记住正确的链接位置，考试中需要查文档时能省很多时间。
- 如果备考期间有时间，CKA 和 CKAD 两门课都上，肯定有帮助。
- 熟悉 `vi` 或 `vim`。我们不确定 `nano` 是否可用，所以优先用 `vi` 或 `vim`。GNU Emacs 也有，但像 `C-p`、`C-n` 这样的常用键绑定在大多数浏览器里不起作用。
- 如果你已经把 alias 或其他 bash 设置存进了 `~/.bashrc`，就不需要 `tmux` 或 `screen`。
- 习惯用鼠标中键粘贴文本。鼠标右键在考试环境里不起作用。

> 💡 **译注**：为什么强调「完整命令」而不是 `alias`？这两门考试考的是在时间压力下对 `kubectl` 的熟练度，而 `alias` 只在你自己的机器上存在——考试环境是干净的，除了 `~/.bashrc` 里你亲手写入的那几行，不会有别人替你准备好缩写。练完整命令，等于把「记忆负担」放在平时而不是考场；只绑少量高频缩写（比如 `k`）才划算。

## 常用命令

下面这份清单*并不完整*，但都是你在练习或考试中必然会用到的：

```
# list running processes
$ ps -aux

# search for string in the output
$ ps -aux | grep -i 'string'

# search for multiple expressions in the output (exp can be plain a string too)
$ ps -aux | grep -e 'exp-one' -e 'exp-two'

# get details about network interfaces
$ ifconfig

# list network interfaces and their IP address
$ ip a

# get the route details
$ ip r

# check service status and also show logs
$ systemctl status kubelet

# restart a service
$ systemctl restart kubelet

# reload the service daemon, if you changed the service file
$ systemctl daemon reload

# detailed logs of the service
$ journalctl -u kubelet

# list out ports, protocol and what processes are listening on those ports
$ netstat -tunlp
```

## 如何预约 CKA 和 CKAD 考试？

你可以在 [Linux Foundation](https://training.linuxfoundation.org/full-catalog/?_sft_product_type=certification) 页面预约考试。

## 考试体验

### CKAD 考试体验

考试当天，尽量提前 15 分钟登录。考官会按流程核验你的身份证件、房间和桌面。整个过程通常要 15–20 分钟甚至更久，但不用慌——所有验证完成、你也觉得可以开始了，考官才会开始考试。CKAD 的题目相对直白，但这是一场与时间的赛跑：有些题要求创建很多 Kubernetes 对象，一旦某个对象创建失败，调试和理解它会花掉更多时间。

### CKA 考试体验

对不少人来说，CKA 的体验更像坐过山车——我们在考试中掉了四五次网络连接。每次连接恢复后，我们都会检查几道之前做过的题，确认之前的工作没有丢。考官通常会帮你暂停考试（避免时间损失），停表，等连接恢复再继续。但整个过程会让人在考中、考后都很紧张（脑子里全是「所有工作可能丢失、导致挂科」的噩梦）。我们中有些人练得足够多，所以在 1.5 小时内做出了 17 道题里的 14–15 道，剩下近 30 分钟用来攻那两三道一开始觉得难、已被标记（搁置）留到后面解决的题。

## CKA 与 CKAD 认证 FAQ

以下是一些备考时闪过我们脑海的问题（除了 [Linux Foundation 官方 FAQ 页面](https://docs.linuxfoundation.org/tc-docs/certification/faq-cka-ckad-cks)上已有的那些）。

***1）考试中可以用双显示器吗？***
可以，我们被允许使用双显示器。

***2）我可以收藏书签并在考试中使用吗？***
可以，只要它们指向考试允许的 Kubernetes 官方文档即可。

***3）考后多久出成绩？***
成绩通常在考试结束满 24 小时后出，个别情况会延迟到 36 小时。如果延迟，你可以就此提交支持工单。

***4）如果断网，我的作答会保留吗？***
会，你的工作会以较高频率自动保存。

***5）CKA / CKAD / CKS 由谁评分？人还是机器？***
大概率是自动化脚本评的。

***6）如果第一次没过，我该重点准备什么？***
重点攻第一次考试中你觉得难的所有题目与场景，以及你在考试中第一次遇到的主题。

***7）考试中遇到问题该找谁？***
可以就此提交[支持工单](https://jira.linuxfoundation.org/plugins/servlet/theme/portal/15)。

***8）什么时间预约 CKA 和 CKAD 最合适？***
当你能在 40–45 分钟内做完所有 lab 和模拟考时，就可以认为自己准备好了。你也可以利用 KubeCon 活动期间以及黑色星期五 / 网购星期一 Linux Foundation 的折扣（最高 50%）来预约。

***9）考试时长是多少？***
CKA 和 CKAD 都是开始考试后 2 小时（不含开始前与考官做身份验证的时间）。

***10）CKAD 或 CKA 有多少道题？***
CKA 和 CKAD 大约都是 17–19 道题。

***11）单题的最低或最高权重是多少？***
题目权重从 2% 到 13% 不等，取决于解题所需的工作量。

***12）考试控制台上有数字时钟吗？***
有，你的考试控制台左上角有一个进度条。

***13）考试中需要在不查外部网站的情况下熟练使用 jsonpath 语法吗？***
你可以练习、重点关注 [cheat sheet](https://kubernetes.io/docs/reference/kubectl/cheatsheet/) 里记录的那些 JSON 表达式，但从应试角度不必花太多时间去精通 JSON 表达式。

***14）考试题目和 [killer.sh](https://killer.sh/) 模拟器上的一样难吗？***
就个人感受而言，我们很多人都觉得真实考试比 Killer.sh 模拟器要容易一些。

好好练习、好好准备 🙂

## 有用资料的参考链接

### 书签

把 Kubernetes 官方文档的书签导入你的 Chrome 或任意浏览器，它能帮你在考试中更快地搜到所需主题。

- <https://github.com/reetasingh/CKAD-Bookmarks>

### 考前推荐阅读的文章

考前至少把下面这些文章过一遍，它们包含一些从 CKA 视角看比较棘手的主题。

- [Resize a PVC](https://www.runlevl4.com/kubernetes/patching-kubernetes-resources)
- [Kubernetes Volume Basics: emptyDir and PersistentVolume](https://www.alibabacloud.com/blog/kubernetes-volume-basics-emptydir-and-persistentvolume_594834)
- [Sidecar containers](https://medium.com/bb-tutorials-and-thoughts/kubernetes-learn-sidecar-container-pattern-6d8c21f873d)
- [Ingress](https://matthewpalmer.net/kubernetes-app-developer/articles/kubernetes-ingress-guide-nginx-example.html)
- [Network policy](https://reuvenharrison.medium.com/an-introduction-to-kubernetes-network-policies-for-security-people-ba92dd4c809d)

## 练习材料

- [CKAD exercises Repo](https://github.com/dgkanatsios/CKAD-exercises)
- [K8s Practice Training Repo](https://github.com/StenlyTU/K8s-training-official)
- [KodeKloud](https://kodekloud.com/)
- [Killer.sh](https://killer.sh/)（现在[随考试报名一起提供](https://training.linuxfoundation.org/announcements/linux-foundation-kubernetes-certifications-now-include-exam-simulator/)）

## 结论

尽管这些 Kubernetes 考试因为是实操形式而显得相对难，但如果你练得足够多，并注意上面这些点，就能轻松通过——不论你此前是否有 Kubernetes 经验。

希望这能帮你更好地规划和准备 CKA 与 CKAD 认证考试。我们也乐意回答其他问题。

## 联系我们

希望这篇文章对你有用。欢迎给我们任何一位作者留言，或分享你的考试经历：

[Ninad Desai](https://www.linkedin.com/in/ninad-desai/)、[Gaurav Gahlot](https://twitter.com/_gauravgahlot)、[Yatish Sharma](https://www.linkedin.com/in/baba230896/)、[Jaiganesh Karthikeyan](https://www.linkedin.com/in/jaiganesh-karthikeyan/)、[Dhruv Mewada](https://www.linkedin.com/in/dhruvmewada/)。

祝各位好运 🙂

---

## 总结

- **顺序上的结论**：先 CKAD 后 CKA。理由不是「简单」，而是 CKAD 范围大致被 CKA 覆盖，且先把 `kubectl` 手速练出来，能在 CKA 里省下大量时间。
- **准备周期要倒着排**：先学完课程再买考试券（完成课程后有一年有效期），并且至少在代金券到期前一周考，否则第一次失败就没有重考机会。
- **判断「准备好了」的客观标准**：一套 lab 或模拟考能在 40–45 分钟内做完，并把模拟考重复做三遍以上。
- **适用边界**：这套经验针对 2021 年前后的 CKA/CKAD 大纲（2 小时、17–19 题、`kubeadm` 集群、Ubuntu 环境）。考纲和题量会变，报名前应以 Linux Foundation 官方页面为准。
- **最容易忽略的细节**：`nano` 未必可用、鼠标右键在考试环境无效（要用中键粘贴）、断网会自动保存并暂停计时——这三条都是现场才想起来就晚了的事。
