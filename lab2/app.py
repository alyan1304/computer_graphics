import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

from processing import DESCRIPTIONS, DEFAULT_PERCENT, LINE_MASKS, process

PANEL = 290                                    # максимальный размер одной картинки в окне
MAX_SIDE = 800                                 # большие изображения уменьшаются (чтобы работало быстро)
ALL_DIRECTIONS = "Все направления"
GLOBAL = "Глобальный порог: итеративный и Оцу (сравнение)"


class App:
    def __init__(self, root):
        root.title("Лабораторная 2 (вариант 9): пороговая обработка и сегментация")
        self.image = None                      # загруженное изображение (PIL)
        self.photos = []                       # ссылки на картинки (иначе tkinter их «забудет»)

        # ---------- левая панель управления
        controls = ttk.Frame(root, padding=10)
        controls.grid(row=0, column=0, sticky="n")

        ttk.Button(controls, text="Открыть изображение...", command=self.open_image).pack(fill="x")
        self.file_label = ttk.Label(controls, text="Файл не выбран", wraplength=270)
        self.file_label.pack(anchor="w", pady=(4, 0))

        ttk.Label(controls, text="Операция:").pack(anchor="w", pady=(14, 0))
        self.operation = tk.StringVar(value=GLOBAL)
        self.operation_box = ttk.Combobox(controls, textvariable=self.operation, state="readonly",
                                          values=list(DESCRIPTIONS), width=36)
        self.operation_box.pack(fill="x")
        self.operation_box.bind("<<ComboboxSelected>>", self.on_operation_change)

        ttk.Label(controls, text="Направление линий:").pack(anchor="w", pady=(14, 0))
        self.direction = tk.StringVar(value=ALL_DIRECTIONS)
        self.direction_box = ttk.Combobox(controls, textvariable=self.direction, state="readonly",
                                          values=[ALL_DIRECTIONS] + list(LINE_MASKS), width=36)
        self.direction_box.pack(fill="x")
        self.direction_box.bind("<<ComboboxSelected>>", lambda e: self.run())

        ttk.Label(controls, text="Порог (% от максимального отклика):").pack(anchor="w", pady=(14, 0))
        self.percent = tk.DoubleVar(value=50)
        self.scale = ttk.Scale(controls, from_=1, to=100, variable=self.percent, command=self.on_slide)
        self.scale.pack(fill="x")
        self.scale.bind("<ButtonRelease-1>", lambda e: self.run())   # пересчёт, когда отпустили ползунок
        self.percent_label = ttk.Label(controls, text="50 %")
        self.percent_label.pack(anchor="w")

        self.description = ttk.Label(controls, wraplength=270, justify="left")
        self.description.pack(anchor="w", pady=(14, 0))

        #  4 картинки (2 x 2)
        view = ttk.Frame(root, padding=10)
        view.grid(row=0, column=1)
        self.titles, self.pictures = [], []
        for i in range(4):
            cell = ttk.Frame(view)
            cell.grid(row=i // 2, column=i % 2, padx=5, pady=5, sticky="n")
            title = ttk.Label(cell, text="", wraplength=PANEL, justify="center")
            title.pack()
            picture = ttk.Label(cell)
            picture.pack()
            self.titles.append(title)
            self.pictures.append(picture)

        self.update_controls()

    # события

    def open_image(self):
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_images")
        path = filedialog.askopenfilename(
            initialdir=folder if os.path.isdir(folder) else None,
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.gif *.tif *.tiff"), ("Все файлы", "*.*")])
        if not path:
            return
        try:
            image = Image.open(path).convert("RGB")
        except Exception as error:
            messagebox.showerror("Ошибка", f"Не удалось открыть файл:\n{error}")
            return
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        self.image = image
        self.file_label.config(text=f"{os.path.basename(path)}  ({image.width}x{image.height})")
        self.run()

    def on_operation_change(self, event=None):
        self.percent.set(DEFAULT_PERCENT.get(self.operation.get(), self.percent.get()))
        self.update_controls()
        self.run()

    def on_slide(self, value):
        self.percent_label.config(text=f"{round(float(value))} %")

    # вспомогательное

    def update_controls(self):
        """Включает только те элементы, которые нужны для выбранной операции."""
        operation = self.operation.get()
        self.description.config(text=DESCRIPTIONS[operation])
        self.on_slide(self.percent.get())

        if operation == GLOBAL:
            self.scale.state(["disabled"])
        else:
            self.scale.state(["!disabled"])
        self.direction_box.config(state="readonly" if operation == "Обнаружение линий" else "disabled")

    def run(self):
        """Выполняет выбранную операцию и показывает 4 картинки."""
        if self.image is None:
            return
        panels = process(self.image, self.operation.get(), round(self.percent.get()), self.direction.get())
        self.photos = []
        for (title, picture), title_label, picture_label in zip(panels, self.titles, self.pictures):
            picture = picture.copy()
            picture.thumbnail((PANEL, PANEL))
            photo = ImageTk.PhotoImage(picture)
            self.photos.append(photo)
            title_label.config(text=title)
            picture_label.config(image=photo)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()
