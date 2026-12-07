FROM alpine:3.23
RUN apk add --no-cache dnsmasq iproute2
COPY --chmod=755 images/common/routes.sh /usr/local/bin/routes.sh
COPY services/dns/dnsmasq.conf /etc/dnsmasq.conf
ENTRYPOINT ["routes.sh"]
CMD ["dnsmasq", "--keep-in-foreground", "--log-facility=-"]
