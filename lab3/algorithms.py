import math

STEP = "Пошаговый алгоритм"
DDA = "Алгоритм ЦДА"
BRESENHAM = "Алгоритм Брезенхема (отрезок)"
CIRCLE = "Алгоритм Брезенхема (окружность)"

HEADERS = {
    STEP: ("№", "t", "k·t + b", "Округление", "Пиксель (x, y)"),
    DDA: ("№", "x", "y", "Пиксель (x, y)"),
    BRESENHAM: ("№", "E' до", "Решение", "E' после", "Пиксель (x, y)"),
    CIRCLE: ("№", "E до", "Решение", "E после", "Точка дуги (X, Y)"),
}


def round_half_up(value):
    return math.floor(value + 0.5 + 1e-9)


def normalize(x1, y1, x2, y2):
    steep = abs(y2 - y1) > abs(x2 - x1)
    if steep:
        x1, y1, x2, y2 = y1, x1, y2, x2
    if x1 > x2:
        x1, y1, x2, y2 = x2, y2, x1, y1
    return steep, x1, y1, x2, y2


def pixel(steep, x, y):
    return (y, x) if steep else (x, y)


def step_by_step(x1, y1, x2, y2, rows=None):
    steep, x1, y1, x2, y2 = normalize(x1, y1, x2, y2)
    k = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
    b = y1 - k * x1
    pixels = []
    for i, x in enumerate(range(x1, x2 + 1)):
        y = k * x + b
        rounded = round_half_up(y)
        p = pixel(steep, x, rounded)
        pixels.append(p)
        if rows is not None:
            rows.append((i, x, f"{y:.4f}", rounded, f"({p[0]}, {p[1]})"))
    return pixels


def dda(x1, y1, x2, y2, rows=None):
    dx, dy = x2 - x1, y2 - y1
    length = max(abs(dx), abs(dy))
    step_x = dx / length if length else 0
    step_y = dy / length if length else 0
    x, y = x1, y1
    pixels = []
    for i in range(length + 1):
        p = (round_half_up(x), round_half_up(y))
        pixels.append(p)
        if rows is not None:
            rows.append((i, f"{x:.3f}", f"{y:.3f}", f"({p[0]}, {p[1]})"))
        x += step_x
        y += step_y
    return pixels


def bresenham_line(x1, y1, x2, y2, rows=None):
    steep, x1, y1, x2, y2 = normalize(x1, y1, x2, y2)
    dx, dy = x2 - x1, abs(y2 - y1)
    y_step = 1 if y2 > y1 else -1
    e = 2 * dy - dx
    x, y = x1, y1
    p = pixel(steep, x, y)
    pixels = [p]
    if rows is not None:
        rows.append((0, "", "начальная точка", e, f"({p[0]}, {p[1]})"))
    for i in range(1, dx + 1):
        before = e
        if e >= 0:
            y += y_step
            e += 2 * (dy - dx)
            decision = "E' ≥ 0: y меняется"
        else:
            e += 2 * dy
            decision = "E' < 0: y прежний"
        x += 1
        p = pixel(steep, x, y)
        pixels.append(p)
        if rows is not None:
            rows.append((i, before, decision, e, f"({p[0]}, {p[1]})"))
    return pixels


def circle(xc, yc, r, rows=None):
    x, y = 0, r
    e = 3 - 2 * r
    arc = [(x, y)]
    if rows is not None:
        rows.append((0, "", "начальная точка", e, f"({x}, {y})"))
    i = 0
    while x < y:
        before = e
        if e >= 0:
            e += 4 * (x - y) + 10
            y -= 1
            decision = "E ≥ 0: x+1, y−1"
        else:
            e += 4 * x + 6
            decision = "E < 0: x+1"
        x += 1
        i += 1
        arc.append((x, y))
        if rows is not None:
            rows.append((i, before, decision, e, f"({x}, {y})"))
    pixels = set()
    for x, y in arc:
        for dx, dy in ((x, y), (x, -y), (-x, y), (-x, -y), (y, x), (y, -x), (-y, x), (-y, -x)):
            pixels.add((xc + dx, yc + dy))
    return pixels


def describe_line(name, x1, y1, x2, y2):
    if name == DDA:
        dx, dy = x2 - x1, y2 - y1
        length = max(abs(dx), abs(dy))
        step_x = dx / length if length else 0
        step_y = dy / length if length else 0
        return (f"Dx = {dx}, Dy = {dy}, L = max(|Dx|, |Dy|) = {length}. "
                f"Шаг по x: Dx/L = {step_x:.4f}, шаг по y: Dy/L = {step_y:.4f}. "
                f"Начиная с (x1, y1), L раз прибавляем шаги к x и y и округляем координаты до целых.")
    steep, a1, b1, a2, b2 = normalize(x1, y1, x2, y2)
    dx, dy = a2 - a1, b2 - b1
    swap = ("Отрезок крутой (|Dy| > |Dx|): оси x и y поменяны местами, ниже x, y, Dx, Dy "
            "относятся к осям после обмена. ") if steep else ""
    if name == STEP:
        k = dy / dx if dx else 0
        b = b1 - k * a1
        return (swap + f"Dx = {dx}, Dy = {dy}, k = Dy/Dx = {k:.4f}, b = y1 − k·x1 = {b:.4f}. "
                f"t (это x) идёт от {a1} до {a2} с шагом 1, y = k·t + b, затем округление до целого.")
    up = b2 > b1
    return (swap + f"Dx = {dx}, Dy = {abs(dy)}, E'₀ = 2·Dy − Dx = {2 * abs(dy) - dx}. "
            f"Если E' ≥ 0: y {'+' if up else '−'} 1 и E' += 2(Dy − Dx); иначе y не меняется и E' += 2Dy. "
            f"Во всех случаях x + 1.")


def describe_circle(xc, yc, r):
    return (f"Центр ({xc}, {yc}), R = {r}. Строим дугу второго октанта относительно центра: старт (0, R) = (0, {r}), "
            f"E₀ = 3 − 2R = {3 - 2 * r}. Пока X < Y: если E ≥ 0, то E += 4(X − Y) + 10, X + 1, Y − 1; "
            f"иначе E += 4X + 6, X + 1. Каждая точка дуги (X, Y) даёт 8 симметричных точек; "
            f"в таблице показаны точки дуги.")
