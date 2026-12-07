FROM alpine:3.23
RUN apk add --no-cache dnsmasq iproute2
COPY --chmod=755 images/common/routes.sh /usr/local/bin/routes.sh
COPY services/dns/dnsmasq.conf /etc/dnsmasq.conf
ENTRYPOINT ["routes.sh"]
# Query DNS dicatat ke syslog lalu diteruskan ke server log.
CMD ["sh", "-c", "syslogd -R 10.10.30.20:514 && exec dnsmasq --keep-in-foreground"]
