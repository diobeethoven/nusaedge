FROM python:3.13-alpine
RUN apk add --no-cache openssh-client \
    && pip install --no-cache-dir "ansible-core>=2.19,<2.20"
COPY --chmod=755 entrypoint.sh /usr/local/bin/entrypoint.sh
ENV ANSIBLE_CONFIG=/ansible/ansible.cfg
WORKDIR /ansible
ENTRYPOINT ["entrypoint.sh"]
CMD ["ansible-playbook", "site.yml"]
