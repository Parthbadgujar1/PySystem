# Command reference

Run commands from the folder containing `main.py`. Prefix each example with `python main.py`. Use `--help` after any command for its arguments.

| Command | Output |
| --- | --- |
| `overview` | Host, active threshold warnings, current usage and top processes. Default when no command is supplied. |
| `info` | OS, architecture, processor, Python, boot time, uptime and CPU counts. Add `--private` to include username, working directory and interpreter path. |
| `cpu` | Overall and per-logical-core utilization plus reported clock speed in MHz. |
| `memory` | Physical RAM and swap. Raw sizes are in bytes. |
| `disk` | Capacity, usage and free space for accessible mounted volumes, plus skipped mounts. |
| `network` | Interface state, reported speed in Mbps, cumulative bytes and recent rates in bytes per second. |
| `processes --sort cpu --limit 10` | Highest CPU use. Use `--sort memory` for resident memory or `--pid 1234` for one process. |
| `health` | Worst threshold level and all current alerts. |
| `scan "C:\Users\Public" --limit 10` | Folder totals, largest files and extension statistics. |
| `duplicates "C:\Users\Public"` | Verified groups, paths, and logical bytes in extra copies. |
| `report --output "reports/today"` | Write a single snapshot in JSON and CSV. |
| `monitor --count 5 --interval 2` | Print a sequence of five readings at a target interval of two seconds. |
| `dashboard` | Live terminal display. Supports the same count and interval options. |
| `web --port 8501` | Local dashboard with history, hardware details, process ranking and downloads. |

One-shot commands accept `--json`. For `report --json`, stdout lists the saved paths. The files contain the actual readings. Continuous modes run until Ctrl+C when no count is given.

## Reading the web dashboard

- **Overview** displays total CPU load, RAM usage, the fullest disk, network rates, history and the top six available processes. Open Recent alert changes to review transitions.
- **Hardware** shows the load on each logical core, volume capacity, memory, interfaces and machine details.
- **Processes** ranks the configured number of processes by CPU or memory. Changing the ranking requests a fresh sample.
- **Reports** downloads a JSON or CSV snapshot. Pause Live before downloading both to keep their timestamps identical. Refresh takes a new measurement. Each browser session has its own history.

## Settings

Edit `config/settings.json` while the app is stopped.

| Key | Default | Range or meaning |
| --- | --- | --- |
| interval_seconds | 2 | 0.5 to 3600. Target time between updates, at least the sample duration. |
| sample_seconds | 0.4 | 0.1 to 5. CPU and network observation window. |
| top_processes | 8 | 1 to 100 rows. |
| history_length | 60 | 5 to 600 browser-session samples. |
| log_level | INFO | DEBUG, INFO, WARNING or ERROR. |

In `config/thresholds.json` set numeric percentages between 0 and 100 for each rule. Warning must be below critical. The defaults are 80/95 for CPU and RAM, 85/95 for each volume. A value exactly at the threshold triggers the level. The alert engine logs changes and recoveries to `logs/pysystem.log` with three rotating backups. The live views show current warnings. A partial reading indicates missing disk data when no threshold is active.

## Interpretation and limits

- Per-process CPU uses one logical core as 100%. Multithreaded programs can exceed 100%. Host CPU is normalized across cores. Protected or short-lived processes may be absent.
- Available RAM accounts for reclaimable memory. It can differ from total minus used. Frequency and physical core counts may be unavailable on virtual machines.
- Network rates include traffic on interfaces reported by the OS, which may include local and virtual traffic. They measure recent usage, not connection capacity.
- File scans include hidden files and count directory entries by logical size. Duplicate checks skip symbolic links, junctions and files with multiple hard links. The extra byte count is an estimate, not guaranteed disk savings. Errors count failed operations. Recheck results after editing files during a scan.
- Thresholds indicate current resource pressure. They do not diagnose hardware failures. No history persists between web sessions except locally written logs and explicit reports.
- JSON preserves nested structures. CSV uses one metric and value per row, such as `cpu.per_core_percent[0]`. Text resembling spreadsheet formulas is prefixed with an apostrophe in CSV.
