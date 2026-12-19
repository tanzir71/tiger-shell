FROM docker.io/kalilinux/kali-rolling@sha256:a79b63a1439fb97f56f1029996d85769660f739127ea1137e7f633b95aed9b93 AS desk
SHELL ["/bin/bash", "-euo", "pipefail", "-c"]
ARG DEBIAN_FRONTEND=noninteractive
ARG SNAPSHOT=edfe6a54833034cf1f78944183ca7ea678b60ea1f2e933e2f38385ce193f345f
# The minimal base lacks a TLS trust store. Bootstrap it from the pinned Kali package.
ADD --checksum=sha256:fb2acc3639081faf3aee727860bfcf8b2b8e83e59a63d8ddbd1d71f10dd76e5f https://kali.download/kali/pool/main/c/ca-certificates/ca-certificates_20261130_all.deb /tmp/ca.deb
RUN dpkg-deb -x /tmp/ca.deb /tmp/ca && mkdir -p /etc/ssl/certs && \
    cat /tmp/ca/usr/share/ca-certificates/mozilla/*.crt > /etc/ssl/certs/ca-certificates.crt && \
    rm -rf /tmp/ca /tmp/ca.deb && \
    sed -i -e 's/^Types:.*/Types: deb deb-src/' -e 's|^URIs:.*|URIs: https://kali.download/kali/|' \
      -e 's/^Suites:.*/Suites: kali-last-snapshot/' /etc/apt/sources.list.d/kali.sources && \
    echo 'Acquire::https::CaInfo "/etc/ssl/certs/ca-certificates.crt";' >/etc/apt/apt.conf.d/98ca && \
    apt-get -o Acquire::Retries=3 update --error-on=any && \
    echo "$SNAPSHOT  /var/lib/apt/lists/kali.download_kali_dists_kali-last-snapshot_InRelease" | sha256sum -c - && \
    apt-get install -y --allow-downgrades --no-install-recommends libbz2-1.0=1.0.8-6+b2 libsepol2=3.11-1 \
      ca-certificates build-essential debhelper git python3 libpng-dev curl gnupg gpgv reprepro xz-utils zstd
ARG BUILD_UID=1000
RUN useradd -m -u "$BUILD_UID" -s /bin/bash builder
WORKDIR /home/builder

FROM desk AS live
RUN apt-get install -y --no-install-recommends live-build=1:20250814+kali4 debootstrap=1.0.145 \
      kali-archive-keyring=2025.3 apt-utils wget xorriso grub2-common=2.14-5+kali1 \
      rsync file bzip2 && test -x /usr/bin/grub-mkfont
WORKDIR /build

FROM desk AS all
RUN apt-get install -y --no-install-recommends qt6-connectivity-dev python3.13-venv \
      cargo rustc nodejs libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev \
      libssl-dev libxdo-dev libgtk-3-dev pkg-config file && \
    apt-get build-dep -y --no-install-recommends kdeconnect=26.08.3-1
USER builder
