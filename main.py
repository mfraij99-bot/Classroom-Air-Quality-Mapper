
from machine import Pin, ADC, time_pulse_us
import dht
import time
import network

# =========================================
# 1. SENSORS
# =========================================

# IR sensors
ir_right = Pin(5, Pin.IN)
ir_left = Pin(4, Pin.IN)

# Ultrasonic
trig = Pin(14, Pin.OUT, value=0)
echo = Pin(12, Pin.IN)

# DHT11
dht_sensor = dht.DHT11(Pin(2))

# MQ2
mq2 = ADC(0)

# WiFi
wifi = network.WLAN(network.STA_IF)

# =========================================
# 2. MOTORS
# =========================================

in1 = Pin(13, Pin.OUT)
in2 = Pin(15, Pin.OUT)
in3 = Pin(16, Pin.OUT)
in4 = Pin(0, Pin.OUT)

OBSTACLE = 25
CLEAR = 35

# =========================================
# 3. M3 DATA LOGGING
# =========================================

LOG_FILE = "M3_test_results.csv"
RUN_ID = 1

LOG_INTERVAL = 1000
ENV_INTERVAL = 2000

def init_log():

    try:
        with open(LOG_FILE, "r"):
            pass

    except OSError:

        with open(LOG_FILE, "w") as f:
            f.write(
                "run_id,time_s,state,distance_cm,"
                "ir_right,ir_left,gas_raw,"
                "temp_c,humidity_pct,wifi_dbm\n"
            )


def save_data(t, state, dist, r, l,
              gas, temp, humi, rssi):

    values = [
        RUN_ID, t, state, dist,
        r, l, gas, temp, humi, rssi
    ]

    row = ",".join(
        "" if x is None else str(x)
        for x in values
    )

    try:
        with open(LOG_FILE, "a") as f:
            f.write(row + "\n")

        print("SAVED:", row)

    except OSError as e:
        print("CSV ERROR:", e)


# =========================================
# 4. MOTOR CONTROL
# ORIGINAL MOVEMENT CODE
# =========================================

def drive(a, b, c, d):
    in1.value(a)
    in2.value(b)
    in3.value(c)
    in4.value(d)

def stop():
    drive(0, 0, 0, 0)

def forward():
    drive(1, 0, 1, 0)

def left():
    drive(0, 1, 1, 0)

def right():
    drive(1, 0, 0, 1)


# =========================================
# 5. ULTRASONIC
# =========================================


def distance():

    trig.off()
    time.sleep_us(3)

    trig.on()
    time.sleep_us(10)
    trig.off()

    pulse = time_pulse_us(echo, 1, 35000)

    if pulse <= 0:
        return None

    cm = pulse * 0.0343 / 2

    if 2 <= cm <= 400:
        return cm

    return None

# =========================================
# 6. ENVIRONMENT READINGS
# =========================================

def read_environment():

    try:
        dht_sensor.measure()

        temp = dht_sensor.temperature()
        humi = dht_sensor.humidity()

    except OSError:
        temp = None
        humi = None

    gas = mq2.read()

    return temp, humi, gas


def read_wifi():

    try:
        if wifi.isconnected():
            return wifi.status("rssi")

    except Exception:
        pass

    return None


# =========================================
# 7. OBSTACLE AVOIDANCE
# ORIGINAL MOVEMENT CODE
# =========================================

def avoid_obstacle():

    r = ir_right.value()
    l = ir_left.value()

    stop()
    time.sleep_ms(200)

    if r == 0 and l == 0:
        print("BOTH SIDES BLOCKED")
        return

    if l == 0:
        direction = "RIGHT"
    elif r == 0:
        direction = "LEFT"
    else:
        direction = "RIGHT"

    print("TURN:", direction)

    # Rotate in the selected direction
    for i in range(12):

        if direction == "RIGHT":
            right()
        else:
            left()

        time.sleep_ms(150)
        stop()
        time.sleep_ms(100)

        d = distance()

        print("Distance after turn:", d)

        if d is None or d > CLEAR:
            if ir_right.value() == 1 and ir_left.value() == 1:
                print("PATH CLEAR")
                stop()
                return

    stop()
    print("NO CLEAR PATH - STOP")


# =========================================
# 8. MAIN PROGRAM
# =========================================

init_log()

start_ms = time.ticks_ms()
last_save_ms = start_ms
last_env_ms = start_ms

temp = None
humi = None
gas = mq2.read()
rssi = None

print("Obstacle avoidance test")
print("M3 DATA LOGGING ENABLED")

try:

    while True:

        d = distance()
        r = ir_right.value()
        l = ir_left.value()

        print("Distance:", d, "IR:", r, l)

        state = "UNKNOWN"

        if r == 0 or l == 0:
            state = "AVOIDING"
            avoid_obstacle()

        elif d is None:
            state = "IR_ONLY"
            forward()
            time.sleep_ms(100)
            stop()

        elif d <= OBSTACLE:
            state = "AVOIDING"
            avoid_obstacle()

        else:
            state = "FORWARD"
            forward()
        # =================================
        # ENVIRONMENT SENSORS EVERY 2 SEC
        # =================================

        now = time.ticks_ms()

        if time.ticks_diff(
            now, last_env_ms
        ) >= ENV_INTERVAL:

            temp, humi, gas = read_environment()
            rssi = read_wifi()

            last_env_ms = now

        # =================================
        # SAVE CSV EVERY 1 SECOND
        # =================================

        now = time.ticks_ms()

        elapsed = time.ticks_diff(
            now, start_ms
        ) // 1000

        if time.ticks_diff(
            now, last_save_ms
        ) >= LOG_INTERVAL:

            save_data(
                elapsed,
                state,
                d,
                r,
                l,
                gas,
                temp,
                humi,
                rssi
            )

            last_save_ms = now

        time.sleep_ms(100)

except KeyboardInterrupt:

    stop()
    print("STOPPED")

finally:

    stop()
    print("MOTORS STOPPED")

