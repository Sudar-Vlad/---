import random
import unittest

from manager import HEARTBEAT_TIMEOUT, DeviceManager, Rule
from models import Actuator, Sensor


class IoTTests(unittest.TestCase):
    def setUp(self):
        self.m = DeviceManager()
        self.sensor = Sensor(1, "T", "room", low=30, high=30)  # завжди 30
        self.fan = Actuator(2, "Fan", "room")
        self.m.add(self.sensor)
        self.m.add(self.fan)

    def test_duplicate_id(self):
        with self.assertRaises(ValueError):
            self.m.add(Actuator(1, "X"))

    def test_rule_turns_on(self):
        self.m.add_rule(Rule(self.sensor, self.fan, 25))
        self.m.run_rules()
        self.assertTrue(self.fan.is_on)

    def test_rule_turns_off(self):
        self.m.add_rule(Rule(self.sensor, self.fan, 40))
        self.fan.set_state(True)
        self.m.run_rules()
        self.assertFalse(self.fan.is_on)

    def test_offline_sensor_skipped(self):
        self.m.add_rule(Rule(self.sensor, self.fan, 25))
        self.m.set_online(1, False)
        self.m.run_rules()
        self.assertFalse(self.fan.is_on)
        self.assertTrue(self.m.alerts)

    def test_command_offline_actuator(self):
        self.m.set_online(2, False)
        self.assertFalse(self.m.command(2, True))

    def test_groups_and_remove(self):
        self.assertEqual(len(self.m.by_group("room")), 2)
        self.assertTrue(self.m.remove(2))
        self.assertEqual(len(self.m.by_group("room")), 1)

    def test_heartbeat_timeout(self):
        self.m.check_heartbeats(now=self.sensor.last_seen + HEARTBEAT_TIMEOUT + 1)
        self.assertFalse(self.sensor.online)

    def test_critical_alert(self):
        self.m.add_rule(Rule(self.sensor, self.fan, 10))  # 30 > 10 + 8
        self.m.run_rules()
        self.assertTrue(any("Критичне" in a for a in self.m.alerts))


if __name__ == "__main__":
    unittest.main()