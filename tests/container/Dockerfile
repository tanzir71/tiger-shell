# The test images every later item runs the desk in. Build from tiger-shell, for example:
#   docker build -t tiger-qa:apps --target apps tests/container
# Stages: desktop (Plasma and the desk's own needs), vm (adds a kernel and QEMU), apps (adds the programs the
# pictures show), grub (vm plus GRUB, for the start menu), editors (apps plus VS Code, for tests/type-qa.sh).
# The first two stages are packaging/Dockerfile's, so both pin the same Kali snapshot. When that snapshot moves
# on, the check in the first stage fails here too: update SNAPSHOT in both files together.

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

FROM desk AS all
RUN apt-get install -y --no-install-recommends qt6-connectivity-dev python3.13-venv \
      cargo rustc nodejs libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev \
      libssl-dev libxdo-dev libgtk-3-dev pkg-config file && \
    apt-get build-dep -y --no-install-recommends kdeconnect=26.08.3-1
USER builder

# Plasma on a virtual screen, the desk's Python and QML modules, and the tools the test scripts call.
FROM all AS desktop
USER root
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get -o Acquire::Retries=3 install -y --no-install-recommends \
      python3-dbus-fast python3-yaml python3-tomlkit python3-watchdog python3-pyudev \
      zsh konsole wl-clipboard xdg-desktop-portal-kde qt6-xdgdesktopportal-platformtheme \
      qt5-xdgdesktopportal-platformtheme libkf6config-bin systemsettings kdialog \
      appmenu-gtk3-module qml6-module-org-kde-plasma-workspace keepassxc fonts-noto-core kwin-style-aurorae \
      sddm kwin-wayland qml6-module-qtquick-controls qml6-module-qtquick-layouts qml6-module-qtquick-templates \
      plymouth plymouth-label plymouth-themes gcc libc6-dev libpng-dev kscreen libkscreen-bin \
      qdbus-qt6 pkexec python3-pil python3-pyside6.qtquick python3-pyside6.qtqml python3-pyside6.qtdbus \
      python3-pyside6.qtsvg python3-pyside6.qtquickcontrols2 qml6-module-org-kde-layershell \
      qml6-module-qtquick-window qml6-module-qtquick-effects qml6-module-qtquick-dialogs qml6-module-qtqml \
      qml6-module-qtqml-workerscript \
      qml6-module-org-kde-pipewire qml6-module-org-kde-notificationmanager network-manager iw bluez wireplumber pipewire-bin brightnessctl upower qml6-module-qtqml-models \
      kde-spectacle tesseract-ocr tesseract-ocr-eng tesseract-ocr-ben xdg-utils xdg-user-dirs \
      tealdeer man-db iproute2 kdeconnect libglib2.0-bin sound-theme-freedesktop ieee-data avahi-daemon arp-scan \
      cryptsetup-bin fdisk util-linux e2fsprogs udev fcitx5 fcitx5-m17n m17n-db plasma-desktop dbus-x11 \
      xvfb xauth python3-pytest python3-pyside6.qttest xdotool xwayland

# A kernel and QEMU, for tests that start a whole system.
FROM desktop AS vm
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get -o Acquire::Retries=3 install -y --no-install-recommends linux-image-amd64 initramfs-tools \
      systemd-sysv libpam-systemd dbus-user-session qemu-system-x86 qemu-utils seabios desktop-file-utils \
      rsync busybox sudo && ls /boot/vmlinuz-* /boot/initrd.img-*

# The programs the pictures show beside the desk: Files, Kate, Firefox, Wireshark, GTK's own demo, and Kvantum
# for M10-05's widget theme.
FROM vm AS apps
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get -o Acquire::Retries=3 install -y --no-install-recommends dolphin plasma-pa plasma-nm kate \
      firefox-esr ksshaskpass libpam-kwallet5 python3-pyside6.qtwidgets gtk-3-examples libgtk-3-bin wireshark qt-style-kvantum && \
    command -v dolphin wireshark

# The start menu, booted from a small CD in QEMU (tests/start-menu-shot.sh).
FROM vm AS grub
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get -o Acquire::Retries=3 install -y --no-install-recommends grub-pc-bin grub-common xorriso mtools

# VS Code for the typing test (tests/TYPING.md, which also says how to add Slate and Ingle).
FROM apps AS editors
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get -o Acquire::Retries=3 install -y --no-install-recommends code-oss && command -v code-oss
