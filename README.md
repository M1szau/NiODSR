# FOSSBot click control (ROS 2 Jazzy)

Interface for controlling the [FOSSBot](https://github.com/LRMPUT/FOSSBotEduSim) mobile robot
(simulated or real) with the mouse. The `click_control` node shows the robot camera image in a
window: a **left click above the horizontal center** of the window drives the robot **forward**,
a **click below the center** drives it **backward**. Commands are published as
`geometry_msgs/msg/Twist` on `/cmd_vel`.

| Action in the window | Result |
|---|---|
| Left click above the yellow line | forward, `linear.x = +linear_speed` |
| Left click below the yellow line | backward, `linear.x = -linear_speed` |
| Left click inside the thin band around the line | stop |
| Right click / `SPACE` | stop |
| `Q` / `ESC` / closing the window / `Ctrl+C` | stop the robot and quit |

The command is re-published at `publish_rate` (10 Hz), because the real robot stops when no
`/cmd_vel` arrives for 0.5 s. If no camera image is available, the window shows a placeholder
and the interface still works.

## Repository structure

```
.
├── src/fossbot_click_control/         # ROS 2 package (ament_python)
│   ├── fossbot_click_control/
│   │   ├── click_control_node.py      # node: OpenCV window, /cmd_vel publisher
│   │   └── click_logic.py             # ROS-independent logic (click -> speed, image, overlay)
│   ├── config/click_control.yaml      # default parameters (for ros2 run)
│   ├── launch/click_control.launch.py # simulator + click_control with parameters
│   ├── test/                          # unit tests + ament linters
│   ├── package.xml
│   └── setup.py
├── .devcontainer/devcontainer.json    # VS Code Dev Container (Windows/WSL2 + WSLg)
├── .vscode/                           # recommended extensions, build/run tasks
├── scripts/
│   ├── start_container.sh         # run the container without VS Code (any Linux/WSL)
│   └── post_create.sh                 # dev container setup: deps + colcon build
└── docs/INSTRUKCJA_PL.md              # detailed step-by-step guide (Polish)
```

## Requirements

* ROS 2 **Jazzy** with the FOSSBot simulator - easiest through the `ros2_fossbot_edu` Docker image
  from [FOSSBotEduSim](https://github.com/LRMPUT/FOSSBotEduSim) (`bash build_image.sh`).
* Runtime dependencies: `rclpy`, `geometry_msgs`, `sensor_msgs`, `std_srvs`, `python3-opencv`,
  `python3-numpy` (all included in the image).

## Installation

### Option A - Linux (lab PC) with the FOSSBotEduSim container

```bash
git clone https://github.com/LRMPUT/FOSSBotEduSim.git
cd FOSSBotEduSim
bash build_image.sh                                    # once, 15-25 min
git clone <URL-of-this-repository> ws_fossbot/src/click_project
bash start_container.sh                                # or start_container_no_gpus.sh
# inside the container:
cd /fossbot_ros2/ws_fossbot
colcon build
source install/setup.bash
```

### Option B - Windows 10/11 with WSL2 + VS Code Dev Container

1. Install WSL2 with Ubuntu 24.04, Docker Engine inside WSL and build the `ros2_fossbot_edu`
   image inside WSL (`bash build_image.sh`).
2. In VS Code install the *WSL*, *Dev Containers* and *Python* extensions, open this folder through
   WSL and run **Dev Containers: Reopen in Container**. The workspace is built automatically
   (`scripts/post_create.sh`); Gazebo/RViz windows are shown on the Windows desktop through WSLg.

Without VS Code: `bash scripts/start_container.sh` from a WSL terminal, then `colcon build`.
The full step-by-step guide (in Polish) is in [docs/INSTRUKCJA_PL.md](docs/INSTRUKCJA_PL.md).

### Option D - Docker Compose (two containers)

```bash
xhost +SI:localuser:$(id -un)
docker compose up --build      # robot: simulator + RViz; control: click_control + dashboard
docker compose down
```

`robot` runs the simulator and drivers from the `ros2_fossbot_edu` image, `control` is built from
the root `Dockerfile` and runs our nodes (`click_control`, `dashboard`). Use `WORLD=depot.sdf`
to change the world. Each service exists once, so no duplicate simulators (which make the robot
"teleport" in RViz) can pile up.

The `dashboard` node plots commanded vs measured linear velocity and the robot path (`/odom`);
disable it with `dashboard:=false` in the launch file.

### Option C - native Ubuntu 24.04 + ROS 2 Jazzy

Install the simulator as described in the FOSSBotEduSim README, then:

```bash
mkdir -p ~/click_ws/src && cd ~/click_ws/src
git clone <URL-of-this-repository>
cd ~/click_ws
rosdep install --from-paths src --ignore-src -y
colcon build && source install/setup.bash
```

## Running

### Everything with one launch file

```bash
source install/setup.bash
ros2 launch fossbot_click_control click_control.launch.py
```

The launch file starts the FOSSBot simulator (Gazebo + RViz, camera and robot driver) and the
`click_control` node, and sets all node parameters. Every parameter is a launch argument:

```bash
# slower, auto-stop 2 s after a click, without RViz
ros2 launch fossbot_click_control click_control.launch.py linear_speed:=0.1 move_duration:=2.0 rviz:=false

# real robot - do not start the simulator
ros2 launch fossbot_click_control click_control.launch.py sim:=false

# laptop camera (usb_cam) instead of the robot camera
ros2 launch fossbot_click_control click_control.launch.py image_topic:=/image_raw

# list all arguments with their defaults
ros2 launch fossbot_click_control click_control.launch.py --show-args
```

| Launch argument | Default | Description |
|---|---|---|
| `sim` | `true` | include `fossbot_educational_description/single.launch.py` (simulator) |
| `world` | `simple_shapes.sdf` | simulator world |
| `rviz` | `true` | start RViz with the simulator |
| all node parameters | see [Node `click_control`](#node-click_control) | passed to the node with the correct type |

`sim:=true` requires the `fossbot_educational_description` package (FOSSBotEduSim workspace),
which is already built and sourced in the `ros2_fossbot_edu` container. `Ctrl+C` in the launch
terminal stops the robot and closes all nodes.

### Node by node

**1. Robot driver - simulator** (terminal 1):

```bash
ros2 launch fossbot_educational_description single.launch.py world:=simple_shapes.sdf
```

The simulated robot already provides the camera driver (`/camera/image_raw`, Gazebo camera
bridged by `ros_gz_bridge`).

**2. Click interface** (terminal 2):

```bash
source install/setup.bash
ros2 run fossbot_click_control click_control
```

With custom parameters:

```bash
ros2 run fossbot_click_control click_control --ros-args \
  -p linear_speed:=0.1 -p move_duration:=2.0
# or with the parameter file:
ros2 run fossbot_click_control click_control --ros-args --params-file \
  $(ros2 pkg prefix fossbot_click_control)/share/fossbot_click_control/config/click_control.yaml
```

**3. Check** (terminal 3):

```bash
ros2 topic echo /cmd_vel          # linear.x = 0.2 / -0.2 / 0.0
ros2 topic hz /cmd_vel            # ~10 Hz
ros2 topic echo /odom --field pose.pose.position
```

### Real robot

Start the robot bridge as described on the course page *Connecting to real robot*
(`fossbot-ros2-bridge`, `ROS_DOMAIN_ID=1`), do **not** launch the simulator, then in the container:

```bash
export ROS_DOMAIN_ID=1
ros2 daemon stop ; ros2 daemon start
ros2 run fossbot_click_control click_control
```

Or with the launch file: `ros2 launch fossbot_click_control click_control.launch.py sim:=false`.
The node calls `/fossbot/enable_motors` on start (parameter `enable_motors_on_start`), because the
real robot starts with the motors disabled. The robot camera is published on `/camera/image_raw`.

### Laptop camera instead of the robot camera (`usb_cam`, Linux)

```bash
sudo apt update && sudo apt install -y ros-jazzy-usb-cam
ros2 run usb_cam usb_cam_node_exe                       # publishes /image_raw
ros2 run fossbot_click_control click_control --ros-args -p image_topic:=/image_raw
```

The container needs access to the camera (`--device=/dev/video0:/dev/video0`).

## Node `click_control`

| Topic / service | Type | Direction |
|---|---|---|
| `image_topic` (`/camera/image_raw`) | `sensor_msgs/msg/Image` | subscribed (best effort) |
| `cmd_vel_topic` (`/cmd_vel`) | `geometry_msgs/msg/Twist` | published |
| `/fossbot/enable_motors` | `std_srvs/srv/SetBool` | called once on start (optional) |

| Parameter | Default | Description |
|---|---|---|
| `image_topic` | `/camera/image_raw` | camera image shown in the window |
| `cmd_vel_topic` | `/cmd_vel` | velocity command topic |
| `linear_speed` | `0.2` | speed after a click [m/s] |
| `proportional_speed` | `false` | speed grows with the distance from the center line (max = `linear_speed`) |
| `dead_zone` | `0.05` | STOP band around the center, fraction of half of the image height |
| `move_duration` | `0.0` | auto-stop after N seconds; `0` = drive until the next click |
| `publish_rate` | `10.0` | `/cmd_vel` publishing rate [Hz] |
| `image_timeout` | `1.0` | after this time [s] the image is marked as old |
| `window_name` | `FOSSBot click control` | OpenCV window title |
| `canvas_width`, `canvas_height` | `640`, `480` | window size when there is no camera image |
| `enable_motors_on_start` | `true` | call `/fossbot/enable_motors` (real robot) |

Supported image encodings: `rgb8`, `bgr8`, `rgba8`, `bgra8`, `mono8`, `mono16`, `yuv422`,
`yuv422_yuy2`. The conversion does not use `cv_bridge`, so it is not affected by NumPy version
conflicts (e.g. after installing MediaPipe).

## Tests

```bash
colcon test --packages-select fossbot_click_control
colcon test-result --verbose
```

`test_click_logic.py` checks the click-to-speed mapping, image conversion and overlay;
`test_flake8.py` / `test_pep257.py` run the standard ament linters.

## Authors

* TODO - name, GitHub login
* TODO - name, GitHub login

License: MIT
