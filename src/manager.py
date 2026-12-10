import time
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Dict, List, Optional, Set, Tuple

from models import Actuator, Device, Sensor

CRITICAL_MARGIN = 8       # на скільки перевищення порогу вважається критичним
HEARTBEAT_TIMEOUT = 90    # секунд без сигналу -> offline


@dataclass
class Rule:
    """Правило «якщо показник датчика > порогу, то увімкнути актуатор»."""
    sensor: Sensor
    actuator: Actuator
    threshold: float

    def evaluate(self) -> Optional[float]:
        """Повертає показник або None, якщо датчик недоступний."""
        if not self.sensor.online:
            return None
        value = self.sensor.read()
        self.actuator.set_state(value > self.threshold)
        return value


class DeviceManager:
    """Реєстр пристроїв з O(1) доступом за ID та індексом груп."""

    def __init__(self) -> None:
        self.devices: Dict[int, Device] = {}
        self._groups: Dict[str, Set[int]] = defaultdict(set)
        self.rules: List[Rule] = []
        self.events: List[str] = []
        self.alerts: List[str] = []
        self.history: List[Tuple[int, float, bool]] = []  # (крок, значення, актуатор)
        self._subscribers: List[Callable[[str], None]] = []
        self._tick = 0

    # --- сповіщення (патерн «спостерігач») ---
    def subscribe(self, handler: Callable[[str], None]) -> None:
        """Підключає обробник сповіщень (email, Telegram тощо)."""
        self._subscribers.append(handler)

    def log(self, message: str) -> None:
        self.events.append(f"{datetime.now():%H:%M:%S} {message}")

    def alert(self, message: str) -> None:
        self.alerts.append(message)
        self.log(f"ALERT: {message}")
        for handler in self._subscribers:
            handler(message)

    # --- реєстр пристроїв ---
    def add(self, device: Device) -> None:
        if device.dev_id in self.devices:
            raise ValueError(f"ID {device.dev_id} вже існує")
        self.devices[device.dev_id] = device
        self._groups[device.group].add(device.dev_id)
        self.log(f"Додано: {device.name}")

    def remove(self, dev_id: int) -> bool:
        device = self.devices.pop(dev_id, None)
        if device is None:
            return False
        self._groups[device.group].discard(dev_id)
        self.rules = [r for r in self.rules
                      if dev_id not in (r.sensor.dev_id, r.actuator.dev_id)]
        self.log(f"Видалено: {device.name}")
        return True

    def by_group(self, group: str) -> List[Device]:
        return [self.devices[i] for i in self._groups.get(group, ())]

    # --- команди і стан ---
    def command(self, dev_id: int, state: bool) -> bool:
        device = self.devices.get(dev_id)
        if isinstance(device, Actuator) and device.online:
            device.set_state(state)
            self.log(f"Команда {device.name}: {'ON' if state else 'OFF'}")
            return True
        self.alert(f"Пристрій {dev_id} недоступний для команди")
        return False

    def set_online(self, dev_id: int, online: bool) -> None:
        device = self.devices.get(dev_id)
        if device is None:
            return
        device.online = online
        if not online:
            self.alert(f"{device.name} перейшов в offline")

    def check_heartbeats(self, now: Optional[float] = None) -> None:
        """Позначає offline пристрої, що мовчать довше за тайм-аут."""
        now = time.time() if now is None else now
        for device in self.devices.values():
            if device.online and now - device.last_seen > HEARTBEAT_TIMEOUT:
                self.set_online(device.dev_id, False)

    # --- автоматизація ---
    def add_rule(self, rule: Rule) -> None:
        self.rules.append(rule)

    def run_rules(self) -> None:
        """Один цикл: збір даних -> аналіз -> дія."""
        self._tick += 1
        for rule in self.rules:
            value = rule.evaluate()
            if value is None:
                self.alert(f"{rule.sensor.name} offline, правило пропущено")
                continue
            self.history.append((self._tick, value, rule.actuator.is_on))
            self.log(f"{rule.sensor.name}={value}; "
                     f"{rule.actuator.name} {'ON' if rule.actuator.is_on else 'OFF'}")
            if value > rule.threshold + CRITICAL_MARGIN:
                self.alert(f"Критичне значення {value} на {rule.sensor.name}")