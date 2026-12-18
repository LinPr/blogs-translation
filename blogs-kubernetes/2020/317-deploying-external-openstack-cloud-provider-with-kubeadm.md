# 用 kubeadm 部署外部 OpenStack Cloud Provider

> 原文标题：Deploying External OpenStack Cloud Provider with Kubeadm
> 原文链接：https://kubernetes.io/blog/2020/02/07/deploying-external-openstack-cloud-provider-with-kubeadm/
> 发布日期：2020-02-07

---

## 核心要点

- 目标是在 CentOS 上用 kubeadm 拉起一套 v1.15 的单 control-plane 集群，再挂上外部 OpenStack cloud provider 和 Cinder CSI，让 Cinder 卷能当 PersistentVolume 用。
- 关键开关只有三个：kubelet 的 `cloud-provider: "external"`、apiserver 的 `runtime-config: "storage.k8s.io/v1=true"`、以及 controller-manager 的 `external-cloud-volume-plugin: openstack` 加云配置挂载。
- 外部 provider 以 DaemonSet 形式只跑在 control-plane 上，通过 `node.cloudprovider.kubernetes.io/uninitialized=true:NoSchedule` 污点的移除来给节点标记 `ProviderID`。
- Cinder CSI 分 controller 插件（StatefulSet，管 create/attach/detach/delete）和 node 插件（DaemonSet，管设备绑定与解绑）两部分。
- 只要建一个 `provisioner: csi-cinderplugin` 的 StorageClass，之后创建 PVC 就会自动在 OpenStack 里建出同名卷（`pvc-<uuid>`）。
- 云配置里的 CA 根证书是必需的：当时 cloud provider 不支持跳过 CA 校验的非安全连接。

## 导读

这条流程做两件事：在 OpenStack 虚机上用 kubeadm 装一套 v1.15 集群，再把「云能力」从树内（in-tree）拆出来，改成外部 OpenStack cloud provider 加 Cinder CSI，最后让 Cinder 卷成为可用的 PersistentVolume。真正值得细读的是「外部 provider 到底改变了什么」：节点起来之后并不会自己变 Ready，而是带着 uninitialized 污点等 CCM 来打标，打的标就是 `ProviderID`——「这台 Kubernetes 节点对应哪个 Nova 实例」的映射；有了它，Kubernetes 才知道该把卷挂到哪台虚机上。后半段的 CSI 部分把 provisioner、attacher 与 node plugin 的分工讲清楚，并给出可直接套用的 YAML。做 OpenStack 自建集群、或想理解 CSI 的 controller/node 二分怎么落地，这是难得的完整样例；但要注意它是 1.15 时代的产物，`runtime-config` 和 `external-cloud-volume-plugin` 这些写法后来都移除了。

---

本文介绍如何在 CentOS 上用 kubeadm 安装一套 v1.15 的单 control-plane Kubernetes 集群，然后部署外部 OpenStack cloud provider 与 Cinder CSI 插件，从而在 Kubernetes 中把 Cinder 卷用作持久卷。

### 在 OpenStack 中做准备

这套集群跑在 OpenStack 虚机上，所以我们先在 OpenStack 里创建几样东西。

- 一个供这套 Kubernetes 集群使用的 project/tenant
- 该 project 下一个给 Kubernetes 用的 user，用于查询节点信息、挂载卷等
- 一个私有网络与子网
- 一个给该私有网络用的 router，并把它连到一个公有网络以获取浮动 IP
- 一个供所有 Kubernetes 虚机使用的 security group
- 一台作为 control-plane 节点的虚机，以及若干台作为 worker 节点的虚机

这个 security group 需要放行以下端口给 Kubernetes 使用。

**Control-Plane 节点**

| 协议 | 端口号 | 说明 |
| --- | --- | --- |
| TCP | 6443 | Kubernetes API Server |
| TCP | 2379-2380 | etcd server client API |
| TCP | 10250 | Kubelet API |
| TCP | 10251 | kube-scheduler |
| TCP | 10252 | kube-controller-manager |
| TCP | 10255 | 只读 Kubelet API |

**Worker 节点**

| 协议 | 端口号 | 说明 |
| --- | --- | --- |
| TCP | 10250 | Kubelet API |
| TCP | 10255 | 只读 Kubelet API |
| TCP | 30000-32767 | NodePort Services |

**control-plane 与 worker 节点上都要开的 CNI 端口**

