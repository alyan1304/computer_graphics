import math
import time
import tkinter as tk
from tkinter import ttk, messagebox

import algorithms as alg

CANVAS_W, CANVAS_H = 700, 420
LEFT, RIGHT, TOP, BOTTOM = 46, 16, 16, 30
MAX_COORD = 50
MIN_CELL, MAX_CELL = 2, 60

GRID_COLOR = "#d0d0d0"
PIXEL_COLOR = "#8c8c8c"
AXIS_COLOR = "#1f3a93"
SHAPE_COLOR = "#d62728"

LINES = {alg.STEP: alg.step_by_step, alg.DDA: alg.dda, alg.BRESENHAM: alg.bresenham_line}

HELP_TEXT = (
    "Как читать сетку.\n"
    "Пиксель (x, y) - это клетка, центр которой лежит в точке с целыми координатами (x, y). "
    "Линии сетки проходят по границам клеток, то есть через полуцелые значения (x ± 0,5), "
    "а подписи осей стоят под центрами клеток. Ось y направлена вверх.\n"
    "Красным показан идеальный математический отрезок (окружность): "
    "он проходит через центры конечных клеток."
)

TIMING = [
    (alg.STEP, alg.step_by_step, (0, 0, 100, 40), (0, 0, 2000, 1000)),
    (alg.DDA, alg.dda, (0, 0, 100, 40), (0, 0, 2000, 1000)),
    (alg.BRESENHAM, alg.bresenham_line, (0, 0, 100, 40), (0, 0, 2000, 1000)),
    (alg.CIRCLE, alg.circle, (0, 0, 50), (0, 0, 1000)),
]
TIMING_HEADERS = ("Алгоритм", "Малая фигура: пикселей", "время, мкс", "Большая фигура: пикселей", "время, мкс")
TIMING_INFO = (
    "Среднее время одного построения фигуры в памяти, без вывода на экран. "
    "Малая фигура: отрезок (0, 0)-(100, 40) и окружность R = 50, среднее по 1000 запускам. "
    "Большая фигура: отрезок (0, 0)-(2000, 1000) и окружность R = 1000, среднее по 20 запускам."
)


