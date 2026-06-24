/*
 * vl53l0x_serial.ino  (for the GY-VL53L0X "V2" module)
 * Streams VL53L0X ToF distance over USB serial for a ROS2 host node.
 *
 * Output protocol (ASCII, 115200 baud):
 *   DISTANCE:<millimeters>     e.g. "DISTANCE:345"
 *   ERROR:<reason>             e.g. "ERROR:TIMEOUT"
 *   INFO:<message>
 *
 * Library: "VL53L0X" by Pololu (Arduino Library Manager)
 *   https://github.com/pololu/vl53l0x-arduino
 *
 * Wiring (VL53L0X -> ESP32):
 *   VIN -> 3.3V   GND -> GND   SDA -> GPIO21   SCL -> GPIO22
 */

#include <Wire.h>
#include <VL53L0X.h>

static const int           SDA_PIN     = 21;
static const int           SCL_PIN     = 22;
static const unsigned long SERIAL_BAUD = 115200;
static const unsigned int  MAX_ERRORS  = 10;

VL53L0X sensor;
unsigned int consecutiveErrors = 0;

bool initSensor() {
  sensor.setTimeout(500);
  if (!sensor.init()) {
    return false;
  }
  // Optional "long range" profile: extends to ~2 m, at the cost of
  // ambient-light tolerance. Comment these three lines out for default range.
  sensor.setSignalRateLimit(0.1);
  sensor.setVcselPulsePeriod(VL53L0X::VcselPeriodPreRange, 18);
  sensor.setVcselPulsePeriod(VL53L0X::VcselPeriodFinalRange, 14);

  sensor.setMeasurementTimingBudget(33000);  // ~33 ms
  sensor.startContinuous(50);                 // ~20 Hz
  return true;
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(100);
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);

  while (!initSensor()) {
    Serial.println("ERROR:SENSOR_INIT_FAILED");
    delay(1000);
  }
  Serial.println("INFO:SENSOR_READY");
}

void loop() {
  uint16_t distance = sensor.readRangeContinuousMillimeters();   // mm

  if (sensor.timeoutOccurred()) {
    Serial.println("ERROR:TIMEOUT");
    consecutiveErrors++;
  } else {
    // VL53L0X reports a large value (~8190) when nothing is in range.
    // We still stream it; the ROS converter filters anything beyond
    // range_max down to "no obstacle", so clearing still works.
    Serial.print("DISTANCE:");
    Serial.println(distance);
    consecutiveErrors = 0;
  }

  if (consecutiveErrors >= MAX_ERRORS) {
    Serial.println("ERROR:SENSOR_LOST_REINIT");
    Wire.begin(SDA_PIN, SCL_PIN);
    if (initSensor()) {
      Serial.println("INFO:SENSOR_RECOVERED");
      consecutiveErrors = 0;
    } else {
      Serial.println("ERROR:REINIT_FAILED");
      delay(1000);
    }
  }

  delay(50);
}
