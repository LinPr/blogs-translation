# KCD Argentina 2024：在容器编排的舞台上跳好 Kubernetes 探戈、踢进关键球

> 原文标题：KCD Argentina 2024: mastering the Kubernetes tango and scoring goals in container orchestration
> 原文链接：https://www.cncf.io/blog/2024/05/24/kcd-argentina-2024-mastering-the-kubernetes-tango-and-scoring-goals-in-container-orchestration/
> 发布日期：2024-05-24
> 原文作者：Angel Ramirez（Cuemby CEO，CNCF & OSPO Ambassador）

---

## 核心要点

- KCD Argentina 2024 在布宜诺斯艾利斯的 Ciudad Cultura Konex 举办，是阿根廷本地社区规模最大的一次云原生聚会。
- 议程覆盖 K8s 安全、eBPF 内核空间入门、KubeChaos 混沌实验、GenAI 圆桌，以及 Kubernetes 自动威胁响应引擎。
- CNCF Ambassador 团队（Angel Ramirez、Cristher Castro、Alvin Estrada）专程赴阿支持，由 Eduardo Spotti 带领的本地组织者与志愿者团队落地。
- 作者本人的两场内容：一场讲云原生落地的真实案例（难点在跨部门协作，收益在缩短发布周期），一场是与本地社区领袖的 AI 圆桌。
- 商业赞助方包括 Cuemby、Crubyt、Kadre、Whitestack、Craftech、BGH Tech Partner、Mercado Libre、DinoCloud、Sysarmy——本地企业的参与是社区可持续的关键。

## 导读

这是 KCD Argentina 2024 的参会回顾，作者身兼两职：既是 CNCF Ambassador，也是赞助方 Cuemby 的 CEO。文章的价值不在技术细节，而在于它呈现了区域社区活动的一条完整链路——国际 Ambassador 飞过来站台、本地组织者把议程排满、赞助商出钱出人、参会者在下班后继续交换联系方式。文中列出的议程可以当作拉美云原生社区当前关注点的切片：安全、eBPF、混沌工程、GenAI 都出现了。如果你正在筹备本地的 KCD 或 Meetup，文中关于「线下活动把网友变朋友」的那段描述，以及组织者名单的处理方式，都值得借鉴。

> 💡 **译注**：为什么 CNCF 的 Ambassador 要自费飞半个地球去参加一场区域 KCD？因为拉美、南亚这类区域社区的瓶颈往往不是技术热情，而是**与国际生态的连接**——本地开发者想知道上游项目在往哪走、想被上游看见、想拿到 CFP 与 KubeCon 的入场券。Ambassador 的角色就是把这条链路接通：他们把上游的议程、最佳实践、人脉带进来，再把本地的案例与人才带出去。所以文中「把网友变成真实的拥抱」不是客套话，那是这条连接真正发生的时刻。

---

