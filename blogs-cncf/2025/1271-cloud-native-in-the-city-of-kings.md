# 王者之城里的云原生：KCD 利马现场

> 原文标题：Cloud Native in the City of Kings
> 原文链接：https://www.cncf.io/blog/2025/08/14/cloud-native-in-the-city-of-kings/
> 发布日期：2025-08-14
> 原文作者：Jake Pineda

---

## 核心要点

- Kubernetes Community Days（KCD）利马站在一个周末举办，**全天到场超过 600 人**，场地满员、场场爆满，中途周边与挂绳发完但热度未减。
- 讲者与参会者来自巴西、阿根廷、智利、哥伦比亚、危地马拉、委内瑞拉、美国和秘鲁，跨国协作是这场活动的底色。
- 秘鲁在培养新贡献者上进展显著，尤其是 **Kubestronauts** 群体不断壮大，已让秘鲁成为拉美云原生势能的中心枢纽。
- 企业圆桌覆盖银行、咨询、采矿、教育、培训与政府等行业，说明云原生实践已在拉美各行业深扎根。
- 会后作者（洪都拉斯移民之子）的判断是：拉美不缺人才，缺的是让人才彼此连接并走上全球舞台的舞台本身。

## 导读

这是一篇活动复盘，写的是 2025 年 8 月在利马举办的 KCD（Kubernetes Community Days）。作者 Jake Pineda 以 CNCF 员工与主题演讲者的双重身份，记录了这场 600 余人规模区域会议的组织方式、跨国参与格局，以及一场企业圆桌透露出的行业分布。文章真正有价值的部分在于它呈现了「区域社区如何长成」：由五位本地组织者牵头、PUCP 提供场地、周边国家社区互相支援。对关心社区运营或拉美市场的人来说，这是一份现场观察而非通稿。

---

利马，秘鲁——「Ciudad de los Reyes」（王者之城）——刚刚过去的这个周末举办了一场本区域最有活力、参与人数最多的 Kubernetes Community Days（KCD）。从一开始就很清楚：这是一场由国际合作与对云原生技术的共同热情塑造起来的聚会，其影响遍及整个拉丁美洲。

讲者与参会者来自巴西、阿根廷、智利、哥伦比亚、危地马拉、委内瑞拉、美国和秘鲁。这种多元的代表性显示出，本区域围绕开源技术的连接有多么紧密——不同国家的社区成员都在积极为共同成长出力。

活动满员，每一场分享都挤满了人。让我印象最深的是，参会者带来的热情与能量完全比得上 KubeCon + CloudNativeCon——只不过这一次，它就发生在利马。从我走进场馆的那一刻起，气氛就是带电的。我们估计，全天有超过 600 人与我们同在。即便到活动中段我们的周边和挂绳就发完了，热度也从未下降。事实上，等到 Pavel Puclla 以惊人的热情主持闭幕抽奖时，房间看起来比早上还要满。

周五晚上，我们聚在一起参加讲者招待会。我们共享了一顿美味的本地餐食，并观看了一场呈现秘鲁人民故事、抗争与胜利的文化演出。这是与本地社区和文化建立连接的有力方式。那天晚上，我们讨论了各自国家的云原生社区如何运作、我们面临哪些挑战，以及我们正在探索哪些策略来扩大参与和采用。我们也分享了如何用云原生工具推动实质性成果的成功案例。

与活动主办方 PUCP 的代表见面是另一个亮点。他们表达了扩大云原生技术方面工作的意愿，我也有机会分享了一些关于更广泛社区以及秘鲁在本区域领导力的见解。秘鲁在培养新贡献者方面取得了令人瞩目的进展——尤其是在不断壮大的 **Kubestronauts** 群体中——并已成为拉美势能的中心枢纽。

作为洪都拉斯移民的儿子，这场活动对我有很深的个人意义。我一直希望看到更多来自拉美的云原生领袖涌现出来，在全球开源生态中占据他们应有的位置。KCD 利马是朝这个目标迈出的清晰一步。这场活动不只是展示了区域人才——它把这些人才托举了起来。它给了我们一个共同协作、学习和领导的空间。

