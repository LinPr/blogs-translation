# KubeCon EU 2016：伦敦的 Kubernetes 社区

> 原文标题：KubeCon EU 2016: Kubernetes Community in London
> 原文链接：https://kubernetes.io/blog/2016/02/kubecon-eu-2016-kubernetes-community-in/
> 发布日期：2016-02-24
> 原文作者：Sarah Novotny（Google）

---

## 核心要点

- KubeCon EU 2016 是首届欧洲 Kubernetes 社区大会，接续 2015 年 11 月的美国站，定位是面向 Kubernetes 爱好者、生产用户和周边生态的教育与社区活动。
- 大会时间地点为 2016 年 3 月 10–11 日，伦敦 CodeNode（10 South Pl）。
- 官方列出的重点议题覆盖硬件改造、容器 runtime（rktnetes）、文档贡献、OpenStack 定位、调度实践、纽约时报生产案例和 NGINX 负载均衡。
- 演讲者来自 Google、CoreOS、OpenStack Foundation、纽约时报和 NGINX，说明此时生态已跨出单一厂商。
- Google 以 Diamond 赞助商身份参会，展位 #13，主推 Kubernetes、GKE 与 Google Cloud Platform。

## 导读

这是一篇社区活动通告，信息密度不高但有几个可读之处：它记录了 Kubernetes 生态第一次在欧洲办会时的议题清单，从中可以看出 2016 年初社区最关心什么——容器 runtime 之争（rkt 与 Docker）、OpenStack 用户往哪走、文档如何协作、以及生产环境落地案例。文章给出了完整议题与讲者名单、会场位置和注册渠道。读完你能把 KubeCon 从「会议」还原成「生态切片」：谁在讲、讲什么，就说明当时谁在推动这个项目。

---

KubeCon EU 2016 是首届欧洲 Kubernetes 社区大会，接续 2015 年 11 月在美国的那场启动会。KubeCon 完全致力于为 [Kubernetes](/) 爱好者、生产用户和周边生态提供教育与社区交流。

来伦敦和我们一起，与数百位 Kubernetes 社区成员相聚，听各种深入的技术专家演讲与用例分享。

不要错过大会上这些精彩的演讲场次：

- Ian Lewis 与 Google 开发者倡导者 Brian Dorsey 的 "Kubernetes Hardware Hacks: Exploring the Kubernetes API Through Knobs, Faders, and Sliders" [https://sched.co/6Bl3](http://sched.co/6Bl3)
- CoreOS 开发者与团队负责人 Jonathan Boulle 的 "rktnetes: what's new with container runtimes and Kubernetes" [https://sched.co/6BY7](http://sched.co/6BY7)
- Google 首席技术文档写作者 John Mulhausen 的 "Kubernetes Documentation: Contributing, fixing issues, collecting bounties" [https://sched.co/6BUP](http://sched.co/6BUP)
- OpenStack Foundation 工程总监 Thierry Carrez 的 "[What is OpenStack's role in a Kubernetes world?](https://kubeconeurope2016.sched.org/event/6BYC/what-is-openstacks-role-in-a-kubernetes-world?iframe=yes&w=i:0;&sidebar=yes&bg=no#?iframe=yes&w=i:100;&sidebar=yes&bg=no)" [https://sched.co/6BYC](http://sched.co/6BYC)
- Google 开发者倡导者 Mandy Waite 的 "A Practical Guide to Container Scheduling" [https://sched.co/6BZa](http://sched.co/6BZa)
- 纽约时报 Web 开发者 Eric Lewis 的 "[Kubernetes in Production in The New York Times newsroom](https://kubeconeurope2016.sched.org/event/67f2/kubernetes-in-production-in-the-new-york-times-newsroom?iframe=yes&w=i:0;&sidebar=yes&bg=no#?iframe=yes&w=i:100;&sidebar=yes&bg=no)" [https://sched.co/67f2](http://sched.co/67f2)
- NGINX 技术产品经理 Andrew Hutchings 的 "[Creating an Advanced Load Balancing Solution for Kubernetes with NGINX](https://kubeconeurope2016.sched.org/event/6Bc9/creating-an-advanced-load-balancing-solution-for-kubernetes-with-nginx?iframe=yes&w=i:0;&sidebar=yes&bg=no#?iframe=yes&w=i:100;&sidebar=yes&bg=no)" <https://sched.co/6Bc9>

……以及更多 <https://kubeconeurope2016.sched.org/>

~~KubeCon EU 的[门票在这里](https://ti.to/kubecon/kubecon-eu-2016)购买~~。

会场位置：CodeNode \* 10 South Pl, London, United Kingdom
住宿：[hotels](https://skillsmatter.com/contact-us#hotels)
网站：[kubecon.io](https://www.kubecon.io/)
Twitter：[@KubeConio](https://twitter.com/kubeconio) #KubeCon

Google 是 KubeCon EU 2016 的 Diamond 赞助商。下个月 3 月 10 日与 11 日来伦敦，到 #13 展位了解 Kubernetes、Google Container Engine（GKE）和 Google Cloud Platform 的全部内容！

> 💡 **译注**：为什么 2016 年的议题清单值得回看？此时 Kubernetes 刚发布 1.1，容器 runtime 还没收敛——"rktnetes" 出现在正式议题里，说明 CoreOS 的 rkt 当时被视为与 Docker 平等的候选；而 OpenStack 专场讨论「OpenStack 在 Kubernetes 世界里扮演什么角色」，反映的是 IaaS 用户对平台层归属的集体焦虑。一年之后这两条线都收敛了：rkt 项目停摆、CNI 接管网络、OpenStack 转向以容器化方式部署自身。把会议议题当成时间戳，就能看出技术选择的窗口期有多短。

## 总结

- 这是社区通告性质的文章，核心可读信息是议题清单，而不是技术论证。
- 议题分布显示 2016 年初的焦点：runtime 竞争、文档可贡献性、调度实践、生产落地（纽约时报）与负载均衡（NGINX）。
- 讲者跨越 Google、CoreOS、OpenStack、纽约时报、NGINX，说明生态不再由单一厂商独占。
- 会场与日期信息（3 月 10–11 日、伦敦 CodeNode）在原文中是以「下个月」相对表述给出的，需要结合发布日 2016-02-24 换算。
- 原文的门票链接已被划掉（会期临近或售罄），保留划除格式以忠实反映页面状态。
