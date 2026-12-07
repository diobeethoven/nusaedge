FROM debian:trixie-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends openssh-server python3 python3-apt sudo \
    && rm -rf /var/lib/apt/lists/* /etc/ssh/ssh_host_* \
    && mkdir -p /run/sshd \
    && useradd -m -s /bin/bash deploy \
    && useradd -m -s /bin/bash intern \
    && echo 'deploy ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/deploy \
    # Kunci "*" = tanpa password, tetapi login dengan kunci tetap boleh.
    && usermod -p '*' deploy && usermod -p '*' intern && usermod -p '*' root \
    # Kondisi awal SENGAJA lemah, untuk diperbaiki oleh Ansible.
    && printf 'PermitRootLogin yes\nPasswordAuthentication yes\n' >> /etc/ssh/sshd_config
COPY --chmod=755 entrypoint.sh /usr/local/bin/entrypoint.sh
CMD ["entrypoint.sh"]