def make_inputs(parent, labels, defaults):
    variables = []
    for i, (label, default) in enumerate(zip(labels, defaults)):
        ttk.Label(parent, text=label).grid(row=i // 2, column=(i % 2) * 2, sticky="e", padx=(0, 4), pady=2)
        variable = tk.StringVar(value=default)
        ttk.Entry(parent, textvariable=variable, width=6).grid(
            row=i // 2, column=(i % 2) * 2 + 1, padx=(0, 12), pady=2)
        variables.append(variable)
    return variables


def read_ints(variables):
    values = []
    for variable in variables:
        try:
            values.append(int(variable.get()))
        except ValueError:
            raise ValueError("Все поля должны содержать целые числа")
    return values


def label_step(cell):
    if cell >= 18:
        return 1
    if cell >= 11:
        return 2
    if cell >= 5:
        return 5
    return 10


class App:
    def __init__(self, root):
        root.title("Лабораторная работа 3: базовые растровые алгоритмы")
        self.pixels = []
        self.shape = None
        self.view = (0, 1, 0, 1)
        self.cell = 20

        left = ttk.Frame(root, padding=10)
        left.grid(row=0, column=0, sticky="n")
        right = ttk.Frame(root, padding=10)
        right.grid(row=0, column=1)

        ttk.Label(left, text="Алгоритм:").pack(anchor="w")
        self.algorithm = tk.StringVar(value=alg.STEP)
        box = ttk.Combobox(left, textvariable=self.algorithm, state="readonly", width=34,
                           values=[alg.STEP, alg.DDA, alg.BRESENHAM, alg.CIRCLE])
        box.pack(fill="x")
        box.bind("<<ComboboxSelected>>", self.on_algorithm_change)

        inputs = ttk.Frame(left)
        inputs.pack(anchor="w", pady=(12, 0))
        self.line_frame = ttk.LabelFrame(inputs, text="Отрезок (целые числа)", padding=6)
        self.line_vars = make_inputs(self.line_frame, ("x1", "y1", "x2", "y2"), ("1", "1", "10", "5"))
        self.circle_frame = ttk.LabelFrame(inputs, text="Окружность (целые числа)", padding=6)
        self.circle_vars = make_inputs(self.circle_frame, ("xc", "yc", "R"), ("6", "5", "5"))
        self.line_frame.grid(row=0, column=0)
        self.circle_frame.grid(row=0, column=0)
        self.circle_frame.grid_remove()
        ttk.Label(left, text=f"Допустимые значения: от -{MAX_COORD} до {MAX_COORD}").pack(anchor="w", pady=(2, 0))

        ttk.Button(left, text="Построить", command=self.build).pack(fill="x", pady=(12, 0))
        ttk.Button(left, text="Замер времени алгоритмов", command=self.measure).pack(fill="x", pady=(4, 0))

        self.scale_label = ttk.Label(left, text="")
        self.scale = ttk.Scale(left, from_=MIN_CELL, to=MAX_CELL, orient="horizontal")
        self.scale.set(self.cell)
        self.scale.configure(command=self.on_scale)
        self.scale_label.pack(anchor="w", pady=(12, 0))
        self.scale.pack(fill="x")

        self.status = ttk.Label(left, text="Клетка под курсором: -")
        self.status.pack(anchor="w", pady=(10, 0))
        ttk.Label(left, text=HELP_TEXT, wraplength=290, justify="left").pack(anchor="w", pady=(10, 0))

        self.canvas = tk.Canvas(right, width=CANVAS_W, height=CANVAS_H, bg="white", highlightthickness=1,
                                highlightbackground="#999999")
        self.canvas.pack()
        self.canvas.bind("<Motion>", self.on_motion)

        self.info = ttk.Label(right, text="", wraplength=CANVAS_W, justify="left")
        self.info.pack(anchor="w", pady=6)

        table_frame = ttk.Frame(right)
        table_frame.pack(fill="x")
        self.tree = ttk.Treeview(table_frame, show="headings", height=6)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="x", expand=True)
        scrollbar.pack(side="right", fill="y")

        root.bind("<Return>", lambda event: self.build())
        self.build()

    def cell_size(self):
        return int(round(float(self.scale.get())))

    def on_scale(self, value=None):
        self.scale_label.config(text=f"Масштаб: {self.cell_size()} px на клетку")
        if self.shape is not None:
            self.draw()

    def on_algorithm_change(self, event=None):
        if self.algorithm.get() == alg.CIRCLE:
            self.line_frame.grid_remove()
            self.circle_frame.grid()
        else:
            self.circle_frame.grid_remove()
            self.line_frame.grid()
        self.build()

    def build(self):
        name = self.algorithm.get()
        rows = []
        try:
            if name == alg.CIRCLE:
                xc, yc, r = read_ints(self.circle_vars)
                if r < 0 or abs(xc) + r > MAX_COORD or abs(yc) + r > MAX_COORD:
                    raise ValueError(f"Радиус должен быть неотрицательным, а окружность должна "
                                     f"помещаться в область от -{MAX_COORD} до {MAX_COORD}")
                pixels = alg.circle(xc, yc, r, rows)
                info = alg.describe_circle(xc, yc, r)
                shape = ("circle", xc, yc, r)
                xs, ys = (xc - r, xc + r), (yc - r, yc + r)
            else:
                x1, y1, x2, y2 = read_ints(self.line_vars)
                if any(abs(v) > MAX_COORD for v in (x1, y1, x2, y2)):
                    raise ValueError(f"Координаты должны быть от -{MAX_COORD} до {MAX_COORD}")
                pixels = LINES[name](x1, y1, x2, y2, rows)
                info = alg.describe_line(name, x1, y1, x2, y2)
                shape = ("line", x1, y1, x2, y2)
                xs, ys = (min(x1, x2), max(x1, x2)), (min(y1, y2), max(y1, y2))
        except ValueError as error:
            messagebox.showerror("Ошибка ввода", str(error))
            return

        self.pixels = pixels
        self.shape = shape
        x_lo, x_hi = min(xs[0], 0) - 1, max(xs[1], 0) + 1
        y_lo, y_hi = min(ys[0], 0) - 1, max(ys[1], 0) + 1
        self.view = (x_lo, x_hi, y_lo, y_hi)
        fit = min((CANVAS_W - LEFT - RIGHT) // (x_hi - x_lo + 1), (CANVAS_H - TOP - BOTTOM) // (y_hi - y_lo + 1))
        self.scale.set(max(MIN_CELL, min(MAX_CELL, fit)))
        self.on_scale()
        self.show_table(alg.HEADERS[name], rows, f"{info}\nВсего пикселей: {len(pixels)}")

    def cx(self, x):
        return LEFT + (x - self.view[0] + 0.5) * self.cell

    def cy(self, y):
        return CANVAS_H - BOTTOM - (y - self.view[2] + 0.5) * self.cell

    def draw(self):
        c = self.canvas
        c.delete("all")
        self.cell = cell = self.cell_size()
        x_lo, x_hi, y_lo, y_hi = self.view
        cols, rows = x_hi - x_lo + 1, y_hi - y_lo + 1
        left, bottom = LEFT, CANVAS_H - BOTTOM
        right, top = left + cols * cell, bottom - rows * cell

        if cell >= 6:
            for i in range(cols + 1):
                c.create_line(left + i * cell, top, left + i * cell, bottom, fill=GRID_COLOR)
            for j in range(rows + 1):
                c.create_line(left, bottom - j * cell, right, bottom - j * cell, fill=GRID_COLOR)
        else:
            c.create_rectangle(left, top, right, bottom, outline=GRID_COLOR)

        for x, y in self.pixels:
            c.create_rectangle(self.cx(x) - cell / 2, self.cy(y) - cell / 2,
                               self.cx(x) + cell / 2, self.cy(y) + cell / 2,
                               fill=PIXEL_COLOR, outline=GRID_COLOR if cell >= 6 else "")

        if self.shape[0] == "line":
            _, x1, y1, x2, y2 = self.shape
            c.create_line(self.cx(x1), self.cy(y1), self.cx(x2), self.cy(y2), fill=SHAPE_COLOR, width=2)
            for x, y in ((x1, y1), (x2, y2)):
                c.create_oval(self.cx(x) - 3, self.cy(y) - 3, self.cx(x) + 3, self.cy(y) + 3,
                              fill=SHAPE_COLOR, outline=SHAPE_COLOR)
        else:
            _, xc, yc, r = self.shape
            c.create_oval(self.cx(xc) - r * cell, self.cy(yc) - r * cell,
                          self.cx(xc) + r * cell, self.cy(yc) + r * cell, outline=SHAPE_COLOR, width=2)
            c.create_oval(self.cx(xc) - 3, self.cy(yc) - 3, self.cx(xc) + 3, self.cy(yc) + 3,
                          fill=SHAPE_COLOR, outline=SHAPE_COLOR)

        axis_x, axis_y = self.cx(0), self.cy(0)
        c.create_line(left, axis_y, right + 12, axis_y, fill=AXIS_COLOR, width=2, arrow=tk.LAST)
        c.create_line(axis_x, bottom, axis_x, top - 12, fill=AXIS_COLOR, width=2, arrow=tk.LAST)
        c.create_text(min(right + 12, CANVAS_W - 8), axis_y - 11, text="x", fill=AXIS_COLOR, font=("Arial", 11, "bold"))
        c.create_text(axis_x + 11, max(top - 12, 8), text="y", fill=AXIS_COLOR, font=("Arial", 11, "bold"))

        step = label_step(cell)
        for x in range(x_lo, x_hi + 1):
            if x % step == 0:
                c.create_text(self.cx(x), bottom + 5, text=str(x), anchor="n", font=("Arial", 8))
        for y in range(y_lo, y_hi + 1):
            if y % step == 0:
                c.create_text(left - 6, self.cy(y), text=str(y), anchor="e", font=("Arial", 8))

    def on_motion(self, event):
        if self.shape is None:
            return
        cell = self.cell_size()
        x = math.floor((event.x - LEFT) / cell) + self.view[0]
        y = math.floor((CANVAS_H - BOTTOM - event.y) / cell) + self.view[2]
        self.status.config(text=f"Клетка под курсором: ({x}, {y})")

    def show_table(self, headers, rows, info):
        self.info.config(text=info)
        self.tree.delete(*self.tree.get_children())
        ids = [f"c{i}" for i in range(len(headers))]
        self.tree["columns"] = ids
        for column, header in zip(ids, headers):
            self.tree.heading(column, text=header)
            self.tree.column(column, width=(CANVAS_W - 20) // len(headers), anchor="center")
        for row in rows:
            self.tree.insert("", "end", values=row)

    def measure(self):
        rows = []
        for name, func, small, big in TIMING:
            row = [name]
            for args, repeat in ((small, 1000), (big, 20)):
                start = time.perf_counter()
                for _ in range(repeat):
                    pixels = func(*args)
                elapsed = (time.perf_counter() - start) / repeat * 1e6
                row += [len(pixels), f"{elapsed:.1f}"]
            rows.append(tuple(row))
        self.show_table(TIMING_HEADERS, rows, TIMING_INFO)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
