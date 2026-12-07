FROM nginx:1.28-alpine
# Satu worker cukup untuk lab (default: satu per thread CPU)
RUN sed -i 's/^worker_processes .*/worker_processes 1;/' /etc/nginx/nginx.conf
COPY --chmod=755 images/common/routes.sh /usr/local/bin/routes.sh
COPY services/web/default.conf.template /etc/nginx/templates/default.conf.template
ENTRYPOINT ["routes.sh", "/docker-entrypoint.sh"]
CMD ["nginx", "-g", "daemon off;"]
