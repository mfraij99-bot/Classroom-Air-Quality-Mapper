
from controller import Robot
import csv
from pathlib import Path

robot = Robot()
step = int(robot.getBasicTimeStep())

left = robot.getDevice("left wheel motor")
right = robot.getDevice("right wheel motor")

left.setPosition(float("inf"))
right.setPosition(float("inf"))
left.setVelocity(0)
right.setVelocity(0)

ps = [robot.getDevice("ps%d" % i) for i in range(8)]

for sensor in ps:
    sensor.enable(step)

def drive(a, b):
    left.setVelocity(a)
    right.setVelocity(b)

point = 0
next_sample = 5.0
resume = 0
turn_until = 0
turn = 1

path = Path(__file__).resolve().parent / "simulated_readings.csv"

with path.open("w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "point_id", "time_s",
        "simulated_mq2_relative",
        "simulated_temperature_c",
        "simulated_humidity_pct",
        "simulated_wifi_dbm"
    ])

    while robot.step(step) != -1:

        t = robot.getTime()

        if point >= 6:
            drive(0, 0)
            continue

        if t < resume:
            drive(0, 0)
            continue

        if t >= next_sample:
            drive(0, 0)
            point += 1

            writer.writerow([
                point, round(t, 2),
                100 + 17 * point,
                22 + 0.4 * point,
                45 + point,
                -42 - 3 * point
            ])

            file.flush()
            print("Simulated measurement point", point)

            resume = t + 1
            next_sample = t + 8
            continue

        if t < turn_until:
            drive(-3 * turn, 3 * turn)
            continue

        values = [s.getValue() for s in ps]

        right_side = max(values[0], values[1])
        left_side = max(values[6], values[7])

        if max(right_side, left_side) > 120:
            turn = 1 if right_side > left_side else -1
            turn_until = t + 1.0
            drive(-3 * turn, 3 * turn)
        else:
            drive(4, 4)
