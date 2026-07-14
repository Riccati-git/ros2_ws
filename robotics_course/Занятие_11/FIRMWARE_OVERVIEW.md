# YDX Rover 1 - Firmware Overview

## Quick Reference

**Platform**: STM32F103C8T6 (ARM Cortex-M3, 32MHz, 64KB Flash, 20KB RAM)
**Robot Type**: Differential Drive Rover
**Control**: 100Hz PI Velocity Controller
**Sensors**: 9-axis IMU (MPU9250), Magnetic Encoders (AS5600 ×2), LiDAR (VL53L0X ×2)

---

## Architecture at a Glance

```
┌─────────────────────────────────────────┐
│     STM32F103C8T6 Main Loop (10ms)      │
│  ┌──────────────────────────────────┐   │
│  │ 1. Read IMU (SPI)                │   │
│  │ 2. Madgwick Filter               │   │
│  │ 3. PI Velocity Control           │   │
│  │ 4. Transmit Telemetry (UART)     │   │
│  │ 5. Refresh Watchdog              │   │
│  └──────────────────────────────────┘   │
└─────────────────────────────────────────┘
           ▲                    │
           │                    ▼
    ┌──────────┐        ┌──────────┐
    │TIM3 ISR  │        │ USART ISR│
    │(100Hz)   │        │(Commands)│
    │Encoders  │        │          │
    └──────────┘        └──────────┘
```

---

## Key Files

| File | Lines | Purpose |
|------|-------|---------|
| `Core/Src/main.c` | 987 | Main loop, initialization, sensor reading |
| `Core/Src/encoder.c` | 321 | Motor control, PI controller, encoder processing |
| `Core/Src/stm32f1xx_it.c` | 461 | Interrupt handlers (TIM3, USART1/2) |
| `Core/Src/MPU9250.c` | 392 | 9-axis IMU driver (SPI) |
| `Core/Src/IMU_Filter.c` | 151 | Madgwick sensor fusion algorithm |
| `Core/Src/VL53L0X.c` | 1023 | Time-of-Flight LiDAR driver (I2C) |

---

## Hardware Pinout

### Motors (PWM @ ~2kHz)
- **Left Motor**: TIM2_CH2 (PA1), DIR (PB12)
- **Right Motor**: TIM2_CH1 (PA0), DIR (PC15)

### Encoders (I2C @ 100kHz)
- **Left**: I2C1 (PB8-SCL, PB9-SDA) → AS5600 @ 0x0C
- **Right**: I2C2 (PB10-SCL, PB11-SDA) → AS5600 @ 0x0C

### IMU (SPI1)
- **MPU9250**: CS (PA4), SCK (PA5), MISO (PA6), MOSI (PA7)

### Communication
- **USART1**: Host interface (115200 baud) - TX (PB6), RX (PB7)
- **USART2**: Secondary interface - TX (PA2), RX (PA3)

### Status LEDs
- **Blue LED**: PD0 (init indicator)
- **Front LED**: PB1 (operational)
- **Status**: PC13, PC14

---

## Control System

### PI Velocity Controller (100Hz)

**Control Law**:
```
error[k] = v_target - v_actual
integral[k] = integral[k-1] + Ki * error[k]
control[k] = Kff * v_target + Kp * error + integral
```

**Default Parameters**:
- **Kp**: 2.0 (proportional gain)
- **Ki**: 0.5 (integral gain)
- **Kff**: 1.6 (left), 1.625 (right) - feed-forward

**Features**:
- Anti-windup (integral reset when target = 0)
- Kickstart pulse for overcoming static friction
- Separate controllers for each wheel
- Output saturation: ±126 PWM levels

---

## Communication Protocol

### UART (115200 baud, 8N1)

#### Command: Velocity (11 bytes)
```
[0x7E][0xA0][v_left:float][v_right:float][led][CRC8]
```

#### Command: PID Parameters (27 bytes)
```
[0x7E][0x0F][Kp_L:float][Ki_L:float][Kff_L:float]
            [Kp_R:float][Ki_R:float][Kff_R:float][CRC8]
```

