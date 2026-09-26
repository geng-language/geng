#!/usr/bin/env python3
"""m2-beam-toptier.md §TT41: a perf profile's self time grouped by what the
symbol does, idle time left out, so that the process dictionary's share of a
run can be read. `./categorize.py profiles/NAME.perf.data`"""
import re, subprocess, sys, collections

RULES = [
    ("idle", r"^(scheduler_wait|erts_thr_progress|sched_.*wait|futex|ethr_)"),
    ("dictionary", r"^(put_2|get_1|erase_1|get_0|erts_pd_|pd_hash|erase_0)"),
    ("hashing (dictionary and maps)", r"^(make_internal_hash|make_hash|block_hash|erts_internal_hash)"),
    ("term compare", r"^(eq|erts_cmp|cmp_)"),
    ("maps", r"^(hashmap_|erts_hashmap|erts_gc_update_map|maps_|erts_maps|flatmap)"),
    ("gc and allocation", r"^(do_minor|garbage_collect|sweep|offset_|erts_garbage|erts_alloc|erts_free|erts_realloc|__memmove|__memcpy|memcpy|memmove|move_|copy_one|minor_collection|major_collection)"),
    ("messages and signals", r"^(copy_struct|size_object|proc_queue_signal|erts_proc_sig|erts_send|send_|erts_msg|erts_queue|erts_factory|erts_monitor|erts_link|monitor_|demonitor|erts_proc_notify|erts_proc_lock|erts_proc_unlock)"),
    ("scheduling", r"^(erts_schedule|schedule|erts_proc_inc|check_|erts_check|pthread_getspecific|erts_thr_)"),
    ("bif dispatch", r"^(\$global::|beam_jit_|call_bif|erts_bif|erts_call)"),
    ("geng_rt", r"^\$geng_rt:"),
    ("other Geng runtime", r"^\$(geng_|app@|core@|github_)"),
    ("gen_server and OTP", r"^\$(gen_server|gen|proc_lib|lists|maps|erlang|gb_sets|sys):"),
    ("kernel", r"^0x|^\[k\]"),
]

def main(path):
    out = subprocess.run(["perf", "report", "-i", path, "--no-children", "--sort", "symbol",
                          "-g", "none", "--stdio", "--percent-limit", "0"],
                         capture_output=True, text=True).stdout
    cats = collections.Counter(); unknown = collections.Counter()
    for line in out.splitlines():
        m = re.match(r"\s*([\d.]+)%\s+\[(.)\]\s+(.*?)\s*(-\s+-\s*)?$", line)
        if not m: continue
        pct, kind, sym = float(m.group(1)), m.group(2), m.group(3).strip()
        if kind == "k": cats["kernel"] += pct; continue
        for name, rx in RULES:
            if re.search(rx, sym): cats[name] += pct; break
        else:
            cats["other"] += pct; unknown[sym] += pct
    busy = 100 - cats["idle"]
    print(f"{path}: {busy:.1f}% busy")
    for name, pct in cats.most_common():
        if name == "idle": continue
        print(f"  {name:34s} {pct:6.2f}% of samples  {100*pct/busy:5.1f}% of busy")
    print("  largest 'other':", ", ".join(f"{s} {p:.2f}" for s, p in unknown.most_common(8)))

for p in sys.argv[1:]: main(p)
