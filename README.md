# tof-obstacle-layer

Integrate a low-cost **VL53L0X / VL53L1X** Time-of-Flight (ToF) sensor into
[Nav2](https://navigation.ros.org/) as an obstacle source, using an ESP32 as a
USB-serial bridge. Built and tested on **ROS 2 Humble / Ubuntu 22.04**.

![Costmap reacting to the sensor](docs/media/demo.gif)

```
VL53L0X --I2C--> ESP32 --USB serial--> serial_bridge --> /tof/range  (sensor_msgs/Range)
   --> tof_to_scan --> /tof_scan (sensor_msgs/LaserScan) --> Nav2 ObstacleLayer --> costmap
```

---

## Why

Spinning LiDAR is expensive. A VL53L0X module costs a couple of dollars and,
while it only sees a narrow cone in one direction, it is a perfectly useful
*supplementary* obstacle sensor for a small robot. This project wires one into
Nav2's costmap so detected obstacles are marked and (while moving) cleared.

> **This is a cheap supplementary sensor, not a full obstacle-avoidance
> solution.** A single ToF sees one thin cone. Do not rely on it as a robot's
> only obstacle sensor on a moving platform.

---

## Hardware

| Sensor pin | ESP32 pin |
|------------|-----------|
| VIN        | 3.3V      |
| GND        | GND       |
| SDA        | GPIO21    |
| SCL        | GPIO22    |

> **Sensor note:** developed with a **VL53L0X** (the common "GY-VL53L0X V2"
> module, ~2 m range, Pololu **VL53L0X** Arduino library). For a **VL53L1X**
> (~4 m, Pololu **VL53L1X** library) swap the firmware library and raise
> `max_range` / `obstacle_max_range` / `raytrace_max_range` accordingly.

---

## Repository layout

```
tof-obstacle-layer/
├── esp32_firmware/          # Arduino .ino for the ESP32
├── ros2_ws/src/
│   ├── vl53l1x_serial_bridge/   # serial -> sensor_msgs/Range
│   ├── tof_to_scan/             # Range  -> sensor_msgs/LaserScan
│   └── nav2_demo/               # costmap config, launch, rviz
├── docs/
└── README.md
```

---

## 1. Flash the ESP32

1. In the Arduino IDE, install the **VL53L0X by Pololu** library (or **VL53L1X
   by Pololu** if you have that chip).
2. Open `esp32_firmware/vl53l0x_serial.ino`, select your ESP32 board + port,
   upload.
3. Open the Serial Monitor at **115200** baud. You should see lines like
   `DISTANCE:345`.

---

## 2. Install ROS 2 Humble + Nav2

Follow the official ROS 2 Humble install for Ubuntu 22.04, then:

```bash
sudo apt install -y ros-humble-navigation2 ros-humble-nav2-bringup \
                    python3-colcon-common-extensions python3-rosdep
pip install pyserial
sudo rosdep init   # ok if already initialized
rosdep update
```

---

## 3. Build the workspace

```bash
cd ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build
source install/setup.bash
```

> **Note:** this project builds with plain `colcon build` (not
> `--symlink-install`). That means **every time you edit a `.py` or `.yaml`
> file you must rebuild** for the change to take effect — config and code are
> copied into `install/` at build time.

---

## 4. Serial permission (once)

```bash
sudo usermod -aG dialout $USER   # then LOG OUT and back in
ls /dev/ttyUSB* /dev/ttyACM*     # find your port
```

---

## 5. Test the sensor pipeline (no Nav2 yet)

```bash
ros2 launch nav2_demo tof_bringup.launch.py serial_port:=/dev/ttyUSB0
```

Check the data in another sourced terminal:

```bash
ros2 topic echo /tof/range       # range in meters; ~0.30 for an object 30 cm away
ros2 topic echo /tof_scan --once # 31 ranges, all equal to the latest reading
```

In RViz set **Fixed Frame** to `base_link` and add the `Range` and `LaserScan`
displays for `/tof/range` and `/tof_scan`.

---

## 6. Run with Nav2 (bench test)

Nav2 needs a complete `map -> odom -> base_link -> tof_link` TF chain. On a real
robot that comes from odometry + localization. For a static bench test, fake the
upper part of the chain:

```bash
ros2 run tf2_ros static_transform_publisher 0 0 0 0 0 0 map odom &
ros2 run tf2_ros static_transform_publisher 0 0 0 0 0 0 odom base_link &
ros2 launch nav2_demo nav2_demo.launch.py
```

In RViz set **Fixed Frame** to `odom` and add a **Map** display for
`/local_costmap/costmap`. Put an object ~30 cm in front of the sensor: cost cells
appear in the forward fan; remove it and (while the robot moves) they clear.

---

## Nav2 obstacle-layer parameters (explained)

In `nav2_demo/config/nav2_params.yaml`, under each costmap:

```yaml
obstacle_layer:
  plugin: "nav2_costmap_2d::ObstacleLayer"
  observation_sources: tof
  tof:
    topic: /tof_scan
    data_type: "LaserScan"
    marking: true              # write obstacles into the costmap
    clearing: true             # raytrace to erase free space
    inf_is_valid: true         # treat +inf beams as "clear to raytrace_max_range"
    obstacle_max_range: 1.8    # max distance a reading marks a cell (< raytrace)
    raytrace_max_range: 2.0    # how far clearing rays reach (== sensor range_max)
```

**Critical:** `obstacle_max_range` must be **less than** `raytrace_max_range`,
and `raytrace_max_range` should equal the sensor's real `range_max` (2.0 m for
VL53L0X). A mismatch here is the most common cause of obstacles that never clear.

---

## Known limitation: clearing on a stationary robot

A single narrow field-of-view ToF clears obstacles reliably only **while the
robot is moving**. On a stationary robot, raytrace clearing can leave small
residual cells at the edges of the cone, because the clearing rays never pass
through those cells. This is inherent to thin-cone sensing, not a bug.

Mitigations: widen the scan FOV (`angle_min`/`angle_max` in `tof_to_scan`) and
increase `num_rays` for denser coverage; reduce `inflation_radius` so any
residue is not visually exaggerated. On a moving base the residue clears on its
own as the cone sweeps.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `exec: "python" ... not found` when compiling firmware | `sudo apt install python-is-python3`, restart Arduino IDE |
| `colcon` error `option --editable not recognized` | newer setuptools in `~/.local`; build with plain `colcon build` (no `--symlink-install`) |
| `module ... has no attribute 'main'` | stale `install/`; rebuild after editing the node |
| `value='115200' is not an instance of <class 'int'>` | pass `'baudrate': 115200` as an int literal (not `ParameterValue` of a string) in the launch file |
| `Invalid frame ID "odom" ... frame does not exist` | the fake `map->odom` / `odom->base_link` transforms aren't running |
| `Can't update static costmap layer, no map received` | harmless for the bench test (no map_server running) |
| Obstacles never clear | check `inf_is_valid: true` and that `obstacle_max_range < raytrace_max_range == sensor range_max` |

---

## License

MIT — see [LICENSE](LICENSE).
