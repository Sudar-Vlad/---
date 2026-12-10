import matplotlib
matplotlib.use("Agg")  # збереження у файл без вікна
import matplotlib.pyplot as plt

from manager import DeviceManager


def print_table(manager: DeviceManager) -> None:
    print(f"{'Крок':<6}{'Значення':<10}{'Актуатор':<8}")
    for tick, value, is_on in manager.history:
        print(f"{tick:<6}{value:<10}{'ON' if is_on else 'OFF':<8}")


def save_chart(manager: DeviceManager, threshold: float,
               path: str = "result.png") -> None:
    ticks = [h[0] for h in manager.history]
    values = [h[1] for h in manager.history]
    states = [int(h[2]) for h in manager.history]
    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(8, 5))
    top.plot(ticks, values, marker="o", label="Температура")
    top.axhline(threshold, color="red", linestyle="--", label="Поріг")
    top.set_ylabel("°C")
    top.legend()
    bottom.step(ticks, states, where="post")
    bottom.set_ylabel("Вентилятор")
    bottom.set_xlabel("Крок")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)