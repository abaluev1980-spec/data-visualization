"""Окно Qt: выбор графика, навигация мышью, описание и сохранение результата."""

from pathlib import Path
import sys

# PySide6 импортируется раньше backend Matplotlib, чтобы однозначно выбрать Qt-binding.
from PySide6.QtCore import QLibraryInfo, QLocale, QSize, Qt, QTranslator, Signal
from PySide6.QtGui import QAction, QColor, QFont, QFontDatabase, QIcon, QKeySequence, QPalette
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QLabel, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QScrollArea, QSplitter,
    QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.text import Text

from .catalog import LAB_DIR, PLOTS, SOURCES, build_plot, get_plot, load_data
from .export import export_path, save_plot


STYLE = """
QMainWindow, QWidget#page { background: #f1f5f9; color: #203247; }
QFrame#sidebar, QFrame#chartCard { background: white; border: 1px solid #dce5ed; border-radius: 9px; }
QLabel { color: #203247; background: transparent; }
QLabel#heading { font-size: 23px; font-weight: 700; }
QLabel#muted { color: #607387; }
QLabel#selectionTitle { font-size: 17px; font-weight: 600; }
QLabel#eyebrow { color: #147d92; font-size: 11px; font-weight: 700; }
QListWidget { background: white; color: #203247; border: none; outline: none; }
QListWidget::item { padding: 9px 10px; margin: 2px 0; border-radius: 6px; }
QListWidget::item:selected { background: #e2f1f4; color: #075d70; }
QListWidget::item:hover:!selected { background: #f1f5f9; }
QToolBar { border: none; background: #f8fafc; spacing: 4px; padding: 5px; }
QToolButton { color: #203247; border: 1px solid transparent; border-radius: 5px; padding: 5px 7px; }
QToolButton:hover { background: #e8eff5; }
QToolButton:checked { background: #d7ecf0; border-color: #9ccbd4; }
QToolButton:disabled { color: #9aa8b5; }
QScrollArea { background: white; border: none; }
QStatusBar { background: #e8eef4; color: #475f75; }
QSplitter::handle { background: transparent; width: 10px; }
"""


class PlotToolbar(NavigationToolbar2QT):
    """Стандартная навигация Matplotlib с русскими кнопками и общим экспортом."""

    save_requested = Signal()
    toolitems = (
        ("Сброс", "Вернуть исходные границы осей", "home", "home"),
        ("Назад", "Предыдущий вид графика", "back", "back"),
        ("Вперед", "Следующий вид графика", "forward", "forward"),
        (None, None, None, None),
        ("Сдвиг", "Перемещать график, удерживая левую кнопку мыши", "move", "pan"),
        ("Масштаб", "Обвести мышью прямоугольник для приближения", "zoom_to_rect", "zoom"),
        (None, None, None, None),
        ("Сохранить", "Сохранить выбранный вид в PNG или SVG (Ctrl+S)", "filesave", "save_figure"),
    )

    def __init__(self, canvas, parent):
        """Создает панель; координаты мыши не занимают место у кнопок."""
        super().__init__(canvas, parent, coordinates=False)
        self.setMovable(False)
        self.setIconSize(QSize(18, 18))
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

    def _icon(self, name):
        """Загружает штатную SVG-иконку Matplotlib; ее DPI обрабатывает сам Qt 6."""
        # Прямой QIcon не обращается к устаревшему флагу AA_UseHighDpiPixmaps.
        path = (Path(mpl.get_data_path()) / "images" / name).with_suffix(".svg")
        return QIcon(str(path))

    def save_figure(self, *args):
        """Передает сохранение окну, которое знает выбранный график и его данные."""
        self.save_requested.emit()

    def reset_for_plot(self):
        """Сбрасывает режим мыши и историю, чтобы они не переходили к другому графику."""
        if self.mode.name == "PAN":
            self.pan()
        elif self.mode.name == "ZOOM":
            self.zoom()
        self.update()