我还有幸主持了一场关于企业云原生的圆桌讨论。对话聚焦于真实世界的挑战、成功案例与最佳实践。圆桌嘉宾来自多个行业，包括银行、咨询、采矿、教育、培训与政府。虽然涉及的行业远未穷尽，但它反映出云原生实践正在拉美各地扎下多深的根。

> 💡 **译注**：KCD（Kubernetes Community Days）是 CNCF 支持的本地化社区会议品牌，由各地志愿者自行组织、CNCF 提供品牌与部分资源支持。它与 KubeCon 的区别不只是规模：KCD 的议程由本地组织者按当地技术成熟度决定，因此「企业圆桌里出现采矿、政府」这类组合反而是区域市场真实需求的直接读数——这正是全球性大会难以反映的信息。

跨国协作的协调程度，以及各方对 KCD 利马的共同投入，清楚地说明这是一场区域运动。这场活动展示了拉丁美洲云原生生态的规模、人才与投入程度。

## 致谢

### **衷心感谢组织者：**

Carol Valencia（CNCF Ambassador）

Pavel Puclla（Se.Colectiva CEO）

Jean Paul Lopez（Red Hat 高级顾问）

Juan Manuel Chavez（BCP 产品负责人）

Ronald Requena（Mibanco 高级工程师）

感谢 PUCP 承办本次活动并支持秘鲁的社区成长。

也真诚感谢所有让这场活动得以实现的讲者：

### **讲者**：

Almendra Paz Rodriguez, Bianca Torres, Bruno Lopes, Caio Medeiros Pinto, Cami Martins, Carlos Martin Candela Espichan, Carolina Herrera Monteza, Daniel Román, Dante Medico Mejia, David Dali Susanibar Arce, Diana Alfaro, Eddú Meléndez Gonzales, Edmar Campos Cardoso, Edson Ferreira, Eduardo Munari, Eduardo Spotti, Emma Flores, Enzo Venturi, Ernesto Cardenas, Francisco Meneses, Gabriel Gómez de la Torre Parodi, Geoffroy Meder, Gina Alegre Milla, Glisse Lisbeth Jorge Malca, Gustavo Carvalho, Hugo Guerrero, Igor Eulálio, Ivan Contreras, Jack Torpoco, Jake Pineda, Jean Paul López, Jhon Inga, Jorge Luis Eduardo Avila Celada, Josef Calderon, Josua Castro, Juan Carlos Salvador, Juan Manuel Chávez, Jürgen Anders Guerra Ramos, Ken Esparta, Luis Falero Otiniano, Luis Rojas, Max Zeballos Torres, Nefi Arroyo, Nelson Luis Contreras Centeno, Paul Escarcena, Peter Lescano, Rafael Brito, Roberto Magallanes Martinez, Rodolfo Barzola Valdez, Rodrigo Alvarez, Sebastián Burgos, Sergio Méndez, Stanislav Yanallalli Emeliev, Stevenson Ramirez, Valeria Alexandra Villacorta Landeo, Willian Marchan Aranda, Yahaira Lisseth Perez Becerra。

感谢你们分享专业知识，帮助这个社区成长。

拉丁美洲的云原生有着光明的未来，而像 KCD 利马这样的活动会持续把这份势能往前推。如果你在考虑加入拉美云原生社区，那就为美食而来，为专业洞见而留。你不会后悔。

---

## 总结

- **区域会议的天花板比预期高**：600 余人、满员、场场爆满，说明拉美对云原生的需求已经能撑起接近 KubeCon 强度的本地活动。
- **跨国参与是这类 KCD 的结构性特征**：八个国家的讲者与参会者，意味着议程必须服务整个区域的成熟度差异，而非单一城市。
- **Kubestronauts 是可见的人才管道指标**：CNCF 认证体系培养出的这批人，正成为秘鲁乃至拉美社区的组织骨干。
- **行业圆桌比技术议程更能反映落地深度**：银行、采矿、政府同时出现在企业云原生讨论里，说明采用已越过互联网公司阶段。
- **社区增长的关键变量是「承载空间」**：作者的核心观点不是拉美缺人才，而是缺让人才连接、展示并走向全球的舞台。一句话概括：把本地热情接进全球网络，才是 KCD 的真正产出。
