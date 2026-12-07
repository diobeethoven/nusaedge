FROM haproxy:3.2-alpine
# root hanya untuk memasang rute; haproxy turun ke user "haproxy" (lihat haproxy.cfg).
USER root
COPY --chmod=755 images/common/routes.sh /usr/local/bin/routes.sh
COPY services/lb/haproxy.cfg /usr/local/etc/haproxy/haproxy.cfg
ENTRYPOINT ["routes.sh"]
CMD ["haproxy", "-W", "-db", "-f", "/usr/local/etc/haproxy/haproxy.cfg"]
