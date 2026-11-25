# 细粒度授权里，什么时候才真的需要属性？

> 原文标题：When do you need attributes in fine-grained authorization?
> 原文链接：https://www.cncf.io/blog/2024/02/12/when-do-you-need-attributes-in-fine-grained-authorization/
> 发布日期：2024-02-12
> 原文作者：Omri Gazitt

---

## 核心要点

- ABAC 当年是为了解决 RBAC 的「角色爆炸」而生的，但当你想把访问权限定到**某一个具体资源**、**某一小组用户**时，属性会退化成另一种角色，同样陷入爆炸——因为每个资源都得有一个专属属性值。
- ReBAC 用**关系**作为一等概念替掉逐条授权：把文件放进文件夹、把用户放进组、给组在文件夹上授 `viewer` 角色，就能靠传递关系覆盖全部成员；这也是 Google Drive / Docs 背后的模型，源自 Google 的 Zanzibar 论文。
- 但关系不是全部，有三类场景仍必须回到属性：**全局封禁开关**（`disabled`）、**数值表达式求值**（`approval_limit > claim.value`）、**环境属性**（时区、日期时间、IP、设备、地域）。
- 用关系去建模环境属性会逼你发明「用户到 IP」「用户到时区」这类合成关系，还得由应用自己维护，复杂度不减反增。
- 真正灵活的模型把两种方式合进**同一份策略**：Topaz 的策略语言既能 `ds.check` 查关系图，也能在同一个 `allowed` 块里读 `input.user.properties` 做布尔/数值判断。
- 判断口径很简单：**描述「谁和谁有关系」用关系，描述「此刻此地的条件是否成立」用属性**。

## 导读

这篇文章回答一个很实际的问题：既然 ReBAC 已经能把层级化的资源与用户管得很好，为什么还要在授权策略里保留属性？作者的论证路径是先把 ABAC 的历史动机摆出来——它本是为了给 RBAC 解围——然后指出属性在「精确到单个资源」时同样会爆炸，由此引出关系模型；接着用三个反例（kill switch、审批额度、环境条件）说明关系的边界在哪，最后给出把两者合进同一份策略的写法。如果你正在选授权引擎，或者已经上了 ReBAC 却发现总有些规则塞不进去，这篇能帮你判断那些规则究竟该归到哪一层。

---

细粒度授权指的是这样一件事：验证一个主体（通常是用户）是否有权限对某个特定资源（比如一份文档）执行某个动作。