| 协议 | 端口号 | 说明 |
| --- | --- | --- |
| TCP | 179 | Calico BGP network |
| TCP | 9099 | Calico felix（健康检查） |
| UDP | 8285 | Flannel |
| UDP | 8472 | Flannel |
| TCP | 6781-6784 | Weave Net |
| UDP | 6783-6784 | Weave Net |

只有在使用对应 CNI 插件时才需要开放该插件的端口。本指南使用 Weave Net，因此 security group 中只需开放 Weave Net 的端口（TCP 6781-6784 与 UDP 6783-6784）。

control-plane 节点至少需要 2 核 4GB 内存。虚机启动后，验证它的 hostname 与 Nova 中的节点名一致。如果 hostname 无法解析，把它加入 `/etc/hosts`。

例如，虚机名为 master1，内网 IP 是 192.168.1.4，就把这条加进 `/etc/hosts`，并把 hostname 设为 master1。

```
echo "192.168.1.4 master1" >> /etc/hosts

hostnamectl set-hostname master1
```

### 安装 Docker 与 Kubernetes

接下来我们按官方文档，用 kubeadm 安装 docker 与 Kubernetes。

按[容器运行时](https://kubernetes.io/docs/setup/production-environment/container-runtimes/)文档中的步骤安装 Docker。

注意，Kubernetes 的[最佳实践是使用 systemd 作为 cgroup driver](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#cgroup-drivers)。如果你使用内部容器镜像仓库，请把它们加进 docker 配置。

```
# Install Docker CE
## Set up the repository
### Install required packages.

yum install yum-utils device-mapper-persistent-data lvm2

### Add Docker repository.

yum-config-manager \
  --add-repo \
  https://download.docker.com/linux/centos/docker-ce.repo

## Install Docker CE.

yum update && yum install docker-ce-18.06.2.ce

## Create /etc/docker directory.

mkdir /etc/docker

# Configure the Docker daemon

cat > /etc/docker/daemon.json <<EOF
{
  "exec-opts": ["native.cgroupdriver=systemd"],
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "100m"
  },
  "storage-driver": "overlay2",
  "storage-opts": [
    "overlay2.override_kernel_check=true"
  ]
}
EOF

mkdir -p /etc/systemd/system/docker.service.d

# Restart Docker
systemctl daemon-reload
systemctl restart docker
systemctl enable docker
```

按[安装 kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/) 文档中的步骤安装 kubeadm。

```
cat <<EOF > /etc/yum.repos.d/kubernetes.repo
[kubernetes]
name=Kubernetes
baseurl=https://packages.cloud.google.com/yum/repos/kubernetes-el7-x86_64
enabled=1
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://packages.cloud.google.com/yum/doc/yum-key.gpg https://packages.cloud.google.com/yum/doc/rpm-package-key.gpg
EOF

# Set SELinux in permissive mode (effectively disabling it)
# Caveat: In a production environment you may not want to disable SELinux, please refer to Kubernetes documents about SELinux
setenforce 0
sed -i 's/^SELINUX=enforcing$/SELINUX=permissive/' /etc/selinux/config

yum install -y kubelet kubeadm kubectl --disableexcludes=kubernetes

systemctl enable --now kubelet

cat <<EOF >  /etc/sysctl.d/k8s.conf
net.bridge.bridge-nf-call-ip6tables = 1
net.bridge.bridge-nf-call-iptables = 1
EOF
sysctl --system

# check if br_netfilter module is loaded
lsmod | grep br_netfilter

# if not, load it explicitly with 
modprobe br_netfilter
```

关于如何创建单 control-plane 集群，官方文档见[用 kubeadm 创建单 control-plane 集群](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/create-cluster-kubeadm/)。

我们大体上遵循那份文档，但为 cloud provider 增加一些额外配置。为了更清楚，我们给 control-plane 节点使用一份 `kubeadm-config.yml`。在这份配置里，我们指定使用外部 OpenStack cloud provider，以及它的配置文件在哪里。我们还在 apiserver 的 runtime config 中启用了 storage API，这样就能在 Kubernetes 中把 OpenStack 卷用作持久卷。

```
apiVersion: kubeadm.k8s.io/v1beta1
kind: InitConfiguration
nodeRegistration:
  kubeletExtraArgs:
    cloud-provider: "external"
---
apiVersion: kubeadm.k8s.io/v1beta2
kind: ClusterConfiguration
kubernetesVersion: "v1.15.1"
apiServer:
  extraArgs:
    enable-admission-plugins: NodeRestriction
    runtime-config: "storage.k8s.io/v1=true"
controllerManager:
  extraArgs:
    external-cloud-volume-plugin: openstack
  extraVolumes:
  - name: "cloud-config"
    hostPath: "/etc/kubernetes/cloud-config"
    mountPath: "/etc/kubernetes/cloud-config"
    readOnly: true
    pathType: File
networking:
  serviceSubnet: "10.96.0.0/12"
  podSubnet: "10.224.0.0/16"
  dnsDomain: "cluster.local"
```

现在为 OpenStack 创建云配置 `/etc/kubernetes/cloud-config`。注意这里的 tenant 就是我们一开始为所有 Kubernetes 虚机创建的那个。所有虚机都应在这一个 project/tenant 里启动。此外，你需要在 tenant 里创建一个 user 供 Kubernetes 查询使用。`ca-file` 是 OpenStack API 端点（例如 `https://openstack.cloud:5000/v3`）的 CA 根证书。撰写本文时，该 cloud provider 不允许不安全连接（跳过 CA 校验）。

```
[Global]
region=RegionOne
username=username
password=password
auth-url=https://openstack.cloud:5000/v3
tenant-id=14ba698c0aec4fd6b7dc8c310f664009
domain-id=default
ca-file=/etc/kubernetes/ca.pem

[LoadBalancer]
subnet-id=b4a9a292-ea48-4125-9fb2-8be2628cb7a1
floating-network-id=bc8a590a-5d65-4525-98f3-f7ef29c727d5

[BlockStorage]
bs-version=v2

[Networking]
public-network-name=public
ipv6-support-disabled=false
```

接下来运行 kubeadm 初始化 control-plane 节点。

```
kubeadm init --config=kubeadm-config.yml
```

初始化完成后，把 admin 配置复制到 .kube 下。

```
  mkdir -p $HOME/.kube
  sudo cp -i /etc/kubernetes/admin.conf $HOME/.kube/config
  sudo chown $(id -u):$(id -g) $HOME/.kube/config
```

此时 control-plane 节点已创建但尚未就绪。所有节点都带有 `node.cloudprovider.kubernetes.io/uninitialized=true:NoSchedule` 污点，等待 cloud-controller-manager 来完成初始化。

```
# kubectl describe no master1
Name:               master1
Roles:              master
......
Taints:             node-role.kubernetes.io/master:NoSchedule
                    node.cloudprovider.kubernetes.io/uninitialized=true:NoSchedule
                    node.kubernetes.io/not-ready:NoSchedule
......
```

现在把 OpenStack cloud controller manager 部署到集群里，步骤参考[配合 kubeadm 使用 controller manager](https://github.com/kubernetes/cloud-provider-openstack/blob/master/docs/using-controller-manager-with-kubeadm.md)。

为 OpenStack cloud provider 创建包含 cloud-config 的 secret。

```
kubectl create secret -n kube-system generic cloud-config --from-literal=cloud.conf="$(cat /etc/kubernetes/cloud-config)" --dry-run -o yaml > cloud-config-secret.yaml
kubectl apply -f cloud-config-secret.yaml
```

获取 OpenStack API 端点的 CA 证书，放入 `/etc/kubernetes/ca.pem`。

创建 RBAC 资源。

```
kubectl apply -f https://github.com/kubernetes/cloud-provider-openstack/raw/release-1.15/cluster/addons/rbac/cloud-controller-manager-roles.yaml
kubectl apply -f https://github.com/kubernetes/cloud-provider-openstack/raw/release-1.15/cluster/addons/rbac/cloud-controller-manager-role-bindings.yaml
```

我们以 DaemonSet 而不是单个 Pod 的方式运行 OpenStack cloud controller manager。该 manager 只会在 control-plane 节点上运行，因此如果存在多个 control-plane 节点，就会跑起多个 Pod 以实现高可用。创建包含以下 manifest 的 `openstack-cloud-controller-manager-ds.yaml`，然后 apply 它。

```
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: cloud-controller-manager
  namespace: kube-system
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: openstack-cloud-controller-manager
  namespace: kube-system
  labels:
    k8s-app: openstack-cloud-controller-manager
spec:
  selector:
    matchLabels:
      k8s-app: openstack-cloud-controller-manager
  updateStrategy:
    type: RollingUpdate
  template:
    metadata:
      labels:
        k8s-app: openstack-cloud-controller-manager
    spec:
      nodeSelector:
        node-role.kubernetes.io/master: ""
      securityContext:
        runAsUser: 1001
      tolerations:
      - key: node.cloudprovider.kubernetes.io/uninitialized
        value: "true"
        effect: NoSchedule
      - key: node-role.kubernetes.io/master
        effect: NoSchedule
      - effect: NoSchedule
        key: node.kubernetes.io/not-ready
      serviceAccountName: cloud-controller-manager
      containers:
        - name: openstack-cloud-controller-manager
          image: docker.io/k8scloudprovider/openstack-cloud-controller-manager:v1.15.0
          args:
            - /bin/openstack-cloud-controller-manager
            - --v=1
            - --cloud-config=$(CLOUD_CONFIG)
            - --cloud-provider=openstack
            - --use-service-account-credentials=true
            - --address=127.0.0.1
          volumeMounts:
            - mountPath: /etc/kubernetes/pki
              name: k8s-certs
              readOnly: true
            - mountPath: /etc/ssl/certs
              name: ca-certs
              readOnly: true
            - mountPath: /etc/config
              name: cloud-config-volume
              readOnly: true
            - mountPath: /usr/libexec/kubernetes/kubelet-plugins/volume/exec
              name: flexvolume-dir
            - mountPath: /etc/kubernetes
              name: ca-cert
              readOnly: true
          resources:
            requests:
              cpu: 200m
          env:
            - name: CLOUD_CONFIG
              value: /etc/config/cloud.conf
      hostNetwork: true
      volumes:
      - hostPath:
          path: /usr/libexec/kubernetes/kubelet-plugins/volume/exec
          type: DirectoryOrCreate
        name: flexvolume-dir
      - hostPath:
          path: /etc/kubernetes/pki
          type: DirectoryOrCreate
        name: k8s-certs
      - hostPath:
          path: /etc/ssl/certs
          type: DirectoryOrCreate
        name: ca-certs
      - name: cloud-config-volume
        secret:
          secretName: cloud-config
      - name: ca-cert
        secret:
          secretName: openstack-ca-cert
```

controller manager 跑起来后，它会向 OpenStack 查询节点信息并移除污点。在节点信息里你会看到该虚机在 OpenStack 中的 UUID。

```
# kubectl describe no master1
Name:               master1
Roles:              master
......
Taints:             node-role.kubernetes.io/master:NoSchedule
                    node.kubernetes.io/not-ready:NoSchedule
......
sage:docker: network plugin is not ready: cni config uninitialized
......
PodCIDR:                     10.224.0.0/24
ProviderID:                  openstack:///548e3c46-2477-4ce2-968b-3de1314560a5
```

现在装上你喜欢的 CNI，control-plane 节点就会变为 Ready。

例如安装 Weave Net，运行这条命令：

```
kubectl apply -f "https://cloud.weave.works/k8s/net?k8s-version=$(kubectl version | base64 | tr -d '\n')"
```

接下来我们配置 worker 节点。

首先，用与 control-plane 节点相同的方式安装 docker 和 kubeadm。要把它们加入集群，我们需要 control-plane 节点安装输出中的 token 和 ca cert hash。如果它们过期或丢失了，可以用下面的命令重新生成。

```
# check if token is expired
kubeadm token list

# re-create token and show join command
kubeadm token create --print-join-command
```

为 worker 节点创建 `kubeadm-config.yml`，填入上面的 token 和 ca cert hash。

```
apiVersion: kubeadm.k8s.io/v1beta2
discovery:
  bootstrapToken:
    apiServerEndpoint: 192.168.1.7:6443
    token: 0c0z4p.dnafh6vnmouus569
    caCertHashes: ["sha256:fcb3e956a6880c05fc9d09714424b827f57a6fdc8afc44497180905946527adf"]
kind: JoinConfiguration
nodeRegistration:
  kubeletExtraArgs:
    cloud-provider: "external"
```

`apiServerEndpoint` 是 control-plane 节点，token 与 caCertHashes 可以从 `kubeadm token create` 命令输出的 join 命令里取。

运行 kubeadm，worker 节点就会加入集群。

```
kubeadm join  --config kubeadm-config.yml
```

到这个阶段，我们就有了一个带外部 OpenStack cloud provider 的可用 Kubernetes 集群。provider 告诉 Kubernetes Kubernetes 节点与 OpenStack 虚机之间的映射关系。当 Kubernetes 想把一个持久卷挂到某个 Pod 上时，它可以借助这张映射判断该 Pod 运行在哪台 OpenStack 虚机上，并把底层的 OpenStack 卷挂到那台虚机上。

![外部 provider 的初始化：kubeadm 拉起的节点带 uninitialized 污点，CCM 查询 OpenStack 后写入 ProviderID 并去掉污点，节点才进入可调度状态。](/images/posts/kubernetes/317-deploying-external-openstack-cloud-provider-with-kubeadm/01-cloud-provider.svg)

> 💡 **译注**：为什么要费劲把 provider 拆成「外部」？因为树内的 cloud provider 代码编译在 kube-controller-manager 里，云厂商的 API 变更、认证方式、配额逻辑只能跟着 Kubernetes 的发版节奏走，云厂商无法独立发布。改成外部组件后，CCM 变成一个普通工作负载，可以单独升级、单独发版。代价就是本文这一堆手工步骤：节点不会自动初始化，必须由 CCM 主动查询云 API 把 `ProviderID` 打到 Node 对象上——而 `ProviderID` 正是「Pod 跑在哪台虚机」这张映射的锚点，没有它，Cinder 卷根本不知道该挂到哪。

### 部署 Cinder CSI

与 Cinder 的集成由外部 Cinder CSI 插件提供，详见 [Cinder CSI](https://github.com/kubernetes/cloud-provider-openstack/blob/master/docs/using-cinder-csi-plugin.md) 文档。

我们按以下步骤安装 Cinder CSI 插件。首先，为 OpenStack API 端点创建包含 CA 证书的 secret。这与上面 cloud provider 使用的是同一个证书文件。

```
kubectl create secret -n kube-system generic openstack-ca-cert --from-literal=ca.pem="$(cat /etc/kubernetes/ca.pem)" --dry-run -o yaml > openstack-ca-cert.yaml
kubectl apply -f openstack-ca-cert.yaml
```

然后创建 RBAC 资源。

```
kubectl apply -f https://raw.githubusercontent.com/kubernetes/cloud-provider-openstack/release-1.15/manifests/cinder-csi-plugin/cinder-csi-controllerplugin-rbac.yaml
kubectl apply -f https://github.com/kubernetes/cloud-provider-openstack/raw/release-1.15/manifests/cinder-csi-plugin/cinder-csi-nodeplugin-rbac.yaml
```

Cinder CSI 插件包含一个 controller 插件和一个 node 插件。controller 与 Kubernetes API 和 Cinder API 通信，完成 Cinder 卷的创建/挂载/卸载/删除。node 插件则运行在每台 worker 节点上，负责把存储设备（已挂载的卷）绑定到 Pod，并在删除时解绑。创建 `cinder-csi-controllerplugin.yaml` 并 apply，以创建 csi controller。

```
kind: Service
apiVersion: v1
metadata:
  name: csi-cinder-controller-service
  namespace: kube-system
  labels:
    app: csi-cinder-controllerplugin
spec:
  selector:
    app: csi-cinder-controllerplugin
  ports:
    - name: dummy
      port: 12345

---
kind: StatefulSet
apiVersion: apps/v1
metadata:
  name: csi-cinder-controllerplugin
  namespace: kube-system
spec:
  serviceName: "csi-cinder-controller-service"
  replicas: 1
  selector:
    matchLabels:
      app: csi-cinder-controllerplugin
  template:
    metadata:
      labels:
        app: csi-cinder-controllerplugin
    spec:
      serviceAccount: csi-cinder-controller-sa
      containers:
        - name: csi-attacher
          image: quay.io/k8scsi/csi-attacher:v1.0.1
          args:
            - "--v=5"
            - "--csi-address=$(ADDRESS)"
          env:
            - name: ADDRESS
              value: /var/lib/csi/sockets/pluginproxy/csi.sock
          imagePullPolicy: "IfNotPresent"
          volumeMounts:
            - name: socket-dir
              mountPath: /var/lib/csi/sockets/pluginproxy/
        - name: csi-provisioner
          image: quay.io/k8scsi/csi-provisioner:v1.0.1
          args:
            - "--provisioner=csi-cinderplugin"
            - "--csi-address=$(ADDRESS)"
          env:
            - name: ADDRESS
              value: /var/lib/csi/sockets/pluginproxy/csi.sock
          imagePullPolicy: "IfNotPresent"
          volumeMounts:
            - name: socket-dir
              mountPath: /var/lib/csi/sockets/pluginproxy/
        - name: csi-snapshotter
          image: quay.io/k8scsi/csi-snapshotter:v1.0.1
          args:
            - "--connection-timeout=15s"
            - "--csi-address=$(ADDRESS)"
          env:
            - name: ADDRESS
              value: /var/lib/csi/sockets/pluginproxy/csi.sock
          imagePullPolicy: Always
          volumeMounts:
            - mountPath: /var/lib/csi/sockets/pluginproxy/
              name: socket-dir
        - name: cinder-csi-plugin
          image: docker.io/k8scloudprovider/cinder-csi-plugin:v1.15.0
          args :
            - /bin/cinder-csi-plugin
            - "--v=5"
            - "--nodeid=$(NODE_ID)"
            - "--endpoint=$(CSI_ENDPOINT)"
            - "--cloud-config=$(CLOUD_CONFIG)"
            - "--cluster=$(CLUSTER_NAME)"
          env:
            - name: NODE_ID
              valueFrom:
                fieldRef:
                  fieldPath: spec.nodeName
            - name: CSI_ENDPOINT
              value: unix://csi/csi.sock
            - name: CLOUD_CONFIG
              value: /etc/config/cloud.conf
            - name: CLUSTER_NAME
              value: kubernetes
          imagePullPolicy: "IfNotPresent"
          volumeMounts:
            - name: socket-dir
              mountPath: /csi
            - name: secret-cinderplugin
              mountPath: /etc/config
              readOnly: true
            - mountPath: /etc/kubernetes
              name: ca-cert
              readOnly: true
      volumes:
        - name: socket-dir
          hostPath:
            path: /var/lib/csi/sockets/pluginproxy/
            type: DirectoryOrCreate
        - name: secret-cinderplugin
          secret:
            secretName: cloud-config
        - name: ca-cert
          secret:
            secretName: openstack-ca-cert
```

创建 `cinder-csi-nodeplugin.yaml` 并 apply，以创建 csi node。

```
kind: DaemonSet
apiVersion: apps/v1
metadata:
  name: csi-cinder-nodeplugin
  namespace: kube-system
spec:
  selector:
    matchLabels:
      app: csi-cinder-nodeplugin
  template:
    metadata:
      labels:
        app: csi-cinder-nodeplugin
    spec:
      serviceAccount: csi-cinder-node-sa
      hostNetwork: true
      containers:
        - name: node-driver-registrar
          image: quay.io/k8scsi/csi-node-driver-registrar:v1.1.0
          args:
            - "--v=5"
            - "--csi-address=$(ADDRESS)"
            - "--kubelet-registration-path=$(DRIVER_REG_SOCK_PATH)"
          lifecycle:
            preStop:
              exec:
                command: ["/bin/sh", "-c", "rm -rf /registration/cinder.csi.openstack.org /registration/cinder.csi.openstack.org-reg.sock"]
          env:
            - name: ADDRESS
              value: /csi/csi.sock
            - name: DRIVER_REG_SOCK_PATH
              value: /var/lib/kubelet/plugins/cinder.csi.openstack.org/csi.sock
            - name: KUBE_NODE_NAME
              valueFrom:
                fieldRef:
                  fieldPath: spec.nodeName
          imagePullPolicy: "IfNotPresent"
          volumeMounts:
            - name: socket-dir
              mountPath: /csi
            - name: registration-dir
              mountPath: /registration
        - name: cinder-csi-plugin
          securityContext:
            privileged: true
            capabilities:
              add: ["SYS_ADMIN"]
            allowPrivilegeEscalation: true
          image: docker.io/k8scloudprovider/cinder-csi-plugin:v1.15.0
          args :
            - /bin/cinder-csi-plugin
            - "--nodeid=$(NODE_ID)"
            - "--endpoint=$(CSI_ENDPOINT)"
            - "--cloud-config=$(CLOUD_CONFIG)"
          env:
            - name: NODE_ID
              valueFrom:
                fieldRef:
                  fieldPath: spec.nodeName
            - name: CSI_ENDPOINT
              value: unix://csi/csi.sock
            - name: CLOUD_CONFIG
              value: /etc/config/cloud.conf
          imagePullPolicy: "IfNotPresent"
          volumeMounts:
            - name: socket-dir
              mountPath: /csi
            - name: pods-mount-dir
              mountPath: /var/lib/kubelet/pods
              mountPropagation: "Bidirectional"
            - name: kubelet-dir
              mountPath: /var/lib/kubelet
              mountPropagation: "Bidirectional"
            - name: pods-cloud-data
              mountPath: /var/lib/cloud/data
              readOnly: true
            - name: pods-probe-dir
              mountPath: /dev
              mountPropagation: "HostToContainer"
            - name: secret-cinderplugin
              mountPath: /etc/config
              readOnly: true
            - mountPath: /etc/kubernetes
              name: ca-cert
              readOnly: true
      volumes:
        - name: socket-dir
          hostPath:
            path: /var/lib/kubelet/plugins/cinder.csi.openstack.org
            type: DirectoryOrCreate
        - name: registration-dir
          hostPath:
            path: /var/lib/kubelet/plugins_registry/
            type: Directory
        - name: kubelet-dir
          hostPath:
            path: /var/lib/kubelet
            type: Directory
        - name: pods-mount-dir
          hostPath:
            path: /var/lib/kubelet/pods
            type: Directory
        - name: pods-cloud-data
          hostPath:
            path: /var/lib/cloud/data
            type: Directory
        - name: pods-probe-dir
          hostPath:
            path: /dev
            type: Directory
        - name: secret-cinderplugin
          secret:
            secretName: cloud-config
        - name: ca-cert
          secret:
            secretName: openstack-ca-cert
```

当两者都运行起来后，为 Cinder 创建一个 storage class。

```
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: csi-sc-cinderplugin
provisioner: csi-cinderplugin
```

然后我们就可以用这个 class 创建一个 PVC。

```
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: myvol
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 1Gi
  storageClassName: csi-sc-cinderplugin
```

PVC 创建后，对应的 Cinder 卷也会被创建出来。

```
# kubectl get pvc
NAME    STATUS   VOLUME                                     CAPACITY   ACCESS MODES   STORAGECLASS          AGE
myvol   Bound    pvc-14b8bc68-6c4c-4dc6-ad79-4cb29a81faad   1Gi        RWO            csi-sc-cinderplugin   3s
```

在 OpenStack 中，卷名会与 Kubernetes 生成的持久卷名一致。本例中是 *pvc-14b8bc68-6c4c-4dc6-ad79-4cb29a81faad*。

现在我们可以创建一个使用该 PVC 的 Pod。

```
apiVersion: v1
kind: Pod
metadata:
  name: web
spec:
  containers:
    - name: web
      image: nginx
      ports:
        - name: web
          containerPort: 80
          hostPort: 8081
          protocol: TCP
      volumeMounts:
        - mountPath: "/usr/share/nginx/html"
          name: mypd
  volumes:
    - name: mypd
      persistentVolumeClaim:
        claimName: myvol
```

Pod 运行起来后，卷会被挂载到该 Pod 上。回到 OpenStack 看，就能看到这个 Cinder 卷已经挂到 Pod 所在的那台 worker 节点上。

![同样是两段式：CSI controller 侧负责在 Cinder 建卷并挂到虚机，node 插件负责把设备绑定进 Pod 的挂载命名空间。](/images/posts/kubernetes/317-deploying-external-openstack-cloud-provider-with-kubeadm/02-cinder-csi.svg)

```
# openstack volume show 6b5f3296-b0eb-40cd-bd4f-2067a0d6287f
+--------------------------------+--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+
| Field                          | Value                                                                                                                                                                                                                                                                                                                          |
+--------------------------------+--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+
| attachments                    | [{u'server_id': u'1c5e1439-edfa-40ed-91fe-2a0e12bc7eb4', u'attachment_id': u'11a15b30-5c24-41d4-86d9-d92823983a32', u'attached_at': u'2019-07-24T05:02:34.000000', u'host_name': u'compute-6', u'volume_id': u'6b5f3296-b0eb-40cd-bd4f-2067a0d6287f', u'device': u'/dev/vdb', u'id': u'6b5f3296-b0eb-40cd-bd4f-2067a0d6287f'}] |
| availability_zone              | nova                                                                                                                                                                                                                                                                                                                           |
| bootable                       | false                                                                                                                                                                                                                                                                                                                          |
| consistencygroup_id            | None                                                                                                                                                                                                                                                                                                                           |
| created_at                     | 2019-07-24T05:02:18.000000                                                                                                                                                                                                                                                                                                     |
| description                    | Created by OpenStack Cinder CSI driver                                                                                                                                                                                                                                                                                         |
| encrypted                      | False                                                                                                                                                                                                                                                                                                                          |
| id                             | 6b5f3296-b0eb-40cd-bd4f-2067a0d6287f                                                                                                                                                                                                                                                                                           |
| migration_status               | None                                                                                                                                                                                                                                                                                                                           |
| multiattach                    | False                                                                                                                                                                                                                                                                                                                          |
| name                           | pvc-14b8bc68-6c4c-4dc6-ad79-4cb29a81faad                                                                                                                                                                                                                                                                                       |
| os-vol-host-attr:host          | rbd:volumes@rbd#rbd                                                                                                                                                                                                                                                                                                            |
| os-vol-mig-status-attr:migstat | None                                                                                                                                                                                                                                                                                                                           |
| os-vol-mig-status-attr:name_id | None                                                                                                                                                                                                                                                                                                                           |
| os-vol-tenant-attr:tenant_id   | 14ba698c0aec4fd6b7dc8c310f664009                                                                                                                                                                                                                                                                                               |
| properties                     | attached_mode='rw', cinder.csi.openstack.org/cluster='kubernetes'                                                                                                                                                                                                                                                              |
| replication_status             | None                                                                                                                                                                                                                                                                                                                           |
| size                           | 1                                                                                                                                                                                                                                                                                                                              |
| snapshot_id                    | None                                                                                                                                                                                                                                                                                                                           |
| source_volid                   | None                                                                                                                                                                                                                                                                                                                           |
| status                         | in-use                                                                                                                                                                                                                                                                                                                         |
| type                           | rbd                                                                                                                                                                                                                                                                                                                            |
| updated_at                     | 2019-07-24T05:02:35.000000                                                                                                                                                                                                                                                                                                     |
| user_id                        | 5f6a7a06f4e3456c890130d56babf591                                                                                                                                                                                                                                                                                               |
+--------------------------------+--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+
```

### 小结

在这篇演练中，我们在 OpenStack 虚机上部署了一套 Kubernetes 集群，并通过外部 OpenStack cloud provider 与 OpenStack 集成。然后在这个 Kubernetes 集群上部署了 Cinder CSI 插件，它能够创建 Cinder 卷，并把这些卷以持久卷的形式暴露给 Kubernetes。

---

## 总结

- **「外部 provider」不是一个开关，而是一次职责搬家。** 云相关逻辑从 kube-controller-manager 移出，变成一个独立发版、独立升级的 DaemonSet；代价是节点的云初始化变成显式步骤——必须靠 CCM 写入 `ProviderID` 并摘掉 uninitialized 污点，节点才可用。

- **三处开关缺一不可**：kubelet 的 `cloud-provider: "external"`（让 kubelet 别自己找云）、apiserver 的 `runtime-config: "storage.k8s.io/v1=true"`（打开存储 API）、controller-manager 的 `external-cloud-volume-plugin: openstack` 加云配置挂载。只改其中一处，表现通常是节点一直 not-ready 或 PVC 一直 Pending。

- **CSI 的 controller/node 二分对应两段不同的权限**：controller 侧（provisioner / attacher / snapshotter）只需要调 API，可以集中部署一份；node 侧要碰宿主机设备，必须 `privileged`、挂 `/dev` 与 `/var/lib/kubelet`，且每个节点都要跑。判断一个 CSI 插件行为异常时，先分清问题落在哪一侧。

- **命名约定是最省事的排障线索**：PVC 名 `myvol` 对应的 Cinder 卷名是 `pvc-<PVC 的 UID>`，所以 `kubectl get pvc` 拿到的 VOLUME 名可以直接去 OpenStack 里 `openstack volume show` 对照。

- **这份文档有明显的版本边界**：v1.15 时代的 `runtime-config`、`external-cloud-volume-plugin`、`cloud-provider: "external"` 写法，以及 `cloud-provider-openstack` 的 `release-1.15` 分支清单，在新版本里都已经变化（后续版本普遍移除了树内 provider 与 flexvolume 相关配置）。照抄之前先确认你的 Kubernetes 版本对应哪套清单。

一句话：外部 cloud provider 解决的是「云厂商要能独立发版」，代价是运维要显式完成原本由树内代码自动完成的初始化——理解 `ProviderID` 这一步，整套流程就顺了。
