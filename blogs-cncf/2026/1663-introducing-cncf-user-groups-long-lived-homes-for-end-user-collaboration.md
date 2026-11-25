# 认识 CNCF 用户组：终端用户协作的长期据点

> 原文标题：Introducing CNCF User Groups: Long-lived homes for End User collaboration
> 原文链接：https://www.cncf.io/blog/2026/11/11/introducing-cncf-user-groups-long-lived-homes-for-end-user-collaboration/
> 发布日期：2026-11-11
> 原文作者：CNCF Staff 与技术咨询委员会（TAB）

---

## 核心要点

- CNCF 终端用户社区在 KubeCon + CloudNativeCon North America 上启动 User Group 计划：按行业垂直或问题域组织，**长期存在**，直接向 CNCF 技术咨询委员会（TAB）汇报。
- 首批四个组：Platform Engineering、Public Sector、Research、Telecom，分别对应平台工程、公共部门、科研机构与电信四类终端用户。
- User Group 与 Technical Community Group（TCG）是同一路径的两个阶段：TCG 是轻量入口（每 90 天一次 meet-up、organizer 两年任期），User Group 需要 charter、TAB 批准的 chair、至少每月一次公开录制会议，并定期向 TAB 汇报健康状况。
- 一个 TCG 想晋级，必须完成足够多的产出、覆盖现有组未覆盖的空白、并通过 TAB 投票；同样的形状也适用于通往 TAG 的路径（投票方换成 TOC）。
- Platform Engineering 是完整案例：从 TAG App Delivery 下的 Working Group 起步，经去年 TAG 重组变成 TCG，现在转为 User Group，期间产出了 Platform Engineering Maturity Model 与 Platforms White Paper。
- 覆盖范围仍是空白判定标准：新组只在「云原生某个技术域存在有据可查的缺口」时成立，起点是与 TAB 的一次对话。

## 导读

这篇公告回答的是「终端用户的声音以什么组织形式存在」这个问题：过去靠一次性项目或单场活动，人散了事就散了；现在给出一个长期编制。文章把组织结构讲得很具体——User Group 的职责、问责方式（charter、录制会议、向 TAB 汇报）、与 TCG/TAG 的层级关系，并用 Platform Engineering 从 Working Group 一路走到 User Group 的经历作为实证。中间那张对比表是全文最实用的部分，能一眼看出 TCG 与 User Group 在治理、会议频率、产出义务上的差别。如果你在考虑为某个行业域（比如金融、医疗、边缘）发起社区，这篇给了明确的入口和门槛。

---

CNCF 终端用户社区在 KubeCon + CloudNativeCon North America 上启动其 User Group 计划。这些是长期存在的组，每个都围绕一个行业垂直或问题域构建，服务于终端用户社区的共同需求，并直接向 CNCF 技术咨询委员会（TAB）汇报。

## 为什么需要用户组

云原生的采用方式，在电信网络、研究实验室、公共机构和软件公司的平台团队里各不相同。每一类都有自己的约束、词汇，以及工具生态里的缺口。CNCF User Group 给这些社区一个持久的地方，围绕自身需求组织起来——而不是依赖那些在单个项目或单场活动之后就消散的一次性努力。

User Group 是这个计划的主要组织单元。它与某个行业垂直、某个问题域或 CNCF 终端用户社区的某个共同需求对齐，并按设计长期存在：用户组为项目及采用这些项目的组织承担常设职能。每个组都：

- 代表并服务其领域内终端用户的需求
- 识别 CNCF 项目组合中的缺口，并帮助吸引项目来填补
- 用无偏、务实、限定在云原生范围内的信息教育用户
- 提出由社区贡献的参考架构、最佳实践与操作指南以供发布
- 就可用性、可靠性和性能向 CNCF 项目提供反馈

用户组同时也要承担问责。每个组都在一份 charter 之下运作，由 TAB 批准的 chair 领导，至少每月举行一次公开会议并录制上传到 YouTube，并定期向 TAB 汇报其健康状况与工作。各组还被期望出现在 KubeCon + CloudNativeCon 上——无论是通过演讲、展台还是生态更新。

## Technical Community Group 与 User Group 有什么区别？

这个计划被设计成一条路径，而不是一扇单独的门。Technical Community Group（TCG）是轻量的起点：作为更广泛的 CNCF Community Groups Program 的一部分，它们充当实践者讨论某个话题、分享知识、协调未来可能举措的集结地。User Group 则是叠加在其之上的、有 charter 的长期层。

