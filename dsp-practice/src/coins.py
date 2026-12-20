"""Сравнение трёх способов выделить границы монет."""
import argparse
import csv
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image
from skimage import data

ROOT = Path(__file__).resolve().parents[1]


def masks(image, threshold, low, high):
    # У Scharr коэффициенты примерно в четыре раза крупнее, чем у Sobel.
    for name, operator, scale in (("Sobel", cv.Sobel, 1), ("Scharr", cv.Scharr, 0.25)):
        dx = operator(image, cv.CV_32F, 1, 0, scale=scale)
        dy = operator(image, cv.CV_32F, 0, 1, scale=scale)
        yield name, cv.compare(cv.magnitude(dx, dy), threshold, cv.CMP_GT)
    yield "Canny", cv.Canny(image, low, high)


def run(min_area=500, kernel=3, sigma=1.0, threshold=70, low=50, high=100,
        out=ROOT / "out" / "coins"):
    if min_area <= 0 or kernel < 1 or kernel % 2 == 0 or sigma <= 0:
        raise ValueError("Нужны положительные площадь, сигма и нечётный размер ядра")
    if threshold <= 0 or not 0 <= low < high:
        raise ValueError("Проверь пороги границ")
    out.mkdir(parents=True, exist_ok=True)
    source = ROOT / "data" / "coins.png"
    if not source.exists():
        source.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(data.coins()).save(source)
    with Image.open(source) as image:
        gray = np.array(image.convert("L"))
    blurred = cv.GaussianBlur(gray, (0, 0), sigma)
    element = cv.getStructuringElement(cv.MORPH_ELLIPSE, (kernel, kernel))
    counts = {}
    with (out / "areas.csv").open("w", newline="", encoding="utf-8") as file:
        table = csv.writer(file)
        table.writerow(["method", "id", "area_px2", "x", "y"])
        for name, raw in masks(blurred, threshold, low, high):
            # Закрываем разрывы границ, затем отбрасываем маленькие контуры.
            closed = cv.morphologyEx(raw, cv.MORPH_CLOSE, element)
            contours, _ = cv.findContours(closed, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
            objects = [c for c in contours if cv.contourArea(c) >= min_area]
            counts[name] = len(objects)
            picture = cv.cvtColor(gray, cv.COLOR_GRAY2RGB)
            cv.drawContours(picture, objects, -1, (44, 240, 178), 2)
            for number, contour in enumerate(objects, 1):
                (x, y), _ = cv.minEnclosingCircle(contour)
                x, y = round(x), round(y)
                table.writerow([name, number, cv.contourArea(contour), x, y])
                cv.circle(picture, (x, y), 10, (11, 34, 52), -1)
                cv.putText(picture, str(number), (x - (7 if number >= 10 else 4), y + 4),
                           cv.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1, cv.LINE_AA)
            for suffix, result in [("raw", raw), ("closed", closed), ("marked", picture)]:
                Image.fromarray(result).save(out / f"{name}_{suffix}.png")
            print(f"{name} — найдено объектов: {len(objects)}")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-area", type=float, default=500)
    parser.add_argument("--kernel", type=int, default=3)
    parser.add_argument("--sigma", type=float, default=1.0)
    parser.add_argument("--threshold", type=float, default=70)
    parser.add_argument("--low", type=int, default=50)
    parser.add_argument("--high", type=int, default=100)
    parser.add_argument("--out", type=Path, default=ROOT / "out" / "coins")
    run(**vars(parser.parse_args()))