#### Telemetry Output (39 bytes @ 10Hz)
```
[0x7E][accel xyz][gyro xyz][mag xyz]
      [pos_L:float][pos_R:float]
      [vel_L:float][vel_R:float]
      [lidar_L:int16][lidar_R:int16]
```

**Error Detection**: CRC8 (polynomial 0x31, init 0xFF)

---

## Sensor Details

### MPU9250 - 9-Axis IMU
- **Accelerometer**: ±16G, 16-bit
- **Gyroscope**: ±250°/s, 16-bit
- **Magnetometer**: AK8963, ±4800µT, 100Hz
- **Filter**: Digital LPF @ 184Hz

### AS5600 - Magnetic Encoder
- **Resolution**: 12-bit (4096 positions)
- **Range**: 0-360° absolute
- **Interface**: I2C @ 0x0C
- **Update**: 100Hz (TIM3 ISR)

### VL53L0X - Time-of-Flight LiDAR
- **Range**: 0-2000mm
- **Accuracy**: ±3%
- **Interface**: I2C

---

## Algorithms

### 1. Madgwick Filter (Sensor Fusion)
- **Input**: 9-axis IMU data (accel, gyro, mag)
- **Output**: Orientation quaternion
- **Update Rate**: 1000Hz (1ms timestep)
- **Parameters**: β=0.866, ζ=0.00302

### 2. Encoder Processing
- **Wraparound Handling**: Detects 0→1 and 1→0 transitions
- **Velocity Estimation**: Δposition / Δt
- **Conversion**: position → radians → rad/s

### 3. Differential Drive Kinematics
```
v_left = (v_linear - ω * wheelbase/2)
v_right = (v_linear + ω * wheelbase/2)
```

---

## Educational Value

This firmware is excellent for learning:

✅ **Embedded Systems**
- Peripheral configuration (I2C, SPI, UART, PWM, Timers)
- Interrupt-driven architecture
- Memory-constrained programming (64KB Flash, 20KB RAM)

✅ **Control Theory**
- PI controller implementation
- Discrete-time control (100Hz loop)
- Anti-windup and saturation handling

✅ **Robotics**
- Differential drive kinematics
- Wheel odometry
- Sensor fusion (IMU + encoders)

✅ **Real-Time Systems**
- Deterministic timing with interrupts
- Watchdog for fault recovery
- Multi-rate task scheduling (100Hz + 10Hz)

✅ **Communication**
- Binary protocol design
- CRC error detection
- State machine parsers

---

## Getting Started

### Prerequisites
- **Hardware**: STM32F103C8T6 (Blue Pill)
- **Programmer**: ST-Link V2
- **IDE**: STM32CubeIDE or PlatformIO

### Build & Flash
```bash
# Using STM32CubeIDE
1. Open project: YDX_Rover_1.ioc
2. Build: Project → Build All
3. Flash: Run → Debug

# Using command line
arm-none-eabi-gcc ... (see Makefile)
st-flash write build/YDX_Rover_1.bin 0x8000000
```

### Serial Monitor
```bash
# Linux/Mac
screen /dev/ttyUSB0 115200

# Python
python3 -m serial.tools.miniterm /dev/ttyUSB0 115200
```

---

## Documentation

📘 **Full Educational Guide** (Russian): [EDUCATIONAL_GUIDE_RU.md](Прошивка_гайд.md)
- Detailed architecture explanation
- Algorithm deep-dive
- 7 practical assignments (beginner to expert)
- Code examples and exercises

📄 **STM32 Resources**:
- [STM32F103 Datasheet](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf)
- [HAL User Manual](https://www.st.com/resource/en/user_manual/dm00154093.pdf)

📊 **Sensor Datasheets**:
- [MPU9250](https://invensense.tdk.com/products/motion-tracking/9-axis/mpu-9250/)
- [AS5600](https://ams.com/as5600)
- [VL53L0X](https://www.st.com/resource/en/datasheet/vl53l0x.pdf)

📐 **Algorithm References**:
- [Madgwick Filter Paper](https://x-io.co.uk/open-source-imu-and-ahrs-algorithms/)
- [PID Control Explained](https://en.wikipedia.org/wiki/PID_controller)

---

## License

Educational Use

---

## Version

**Document**: 1.0
**Date**: 2025-12-05
