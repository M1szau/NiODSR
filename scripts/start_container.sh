set -euo pipefail

NAME=fossbot_project
IMAGE="${IMAGE:-ros2_fossbot_edu}"
FOSSBOT_WS="${FOSSBOT_WS:-$HOME/FOSSBotEduSim/ws_fossbot}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if docker ps --format '{{.Names}}' | grep -qx "$NAME"; then
    echo "Container $NAME is already running - opening another shell in it."
    exec docker exec -it "$NAME" bash
fi

DISPLAY_NUM="${DISPLAY:-:0}"
DISPLAY_NUM="${DISPLAY_NUM#:}"
if [ ! -S "/tmp/.X11-unix/X${DISPLAY_NUM}" ]; then
    echo "X server socket /tmp/.X11-unix/X${DISPLAY_NUM} not found (DISPLAY=$DISPLAY). Start your desktop session first." >&2
    exit 1
fi

if ! docker image inspect "$IMAGE" > /dev/null 2>&1; then
    echo "Docker image '$IMAGE' not found. Build it first:" >&2
    echo "  git clone https://github.com/LRMPUT/FOSSBotEduSim.git ~/FOSSBotEduSim" >&2
    echo "  cd ~/FOSSBotEduSim && bash build_image.sh" >&2
    exit 1
fi

RENDER_ARGS=(-e LIBGL_ALWAYS_SOFTWARE=1)
if [ "${GPU:-0}" = "1" ] && [ -e /dev/dri/renderD128 ]; then
    echo "Using GPU rendering through /dev/dri."
    RENDER_ARGS=(--device=/dev/dri:/dev/dri --group-add video --group-add render)
fi

xhost +SI:localuser:$(id -un) >/dev/null 2>&1 || true

docker run -it --rm \
    --name "$NAME" \
    --network=host \
    --ipc=host \
    --shm-size=1g \
    --mount type=bind,src=/tmp/.X11-unix,dst=/tmp/.X11-unix \
    -e DISPLAY="$DISPLAY" \
    -e QT_QPA_PLATFORM=xcb \
    -e QT_X11_NO_MITSHM=1 \
    "${RENDER_ARGS[@]}" \
    -v "$PROJECT_DIR:/workspaces/Project" \
    -v "$FOSSBOT_WS:/fossbot_ros2/ws_fossbot" \
    -w /workspaces/Project \
    "$IMAGE" \
    bash
