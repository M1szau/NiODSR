FROM ros2_fossbot_edu
USER root
RUN mkdir /ws && chown fossbot:fossbot /ws
USER fossbot
WORKDIR /ws
COPY --chown=fossbot:fossbot src src
RUN . /opt/ros/jazzy/setup.sh && colcon build
CMD ["bash", "-c", ". /opt/ros/jazzy/setup.bash && . /ws/install/setup.bash && exec ros2 launch fossbot_click_control click_control.launch.py sim:=false"]
