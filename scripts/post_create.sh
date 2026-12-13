set -e

source /opt/ros/jazzy/setup.bash
source /fossbot_ros2/ws_fossbot/install/setup.bash

WS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$WS_DIR"

if ! python3 -c "import cv2, numpy" 2>/dev/null; then
    echo "Installing python3-opencv ..."
    sudo apt-get update && sudo apt-get install -y python3-opencv python3-numpy
fi

colcon build

LINE="[ -f \"$WS_DIR/install/setup.bash\" ] && source \"$WS_DIR/install/setup.bash\""
grep -qxF "$LINE" ~/.bashrc || echo "$LINE" >> ~/.bashrc

echo
echo "Workspace built. Open a new terminal and run:"
echo "  ros2 launch fossbot_educational_description single.launch.py world:=simple_shapes.sdf"
echo "  ros2 run fossbot_click_control click_control"
