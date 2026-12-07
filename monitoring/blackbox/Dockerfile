FROM prom/blackbox-exporter:v0.27.0 AS upstream

FROM alpine:3.23
RUN apk add --no-cache iproute2 su-exec
COPY --from=upstream /bin/blackbox_exporter /usr/local/bin/
COPY --chmod=755 images/common/routes.sh /usr/local/bin/routes.sh
COPY monitoring/blackbox/blackbox.yml /etc/blackbox.yml
ENTRYPOINT ["routes.sh", "su-exec", "nobody"]
CMD ["blackbox_exporter", "--config.file=/etc/blackbox.yml"]
