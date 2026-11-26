"""
Лабораторная работа 2, вариант 9.
Алгоритмы (без графического интерфейса):
  1) глобальная пороговая обработка: итеративный метод и метод Оцу;
  2) сегментация: обнаружение точек, линий и перепадов яркости (краёв).
"""
import numpy as np
from PIL import Image, ImageDraw


# ---------------------------------------------------------------- основа

def to_gray(img):
    """PIL-изображение -> матрица яркости 0..255 (формула Y = 0.299R + 0.587G + 0.114B)."""
    return np.asarray(img.convert("L"), dtype=float)


def to_image(arr):
    """Матрица -> PIL-изображение (значения обрезаются до 0..255)."""
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def normalize(arr):
    """Растягивает значения матрицы на диапазон 0..255 (чтобы отклик было видно)."""
    m = arr.max()
    return arr * 255 / m if m > 0 else arr


def histogram(gray):
    """Гистограмма: сколько пикселей имеет каждую яркость 0..255."""
    return np.bincount(gray.astype(np.uint8).ravel(), minlength=256)


def filter3x3(gray, kernel):
    """Применение маски 3x3: сумма (маска * окрестность пикселя). Края достраиваются повтором."""
    h, w = gray.shape
    padded = np.pad(gray, 1, mode="edge")
    result = np.zeros_like(gray)
    for i in range(3):
        for j in range(3):
            result += kernel[i][j] * padded[i:i + h, j:j + w]
    return result


# ------------------------------------------------ глобальная пороговая обработка

def threshold_iterative(gray, eps=0.5):
    """
    Итеративный метод:
    1) T = средняя яркость; 2) делим пиксели на <=T и >T;
    3) новый T = (среднее нижней группы + среднее верхней группы) / 2;
    4) повторяем, пока T меняется больше, чем на eps.
    """
    t = gray.mean()
    while True:
        low, high = gray[gray <= t], gray[gray > t]
        if low.size == 0 or high.size == 0:      # изображение одноцветное
            return t
        new_t = (low.mean() + high.mean()) / 2
        if abs(new_t - t) < eps:
            return new_t
        t = new_t


def threshold_otsu(gray):
    """
    Метод Оцу: выбираем порог, при котором межклассовая дисперсия максимальна.
    Для порога t: w0 - доля тёмных пикселей, m - сумма p*уровень для них, mt - средняя яркость всего изображения.
    Межклассовая дисперсия = (mt*w0 - m)^2 / (w0 * (1 - w0)).
    """
    p = histogram(gray) / gray.size
    w0 = np.cumsum(p)
    m = np.cumsum(p * np.arange(256))
    denom = w0 * (1 - w0)
    denom[denom == 0] = np.inf                   # пустой класс -> дисперсия 0
    sigma_b = (m[-1] * w0 - m) ** 2 / denom
    return int(np.argmax(sigma_b))


def apply_threshold(gray, t):
    """Бинаризация: яркость > T -> белый (255), иначе чёрный (0)."""
    return np.where(gray > t, 255, 0)


def histogram_image(gray, marks):
    """Рисует гистограмму и вертикальные линии порогов. marks = [(порог, цвет), ...]."""
    hist = histogram(gray)
    w, h = 512, 256
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    top = max(hist.max(), 1)
    for level in range(256):
        bar = int((h - 30) * hist[level] / top)
        d.rectangle([level * 2, h - bar, level * 2 + 1, h], fill=(130, 130, 130))
    for t, color in marks:
        x = int(t) * 2
        d.line([x, 0, x, h], fill=color, width=2)
    return img


# ------------------------------------------------------------------ сегментация

POINT_MASK = [[-1, -1, -1],
              [-1,  8, -1],
              [-1, -1, -1]]

LINE_MASKS = {
    "Горизонтальные": [[-1, -1, -1], [ 2,  2,  2], [-1, -1, -1]],
    "Вертикальные":   [[-1,  2, -1], [-1,  2, -1], [-1,  2, -1]],
    "Диагональ +45°": [[-1, -1,  2], [-1,  2, -1], [ 2, -1, -1]],
    "Диагональ -45°": [[ 2, -1, -1], [-1,  2, -1], [-1, -1,  2]],
}

SOBEL_X = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]
SOBEL_Y = [[-1, -2, -1], [0, 0, 0], [1, 2, 1]]
LAPLACE = [[0, -1, 0], [-1, 4, -1], [0, -1, 0]]


def detect_points(gray):
    """Отклик маски точки: большой по модулю там, где пиксель сильно отличается от соседей."""
    return np.abs(filter3x3(gray, POINT_MASK))


