# 孟买 Maha Mahotsav——KubeCon + CloudNativeCon 印度站

> 原文标题：Mumbai Maha Mahotsav – KubeCon + CloudNativeCon India edition
> 原文链接：https://www.cncf.io/blog/2026/06/02/mumbai-maha-mahotsav-kubecon-cloudnativecon-india-edition/
> 发布日期：2026-06-02
> 原文作者：Sonali Srivastava（KubeCon + CloudNativeCon India 2026 联合主席）

---

## 核心要点

- KubeCon + CloudNativeCon India 2026 于 **6 月 18–19 日**在孟买 BKC 的 Jio World Convention Centre（JWCC）举办，作者是本届议程联合主席 Sonali Srivastava。
- 会期正撞季风：原文的措辞是「带一把折叠伞——不是可选项」，另配快干衣物、防水凉鞋、手机与笔记本的防水袋。
- 市区出行分四层：Metro（快、带空调、便宜）、Local Train（极快极便宜但高峰极挤）、Uber/Ola/Rapido、BEST 公交；BKC 本身可步行。
- 孟买郊区铁路每天运送数百万乘客、从黎明前跑到接近午夜，这也是 dabbawala 每个工作日送达数千份自做饭菜的基础——错误率约每 600 万次配送 1 次。
- 作者点名 5 场值得关注的演讲：MultiKueue 的全球 GPU 调度、用 policy-as-code 自动化 RBI 合规、不泄露 IP 的 SBOM 密码学审计、kagent + kgateway 的自愈集群、Cilium 的金融零信任。

## 导读

这是一篇写给所有飞往孟买参会的人的落地指南，而不是技术文章：作者以本届议程联合主席的身份，把「为什么是孟买」和「到了孟买怎么活」两件事放在一起讲。前半段讲这座城市的运行节奏——凌晨三点开工的 Sassoon Dock、跑了一百三十多年的 dabbawala 送餐系统、今天承载印度最大银行与交易所的工程文化；后半段是可执行清单：场馆、季风装备、四种交通工具的取舍、值得安排的半日行程、街头小吃与老牌咖啡馆、精酿酒吧和需要正装出席的餐厅。最后作者给出 5 场她认为最值得排进日程的演讲，以及一句「早点买票，去年就卖光了」。读完你能直接把行李清单、市内交通方案和会议日程定下来。

---

欢迎来到孟买——梦想之城，在这里「野心」是唯一被认可的着装要求——它也是 KubeCon + CloudNativeCon India 2026 的举办城市。

作为今年议程的联合主席，我花了几个月时间琢磨：到底是什么让这一届 KubeCon + CloudNativeCon 与众不同。想得越久，我越确信这座城市本身就是答案的一部分。

这篇文章是写给所有为这场大会来到孟买的人的。不管你是从班加罗尔还是柏林飞过来，下面这些内容能帮你把在这座非凡城市里的时间用到极致。

## 一座不睡觉的城市

孟买的 Sassoon Dock 凌晨三点左右就开工，每天吞吐成吨的海鲜，养活了周边整条供应链上的生计。等到这座城市的大多数人喝上早晨那杯 chai，Sassoon Dock 已经运转了五个小时。

本地火车网络每天运送数百万乘客，是世界上最繁忙的郊区铁路系统之一，天没亮就发车，一直跑到接近午夜。

