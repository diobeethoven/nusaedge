FROM alpine:3.23
RUN apk add --no-cache nftables wireguard-tools-wg iproute2 prometheus-node-exporter \
    jq openssl curl bind-tools
COPY --chmod=755 images/common/routes.sh images/netbox/router.sh images/netbox/pki-init.sh /usr/local/bin/
