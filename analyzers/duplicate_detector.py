"""Group equal sizes, then equal SHA-256 digests, then verify bytes."""

import hashlib
import stat
from collections import defaultdict

from analyzers.file_analyzer import walk_files
from utils.validators import directory

CHUNK = 1024 * 1024


def fingerprint(path):
    info = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode):
        raise OSError("File changed during scan")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_nlink


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(CHUNK):
            result.update(chunk)
    return result.hexdigest()


def equal_bytes(first, second):
    with first.open("rb") as left, second.open("rb") as right:
        while True:
            block = left.read(CHUNK)
            if block != right.read(CHUNK):
                return False
            if not block:
                return True


def find_duplicates(path):
    root = directory(path)
    result = {
        "folder": str(root),
        "errors": 0,
        "links_skipped": 0,
        "directories": 0,
        "files": 0,
        "hard_links_skipped": 0,
        "extra_bytes": 0,
        "groups": [],
    }
    by_size = defaultdict(list)
    for item, size in walk_files(root, result):
        result["files"] += 1
        by_size[size].append(item)
    seen = set()
    for size, items in sorted(by_size.items(), reverse=True):
        if len(items) < 2:
            continue
        matches = defaultdict(list)
        for item in items:
            try:
                identity = fingerprint(item)
                if identity[2] != size:
                    raise OSError("Size changed")
                if identity[-1] > 1:
                    result["hard_links_skipped"] += 1
                    continue
                if identity[1] and identity[:2] in seen:
                    continue
                seen.add(identity[:2])
                key = digest(item)
                if fingerprint(item) != identity:
                    raise OSError("File changed")
                for group in matches[key]:
                    if equal_bytes(group[0][0], item):
                        group.append((item, identity))
                        break
                else:
                    matches[key].append([(item, identity)])
            except OSError:
                result["errors"] += 1
        for key, groups in matches.items():
            for group in groups:
                if len(group) < 2:
                    continue
                valid = []
                for item, identity in group:
                    try:
                        if fingerprint(item) != identity:
                            raise OSError("File changed")
                        valid.append(str(item))
                    except OSError:
                        result["errors"] += 1
                if len(valid) > 1:
                    result["groups"].append(
                        {"bytes_each": size, "sha256": key, "paths": sorted(valid)}
                    )
                    result["extra_bytes"] += size * (len(valid) - 1)
    return result
