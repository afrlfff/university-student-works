"""
Практическая работа №5. Структурная оптимизация многопроцессорной системы.

Зависимости между задачами взяты из рис. 5.1 пособия.
Длительности выбраны в диапазоне от 10 до 100 условных единиц.
Каждая задача выполняется целиком на одном процессоре.
"""

import csv
from math import ceil
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output/practice5"

# Номера задач уже идут в топологическом порядке.
DURATIONS = {
    1: 35, 2: 55, 3: 25, 4: 45, 5: 35, 6: 40, 7: 65,
    8: 45, 9: 45, 10: 35, 11: 30, 12: 40, 13: 55,
}
PREDECESSORS = {
    1: (), 2: (), 3: (), 4: (), 5: (2, 4), 6: (1, 5),
    7: (5,), 8: (3, 5), 9: (6,), 10: (6, 7, 8), 11: (10,),
    12: (9, 10), 13: (10,),
}


def calculate_critical_path():
    early_finish = {}
    latest_predecessor = {}
    rows = []

    for task, duration in DURATIONS.items():
        predecessors = PREDECESSORS[task]
        previous = max(predecessors, key=early_finish.__getitem__, default=None)
        start = early_finish.get(previous, 0)
        finish = start + duration
        early_finish[task] = finish
        latest_predecessor[task] = previous
        rows.append({
            "task": f"X{task}",
            "predecessors": ", ".join(f"X{item}" for item in predecessors),
            "duration": duration,
            "early_start": start,
            "early_finish": finish,
        })

    last_task = max(early_finish, key=early_finish.__getitem__)
    path = []
    task = last_task
    while task is not None:
        path.append(task)
        task = latest_predecessor[task]
    return rows, path[::-1], early_finish[last_task]


def build_schedule(processor_count):
    # Приоритет задачи — длина самого длинного пути от неё до конца графа.
    remaining_time = DURATIONS.copy()
    for task in reversed(DURATIONS):
        for previous in PREDECESSORS[task]:
            remaining_time[previous] = max(
                remaining_time[previous], DURATIONS[previous] + remaining_time[task]
            )
    priority = sorted(DURATIONS, key=lambda task: (-remaining_time[task], task))

    schedule = {}
    processor_free = [0] * processor_count
    time = 0
    while len(schedule) < len(DURATIONS):
        ready_tasks = [
            task for task in priority
            if task not in schedule and all(
                previous in schedule and schedule[previous]["finish"] <= time
                for previous in PREDECESSORS[task]
            )
        ]
        free_processors = [
            index for index, finish in enumerate(processor_free) if finish <= time
        ]
        for task, index in zip(ready_tasks, free_processors):
            finish = time + DURATIONS[task]
            schedule[task] = {
                "processor": index + 1,
                "start": time,
                "finish": finish,
            }
            processor_free[index] = finish

        # Следующие задачи становятся доступны в момент завершения одной из работ.
        time = min(finish for finish in processor_free if finish > time)
    return schedule


def check_schedule(schedule, processor_count, critical_time):
    if schedule.keys() != DURATIONS.keys():
        raise ValueError("Расписание должно содержать все задачи.")

    processor_free = [0] * processor_count
    for task, row in sorted(schedule.items(), key=lambda entry: entry[1]["start"]):
        processor, start, finish = row["processor"], row["start"], row["finish"]
        if not 1 <= processor <= processor_count or finish - start != DURATIONS[task]:
            raise ValueError(f"Неверное назначение задачи X{task}.")
        if start < processor_free[processor - 1]:
            raise ValueError(f"Задача X{task} пересекается с другой на процессоре {processor}.")
        if any(schedule[previous]["finish"] > start for previous in PREDECESSORS[task]):
            raise ValueError(f"Нарушена зависимость задачи X{task}.")
        processor_free[processor - 1] = finish

    if max(processor_free) != critical_time:
        raise ValueError("Расписание не достигает времени критического пути.")


