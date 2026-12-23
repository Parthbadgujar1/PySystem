# How a reading reaches the dashboard

```mermaid
flowchart TD
    App[main.py] --> CLI[cli.py]
    CLI --> One[Single snapshot]
    CLI --> Thread[Background monitor]
    CLI --> Web[Local Streamlit server]
    CLI --> Scan[Folder walker]
    Scan --> Files[File totals]
    Scan --> Match[Duplicate groups]
    Thread --> Sample[Shared snapshot function]
    Web --> Sample
    One --> Sample
    Sample --> Core[Resource collectors]
    Core --> Rules[Threshold checks]
    Rules --> Rich[Terminal view]
    Rules --> Chart[Browser view]
    Rules --> Export[JSON and CSV]
    Rules --> Events[Alert transitions]
```

## Trace one measurement

1. Start at `main.py`. Follow the command to `execute()` in `cli.py`. Simple requests such as `info`, `disk` or `memory` access their collector directly.
2. Open `services/background_monitor.py`. The `snapshot()` function primes process CPU counters, saves network totals and starts host CPU measurement. A single wait serves all three. Each collector returns plain Python data.
3. Read `analyzers/health_analyzer.py`. Its pure function takes those readings and the configured thresholds. It checks critical levels first and returns structured alerts.
4. See `services/alert_engine.py` for how comparing a new alert set to the previous one avoids logging the same warning repeatedly.
5. Terminal monitoring uses a worker thread and a queue with room for the latest reading only. An event interrupts the delay when monitoring ends. Streamlit samples in a timed fragment, keeping history in a bounded deque per session.
6. The CLI report command writes each file via a temporary file followed by replacement. Browser downloads serialize the current snapshot directly. These interfaces share `services/report_generator.py`.

## Follow a directory scan

`analyzers/file_analyzer.py` uses an explicit directory stack. A counter tracks file extensions, and a bounded heap holds only the largest requested entries. The duplicate detector groups paths by size before reading content. Equal-size candidates are hashed in 1 MiB blocks. Equal digests are checked byte by byte, and file metadata is checked again before returning a group. The scan stores candidate paths in memory. Very large folders may take time.

## A small exercise

Run `python main.py monitor --count 3`. Change the CPU warning to 0 in the thresholds file, keeping critical above it. Repeat the command and check the log for an alert transition. Restore the original value of 80 and run `python -m unittest discover -v`. For a code change, try adding an available-memory percentage to the memory collector and a test for its range.
