"""Iterative directory walk with bounded memory for largest-file statistics."""

import heapq
import os
import stat
from collections import Counter
from pathlib import Path

from utils.validators import directory


def walk_files(folder, stats):
    pending = [folder]
    while pending:
        current = pending.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink() or (
                            hasattr(entry, "is_junction") and entry.is_junction()
                        ):
                            stats["links_skipped"] += 1
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stats["directories"] += 1
                            pending.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            info = entry.stat(follow_symlinks=False)
                            if stat.S_ISREG(info.st_mode):
                                yield Path(entry.path), info.st_size
                    except OSError:
                        stats["errors"] += 1
        except OSError:
            stats["errors"] += 1


def analyze_folder(path, limit=10):
    root = directory(path)
    stats = {
        "folder": str(root),
        "files": 0,
        "directories": 0,
        "total_bytes": 0,
        "errors": 0,
        "links_skipped": 0,
    }
    counts, sizes, biggest = Counter(), Counter(), []
    for item, size in walk_files(root, stats):
        suffix = item.suffix.lower() or "(no extension)"
        stats["files"] += 1
        stats["total_bytes"] += size
        counts[suffix] += 1
        sizes[suffix] += size
        heapq.heappush(biggest, (size, str(item)))
        if len(biggest) > limit:
            heapq.heappop(biggest)
    stats["largest"] = [
        {"path": name, "bytes": size} for size, name in sorted(biggest, reverse=True)
    ]
    stats["types"] = [
        {"extension": ext, "count": counts[ext], "bytes": size} for ext, size in sizes.most_common()
    ]
    return stats
