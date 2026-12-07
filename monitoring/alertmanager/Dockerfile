FROM prom/alertmanager:v0.28.1 AS upstream

FROM alpine:3.23
RUN apk add --no-cache su-exec ca-certificates
COPY --from=upstream /bin/alertmanager /bin/amtool /usr/local/bin/
COPY --chmod=755 monitoring/alertmanager/start.sh /usr/local/bin/start.sh
CMD ["start.sh"]