def detect_lines(gray, direction):
    """Отклик масок линий. direction - ключ из LINE_MASKS или 'Все направления'."""
    if direction in LINE_MASKS:
        return np.abs(filter3x3(gray, LINE_MASKS[direction]))
    responses = [np.abs(filter3x3(gray, k)) for k in LINE_MASKS.values()]
    return np.max(responses, axis=0)


def detect_edges_sobel(gray):
    """Градиент Собеля: sqrt(Gx^2 + Gy^2) - модуль перепада яркости."""
    gx = filter3x3(gray, SOBEL_X)
    gy = filter3x3(gray, SOBEL_Y)
    return np.sqrt(gx ** 2 + gy ** 2)


def detect_edges_laplace(gray):
    """Лапласиан: вторая производная, модуль отклика."""
    return np.abs(filter3x3(gray, LAPLACE))


def overlay(gray, mask):
    """Исходное изображение (серое), на котором найденные пиксели закрашены красным."""
    rgb = np.stack([gray, gray, gray], axis=-1)
    rgb[mask] = (255, 0, 0)
    return to_image(rgb)


# ------------------------------------------------- единая точка входа для GUI

DESCRIPTIONS = {
    "Глобальный порог: итеративный и Оцу (сравнение)":
        "Один порог T на всё изображение: пиксель белый, если яркость > T.\n\n"
        "Итеративный: T = середина между средними яркостями двух групп, повторяется до сходимости.\n\n"
        "Оцу: T, при котором межклассовая дисперсия максимальна.\n\n"
        "Красная и синяя линии на гистограмме - найденные пороги.",
    "Обнаружение точек":
        "Маска: 8 в центре, -1 вокруг. На однородной области отклик 0, на одиночной яркой "
        "или тёмной точке - большой.\n\n"
        "Точкой считается пиксель, у которого |отклик| >= T, где T - заданный процент от максимального отклика.",
    "Обнаружение линий":
        "Четыре маски (горизонталь, вертикаль, две диагонали): 2 вдоль направления, -1 по бокам.\n\n"
        "Отклик максимален на линии толщиной 1 пиксель нужного направления. "
        "Края областей тоже дают отклик, но примерно вдвое слабее - их отсекает порог.",
    "Перепады яркости: Собель":
        "Gx и Gy - производные по горизонтали и вертикали, модуль градиента = sqrt(Gx^2 + Gy^2).\n\n"
        "Перепадом считается пиксель, у которого градиент >= T (процент от максимального). Устойчив к шуму.",
    "Перепады яркости: Лапласиан":
        "Вторая производная: на перепаде даёт всплеск с двух сторон, поэтому края получаются двойными.\n\n"
        "Сильно чувствителен к шуму - для сравнения с Собелем используйте зашумлённое изображение.",
}

# значение ползунка (процент от максимального отклика) по умолчанию
DEFAULT_PERCENT = {
    "Обнаружение точек": 50,
    "Обнаружение линий": 70,
    "Перепады яркости: Собель": 25,
    "Перепады яркости: Лапласиан": 25,
}


def process(img, operation, percent=50, direction="Все направления"):
    """
    Возвращает список из 4 панелей [(заголовок, PIL-изображение), ...] для показа в окне.
    percent - порог сегментации в % от максимального отклика, direction - направление линий.
    """
    gray = to_gray(img)
    original = to_image(gray)

    if operation.startswith("Глобальный порог"):
        t_iter = threshold_iterative(gray)
        t_otsu = threshold_otsu(gray)
        hist = histogram_image(gray, [(t_iter, (220, 0, 0)), (t_otsu, (0, 0, 220))])
        return [("Исходное (градации серого)", original),
                ("Гистограмма: красная линия - итеративный, синяя - Оцу", hist),
                (f"Итеративный, T = {t_iter:.1f}", to_image(apply_threshold(gray, t_iter))),
                (f"Оцу, T = {t_otsu}", to_image(apply_threshold(gray, t_otsu)))]

    if operation == "Обнаружение точек":
        response = detect_points(gray)
    elif operation == "Обнаружение линий":
        response = detect_lines(gray, direction)
    elif operation == "Перепады яркости: Собель":
        response = detect_edges_sobel(gray)
    else:
        response = detect_edges_laplace(gray)

    t = response.max() * percent / 100
    mask = (response >= t) & (response > 0)
    return [("Исходное (градации серого)", original),
            ("Отклик маски (нормирован)", to_image(normalize(response))),
            (f"Результат: отклик >= {percent}% от максимума", to_image(np.where(mask, 255, 0))),
            ("Найденное на исходном (красным)", overlay(gray, mask))]