作为 [Cloud Native Computing Foundation（CNCF）](https://www.linkedin.com/company/cloud-native-computing-foundation/)与 [TODO（OSPO）Group](https://www.linkedin.com/company/todo-group/)的 Ambassador，我最近有幸参加了 [KCD Argentina](https://www.linkedin.com/company/kcd-argentina/)。这场活动充分体现了社区精神与创新活力。与我同行的还有我敬重的同事、同为 Ambassador 的 [Cristher Castro](https://www.linkedin.com/in/cristhercastro/)与 [Alvin Estrada](https://www.linkedin.com/in/adawolfs/)，他们对拉美社区成长的支援毫无保留。

我们远赴阿根廷，是为了支持这个充满活力的本地社区，以及那支出色的组织团队：[Agustin Celano](https://www.linkedin.com/in/agustincelano/)、[☁️🛡 Alfredo Pardo](https://www.linkedin.com/in/a10o/)、[Facundo Orsi](https://www.linkedin.com/in/orsifacundo/)、[Matías Mospan](https://www.linkedin.com/in/matiasmospan/)、[Milagros Zea Cárdenas](https://www.linkedin.com/in/milagros-zea-c%C3%A1rdenas-56212217/)，以及那些以专业与投入打出漂亮一仗的志愿者们：[Pablo Esquerra Veas](https://www.linkedin.com/in/pabloesquerra/)（期待 KCD Chile 2025！）、[Camila Sofía Fernández](https://www.linkedin.com/in/camilasofiafernandez/)，整个团队由 [Eduardo Spotti](https://www.linkedin.com/in/eduardo-spotti/) 带领，正是他们的付出让这场活动大获成功。

这场活动很好地展示了阿根廷社区的热情与专业。干货演讲与动手工作坊以 Marcos Nils 的精彩开场拉开序幕，随后是 [Octavio Serpez](https://www.linkedin.com/in/octavio-serpez/) 与 [Martin Medina](https://www.linkedin.com/in/martin-medina-a06519129/) 带来的 K8s 安全；[Juliano Martins](https://www.linkedin.com/in/julianommartins/) 与 Marcelo Quadros 有一场关于 Kubernetes 采用的精彩分享；[Alvin Estrada](https://www.linkedin.com/in/adawolfs/) 介绍了内核空间中的 eBPF；还有 [Rossana Suarez](https://www.linkedin.com/in/roxsross/) 与 [Axel Gabriel Labruna](https://www.linkedin.com/in/axelglabruna/) 讲如何用 KubeChaos 把自己练成「打不死」；接着是 [Mauricio Ferreyra](https://www.linkedin.com/in/mferreyra/)、[Ulises Martins](https://www.linkedin.com/in/ulisesmartins/) 与 [Pablo Casas](https://www.linkedin.com/in/pcasas/) 的 GenAI 圆桌，由 [Eduardo Spotti](https://www.linkedin.com/in/eduardo-spotti/) 主持；最后以 [Igor Eulalio Morgado Lopes](https://www.linkedin.com/in/igor-eulalio-morgado-lopes-310687163/) 关于 Kubernetes 自动威胁响应引擎（Automatic Threat Response Engine）的演讲隆重收尾。选择实在太多，我恨不得每一场都听。

活动在美丽的 Ciudad Cultura Konex 举行，是结识老朋友、认识新面孔的绝佳机会。[Emilia Vicini](https://www.linkedin.com/in/emilia-vicini/)、[Hernán Farruggia](https://www.linkedin.com/in/hernanfarruggia/)、[Edward Monzon](https://www.linkedin.com/in/edsmon/)、[Axel Gabriel Labruna](https://www.linkedin.com/in/axelglabruna/)、[Lucio Bassani](https://www.linkedin.com/in/lucio-bassani-419106195/)、[Sergio Canales](https://www.linkedin.com/in/sergio-canales-espinoza/) 等等——如果我漏了谁，请见谅。特别感谢 [Kadre](https://www.linkedin.com/company/wearekadre/) 团队，以及 Emilia 和 Hernan，感谢你们纵身一跃加入我们。作为一名 CNCF Ambassador，我想表达我的感激。

这类活动有一个独特作用：它填补了线上联系与线下互动之间的空隙，把网友变成真实的拥抱与握手。那种同伴情谊与共同目标，让每个人在社区里都感到被重视。前方高能：照片要来了！

作为 [Cuemby](https://www.linkedin.com/company/cuemby/) 的 CEO，我相信要支持社区，尤其是在开源世界快速变化、充满不确定性的时期。我们出现在 KCD Argentina，与 [Crubyt](https://www.linkedin.com/company/crubyt/)、[Kadre](https://www.linkedin.com/company/wearekadre/)、[Whitestack](https://www.linkedin.com/company/whitestack/)、[Craftech](https://www.linkedin.com/company/craftech-io/)、[BGH Tech Partner](https://www.linkedin.com/company/bgh-tech-partner/)、[Mercado Libre](https://www.linkedin.com/company/mercadolibre/)、[DinoCloud](https://www.linkedin.com/company/dinocloud/) 与 [Sysarmy](https://www.linkedin.com/company/sysarmy10/) 这些同样乐于支持的公司一起，正体现了我们对促进协作与创新的承诺。我们通过深度参与、协作与共同创造来兑现这一承诺。集体支持带来的影响令人振奋，也强化了一个想法：我们都在为同一件事努力——用技术让世界更好、更可持续。

活动期间，我分享了一个云原生落地的成功案例。我讲了真实项目里的挑战，比如云原生与 Kubernetes 采用过程的复杂性；也讲了收获，比如缩短新特性的发布时间；以及要成功就必须持续演进。我在演讲中重点提到的一点是：公司内部跨部门的协作——包括工程与管理层——才是关键。

此外，我还主持了一场生动的圆桌炉边谈话，嘉宾是 [Hernán Farruggia](https://www.linkedin.com/in/hernanfarruggia/)、[Alvin Estrada](https://www.linkedin.com/in/adawolfs/)、[Rossana Suarez](https://www.linkedin.com/in/roxsross/) 与 [Eduardo Spotti](https://www.linkedin.com/in/eduardo-spotti/)，我们深入探讨了 AI 这个多面向的话题：成本影响、采用策略、人才招募、演进路径，甚至与区块链趋势做了对比。我也要感谢听众的积极参与和互动，你们的问题与洞见让讨论更丰富，也让 KCD Argentina 令人难忘。KCD Argentina 不只是一场活动；它庆祝的是社区、协作，以及用技术带来积极影响的共同愿景。

我要衷心感谢 Eduardo Spotti 的热情接待，他营造出一种「宾至如归」的氛围。我由衷感激他作为社区领袖、也作为个人所展现的好客。社区就是每个人，我也要感谢 Edu 的家人，他们欢迎我们、让我们成为他们的一部分，让这次经历变得非常美好。

对 Edu 的家人，我要致以全部感激与敬意——感谢你们支持并参与这场活动，让这个社区独一无二。每个人都是它的一部分！

---

## 总结

- **一场区域 KCD 的完整链路**：国际 Ambassador 站台 → 本地组织者排议程 → 赞助商出钱出人 → 参会者线下连接，四环缺一不可。
- **议程即社区关注点切片**：K8s 安全、内核 eBPF、KubeChaos 混沌、GenAI 圆桌、自动威胁响应引擎——安全与 AI 是 2024 年的两条主线。
- **演讲给同行的启示**：云原生落地的真瓶颈往往不是技术选型，而是工程与管理层之间的跨部门协作。
- **赞助的价值不在 Logo**：作者反复强调的是「沉浸、协作、共同创造」，而非曝光位；本地企业的参与决定了社区能否持续。
- **值得学习的一点**：文中把组织者、志愿者、演讲者逐一点名致谢，这种「把功劳归给具体的人」的写法，是社区运营的基本功。

一句话概括：KCD Argentina 2024 讲的是技术，成的却是人。