[基于属性的访问控制（ABAC）](https://www.aserto.com/use-cases/attribute-based-access-control-abac)当初被发明出来，是为了从[基于角色（RBAC）](https://www.aserto.com/use-cases/multi-tenant-saas-rbac)的做法扩展出去——后者受困于扩展性问题（也就是「角色爆炸」）。在传统 ABAC 系统里，做法是把用户身上的属性与资源身上的属性做匹配。比如某个用户带有「绝密许可」属性，那么凡是带「绝密」属性的文档他都能访问。如果一个领域能轻松地离散成资源与用户两侧的有限个属性，ABAC 就兑现了它的承诺。

## 属性也有扩展性问题

但在实际场景中，ABAC 的做法并不能总是扩展。举个例子：如果我想把某个**特定文件**的访问锁到**特定一组用户**身上，我就得为那个文件建模一个专属属性（比如 `file-1`），并确保只有被授予同一属性的用户才有访问权。这样用起来，属性跟角色没有区别，同样受制于「角色爆炸」问题：用户对他能访问的每一个资源，都需要被显式赋权（通过角色或属性）。这显然不是可扩展的模型。

下图示意授权模型为解决规模问题而走过的路径：

{{< figure src="/images/posts/cncf/709-when-do-you-need-attributes-in-fine-grained-authorization/01-model-evolution.svg"
    caption="RBAC 因角色爆炸催生 ABAC；ABAC 在需要精确到单个资源时同样爆炸，于是催生以关系图为中心的 ReBAC；最终属性作为「条件与状态」的补位者回到同一份策略里。" >}}

## 关系可以帮忙

把资源和用户组织成层级会有帮助。而把连接这些层级的**关系**定义成一等概念，会成为驾驭复杂性的一件有力工具。

举例来说，如果我能把文件放进文件夹、把用户放进组、再给这个组在文件夹上授予 `viewer` 角色，我就可以不再把角色或属性直接指派给用户与资源，而是用可传递的关系来表达这些指派。更进一步，我可以嵌套组或文件夹，并把传递求值交给专门的图处理器，而不是「手工」去算。

这就是所谓的[基于关系的访问控制（ReBAC）](https://www.aserto.com/use-cases/relationship-based-access-control-rebac)。它也是 Google Drive 与 Google Docs 底层的模型，经由 Google 的 [Zanzibar](https://research.google/pubs/pub48190/) 论文而广为人知，并且被证明对用户和管理员而言都足够直观、容易理解。

> 💡 **译注**：ReBAC 的「可扩展」并不是把规则变少，而是把**授权写在哪一层**换掉了。RBAC/ABAC 要在「用户 ↔ 资源」这条边上逐对记录，边数随用户数乘资源数增长；ReBAC 只需要记录「文件在文件夹里」「用户在组里」这类**结构边**，具体某个用户对某个文件有没有权限，是运行时沿图递归算出来的。代价是求值变贵、依赖图存储的一致性，收益是权限变更只改一处——把用户移出组，他名下所有文件的访问权一次性失效。

## 属性依然重要

但在大多数真实场景里，关系并不是故事的全部。那我们什么时候该继续用属性？

### 拒绝场景——用户的「一键切断」

如上所述，在文档管理系统里授权文档访问，是关系型访问控制的绝佳场景，因为用户、组、文件夹、文件都恰好能嵌进层级结构。但如果我们要禁用某个特定用户呢——比如因为他表现出了可疑行为？

我们不希望把他与各组的全部关系都删掉，然后再一条条重建。相反，我们希望在这个用户身上有一个「覆盖」属性（比如 `disabled`），并且能够立即切断他对任何资源的访问，即使他与该资源之间确实存在关系。

### 通过表达式求值来判定访问

访问控制逻辑常常需要拿用户去对一个数值或布尔表达式求值——比如他的审批额度。举个例子：某位理赔专员可以审批 5 万美元以下的索赔，超过这个数额的必须转给经理。

数值表达式用属性建模比用关系建模容易得多：用户身上有一个审批额度属性（$50,000），索赔单上有一个金额（$40,000）。授权逻辑求值的表达式大致是 `user.approval_limit > claim.value`。这比去建模各种依赖审批额度的关系类型要容易指定得多——比如 `can_approve_under_50k`、`can_approve_under_75k` 等等。

数值表达式求值在扩展性上远胜静态的关系指派，这类场景就该用它。

### 环境属性

有时访问控制逻辑需要求值外部数据，比如用户所在的时区、当前日期时间，或者 IP 地址。举个例子：某个外包人员只应在工作时间、通过 VPN 连接、并且处于特定地理区域内时才能访问某份文档。

这些环境属性与用户或资源并不直接相关——它们体现的是另外一些可能进入授权决策的要素，比如设备、位置和时间。

传统上，这正是基于属性的访问控制大放异彩的地方。用关系来建模这些会带来显著挑战，可能逼你发明一些合成关系（用户到时区、用户到 IP 地址等等），再由应用去管理，结果是在增加复杂度，而不是在管理复杂度。

环境属性显然是属性优于关系的场景。

下图对比两类模型各自擅长的判定：

{{< figure src="/images/posts/cncf/709-when-do-you-need-attributes-in-fine-grained-authorization/02-relationship-vs-attributes.svg"
    caption="关系负责「结构」——谁和谁有关系、权限如何沿层级传递；属性负责「状态与条件」——全局开关、数值表达式、时间地点设备。硬要把后者塞进关系，就得造出合成关系。" >}}

## 把属性与关系合在一起

一个真正灵活的授权模型，允许把基于关系的访问控制与基于属性的访问控制合并进**同一份**授权策略。幸运的是，[Topaz](https://www.topaz.sh/) 授权引擎正是为此而生的！前面描述的三种场景，用 Topaz 策略表达起来都很简单。

### 用户「一键切断」

这份策略的做法是：如果用户与目标文档之间存在带 `can_read` 权限的关系，**并且**该用户没有 `disabled` 属性，就允许访问。

```
allowed {
 # check if the user can_read the document
 ds.check({
   "subject_type": "user",
   "subject_id": input.user.id,
   "relation": "can_read",
   "object_type": "document",
   "object_id": input.resource.document_id
 })

 # also check whether the user is not disabled
 !input.user.properties.disabled
}
```

### 表达式求值

这份策略的做法是：如果理赔专员是该索赔单的 owner，**并且**索赔金额低于该专员的审批额度，就允许他审批。

```
allowed {
 # check if the user is the owner of the claim
 ds.check({
   "subject_type": "user",
   "subject_id": input.user.id,
   "relation": "owner",
   "object_type": "claim",
   "object_id": input.resource.claim_id
 })

 # get the claim object
 claim := ds.object({
   "object_type": "claim",
   "object_id": input.resource.claim_id
 })
 # check claim value is under user's approval limit
 claim.claim_value < input.user.properties.approval_limit
}
```

### 环境属性

这份策略的做法是：如果用户与目标文档之间存在带 `can_read` 权限的关系，**并且**本次访问发生在工作日，就允许访问。

```
allowed {
 # check if the user can_read the document
 ds.check({
   "subject_type": "user",
   "subject_id": input.user.id,
   "relation": "can_read",
   "object_type": "document",
   "object_id": input.resource.document_id
 })

 # check if access is during a workday
 workdays := ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
 now := time.now_ns()
 day := time.weekday(now)
 day == workdays[_]
}
```

> 💡 **译注**：注意这三段策略的结构完全一致——一个 `allowed` 块内部既有 `ds.check`（图查询，关系侧），也有直接对 `input` 的属性判断（属性侧）。真正的分界线不在「用哪个引擎」，而在**同一次求值中把两类事实放在一起看**：关系回答「他本来有没有权限」，属性回答「此刻还该不该给他」。这也解释了为什么 kill switch 不该做成「删关系」——删关系是有副作用的写操作，而属性判断是幂等的读。

## 来试试 Topaz！

想上手 [Topaz](https://www.topaz.sh/)，可以跟着 quickstart 走，再看看那些教程！如果有任何问题，欢迎到 [Topaz 社区 slack](https://www.aserto.com/slack) 里提问。

Happy hacking!

---

## 总结

- **属性没有过时，但它不再是默认答案**：ABAC 在「有限个离散属性」的领域里依然好用；一旦要精确到单个资源，它就和 RBAC 一样爆炸。
- **ReBAC 解决的是授权书写的粒度问题**：把「谁有权限」从逐条指派改成沿层级传递的关系，权限变更从 N 次变成 1 次，代价是求值要依赖图处理器。
- **三类场景必须用属性**：全局封禁（kill switch）、数值/布尔表达式（审批额度、限额）、环境条件（时间、地点、设备、IP）。这三类的共同点是它们描述的**不是资源结构，而是判定时的状态**。
- **不要用关系硬凑环境属性**：造「用户到 IP」这类合成关系，会把应用变成一张手工维护的图，复杂度只增不减。
- **最佳实践是同一份策略里混用**：像 Topaz 那样在一个 `allowed` 块里同时 `ds.check` 关系图、读 `input.user.properties` 判断属性，才能既保住可扩展性，又保住表达力。
