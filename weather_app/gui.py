import sys
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from . import cli, config, geocoding
from .errors import WeatherAppError
from .formatter import format_report


class WeatherWindow:
    def __init__(self, root: tk.Tk, autoload: bool = True) -> None:
        self.root = root
        self.city_var = tk.StringVar(value=config.DEFAULT_CITY)
        self.days_var = tk.StringVar(value=str(config.DEFAULT_FORECAST_DAYS))
        self.status_var = tk.StringVar(value="Готово")

        self._setup_window()
        self._build_widgets()

        if autoload:
            self.root.after(100, self.show_weather)

    def _setup_window(self) -> None:
        self.root.title("Прогноз погоды")
        self.root.geometry("780x560")
        self.root.minsize(620, 420)

    def _build_widgets(self) -> None:
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=(0, 8))

        ttk.Label(controls, text="Город:").pack(side="left")
        city_entry = ttk.Entry(controls, textvariable=self.city_var, width=28)
        city_entry.pack(side="left", padx=(4, 12))
        city_entry.bind("<Return>", lambda _event: self.show_weather())

        ttk.Label(controls, text="Дней:").pack(side="left")
        ttk.Spinbox(
            controls,
            from_=1,
            to=config.MAX_FORECAST_DAYS,
            width=4,
            textvariable=self.days_var,
        ).pack(side="left", padx=(4, 12))

        ttk.Button(
            controls, text="Показать", command=self.show_weather
        ).pack(side="left", padx=2)
        ttk.Button(
            controls,
            text="Обновить",
            command=lambda: self.show_weather(use_cache=False),
        ).pack(side="left", padx=2)
        ttk.Button(
            controls, text="Найти город", command=self.open_search
        ).pack(side="left", padx=2)

        self.output = ScrolledText(
            main,
            wrap="none",
            font=("Consolas", 10),
            height=24,
            state="disabled",
        )
        self.output.pack(fill="both", expand=True)

        ttk.Label(
            main,
            textvariable=self.status_var,
            anchor="w",
            relief="sunken",
            padding=4,
        ).pack(fill="x", pady=(8, 0))

    def _set_text(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    def _read_days(self) -> int | None:
        try:
            days = int(self.days_var.get())
        except ValueError:
            messagebox.showwarning(
                "Неверное значение", "Число дней должно быть целым."
            )
            return None

        if not 1 <= days <= config.MAX_FORECAST_DAYS:
            messagebox.showwarning(
                "Неверное значение",
                f"Допустимо от 1 до {config.MAX_FORECAST_DAYS} дней.",
            )
            return None
        return days

    def _set_busy(self, busy: bool, message: str = "") -> None:
        self.root.configure(cursor="watch" if busy else "")
        self.status_var.set(message)
        self.root.update_idletasks()

    def show_weather(self, use_cache: bool = True) -> None:
        city = self.city_var.get().strip()
        if not city:
            messagebox.showwarning("Город не указан", "Введите название города.")
            return

        days = self._read_days()
        if days is None:
            return

        self._set_busy(True, "Загрузка данных...")
        report = None
        error = None
        try:
            report = cli.load_report(city, days, use_cache=use_cache)
        except WeatherAppError as exc:
            error = str(exc)
        finally:
            self._set_busy(False)

        if error is not None or report is None:
            self.status_var.set("Не удалось получить прогноз")
            messagebox.showerror("Ошибка", error or "Неизвестная ошибка")
            return

        self._set_text(format_report(report))
        self.status_var.set(
            "Данные из кэша" if report.from_cache else "Данные из интернета"
        )

    def open_search(self) -> None:
        name = self.city_var.get().strip() or config.DEFAULT_CITY

        self._set_busy(True, "Поиск городов...")
        cities = []
        error = None
        try:
            cities = geocoding.search_cities(name)
        except WeatherAppError as exc:
            error = str(exc)
        finally:
            self._set_busy(False)

        if error is not None:
            self.status_var.set("Поиск не удался")
            messagebox.showerror("Ошибка", error)
            return

        if not cities:
            self.status_var.set("Ничего не найдено")
            messagebox.showinfo("Поиск", f"Город «{name}» не найден.")
            return

        self.status_var.set(f"Найдено городов: {len(cities)}")
        self._show_choices(cities)

    def _show_choices(self, cities: list) -> None:
        window = tk.Toplevel(self.root)
        window.title("Найденные города")
        window.geometry("560x260")
        window.transient(self.root)
        window.grab_set()

        frame = ttk.Frame(window, padding=10)
        frame.pack(fill="both", expand=True)

        listbox = tk.Listbox(frame, height=min(8, len(cities)))
        listbox.pack(fill="both", expand=True)
        for city in cities:
            listbox.insert("end", self._describe_city(city))

        def choose() -> None:
            selection = listbox.curselection()
            if not selection:
                return
            city = cities[selection[0]]
            self.city_var.set(city.name)
            window.destroy()
            self.show_weather()

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Выбрать", command=choose).pack(side="right")
        ttk.Button(buttons, text="Отмена", command=window.destroy).pack(
            side="right", padx=(0, 6)
        )

        listbox.bind("<Double-Button-1>", lambda _event: choose())
        listbox.selection_set(0)

    @staticmethod
    def _describe_city(city) -> str:
        parts = [city.name]
        if city.admin1 and city.admin1 != city.name:
            parts.append(city.admin1)
        text = ", ".join(parts)
        if city.country:
            text = f"{text} ({city.country})"
        return f"{text} — {city.latitude:.2f}, {city.longitude:.2f}"


def main() -> int:
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print(f"Не удалось открыть окно: {exc}", file=sys.stderr)
        return 1

    WeatherWindow(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
