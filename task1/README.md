# Task 1 - Intelligent Maintenance Agent

This task processes a maintenance complaint with a documented keyword baseline,
creates a strict `MaintenanceResult`, and stores it in SQLite.

## Run

```powershell
python -m task1.main "Conveyor belt is making noise"
python -m task1.main "Machine has stopped due to overheating"
python -m task1.main --list
```

Use `--database path/to/file.db` to select a different database.

## Classification rules

- Category is `Electrical`, `Mechanical`, `Sensor`, or `Unknown`.
- If exactly one category keyword family matches, that category is selected.
- Multiple or no matches become `Unknown`.
- Priority is `High` for stopped, burning, overheating, smoke, hazard, fire, or failure
  language; `Medium` for reduced, intermittent, vibration, noise, or inaccurate language;
  otherwise `Low`.
- Wiring/cable text combined with damage language (damaged, frayed, cut, broken, or
  exposed), such as "Motor wiring is damaged", is a contextual `Electrical`/`High` case.

## SQL

The table is `maintenance_complaints` with `id`, `complaint`, `category`, `priority`,
and `created_at`. Database setup and inserts use parameterized SQL.
