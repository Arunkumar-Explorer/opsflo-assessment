import tempfile
import unittest
import json
import subprocess
import sys
from pathlib import Path

from task1.classifier import classify_category, assign_priority, process_complaint
from task1.database import MaintenanceDatabase
from task1.models import MaintenanceResult


class MaintenanceTests(unittest.TestCase):
    def test_category_examples(self) -> None:
        cases = [
            ("Motor wiring is damaged", "Electrical"),
            ("Conveyor belt is making noise", "Mechanical"),
            ("Temperature sensor is not responding", "Sensor"),
            ("Something is wrong with the machine", "Unknown"),
        ]
        for complaint, expected in cases:
            with self.subTest(complaint=complaint):
                self.assertEqual(classify_category(complaint), expected)

    def test_priority_examples(self) -> None:
        self.assertEqual(assign_priority("Motor wiring is damaged"), "High")
        self.assertEqual(assign_priority("Machine has stopped due to overheating"), "High")
        self.assertEqual(assign_priority("Conveyor belt is making noise"), "Medium")

    def test_generic_not_responding_is_not_sensor(self) -> None:
        self.assertEqual(classify_category("The machine is not responding"), "Unknown")
        self.assertEqual(classify_category("Temperature sensor is not responding"), "Sensor")

    def test_broken_wiring_is_electrical_high_priority(self) -> None:
        complaint = "The motor cable is broken"
        self.assertEqual(classify_category(complaint), "Electrical")
        self.assertEqual(assign_priority(complaint), "High")

    def test_validation_rejects_unknown_labels(self) -> None:
        with self.assertRaises(ValueError):
            MaintenanceResult("test", "Software", "Low")

    def test_sqlite_storage_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = MaintenanceDatabase(Path(directory) / "maintenance.db")
            record = process_complaint("Motor wiring is damaged")
            record_id = database.insert(record)
            records = database.list_records()
            self.assertEqual(records[0]["id"], record_id)
            self.assertEqual(records[0]["complaint"], "Motor wiring is damaged")
            self.assertEqual(records[0]["category"], "Electrical")
            self.assertEqual(records[0]["priority"], "High")

    def test_task1_cli_end_to_end_in_unique_temp_directory(self) -> None:
        with tempfile.TemporaryDirectory(prefix="opsflo-task1-") as directory:
            database_path = Path(directory) / "maintenance.db"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "task1.main",
                    "Motor wiring is damaged",
                    "--database",
                    str(database_path),
                ],
                cwd=Path(__file__).resolve().parents[1],
                capture_output=True,
                text=True,
                check=True,
            )
            output = json.loads(completed.stdout)
            self.assertEqual(output["status"], "success")
            self.assertEqual(output["category"], "Electrical")
            self.assertEqual(output["priority"], "High")
            self.assertTrue(database_path.is_file())

            database = MaintenanceDatabase(database_path)
            records = database.list_records()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["complaint"], "Motor wiring is damaged")


if __name__ == "__main__":
    unittest.main()
