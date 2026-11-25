# KubeVirt 热迁移实战：用 Kube-OVN 实现网络透明

> 原文标题：KubeVirt Live Migration Mastery: Network Transparency with Kube-OVN
> 原文链接：https://www.cncf.io/blog/2025/03/20/kubevirt-live-migration-mastery-network-transparency-with-kube-ovn/
> 发布日期：2025-03-20

---

## 核心要点

- 在 VM Spec 里加一个注解 `kubevirt.io/allow-pod-bridge-network-live-migration: "true"`，Kube-OVN 就会接管迁移过程中的网络处理，无需改动网络配置。
- 默认情况下 KubeVirt **不支持** bridge 网络模式下虚拟机的热迁移，且只处理内存与磁盘迁移，对网络迁移没有专门优化；IP 变化或网络中断都会破坏「无缝」这个前提。
- Kube-OVN 的做法源自 Red Hat 团队的多 chassis 端口绑定方案：迁移期间**源与目标 Pod 共享同一个 IP**，靠流量复制 + 目标端口暂禁用来避免流量混乱。
- 实测网络中断控制在 **0.5 秒以内**，TCP 连接依靠重试机制不中断；SSH 会话在迁移全程保持，`ping` 只丢少数几个包。
- 中断窗口只落在第 5 步（源 Pod 停用）到第 6 步（libvirt 发 RARP 激活目标端口）之间，时间主要取决于 RARP 的发出速度。
- 迁移完成后 Kube-OVN 通过 watch `Migration` CR 感知结束事件并停止流量复制。

## 导读

虚拟机热迁移在网络层面有一个绕不开的悖论：要在切换瞬间不丢包，就得让两个位置的同一台机器同时在线；可一旦两个 Pod 同时持有同一个 IP，二层网络立刻会陷入混乱。这篇文章给出 Kube-OVN 的解法——用流量复制让两端同时收到入向流量，但只让一端真正处理，再用 RARP 在切换时刷新上游的 ARP 缓存。文章给出一段可直接 `kubectl apply` 的 YAML、一段 SSH + ping 的验证方法和七个步骤的机制拆解，是少见的把「网络透明」讲到步骤级别的材料。

---

*看看 Kube-OVN 如何实现 IP 保持、网络中断低于 0.5 秒的透明 KubeVirt 热迁移。*

在虚拟机的使用场景中，热迁移（live migration）允许把一台虚拟机从一个节点搬到另一个节点，用于节点维护、升级、故障转移等操作。

然而 KubeVirt 在热迁移过程中面临以下挑战：

- KubeVirt 默认不支持使用 bridge 网络模式的虚拟机进行热迁移。
- KubeVirt 只处理内存与磁盘的迁移，对网络迁移没有专门的优化。
- 如果虚拟机在迁移过程中 IP 发生变化，就无法实现无缝热迁移。
- 如果迁移过程中网络中断，同样无法实现无缝热迁移。

Kube-OVN 专门解决了虚拟机迁移过程中的上述问题，让用户可以执行网络透明的热迁移。我们的测试显示，网络中断时间可以控制在 0.5 秒以内，TCP 连接保持不中断。

**使用方法**

用户只需在 VM Spec 里加上注解 `kubevirt.io/allow-pod-bridge-network-live-migration: "true"`，Kube-OVN 就会在此过程中自动处理网络迁移。

1. **创建 VM**

```
kubectl apply -f - <<EOF
apiVersion: kubevirt.io/v1
kind: VirtualMachine
metadata:
  name: testvm
spec:
  runStrategy: Always 
  template:
    metadata:
      labels:
        kubevirt.io/size: small
        kubevirt.io/domain: testvm
      annotations:
        kubevirt.io/allow-pod-bridge-network-live-migration: "true"
    spec:
      domain:
        devices:
          disks:
            - name: containerdisk
              disk:
                bus: virtio
            - name: cloudinitdisk
              disk:
                bus: virtio
          interfaces:
          - name: default
            bridge: {}
        resources:
          requests:
            memory: 64M
      networks:
      - name: default
        pod: {}
      volumes:
        - name: containerdisk
          containerDisk:
            image: quay.io/kubevirt/cirros-container-disk-demo
        - name: cloudinitdisk
          cloudInitNoCloud:
            userDataBase64: SGkuXG4=
EOF
```

2. **SSH 登录虚拟机并测试网络连通性**

```
# password: gocubsgo
virtctl ssh cirros@testvm
ping 8.8.8.8
```

3. **在另一个终端执行迁移，同时观察虚拟机的网络连通性**

```
virtctl migrate testvm
```

可以观察到，在 VM 热迁移过程中 SSH 连接保持不中断，`ping` 只在少数几次出现丢包。

**热迁移机制**

