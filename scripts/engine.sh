# Sourced by the build scripts: picks the container engine and its user mapping.
#   ENGINE  docker when its daemon answers this user, else podman (docker is often installed without the user in
#           its group: then it can't reach /var/run/docker.sock, and podman needs no daemon). QLHS_ENGINE overrides.
#   USERNS  rootless podman maps the container's uids onto the host's subuids, so -u's uid would have no write access to
#           the mounted /src: keep-id maps the builder onto its own host uid. Docker and rootful podman need no flag.
if [ -n "$QLHS_ENGINE" ]; then
  ENGINE=$(command -v "$QLHS_ENGINE") || { echo "QLHS_ENGINE=$QLHS_ENGINE: not found" >&2; exit 1; }
elif command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  ENGINE=$(command -v docker)
elif command -v podman >/dev/null 2>&1; then
  ENGINE=$(command -v podman)
elif command -v docker >/dev/null 2>&1; then
  echo "docker is installed but its daemon doesn't answer this user (not in the docker group?); install podman," \
       "or set QLHS_HOST_BUILD=1 for the driver" >&2
  exit 1
else
  echo "docker or podman needed (or QLHS_HOST_BUILD=1 for the driver)" >&2
  exit 1
fi
USERNS=""
if [ "$(basename "$ENGINE")" = podman ] && [ "$(id -u)" -ne 0 ]; then USERNS="--userns=keep-id"; fi
