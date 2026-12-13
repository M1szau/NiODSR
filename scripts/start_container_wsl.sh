set -euo pipefail

NAME=fossbot_project
IMAGE="${IMAGE:-ros2_fossbot_edu}"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if docker ps --format '{{.Names}}' | grep -qx "$NAME"; then
    echo "Container $NAME is already running - opening another shell in it."
    exec docker exec -it "$NAME" bash
fi

if [ ! -S /mnt/wslg/.X11-unix/X0 ]; then
    echo "WSLg X server not found (/mnt/wslg/.X11-unix/X0)." >&2
    echo "Run 'wsl --update' and 'wsl --shutdown' in PowerShell, then open Ubuntu again." >&2
    exit 1
fi

if ! docker image inspect "$IMAGE" > /dev/null 2>&1; then
    echo "Docker image '$IMAGE' not found. Build it first:" >&2
    echo "  git clone https://github.com/LRMPUT/FOSSBotEduSim.git ~/FOSSBotEduSim" >&2
    echo "  cd ~/FOSSBotEduSim && bash build_image.sh" >&2
    exit 1
fi

RENDER_ARGS=(-e LIBGL_ALWAYS_SOFTWARE=1)
if [ "${GPU:-0}" = "1" ] && [ -e /dev/dxg ]; then
    echo "Using GPU rendering through /dev/dxg (d3d12)."
    RENDER_ARGS=(--device=/dev/dxg -v /usr/lib/wsl:/usr/lib/wsl:ro
                 -e LD_LIBRARY_PATH=/usr/lib/wsl/lib -e GALLIUM_DRIVER=d3d12
                 -e MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA)
fi

docker run -it --rm \
    --name "$NAME" \
    --network=host \
    --ipc=host \
    --shm-size=1g \
    --mount type=bind,src=/mnt/wslg/.X11-unix,dst=/tmp/.X11-unix,readonly \
    -e DISPLAY=:0 \
    -e QT_QPA_PLATFORM=xcb \
    -e QT_X11_NO_MITSHM=1 \
    "${RENDER_ARGS[@]}" \
    -v "$PROJECT_DIR:/workspaces/Project" \
    -w /workspaces/Project \
    "$IMAGE" \
    bash