在热迁移过程中，Kube-OVN 实现的技术方案受 Red Hat 团队的 [Live migration – Reducing downtime with multi-chassis port bindings](https://www.openvswitch.org/support/ovscon2022/slides/Live-migration-with-OVN.pdf) 启发。

为保证迁移期间源虚拟机与目标虚拟机的网络一致性，同一 IP 地址会同时存在于网络上的源 VM 与目标 VM 上。这就需要处理网络冲突与流量混乱。具体步骤如下：

> 💡 **译注**：为什么非要「同一个 IP 同时存在」？因为 VM 内部不知道自己在搬家——它的网卡、路由表、监听 socket 都没变，如果换了 IP，所有已建立的 TCP 连接都会失效，应用的会话状态也会断。所以保持 IP 不变不是优化，而是「无缝」的定义前提。代价是把冲突处理的负担全部推给了 CNI：它必须在同一时刻保证只有一个端口真正接收流量，并且在切换后让上层的 ARP 表立刻指向新位置。

1. KubeVirt 发起迁移，并在目标节点上创建对应的 Pod。

2. Kube-OVN 检测到该 Pod 是一次热迁移的目标 Pod，于是复用源 Pod 的网络端口信息。

3. Kube-OVN 建立流量复制，网络流量会被同时复制到源 Pod 与目标 Pod。这有助于减少网络迁移期间控制面切换造成的中断时间。目标 Pod 的网络端口被暂时禁用，因此目标 Pod 实际上不会接收被复制的流量，从而避免流量混乱。

4. KubeVirt 同步 VM 内存。

5. KubeVirt 完成内存同步并停用源 Pod。此时源 Pod 不再处理网络流量。

6. KubeVirt 激活目标 Pod。此时 libvirt 发送一个 RARP 来激活目标 Pod 的网络端口，目标 Pod 开始处理流量。

7. KubeVirt 删除源 Pod，完成热迁移。Kube-OVN 通过 watch `Migration` CR 监听迁移完成事件，在迁移结束后停止流量复制。

下图把这七个步骤按「流量实际落在哪一端」重排，可以看清中断窗口的位置：

{{< figure src="/images/posts/cncf/1162-kubevirt-live-migration-mastery-network-transparency-with-kube-ovn/01-live-migration.svg"
    caption="源与目标共享同一 IP，入向流量在复制阶段被同时送往两端，但只有源端口真正收包；RARP 生效前的一瞬是唯一的中断窗口，实测小于 0.5 秒。" >}}

在这个流程中，网络中断主要发生在第 5 步与第 6 步之间。中断时间主要取决于 libvirt 发送 RARP 所需的时间。测试表明，网络中断时间可以控制在 0.5 秒以内，而 TCP 连接不会因此中断——重试机制会兜住这一小段丢包。

**加入 Kube-OVN 社区**

你对容器网络有热情吗？Kube-OVN 是 CNCF 下第一个开源的 CNI 网络项目，致力于为 Kubernetes 打造强大的多租户网络方案。我们正在全球寻找志同道合的人加入！

参与方式：

在 GitHub 上给 Kube-OVN 项目点星，以表示支持

– GitHub：<https://github.com/kubeovn/kube-ovn>

– 网站：[https://www.kube-ovn.io](https://www.kube-ovn.io/)

– 在 Slack 上加入我们：[http://communityinviter.com/apps/kube-ovn/kube-ovn](http://communityinviter.com/apps/kube-ovn/kube-ovn)

加入社区，一起构建 Kubernetes 网络的未来！

---

## 总结

- **「网络透明」的含义是 VM 无感，不是网络无感。** 迁移期间确实发生了端口绑定变更、流量复制与 ARP 刷新，只是这些动作都不需要 VM 内部的配置配合。用户侧的代价被压缩成一个注解。
- **注解是开关，不是配置。** `kubevirt.io/allow-pod-bridge-network-live-migration: "true"` 只负责允许 bridge 模式的 Pod 网络走热迁移路径，之后的端口复用、流量复制、RARP 都由 Kube-OVN 自动完成。
- **共享 IP 的风险靠「只启用一端」来消解。** 两端同时绑定同一 IP 必然冲突，方案是把复制来的流量丢弃在禁用的目标端口上，直到源端口下线、目标端口由 RARP 激活。这个顺序一旦颠倒，就会出现双端同时应答的短暂混乱。
- **0.5 秒的数字对应的是 RARP 时延，不是整个迁移时间。** 中断窗口只在第 5 步到第 6 步之间；内存同步的时长与业务负载大小相关，与这个数字无关。
- **TCP 不断是因为重试，不是因为零丢包。** 0.5 秒内的丢包对 ping 可见（少数几个包），但对已建立的 TCP 连接通常落在 RTO 之内，所以会话保持。对时延极敏感、不能容忍重传的业务，仍要按「会丢几包」来设计。
- **关注 `Migration` CR 是一个可复用的模式。** 让 CNI 通过 watch CR 感知生命周期事件、在结束后清理复制规则，比在 KubeVirt 里塞网络逻辑更干净——网络的事归网络组件管。
