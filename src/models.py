import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Device(ABC):
    """Базовий пристрій: ідентифікатор, група, статус зв'язку."""
    dev_id: int
    name: str
    group: str = "default"
    online: bool = True
    last_seen: float = field(default_factory=time.time)

    def heartbeat(self, now: Optional[float] = None) -> None:
        """Реєструє сигнал «живий» від пристрою."""
        self.last_seen = time.time() if now is None else now
        self.online = True

    @abstractmethod
    def describe(self) -> str:
        """Короткий текстовий опис стану."""

    def _status(self) -> str:
        return "online" if self.online else "offline"


@dataclass
class Sensor(Device):
    """Датчик: повертає показник у діапазоні [low, high]."""
    low: float = 15.0
    high: float = 35.0
    value: Optional[float] = None
    rng: random.Random = field(default_factory=random.Random, repr=False)

    def read(self) -> float:
        self.value = round(self.rng.uniform(self.low, self.high), 1)
        return self.value

    def describe(self) -> str:
        return f"[{self.dev_id}] {self.name} ({self.group}) {self._status()}, значення={self.value}"


@dataclass
class Actuator(Device):
    """Виконавчий пристрій (реле, вентилятор): ON/OFF."""
    is_on: bool = False

    def set_state(self, state: bool) -> None:
        self.is_on = state

    def describe(self) -> str:
        state = "ON" if self.is_on else "OFF"
        return f"[{self.dev_id}] {self.name} ({self.group}) {self._status()}, стан={state}"