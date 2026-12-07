FROM python:3.13-alpine
RUN apk add --no-cache iproute2 su-exec && mkdir /logs && chown nobody /logs
COPY --chmod=755 images/common/routes.sh /usr/local/bin/routes.sh
COPY services/logserver/logserver.py services/logserver/correlate.py /app/
ENTRYPOINT ["routes.sh", "su-exec", "nobody"]
CMD ["python", "-u", "/app/logserver.py"]