class ChartArea(QScrollArea):
    """Область FigureCanvas с сохранением пропорций и прокруткой больших графиков."""

    def __init__(self, canvas: FigureCanvasQTAgg, parent=None):
        """Настраивает полотно, которое подстраивается по ширине доступной области."""
        super().__init__(parent)
        self.canvas = canvas
        self.plot_inches = (13.5, 8.5)
        self.base_fonts = {}
        self.font_scale = 1.0
        self.setWidget(canvas)
        self.setWidgetResizable(False)
        self.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.setMinimumSize(420, 300)
        canvas.setAccessibleName("Область выбранного графика")

    def prepare_plot(self, figsize):
        """Запоминает размеры шрифтов и подгоняет новый график под окно."""
        self.plot_inches = figsize
        self.canvas.draw()
        self.base_fonts = {text: text.get_fontsize() for text in self.canvas.figure.findobj(Text)}
        self.font_scale = 1.0
        self.fit_width()
        self.verticalScrollBar().setValue(0)
        self.horizontalScrollBar().setValue(0)

    def resizeEvent(self, event):
        """Меняет размер рисунка при изменении окна."""
        super().resizeEvent(event)
        if hasattr(self, "canvas"):
            self.fit_width()

    def fit_width(self):
        """Меняет размер подписей и сохраняет пропорции рисунка."""
        width = max(800, self.viewport().width() - 2)
        height = round(width * self.plot_inches[1] / self.plot_inches[0])
        self.canvas.resize(width, height)
        scale = width / (self.plot_inches[0] * 100)
        for text in self.canvas.figure.findobj(Text):
            # Новые подписи делений после приближения наследуют уже уменьшенный шрифт.
            if text not in self.base_fonts:
                self.base_fonts[text] = text.get_fontsize() / self.font_scale
            text.set_fontsize(self.base_fonts[text] * scale)
        self.font_scale = scale
        self.canvas.draw_idle()