*图片来源：[Wikipedia](https://en.wikipedia.org/wiki/Dabbawala#/media/File:Dabbawalasmumbai.jpg)*

这些火车也正是 [dabbawala](https://en.wikipedia.org/wiki/Dabbawala) 能在每个工作日把数千份家里做的午餐送到全城办公室的原因——错误率大约是每 600 万次配送出 1 次差错。

没有 GPS，没有追踪 App。只有每个 tiffin 饭盒上一套彩色编码的字母数字标记、本地火车的时刻表，以及一套从 1890 年运转至今的协作信任。这种运营精度足以让一位资深 SRE 真的动情。

> 💡 **译注**：dabbawala 值得被工程人当作案例看，是因为它把「路由决策」提前编译进了静态标识——字母数字编码直接写清起点站、目的地站和交接人，配送过程中不再需要任何实时查询或中心调度。这等价于把控制平面压缩到数据平面的标签里：省掉了可观测性与协调开销，代价是编码空间必须预先约定、且无法动态改道。这也是原文把它称作「运营精度」而非「物流奇迹」的原因。

## 孟买与技术

今天，这座城市支撑着印度一些最大的银行、证券交易所、支付平台、OTT 服务和企业系统。这孕育出了一种围绕可用性、可观测性、基础设施自动化和安全的强工程文化。

云原生技术在这里与现实世界的运维需求深度绑定：无论是交易时段内处理金融交易、在体育直播期间给流媒体平台扩容，还是支撑 7×24 运转的物流网络。

## 规划你的行程

[KubeCon + CloudNativeCon India](https://events.linuxfoundation.org/kubecon-cloudnativecon-india/register/) [6 月 18–19 日]——由 [Cloud Native Computing Foundation（CNCF）](https://www.linkedin.com/company/cloud-native-computing-foundation) 汇聚来自领先开源与云原生社区的采用者与技术人。

### 场馆

大会在孟买 Bandra Kurla Complex（BKC）的 Jio World Convention Centre（JWCC）举行，这是亚洲最现代化的会展设施之一。

### 天气与行李

衣服带轻薄、快干的面料。**带一把折叠伞——不是可选项**。防水凉鞋或者一双不怕泡水的鞋，比运动鞋更合适。给手机和笔记本准备一个小防水袋或几个密封袋是值得的。

不过孟买的季风雨真的壮观。暴雨时站在 Marine Drive 海滨大道上看阿拉伯海变成灰绿色，是那种会一直留在你记忆里的体验。

要看实时天气，关注 [India Meteorological Department Mumbai](https://mausam.imd.gov.in/mumbai/) 以及 X 上的地区天气账号。

### 市内出行

一旦你弄懂了孟买的本地交通生态，会发现它层次分明且相当有趣。

- **Metro（地铁）：** 孟买地铁网络快、有空调、非常便宜。住在西郊或 Bandra 一带的参会者很适用。
- **Local Train（本地火车）：** 郊区铁路网是这座城市真正的生命线——极快、极便宜，但高峰时段极其拥挤。
- **Uber / Ola / Rapido：** 覆盖广、总体可靠。郊区可以叫 auto-rickshaw（三轮出租），打表计价，适合短途。
- **BEST 公交：** 线路密集，部分有空调；熟悉线路之后很好用。

**实用建议：** BKC 本身适合步行，环境也舒服。多数会议酒店打车几分钟就到。但要为堵车留余量，任何跨城行程都多留一点时间。

## 在孟买可以做什么

当你在会议议程的技术能量里被点燃、被激励之后，就该去吸收孟买的文化能量了。从这里开始。

### 走走看看

住在孟买，你有机会同时享受 Kashid 的海滩和 Lonavala 的山。我在这两个相反的方向上都走过，从孟买开车各约一小时。

#### Gateway of India（印度门）

这座 1924 年建成的玄武岩拱门立在 Apollo Bunder 海滨，是孟买的标志。黄昏时来——背后是 Taj Mahal Palace Hotel，前方是海港。

*图片来源：[Wikipedia](https://en.wikipedia.org/wiki/Gateway_of_India#/media/File:Panoramic_view_of_Taj_Palace_Hotel_and_Taj_Tower_with_the_iconic_Gateway_of_India_in_the_background_(cropped).jpg)*

#### Lonavala（一日游——距孟买 80 公里，车程约 1.5–2 小时）

Lonavala 是嵌在 Sahyadri 山脉里的山间小镇，孟买人躲避城市炎热与噪音的首选去处。季风期的瀑布很戏剧化，山谷碧绿，还有著名的 chikki（一种花生糖）。如果你有一个空闲的日子，值得一去。

#### Bollywood Park——孟买 Film City

Goregaon 的 Film City 是宝莱坞相当一部分作品诞生地，而 Bollywood Park 是官方授权、可以正式体验它的方式。2–3 小时的导览会带你穿过真实拍摄片场、电视剧布景和标志性外景地。

### 吃

孟买的饮食文化值得单独写一篇，但以下是必知项。

#### 街头小吃——不能错过

孟买的街头小吃是一种城市公共制度。vada pav——把香料调味的土豆饼夹进松软的小面包，抹上绿色酸辣酱、撒上蒜粉——是这座城市非官方的吉祥物。Dadar 站附近最好吃。另一个是 pav bhaji：黄油炒香的蔬菜泥配烤过的面包，最后挤上青柠汁。黄昏时的 Chowpatty Beach 是经典场景。

#### 咖啡馆

孟买的咖啡馆文化沿着两条并行轨道发展：一条是近一个世纪几乎没变过的老 Irani 咖啡馆，另一条是过去十年爆发的精品咖啡新浪潮。两条都值得花时间。

- [**Leopold Café**](https://www.google.com/search?q=Leopold+Cafe+Mumbai)——自 1871 年起就是 Colaba 的地标。墙上留着 2008 年袭击事件的弹孔，有冰啤酒、还不错的食物，以及 150 年来旅人穿梭留下的那种气场。去一次。
- [**Kyani & Co.**](https://www.google.com/search?q=Kyani+and+Co+Mumbai)——硕果仅存的伟大 Irani 咖啡馆之一，1904 年在 Marine Lines 附近开业。brun maska、chai，还有那种可以坐几个小时的卡座。完全没变，也正因如此更好。
- [**Café Mondegar**](https://www.google.com/search?q=Cafe+Mondegar+Colaba+Mumbai)——Colaba 人最爱的街区咖啡馆，以覆满每面墙的 Mario Miranda 壁画闻名。冰镇 Kingfisher、点唱机，一种无可替代的气氛。

#### 精酿酒吧

BKC 及周边有相当扎实的精酿啤酒场景，会后放松非常方便。

- [**Doolally Taproom**](https://www.google.com/search?q=Doolally+Taproom+Andheri+Mumbai)——出自印度最早的微型啤酒厂。气氛松弛，有桌游，酒柱上有 Belgian Witbier 和 Apple Cider。要去的分店在 Andheri。

*图片来源：Google Photos，由 Doolally 所有者提供*

- [**Gateway Taproom BKC**](https://www.google.com/search?q=Gateway+Taproom+BKC+Mumbai)——孟买最早一批精酿啤酒厂之一，就在 BKC 里面。以 White Zen、Doppelganger 闻名，餐单也足够认真，可以直接当晚餐目的地。
- [**British Brewing Company**](https://www.google.com/search?q=British+Brewing+Company+BKC+Mumbai)——印度金融区正中的一间英式酒馆。啤酒选择扎实，木质内装温馨，适合耗掉一个漫长的夜晚。

#### 🍽️ 餐厅

如果你打算在孟买为一顿晚餐破费，这几间值得为它换身衣服。

- [**Golden Dragon – Taj Mahal Palace**](https://www.google.com/search?q=Golden+Dragon+Taj+Mahal+Palace+Mumbai)——粤菜与川菜，餐厅本身就带着真实的历史。

*图片来源：Google Photos，由 Golden Dragon 提供*

- [**Gaylord Restaurant**](https://www.google.com/search?q=Gaylord+Restaurant+Mumbai+Churchgate)——1956 年开业、位于 Churchgate 的孟买老字号。大陆菜与北印度经典菜，环境比这份名单上任何一家都更古老。那种会提醒你「这座城市一直是国际化的」的地方。
- [**Ziya – The Oberoi Mumbai**](https://www.google.com/search?q=Ziya+Oberoi+Mumbai)——Marine Drive 之上的当代印度精致料理，可以望见「女王的项链」海岸灯带。精致、有创造力，是这座城市最优雅的餐厅之一。

## 5 场值得关注的演讲

- [GPU Hunter: Architecting Global GPU Availability With MultiKueue](https://kccncind2026.sched.com/event/2IW3k/gpu-hunter-architecting-global-gpu-availability-with-multikueue-kishore-jagannath-ram-j-a-google?iframe=yes&w=100%&sidebar=yes&bg=no)——Kishore Jagannath & Ram J A，Google
- [Keynote: Automating RBI Compliance With Unified Policy-as-Code](https://kccncind2026.sched.com/event/2IW1r/keynote-automating-rbi-compliance-with-unified-policy-as-code-jim-bugwadia-founder-and-ceo-nirmata-ashwath-kumar-head-of-security-razorpay?iframe=yes&w=100%&sidebar=yes&bg=no)——Jim Bugwadia（Nirmata 创始人兼 CEO）& Ashwath Kumar（Razorpay 安全负责人）
- [Commit-Then-Disclose: Cryptographic SBOM Auditing Without IP Leakage](https://kccncind2026.sched.com/event/2IW26/commit-then-disclose-cryptographic-sbom-auditing-without-ip-leakage-sharvil-bhatt-reliance-industries-limited-swastik-gour-improving?iframe=yes&w=100%&sidebar=yes&bg=no)——Sharvil Bhatt（Reliance Industries）& Swastik Gour（Improving）
- [Zero-GPU Autopilot: Orchestrating Kagent and Kgateway for Private, Self-Healing Clusters](https://kccncind2026.sched.com/event/2IW2X/zero-gpu-autopilot-orchestrating-kagent-and-kgateway-for-private-self-healing-clusters-ashok-m-digitalocean-dillibabu-sampath-wells-fargo?iframe=yes&w=100%&sidebar=yes&bg=no)——Ashok M（DigitalOcean）& Dillibabu Sampath（Wells Fargo）
- [Zero Trust for Fintech: Building Secure Banking Infrastructure With Cilium](https://kccncind2026.sched.com/event/2IW4l/zero-trust-for-fintech-building-secure-banking-infrastructure-with-cilium-prasta-maha-herbert-sianturi-krom-bank-indonesia?iframe=yes&w=100%&sidebar=yes&bg=no)——Prasta Maha & Herbert Sianturi（Krom Bank Indonesia）

## Amachi Mumbai 在等你

**在票卖光之前[注册](https://events.linuxfoundation.org/kubecon-cloudnativecon-india/register/) KubeCon——就像去年一样！**

我已经联合主持今年的 KubeCon India 好几个月了，我想坦诚地告诉你为什么我认为你应该来。两年前我从金奈搬到这里，孟买至今还在让我意外。这座城市有一种方式，让你觉得自己的野心是合理的——如果你有一个好想法，并且愿意为它付出，城市会为你腾出位置。那种能量是有传染性的，它也会出现在 KubeCon 的会场里。

不管你是为平台工程、AI 基础设施还是供应链安全而来，议程里都有实打实的内容等你自己去发现。项目展区的展位让你有机会和真正支撑你基础设施的人建立联系、理解他们的动机。但在演讲之外，还有一些更难用语言描述的东西。[女性社区聚会](https://kccncind2026.sched.com/event/2NDGX/womens-community-gathering?iframe=yes&w=100%&sidebar=yes&bg=no) 欢迎每一个想分享自己旅程、想激励他人的人。我会在 MCP Dev Summit 演讲，也会在 KubeCon 做 keynote 和联合主持。过来打个招呼吧，我们可以聊开源、云原生、安全、AI 辅助开发、食物、云原生女性，或者我个人最喜欢的——做母亲这件事。你也可以随时在 [LinkedIn](https://www.linkedin.com/in/sonali-srivastava-530782ab/) 上找到我。

孟买见 🚀

---

## 总结

- **这是一份落地手册，不是议程摘要。** 真正有价值的是那些可执行的细节：折叠伞是硬性要求、防水鞋优先于运动鞋、跨城行程必须留出堵车余量。
- **季节性风险集中在 6 月。** 会期正落在季风峰值，装备决定体验；原文没有给降雨概率，只给了「必带伞、快干衣、防水袋」这一组结论。
- **交通按距离分层选择。** BKC 内部步行，短途 auto-rickshaw，跨城用 Metro 或叫车；本地火车是本地人的最优解，但不是第一次来的人的最优解。
- **城市本身就是议程的一部分。** 作者把 Sassoon Dock、dabbawala 和本地铁路当作「运营精度」的例子来讲，这是她认为孟买工程文化的来源。
- **如果只安排一件事：** 挑一场演讲之外的城市体验——黄昏的印度门、Lonavala 一日游，或 Chowpatty 的街头小吃。
- **购票要早。** 原文明确提到去年的票卖光了，这是唯一的行动项提醒。
