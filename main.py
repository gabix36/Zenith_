import math
import time
import board
import busio
import adafruit_lsm6ds
import adafruit_bmp3xx
import json
from datetime import datetime


#deklaracje klas

class Sensors:
    def __init__(self):
        self.i2c = busio.I2C(board.SCL, board.SDA)
        self.imu = adafruit_lsm6ds.LSM6DSOX(self.i2c)
        self.bmp = adafruit_bmp3xx.BMP3XX_I2C(self.i2c)

        self.bmp.pressure_oversampling = 8
        self.bmp.temperature_oversampling = 2

    def read_sensors(self):
        pressure = self.bmp.pressure
        temperature = self.bmp.temperature
        accel = self.imu.acceleration
        gyro = self.imu.gyro
    # zwraca/tworzy slownik
        return {
            "pressure": pressure,
            "temperature": temperature,
            "accel": accel,
            "gyro": gyro,
        }

class LowPassFilter:
    def __init__(self, alpha=0.2):
       self.alpha = alpha
       self.prev_val = None

    def low_pass_filter(self, raw_value):
        if self.prev_val is None:
            self.prev_val = raw_value
            return raw_value
        filtered = self.alpha * raw_value + (1 - self.alpha) * self.prev_val
        self.prev_val = filtered
        return filtered


class ComplementaryFilter:

    def __init__(self, alpha=0.98):
        self.alpha = alpha
        self.roll = 0.0
        self.pitch = 0.0

    def update(self, ax, ay, az, gx, gy, dt):

        # Katy z akcelerometru [°]
        roll_acc = math.degrees(math.atan2(ay, az))
        pitch_acc = math.degrees(math.atan2(-ax, math.sqrt(ay**2 + az**2)))

        # Giroskop: rad/s → °/s
        gx_deg = math.degrees(gx)
        gy_deg = math.degrees(gy)

        # Filtr komplementarny
        self.roll = (self.alpha * (self.roll + gx_deg * dt) + (1 - self.alpha) * roll_acc)
        self.pitch = (self.alpha * (self.pitch + gy_deg * dt) + (1 - self.alpha) * pitch_acc)

        return self.roll, self.pitch

class ApogeeDetector:
    def __init__(self, pressure_threshold=100, vertical_velocity_threshold=0.5):
        self.pressure_threshold = pressure_threshold
        self.vertical_velocity_threshold = vertical_velocity_threshold
        self.state = "not_started"
        self.prev_pressure = None
        self.prev_vertical_velocity = 0.0
        self.launch_time = None
        self.p0 = None
        self.max_alt = 0.0

    def calculate_vertical_velocity(self, pressure_pa, prev_pressure_pa, dt):
        if prev_pressure_pa is None or dt == 0:
            return 0.0
        delta_p = pressure_pa - prev_pressure_pa  # press difference in Pa
        rho = 1.225  # kg/m³ at sea level
        g = 9.81  # m/s²
        dh = -delta_p / (rho * g) # height change
        vertical_velocity = dh / dt # vertical velocity
        return vertical_velocity

    def update(self, pressure_pa, dt, current_time):

        altitude = self.calculate_altitude(pressure_pa)

        vertical_velocity = self.calculate_vertical_velocity(pressure_pa, self.prev_pressure, dt)
        if self.state == "not_started":
            if self.prev_pressure is not None:
                pressure_drop = self.prev_pressure - pressure_pa
                if pressure_drop > self.pressure_threshold and vertical_velocity > self.vertical_velocity_threshold:
                    self.state = "in_flight"
                    self.launch_time = current_time

        elif self.state == "in_flight":
            if altitude > self.max_alt:
                self.max_alt = altitude
            if self.prev_vertical_velocity > 0 and vertical_velocity < 0:
                self.state = "apogee_detected"
        self.prev_pressure = pressure_pa
        self.prev_vertical_velocity = vertical_velocity

        return self.state, vertical_velocity, altitude

    def get_state(self):
        return self.state

    def calculate_altitude(self, pressure_pa):
        if self.p0 is None:
            self.p0 = pressure_pa
            return 0.0
        rho = 1.225
        g = 9.81

        altitude = -(pressure_pa - self.p0) / (rho * g)

        return altitude

    def get_apogee_altitude(self):
        return self.max_alt

    def reset(self):
        """Reset detector for next flight"""
        self.state = "not_started"
        self.prev_pressure = None
        self.prev_vertical_velocity = 0.0
        self.launch_time = None
        self.p0 = None
        self.max_alt = 0.0

#inicjalizacja obiektow
sensors = Sensors()
filtr_baro = LowPassFilter(alpha=0.2)
filtr_imu = ComplementaryFilter(alpha=0.98)
apogee_detector = ApogeeDetector(pressure_threshold=50, vertical_velocity_threshold=0.5)

previous_time = time.monotonic()
#flight_data = []

# przygotowanie pliku csv
filename = datetime.now().strftime("flight_%Y-%m-%d_%H-%M-%S.cv")
f = open(filename, "w")
f.write(
    "time,pressure,temperature,altitude,vertical_velocity,"
    "ax,ay,az,gx,gy,gz,roll,pitch,state\n"
)
#Petla glowna

while True:
    current_time = time.monotonic()
    dt = current_time - previous_time
    previous_time = current_time

    #odczyt z czujnikow
    data = sensors.read_sensors()

    #filtracja cisnienia i zmiana jednostek
    clean_pressure = filtr_baro.low_pass_filter(data["pressure"])
    clean_pressure_pa = clean_pressure * 100

    #filtracja imu
    ax, ay, az = data["accel"]
    gx, gy, gz = data["gyro"]
    roll, pitch = filtr_imu.update(ax, ay, az, gx, gy, dt)

    # apogee detection
    state, vertical_velocity, altitude = apogee_detector.update(clean_pressure_pa, dt, current_time)
    # state, vertical_velocity = apogee_detector.update(clean_pressure_pa, dt, current_time)
    print(f"Stan: {state:15s} | P: {clean_pressure:6.1f} hPa | V_vert: {vertical_velocity:5.2f} m/s | Roll: {roll:4.1f}° | Pitch: {pitch:4.1f}°")

    #print(f"Cisnienie: {clean_pressure:.2f} hPa | Roll: {roll:.1f}° | Pitch: {pitch:.1f}°")

    # flight_data.append({
    #     "time": current_time,
    #     "pressure": clean_pressure,
    #     "temperature": data["temperature"],
    #     "altitude": altitude,
    #     "vertical_velocity": vertical_velocity,
    #     "acceleration": data["accel"],
    #     "gyro": data["gyro"],
    #     "roll": roll,
    #     "pitch": pitch,
    #     "state": state
    # })

    f.write(
        f"{current_time},{clean_pressure},{data['temperature']},"
        f"{altitude},{vertical_velocity},"
        f"{ax},{ay},{az},{gx},{gy},{gz},"
        f"{roll},{pitch},{state}\n"
    )

    f.flush()

    if state == "apogee_detected":
        print("=== DETEKCJA APOGEUM! ===")
        print(f"Wysokosc apogeum: {apogee_detector.get_apogee_altitude():.2f} m")

    time.sleep(0.02)  # Probkowanie 50 Hz

