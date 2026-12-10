import random

from manager import DeviceManager, Rule
from models import Actuator, Sensor
from report import print_table, save_chart

THRESHOLD = 25


def build_demo() -> DeviceManager:
    manager = DeviceManager()
    sensor = Sensor(1, "Датчик температури", "room", rng=random.Random(42))
    fan = Actuator(2, "Вентилятор", "room")
    manager.add(sensor)
    manager.add(fan)
    manager.add_rule(Rule(sensor, fan, THRESHOLD))
    return manager


def add_device(manager: DeviceManager) -> None:
    kind = input("sensor/actuator: ").strip()
    dev_id, name = int(input("ID: ")), input("Назва: ")
    manager.add(Sensor(dev_id, name) if kind == "sensor" else Actuator(dev_id, name))


def main() -> None:
    manager = build_demo()
    manager.subscribe(lambda msg: print(f"!!! {msg}"))
    actions = {
        "1": lambda: [print(d.describe()) for d in manager.devices.values()],
        "2": manager.run_rules,
        "3": lambda: manager.command(int(input("ID: ")), input("on/off: ") == "on"),
        "4": lambda: manager.set_online(int(input("ID: ")),
                                        input("online/offline: ") == "online"),
        "5": lambda: add_device(manager),
        "6": lambda: print("\n".join(manager.events)),
        "7": lambda: (print_table(manager), save_chart(manager, THRESHOLD)),
    }
    while True:
        print("\n1.Пристрої 2.Правила 3.Команда 4.Online/Offline "
              "5.Додати 6.Журнал 7.Таблиця+графік 0.Вихід")
        choice = input("Вибір: ").strip()
        if choice == "0":
            break
        action = actions.get(choice)
        try:
            if action:
                action()
        except ValueError as err:
            print(f"Помилка: {err}")


if __name__ == "__main__":
    main()