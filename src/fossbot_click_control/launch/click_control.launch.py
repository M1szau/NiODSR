from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


# (name, default value, type, description) - every parameter of the click_control node
CLICK_CONTROL_PARAMETERS = [
    ('image_topic', '/camera/image_raw', str, 'Camera image shown in the window'),
    ('cmd_vel_topic', '/cmd_vel', str, 'Velocity command topic'),
    ('linear_speed', '0.2', float, 'Speed after a click [m/s]'),
    ('proportional_speed', 'false', bool, 'Speed grows with the distance from the center line'),
    ('dead_zone', '0.05', float, 'STOP band around the center (fraction of half the height)'),
    ('move_duration', '0.0', float, 'Auto-stop after N seconds, 0 = drive until next click'),
    ('publish_rate', '10.0', float, '/cmd_vel publishing rate [Hz]'),
    ('image_timeout', '1.0', float, 'After this time [s] the image is marked as old'),
    ('window_name', 'FOSSBot click control', str, 'OpenCV window title'),
    ('canvas_width', '640', int, 'Window width when there is no camera image'),
    ('canvas_height', '480', int, 'Window height when there is no camera image'),
    ('enable_motors_on_start', 'true', bool, 'Call /fossbot/enable_motors (real robot)'),
]


def generate_launch_description():
    launch_args = [
        DeclareLaunchArgument('sim', default_value='true',
                              description='Start the FOSSBot simulator (false = real robot)'),
        DeclareLaunchArgument('world', default_value='simple_shapes.sdf',
                              description='Simulator world file (from the simulator worlds/)'),
        DeclareLaunchArgument('rviz', default_value='true',
                              description='Start RViz together with the simulator'),
        DeclareLaunchArgument('dashboard', default_value='true',
                              description='Start the real-time plot dashboard'),
    ]
    launch_args += [
        DeclareLaunchArgument(name, default_value=default, description=description)
        for name, default, _, description in CLICK_CONTROL_PARAMETERS
    ]

    simulator = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare('fossbot_educational_description'), 'launch', 'single.launch.py'])),
        launch_arguments={
            'world': LaunchConfiguration('world'),
            'rviz': LaunchConfiguration('rviz'),
        }.items(),
        condition=IfCondition(LaunchConfiguration('sim')),
    )

    click_control = Node(
        package='fossbot_click_control',
        executable='click_control',
        name='click_control',
        output='screen',
        emulate_tty=True,
        parameters=[{
            name: ParameterValue(LaunchConfiguration(name), value_type=value_type)
            for name, _, value_type, _ in CLICK_CONTROL_PARAMETERS
        }],
    )

    dashboard = Node(
        package='fossbot_click_control',
        executable='dashboard',
        name='dashboard',
        output='screen',
        condition=IfCondition(LaunchConfiguration('dashboard')),
    )

    return LaunchDescription(launch_args + [simulator, click_control, dashboard])
