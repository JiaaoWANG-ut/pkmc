"""Layer directory helpers."""

import os
import re


def find_max_LM(base="saddle_search"):
    """Return max LM_x index under base dir, or None if none found."""
    if not os.path.isdir(base):
        return None
    lm_list = []
    for name in os.listdir(base):
        m = re.match(r"LM_(\d+)$", name)
        if m:
            lm_list.append(int(m.group(1)))
    return max(lm_list) if lm_list else None


def sorted_subdirs(lm_dir):
    """Return sorted numeric subdirectory names in a layer dir."""
    return [
        name for name in sorted(os.listdir(lm_dir), key=lambda x: (len(x), x))
        if os.path.isdir(os.path.join(lm_dir, name))
    ]