|  | Technical Community Group | User Group |
| --- | --- | --- |
| 目的 | 围绕某个话题或领域讨论、分享知识、形成集结地 | 对某个行业垂直或问题域的常设、长期覆盖 |
| 治理 | 最小化；遵循 Community Groups 流程，另加 TAB 批准 | 需要 charter；直接向 TAB 汇报 |
| 领导 | organizer（两年任期） | 经 TAB 批准的 chair（两年任期） |
| 会议 | 每 90 天一次 meet-up | 至少每月一次公开会议，录制并上传到 YouTube |
| 汇报 | 最小化 | 定期向 TAB 提交健康状况与举措更新；期望在 KubeCon 露面 |
| 工作范围 | 可自由提议带有明确交付物的举措 | 常设职能，外加举措、白皮书与参考架构 |

该治理模型预期未来多数用户组都以社区组的形式起步。一个想晋级的 TCG 必须已经完成大量举措、覆盖现有组尚未服务的缺口，并获得 TAB 批准。随后该组起草一份界定范围的 charter，由 TAB 投票表决。投票通过，用户组即成立。来源：[User Group Governance](https://endusers.cncf.io/community/technical-advisory-board/governance/#technical-community-groups)。

### 一条入口，两个目的地

社区组是整个 CNCF 共享的上车点。一个 TCG 最终落在哪里，取决于它的焦点。由终端用户驱动的领域（例如某个行业垂直）走向 TAB，成为 User Group；以项目为中心的领域走向技术监督委员会（TOC），可以成为技术咨询组（TAG）。治理文档建议 TCG 的 organizer 尽早与 TOC 和 TAB 的 chair 沟通，好让组落在正确的位置。

{{< figure src="/images/posts/cncf/1663-introducing-cncf-user-groups-long-lived-homes-for-end-user-collaboration/01-one-ramp-two-destinations.svg"
    caption="一条入口、两个去向：Community Group 是共同上车点，终端用户驱动的领域走 TAB 变成 User Group，项目驱动的领域走 TOC 变成 TAG，两条路径的晋级门槛形状相同。" >}}

TAG 路径与 User Group 路径形状相同。一个申请成为 TAG 的 TCG 必须已完成大量举措、覆盖当前已定义组之间的缺口、有与母组协作的书面记录，并获得 TOC 批准。随后该组起草 charter，由 TOC 投票，投票通过后 TAG 成立。来源：[Tech Group Governance](https://contribute.cncf.io/community/governance/tech-group-governance/#technical-community-groups)。

> 💡 **译注**：把 TCG 设成共同入口、再按「议题属于终端用户还是属于项目」分流到 TAB 或 TOC，是为了避免终端用户的需求被塞进项目治理流程里评估——项目方天然会按「是否该进某个项目」来评判，而行业垂直的诉求（合规、采购、垂直场景的参考架构）往往不落在任何单一项目的范围内。分流的意义在于让评判标准与诉求性质匹配，而不是让所有组都走同一条评审路径。

## Platform Engineering：从 TCG 到 User Group

Platform Engineering 社区展示了这条路径在实践中如何运作。它最初是前 TAG App Delivery 下的一个 Working Group，在去年的 [TAG 重组](https://www.cncf.io/blog/2025/05/07/10-years-in-cloud-native-toc-restructures-technical-groups/)中成为 Technical Community Group，现在正转为 User Group。随着时间推移，该组从对话走向产出，包括 [Platform Engineering Maturity Model](https://www.cloudnativeplatforms.com/whitepapers/platform-eng-maturity-model/) 和 [Platforms White Paper](https://www.cloudnativeplatforms.com/whitepapers/platforms/)。

成为 User Group 改变了这个社区能做的事。它现在有了 TAB 批准的 charter、一条直接向 TAB 汇报的渠道、一个常设的公开月度会议，以及在 CNCF 生态中代表平台工程终端用户的正式角色。其关注领域包括内部开发者平台、黄金路径、自助服务能力、平台即产品、开发者体验，以及 GitOps 和策略即代码这类运维实践。

> "被认定为一个 CNCF User Group，对我们来说是一个激动人心的里程碑。它验证了社区成员多年的投入，也提供了我们所需的更高可见度，用来引入新想法、吸引新人才，并一起继续塑造平台工程的未来。"
>
> —— Chris Plank（又名 Planko）

## 四个用户组，以及成长空间

该计划以四个组启动，每个服务一个不同的终端用户社区：

- [Platform Engineering](https://endusers.cncf.io/community/user-groups/platform-engineering/)：面向平台工程终端用户的云原生协作
- [Public Sector](https://endusers.cncf.io/community/user-groups/public-sector/)：面向公共部门终端用户的云原生协作
- [Research](https://endusers.cncf.io/community/user-groups/research/)：面向科研机构与科学工作负载的云原生协作
- [Telecom](https://endusers.cncf.io/community/user-groups/telecom/)：面向电信终端用户的云原生协作

新组在「云原生内部某个技术域的覆盖存在有据可查且尚未填补的缺口」时成立。如果你的社区符合这个描述，路径从与 TAB 的一次对话开始。已有举措完成记录的社区组，是天然的候选者。

## 在 KubeCon 见见 Platform Engineering User Group

了解一个用户组在做什么，最好的方式就是去见组里的人。欢迎在**第 1 天，11 月 10 日周二，下午 3:00 至 7:00，P-16B** 到 Platform Engineering User Group 的展台来。和这个组聊聊你的平台挑战，听听从 TCG 转向用户组是怎么发生的，并了解如何参与。

到不了展场？你随时可以加入对话：

- 在 [endusers.cncf.io/community/user-groups](https://endusers.cncf.io/community/user-groups/) 了解该计划与每个组
- 在 [cloudnativeplatforms.com](https://www.cloudnativeplatforms.com/) 找到会议细节与各项举措
- 在 [CNCF Slack](https://slack.cncf.io/) 加入 #platform-engineering
- 与这个组分享一份平台架构或案例研究

## KubeCon 上还有：Public Sector User Group

在政府或其他受监管环境中工作，或与之协作？Public Sector User Group 本周有两场连着的会议：

- [**Public Sector User Group Meetup: Cloud Native in the Public Sector**](https://kubecon-cloudnativecon-north-america-2026.sessionize.com/session/1374958) 是一场非正式的社交聚会，没有幻灯片也没有议程。来见见 co-chair 和其他成员，交换在受监管环境中部署云原生技术的故事，并了解如何参与。
- [**Public Sector User Group BoF: Roadmap, White Papers, Our Group**](https://kubecon-cloudnativecon-north-america-2026.sessionize.com/session/1374960) 是一场由 co-chair William Crum 和 Daniel Moch 主持的 Birds of a Feather 会议。内容涵盖该组的使命与路线图、已发布与进行中的白皮书，以及它如何与 TAB 协作。他们还会就当前工作寻求帮助，并开启一场关于公共部门最大采用挑战的讨论。

两场附属活动都面向政府雇员、承包商和军人。来不了？该组每两周在美东时间周三下午 2:00 开会。细节见 [Public Sector User Group 页面](https://endusers.cncf.io/community/user-groups/public-sector/)、[CNCF 社区页面](https://community.cncf.io/public-sector-user-group/)，或 [CNCF Slack](https://slack.cncf.io/) 上的 #ug-public-sector。

---

## 总结

- **组织定位**：User Group 是按行业垂直或问题域划分的长期单元，直接向 TAB 汇报，承担的是常设职能而不是一次性项目。
- **问责机制是硬约束**：charter、TAB 批准的 chair、至少每月一次公开且录制的会议、定期健康汇报、KubeCon 露面——这些构成 User Group 与松散兴趣小组的实质差别。
- **层级关系**：Community Group 是共享入口；终端用户域经 TAB 投票成为 User Group，项目域经 TOC 投票成为 TAG，两条路径的晋级条件（足够举措、填补空白、书面协作记录、投票通过）形状一致。
- **实证案例**：Platform Engineering 走了 Working Group → TCG → User Group 三步，产出 Maturity Model 与 Platforms White Paper，说明这条路径的产出义务是真实存在的。
- **启动阵容**：Platform Engineering、Public Sector、Research、Telecom 四组；新组只在对某个技术域存在有据可查缺口时成立，起点是与 TAB 对话。
- **容易误读之处**：User Group 不等于「本地 meetup 群」，也不等于项目的工作组——它没有代码交付义务，考核的是对终端用户需求的代表、教育与参考架构产出。
