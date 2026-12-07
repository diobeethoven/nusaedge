FROM prom/prometheus:v3.5.0 AS upstream

FROM alpine:3.23
RUN apk add --no-cache iproute2 su-exec && mkdir /prometheus && chown nobody /prometheus
COPY --from=upstream /bin/prometheus /bin/promtool /usr/local/bin/
COPY --chmod=755 images/common/routes.sh /usr/local/bin/routes.sh
COPY monitoring/prometheus/prometheus.yml monitoring/prometheus/alerts.yml /etc/prometheus/
RUN promtool check config /etc/prometheus/prometheus.yml
ENTRYPOINT ["routes.sh", "su-exec", "nobody"]
CMD ["prometheus", "--config.file=/etc/prometheus/prometheus.yml", "--storage.tsdb.path=/prometheus", "--storage.tsdb.retention.time=3d"]