class MainWindow(QMainWindow):
    """Окно со списком графиков, описанием и кнопками управления."""

    def __init__(self, initial_plot: int = 1):
        """Загружает данные, собирает окно и открывает выбранный график."""
        super().__init__()
        get_plot(initial_plot)
        self.data = load_data()
        self.current_spec = None
        self.last_directory = LAB_DIR / "outputs"
        self.setWindowTitle("Лабораторная №3 - Просмотр графиков")
        self.setMinimumSize(1000, 680)
        self.resize(1440, 940)
        self.setStyleSheet(STYLE)
        self._create_widgets()
        self._connect_actions()
        self.plot_list.setCurrentRow(initial_plot - 1)

    def _create_widgets(self):
        """Размещает список слева, сведения и интерактивный график справа."""
        page = QWidget()
        page.setObjectName("page")
        self.setCentralWidget(page)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(22, 18, 22, 14)
        outer.setSpacing(14)
        heading = QLabel("Просмотр пятнадцати графиков")
        heading.setObjectName("heading")
        outer.addWidget(heading)
        subtitle = QLabel("Лабораторная №3. Интерфейс на PySide6")
        subtitle.setObjectName("muted")
        outer.addWidget(subtitle)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        outer.addWidget(splitter, 1)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setMinimumWidth(245)
        sidebar.setMaximumWidth(460)
        left = QVBoxLayout(sidebar)
        left.setContentsMargins(14, 16, 14, 14)
        label = QLabel("Список графиков")
        label.setObjectName("eyebrow")
        left.addWidget(label)
        self.plot_list = QListWidget()
        self.plot_list.setAccessibleName("Список пятнадцати визуализаций")
        self.plot_list.setWordWrap(True)
        self.plot_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for spec in PLOTS:
            item = QListWidgetItem(f"{spec.number:02d}  {spec.title}")
            item.setData(Qt.ItemDataRole.UserRole, spec.number)
            item.setToolTip(f"{SOURCES[spec.dataset]}\nПример №{spec.article_number} на Habr")
            item.setSizeHint(QSize(260, 62))
            self.plot_list.addItem(item)
        left.addWidget(self.plot_list, 1)
        hint = QLabel("Выбор мышью или клавишами ↑ ↓")
        hint.setObjectName("muted")
        left.addWidget(hint)
        splitter.addWidget(sidebar)

        card = QFrame()
        card.setObjectName("chartCard")
        right = QVBoxLayout(card)
        right.setContentsMargins(16, 14, 16, 12)
        right.setSpacing(10)
        self.selection_title = QLabel()
        self.selection_title.setObjectName("selectionTitle")
        self.selection_title.setWordWrap(True)
        self.source_label = QLabel()
        self.source_label.setObjectName("muted")
        self.source_label.setWordWrap(True)
        right.addWidget(self.selection_title)
        right.addWidget(self.source_label)

        self.canvas = FigureCanvasQTAgg(Figure(figsize=(13.5, 8.5), dpi=100))
        self.toolbar = PlotToolbar(self.canvas, self)
        right.addWidget(self.toolbar)
        self.chart_area = ChartArea(self.canvas)
        right.addWidget(self.chart_area, 1)
        self.description = QLabel()
        self.description.setWordWrap(True)
        self.description.setTextFormat(Qt.TextFormat.PlainText)
        self.description.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        right.addWidget(self.description)
        splitter.addWidget(card)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([300, 1060])
        self.statusBar().showMessage("Данные загружены из папки data")

    def _connect_actions(self):
        """Соединяет выбор строки, кнопку экспорта и сочетание Ctrl+S с обработчиками."""
        self.plot_list.currentRowChanged.connect(self._selection_changed)
        self.toolbar.save_requested.connect(self.save_current)
        save_action = QAction("Сохранить график", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self.save_current)
        self.addAction(save_action)

    def _selection_changed(self, row: int):
        """Строит выбранный график и обновляет описание."""
        if row < 0:
            return
        number = self.plot_list.item(row).data(Qt.ItemDataRole.UserRole)
        spec = get_plot(number)
        previous = self.current_spec
        try:
            self.statusBar().showMessage(f"Построение графика {number:02d}…")
            self.toolbar.reset_for_plot()
            build_plot(number, self.data, self.canvas.figure)
            self.chart_area.prepare_plot(spec.figsize)
        except Exception as error:
            # Ошибка одного рисунка не должна закрывать все окно. Если возможно,
            # возвращаем последний рабочий график и соответствующую строку списка.
            if previous is not None:
                build_plot(previous.number, self.data, self.canvas.figure)
                self.chart_area.prepare_plot(previous.figsize)
                self.plot_list.blockSignals(True)
                self.plot_list.setCurrentRow(previous.number - 1)
                self.plot_list.blockSignals(False)
            self.statusBar().showMessage("Не удалось построить график")
            QMessageBox.critical(self, "Ошибка построения", str(error))
            return
        self.current_spec = spec
        self.selection_title.setText(f"{number:02d} / 15   {spec.title}")
        self.source_label.setText(f"{SOURCES[spec.dataset]}  ·  Пример №{spec.article_number} на Habr")
        self.description.setText(f"{spec.description}\n{spec.note}")
        self.statusBar().showMessage(f"Открыт график {number:02d} из 15. Ctrl+S - сохранить изображение.")

    def save_current(self):
        """Открывает диалог, проверяет имя файла и сохраняет график."""
        if self.current_spec is None:
            return
        try:
            self.last_directory.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            QMessageBox.critical(self, "Ошибка открытия папки", str(error))
            return
        default = self.last_directory / f"{self.current_spec.number:02d}_{self.current_spec.slug}.png"
        filename, selected_filter = QFileDialog.getSaveFileName(
            self, "Сохранить график", str(default), "PNG (*.png);;SVG (*.svg)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if not filename:
            return
        try:
            path = export_path(filename, selected_filter)
            if path.exists():
                answer = QMessageBox.question(
                    self, "Заменить файл?", f"Файл уже существует:\n{path}\n\nЗаменить его?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return
            save_plot(self.current_spec, self.data, self.canvas.figure, path)
        except Exception as error:
            QMessageBox.critical(self, "Ошибка сохранения", str(error))
            self.statusBar().showMessage("Изображение не сохранено")
            return
        self.last_directory = path.parent
        self.statusBar().showMessage(f"Сохранено: {path.resolve()}")


def configure_application(app: QApplication) -> None:
    """Задает светлые цвета окна и шрифт с русскими буквами."""
    app.setApplicationName("Лабораторная №3")
    app.setStyle("Fusion")
    mpl.rcParams["axes.unicode_minus"] = False
    # Светлая палитра применяется только к этому приложению. Темная тема ОС
    # не должна превращать подписи в белый текст на белом фоне.
    palette = QPalette()
    for role, color in (
        (QPalette.ColorRole.Window, "#f1f5f9"),
        (QPalette.ColorRole.WindowText, "#203247"),
        (QPalette.ColorRole.Base, "#ffffff"),
        (QPalette.ColorRole.AlternateBase, "#f1f5f9"),
        (QPalette.ColorRole.Text, "#203247"),
        (QPalette.ColorRole.Button, "#f1f5f9"),
        (QPalette.ColorRole.ButtonText, "#203247"),
        (QPalette.ColorRole.Highlight, "#147d92"),
        (QPalette.ColorRole.HighlightedText, "#ffffff"),
    ):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    # Берем шрифт из Matplotlib, чтобы подписи работали и без системных шрифтов.
    font_dir = Path(mpl.get_data_path()) / "fonts" / "ttf"
    for filename in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"):
        if QFontDatabase.addApplicationFont(str(font_dir / filename)) < 0:
            raise OSError(f"Не удалось загрузить шрифт {filename}.")
    app.setFont(QFont("DejaVu Sans", 10))


def run_application(initial_plot: int = 1) -> int:
    """Открывает окно и ждет, пока пользователь его закроет."""
    app = QApplication.instance() or QApplication([sys.argv[0]])
    configure_application(app)
    translator = QTranslator(app)
    if translator.load(QLocale("ru_RU"), "qtbase", "_",
                       QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
    try:
        window = MainWindow(initial_plot)
    except (OSError, ValueError, KeyError) as error:
        QMessageBox.critical(None, "Не удалось загрузить данные", str(error))
        return 1
    screen = app.primaryScreen()
    if screen is not None:
        available = screen.availableGeometry()
        window.resize(min(1440, available.width() - 60), min(940, available.height() - 80))
    window.show()
    return app.exec()
