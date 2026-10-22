#!/bin/bash
set -euo pipefail

apt update
apt install -y qemu-utils cpu-checker

# Enable KVM nested virtualization in the guest so Kata workloads can use HW acceleration.
cat <<EOF >/etc/modprobe.d/kvm-nested.conf
options kvm_intel nested=1
EOF

modprobe -r kvm_intel || true
modprobe kvm_intel nested=1 || true

if command -v virt-host-validate >/dev/null 2>&1; then
  virt-host-validate || true
fi

echo "Kata VM bootstrap complete"


wget https://raw.githubusercontent.com/manuelbuil/PoCs/refs/heads/main/2022/terraform/cloud-init-scripts/utils.sh -O /tmp/utils.sh

source /tmp/utils.sh

# The other created VM has the next or the previous IP. Ping to check which one is it
myIP=$(ip addr show $(ip route | awk '/default/ { print $5 }') | grep "inet" | head -n 1 | awk '/inet/ {print $2}' | cut -d'/' -f1)
echo This my myIP: ${myIP}

result=$(getServerIP ${myIP})

cat <<EOF > config.yaml
server: "https://${result}:9345"
token: "secret"
# curl -sfL https://get.rke2.io | sudo INSTALL_RKE2_CHANNEL="latest" INSTALL_RKE2_TYPE="agent" sh -
EOF

mkdir -p /etc/rancher/rke2
cp config.yaml /etc/rancher/rke2/config.yaml
user=$(ls /home/)
mv config.yaml /home/${user}/config.yaml
chown ${user}:${user} /home/${user}/config.yaml

curl -sfL https://get.rke2.io | INSTALL_RKE2_CHANNEL="latest" INSTALL_RKE2_TYPE="agent" sh -
systemctl enable --now rke2-agent