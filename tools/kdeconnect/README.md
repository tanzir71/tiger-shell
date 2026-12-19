On Kali with matching source repositories, install the build dependencies with `apt-get build-dep kdeconnect=26.08.3-1` and install `qt6-connectivity-dev`, `git` and `dpkg-dev`.
Run `bash tools/kdeconnect/build.sh` as an ordinary build user. Install the matching daemon, library and QML packages from `tools/work/` together.