def summarize_utilization(schedule_rows, processor_count, critical_time):
    rows = []
    for processor in range(1, processor_count + 1):
        tasks = [row for row in schedule_rows if row["processor"] == processor]
        busy = sum(row["finish"] - row["start"] for row in tasks)
        rows.append({
            "processor": processor,
            "tasks": ", ".join(row["task"] for row in tasks),
            "busy": busy,
            "idle": critical_time - busy,
            "utilization_pct": round(100 * busy / critical_time, 2),
        })
    return rows


def save_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), delimiter=";")
        writer.writeheader()
        writer.writerows(rows)


def save_gantt(schedule_rows, critical_path, processor_count, critical_time):
    left, right, top, row_height = 230, 1520, 110, 76
    bottom = top + processor_count * row_height
    image = Image.new("RGB", (1600, bottom + 115), "white")
    draw = ImageDraw.Draw(image)
    font_name = "arial.ttf" if os.name == "nt" else "DejaVuSans.ttf"
    font = ImageFont.truetype(font_name, 29)
    title_font = ImageFont.truetype(font_name, 38)
    dark, light = "#24486c", "#547b9f"
    scale = (right - left) / critical_time

    draw.text((800, 42), "График загрузки процессоров", font=title_font,
              fill="black", anchor="mm")
    for time in [*range(0, critical_time, 25), critical_time]:
        x = round(left + time * scale)
        draw.line((x, top, x, bottom), fill="#dddddd", width=2)
        draw.text((x, bottom + 27), str(time), font=font, fill="black", anchor="mm")

    for processor in range(1, processor_count + 1):
        y = top + (processor - 1) * row_height + row_height // 2
        draw.text((left - 20, y), f"Процессор {processor}", font=font,
                  fill="black", anchor="rm")

    critical_tasks = {f"X{task}" for task in critical_path}
    for row in schedule_rows:
        y = top + (row["processor"] - 1) * row_height + row_height // 2
        x_start = round(left + row["start"] * scale)
        x_finish = round(left + row["finish"] * scale)
        color = dark if row["task"] in critical_tasks else light
        draw.rectangle((x_start, y - 24, x_finish - 1, y + 24),
                       fill=color, outline="white", width=2)
        draw.text(((x_start + x_finish) / 2, y), row["task"], font=font,
                  fill="white", anchor="mm")

    draw.line((left, bottom, right, bottom), fill="black", width=2)
    draw.text(((left + right) / 2, bottom + 74), "Время, усл. ед.", font=font,
              fill="black", anchor="mm")
    draw.rectangle((left, bottom + 64, left + 22, bottom + 86), fill=dark)
    draw.text((left + 34, bottom + 75), "Критический путь", font=font,
              fill="black", anchor="lm")
    image.save(OUTPUT_DIR / "gantt.png", dpi=(200, 200))


def main():
    early_rows, critical_path, critical_time = calculate_critical_path()
    total_time = sum(DURATIONS.values())
    processor_count = ceil(total_time / critical_time)
    schedule = build_schedule(processor_count)
    check_schedule(schedule, processor_count, critical_time)

    schedule_rows = [{"task": f"X{task}", **row} for task, row in schedule.items()]
    schedule_rows.sort(key=lambda row: (row["processor"], row["start"]))
    utilization = summarize_utilization(schedule_rows, processor_count, critical_time)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    save_csv(OUTPUT_DIR / "early_times.csv", early_rows)
    save_csv(OUTPUT_DIR / "schedule.csv", schedule_rows)
    save_csv(OUTPUT_DIR / "utilization.csv", utilization)
    save_gantt(schedule_rows, critical_path, processor_count, critical_time)

    path = " → ".join(f"X{task}" for task in critical_path)
    speedup = total_time / critical_time
    print(f"Критический путь: {path}")
    print(f"Tкр = {critical_time}, T0 = {total_time} усл. ед.")
    print(f"Минимальное число процессоров: {processor_count}")
    print(f"Средняя загрузка: {100 * speedup / processor_count:.2f} %")
    print(f"Ускорение: {speedup:.2f}")
    print(f"Результаты сохранены: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
