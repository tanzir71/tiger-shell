On Kali amd64 with python3.13-venv, git, curl and dpkg-dev, run `bash tools/saydraft/build.sh` and `bash tools/saydraft/model.sh small` to make the two packages in `tools/work/`.
For an optional larger model, run `bash tools/saydraft/model.sh medium` or `bash tools/saydraft/model.sh large` and install the resulting package. The next worker uses the largest installed model.
