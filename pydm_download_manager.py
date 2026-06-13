#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║           PyDM  —  Multi-Threaded Download Manager  (OS Edition)            ║
║     Real downloads · OS concepts · tkinter GUI                              ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  OS Concepts Demonstrated:                                                  ║
║   Week 4  • Process Life Cycle   — task states: QUEUED→RUNNING→DONE        ║
║   Week 5  • CPU Scheduling       — FCFS, SJF, Priority scheduling modes    ║
║   Week 6  • Round Robin / LJF    — quantum-based time-slicing, LJF mode    ║
║   Week 7  • Multithreading       — one thread per download + thread panel   ║
║   Week 9  • Deadlock Avoidance   — Banker's Algorithm on slot allocation    ║
║   Week 10 • Producer-Consumer    — clipboard watcher → bounded buffer      ║
║           • Reader-Writer        — RW-lock on task state dict               ║
║   Week 11 • Memory Allocation    — Best/Worst/Next Fit for slot assignment  ║
║   Week 12 • Disk Scheduling      — FCFS / SCAN chunk fetch visualiser       ║
║   Week 13 • C-SCAN / LOOK        — extended disk scheduling modes           ║
╚══════════════════════════════════════════════════════════════════════════════╝

Requirements:
    pip install requests
    tkinter is included with standard Python on Windows/macOS/most Linux distros.
"""

import os, sys, time, threading, queue, re, itertools, math, json
import urllib.request, urllib.parse, urllib.error
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple
from enum import Enum
from pathlib import Path

try:
    import requests
    REQUESTS = True
except ImportError:
    REQUESTS = False

try:
    import yt_dlp
    YTDLP = True
except ImportError:
    YTDLP = False

# ── Flask API server (for Chrome extension) ───────────────────────────────────
try:
    from flask import Flask, request as flask_request, jsonify
    from flask_cors import CORS
    FLASK = True
except ImportError:
    FLASK = False

API_PORT = 8765   # localhost port the Chrome extension talks to

_uid_counter = itertools.count(1)
_uid_lock    = threading.Lock()

def _next_uid() -> str:
    with _uid_lock:
        return str(next(_uid_counter))

YT_PATTERN = re.compile(
    r'(https?://)?(www\.)?(youtube\.com/watch|youtu\.be/|youtube\.com/shorts/|'
    r'youtube\.com/playlist|music\.youtube\.com)',
    re.IGNORECASE
)

def _is_youtube(url: str) -> bool:
    return bool(YT_PATTERN.search(url))

MAX_CONCURRENT  = 3
CHUNK_SIZE      = 65536
RETRY_LIMIT     = 3
DOWNLOAD_DIR    = str(Path.home() / "Downloads" / "PyDM")
TEMP_SUFFIX     = ".pydm_tmp"
CLIPBOARD_POLL  = 1.5
RR_QUANTUM_SEC  = 10
CLIP_BUF_MAX    = 10
DISK_TRACKS     = 200
SESSION_FILE    = str(Path.home() / "Downloads" / "PyDM" / "session.json")

class DLState(Enum):
    QUEUED    = "QUEUED"
    RUNNING   = "RUNNING"
    PAUSED    = "PAUSED"
    DONE      = "DONE"
    FAILED    = "FAILED"
    CANCELLED = "CANCELLED"

class Priority(Enum):
    HIGH   = 1   # displayed as 1 (highest)
    NORMAL = 2   # displayed as 2
    LOW    = 3   # displayed as 3 (lowest)

class SchedMode(Enum):
    PRIORITY  = "Priority"
    FCFS      = "FCFS"
    SJF       = "SJF"
    SRTF      = "SRTF"
    LJF       = "LJF"
    LRTF      = "LRTF"
    RR        = "Round Robin"

class MemFitMode(Enum):
    BEST  = "Best Fit"
    WORST = "Worst Fit"
    NEXT  = "Next Fit"

class DiskSchedMode(Enum):
    FCFS   = "FCFS"
    SCAN   = "SCAN"
    CSCAN  = "C-SCAN"
    LOOK   = "LOOK"

# ── Week 10 — Reader-Writer Lock ──────────────────────────────────────────────
class RWLock:
    def __init__(self):
        self._read_count = 0
        self._rc_lock    = threading.Lock()
        self._write_lock = threading.Lock()

    def acquire_read(self):
        with self._rc_lock:
            self._read_count += 1
            if self._read_count == 1:
                self._write_lock.acquire()

    def release_read(self):
        with self._rc_lock:
            self._read_count -= 1
            if self._read_count == 0:
                self._write_lock.release()

    def acquire_write(self):
        self._write_lock.acquire()

    def release_write(self):
        self._write_lock.release()

# ── Download Task (PCB analogue) ──────────────────────────────────────────────
@dataclass
class DownloadTask:
    uid:          str
    url:          str
    filename:     str
    priority:     Priority        = Priority.NORMAL
    state:        DLState         = DLState.QUEUED
    total_size:   int             = 0
    downloaded:   int             = 0
    speed_bps:    float           = 0.0
    eta_sec:      float           = 0.0
    retries:      int             = 0
    error:        str             = ""
    started_at:   Optional[float] = None
    finished_at:  Optional[float] = None
    arrival_time: float           = field(default_factory=time.time)
    thread:       Optional[threading.Thread] = None
    max_slots_needed: int = 1
    slots_held:       int = 0
    last_chunk_offset: int = 0
    yt_format:         str = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"

    pause_event:  threading.Event = field(default_factory=threading.Event)
    cancel_event: threading.Event = field(default_factory=threading.Event)

    def __post_init__(self):
        self.pause_event.set()

    @property
    def progress(self) -> float:
        return (self.downloaded / self.total_size * 100) if self.total_size else 0.0

    @property
    def elapsed(self) -> float:
        if self.started_at is None: return 0.0
        end = self.finished_at or time.time()
        return round(end - self.started_at, 1)

    def __lt__(self, other):
        return self.priority.value < other.priority.value

# ── Week 11 — Slot Allocator ──────────────────────────────────────────────────
class SlotAllocator:
    def __init__(self, total_slots: int, mode: MemFitMode = MemFitMode.BEST):
        self.total   = total_slots
        self.mode    = mode
        self._slots: List[Optional[str]] = [None] * total_slots
        self._lock   = threading.Lock()
        self._next_ptr = 0

    def resize(self, n: int):
        with self._lock:
            old = self._slots[:]
            self._slots = [None] * n
            for i in range(min(n, len(old))):
                self._slots[i] = old[i]
            self.total = n

    def allocate(self, uid: str) -> int:
        with self._lock:
            free = [i for i, s in enumerate(self._slots) if s is None]
            if not free:
                return -1
            if self.mode == MemFitMode.BEST:
                idx = free[0]
            elif self.mode == MemFitMode.WORST:
                idx = free[-1]
            else:
                ordered = sorted(free, key=lambda i: (i < self._next_ptr, i))
                idx = ordered[0]
                self._next_ptr = (idx + 1) % self.total
            self._slots[idx] = uid
            return idx

    def free(self, uid: str):
        with self._lock:
            for i, s in enumerate(self._slots):
                if s == uid:
                    self._slots[i] = None
                    return

    def snapshot(self) -> List[Optional[str]]:
        with self._lock:
            return self._slots[:]

# ── Week 12/13 — Disk Scheduler ───────────────────────────────────────────────
class DiskScheduler:
    def __init__(self, tracks: int = DISK_TRACKS, mode: DiskSchedMode = DiskSchedMode.SCAN):
        self.tracks     = tracks
        self.mode       = mode
        self.head       = 0
        self._direction = 1
        self._requests: List[int] = []
        self._served:   List[int] = []
        self._lock      = threading.Lock()

    def add_request(self, track: int):
        with self._lock:
            self._requests.append(max(0, min(self.tracks - 1, track)))

    def step(self) -> Optional[int]:
        with self._lock:
            if not self._requests:
                return None
            if self.mode == DiskSchedMode.FCFS:
                nxt = self._requests.pop(0)
            elif self.mode == DiskSchedMode.SCAN:
                nxt = self._scan_next()
            elif self.mode == DiskSchedMode.CSCAN:
                nxt = self._cscan_next()
            else:
                nxt = self._look_next()
            self.head = nxt
            self._served.append(nxt)
            if len(self._served) > 40:
                self._served = self._served[-40:]
            return nxt

    def _scan_next(self) -> int:
        ahead = [r for r in self._requests if (r - self.head) * self._direction >= 0]
        if not ahead:
            self._direction *= -1
            ahead = self._requests[:]
        nxt = min(ahead, key=lambda r: abs(r - self.head))
        self._requests.remove(nxt)
        return nxt

    def _cscan_next(self) -> int:
        ahead = [r for r in self._requests if r >= self.head]
        if not ahead:
            if self._requests:
                nxt = min(self._requests)
                self._requests.remove(nxt)
                return nxt
            return self.head
        nxt = min(ahead)
        self._requests.remove(nxt)
        return nxt

    def _look_next(self) -> int:
        ahead = [r for r in self._requests if (r - self.head) * self._direction >= 0]
        if not ahead:
            self._direction *= -1
            ahead = self._requests[:]
        nxt = min(ahead, key=lambda r: abs(r - self.head))
        self._requests.remove(nxt)
        return nxt

    def snapshot(self) -> Tuple[int, List[int], List[int]]:
        with self._lock:
            return self.head, self._requests[:], self._served[:]

# ── Week 9 — Banker's Algorithm ───────────────────────────────────────────────
def bankers_safe(available: int, tasks: List[DownloadTask]) -> Tuple[bool, str]:
    """
    Simplified Banker's safety check for download slot allocation.
    Safe if: allocating one slot still leaves enough future slots for all
    currently-running tasks to eventually finish and release their slots.
    Special case: if nothing is running, always safe to start — otherwise
    the system deadlocks with slots=1.
    """
    running = [t for t in tasks if t.state == DLState.RUNNING]
    queued  = [t for t in tasks if t.state == DLState.QUEUED]
    if available <= 0:
        return False, "No free slots"
    # If nothing is running yet, always safe to allocate — no circular wait possible
    if not running:
        return True, "Safe state (no running tasks)"
    # After allocating one slot, how many will eventually become free?
    # Each running task will finish and release its slot.
    future_slots = (available - 1) + len(running)
    # We need at least enough future slots so every queued task can eventually start
    remaining_queued = len(queued) - 1  # -1 because we're about to start one
    if future_slots >= remaining_queued:
        return True, "Safe state"
    return False, f"Unsafe: {future_slots} future slots for {remaining_queued} remaining queued"

# ══════════════════════════════════════════════════════════════════════════════
#  DOWNLOAD ENGINE
# ══════════════════════════════════════════════════════════════════════════════
class DownloadEngine:
    def __init__(self, sched_mode=None):
        os.makedirs(DOWNLOAD_DIR, exist_ok=True)
        self.max_concurrent  = MAX_CONCURRENT
        self._semaphore      = threading.Semaphore(self.max_concurrent)
        self._rw_lock        = RWLock()
        self._tasks: Dict[str, DownloadTask] = {}
        self._clip_buffer: queue.Queue = queue.Queue(maxsize=CLIP_BUF_MAX)
        self._log:   List[str] = []
        self._stop   = threading.Event()
        self.sched_mode: SchedMode = sched_mode or SchedMode.PRIORITY
        self._rr_quantum  = RR_QUANTUM_SEC
        self._rr_enabled  = (self.sched_mode == SchedMode.RR)
        self._rr_index    = 0
        self.mem_fit_mode: MemFitMode = MemFitMode.BEST
        self._allocator   = SlotAllocator(self.max_concurrent, self.mem_fit_mode)
        self.disk_mode: DiskSchedMode = DiskSchedMode.SCAN
        self.disk         = DiskScheduler(DISK_TRACKS, self.disk_mode)
        self._clip_gui_cb = None
        self._stats: Dict[str, dict] = {}
        self._context_switches: int  = 0

        threading.Thread(target=self._dispatch_loop,  daemon=True, name="dispatcher").start()
        threading.Thread(target=self._rr_loop,        daemon=True, name="rr-scheduler").start()
        threading.Thread(target=self._disk_step_loop, daemon=True, name="disk-sched").start()
        threading.Thread(target=self._clip_consumer,  daemon=True, name="clip-consumer").start()

    # ── Session persistence ───────────────────────────────────────────────────
    def save_session(self):
        saveable_states = {DLState.QUEUED, DLState.RUNNING, DLState.PAUSED, DLState.FAILED}
        self._rw_lock.acquire_read()
        tasks = [t for t in self._tasks.values() if t.state in saveable_states]
        self._rw_lock.release_read()
        data = []
        for t in tasks:
            data.append({
                "uid":         t.uid,
                "url":         t.url,
                "filename":    t.filename,
                "priority":    t.priority.name,
                "downloaded":  t.downloaded,
                "total_size":  t.total_size,
                "arrival_time": t.arrival_time,
            })
        try:
            os.makedirs(DOWNLOAD_DIR, exist_ok=True)
            with open(SESSION_FILE, "w") as f:
                json.dump({"sched_mode": self.sched_mode.value, "tasks": data}, f, indent=2)
        except Exception:
            pass

    @staticmethod
    def load_session():
        try:
            with open(SESSION_FILE) as f:
                return json.load(f)
        except Exception:
            return {}

    @staticmethod
    def clear_session():
        try:
            os.remove(SESSION_FILE)
        except Exception:
            pass

    def restore_session(self, session: dict):
        for t_data in session.get("tasks", []):
            try:
                pri = Priority[t_data.get("priority", "NORMAL")]
            except KeyError:
                pri = Priority.NORMAL
            uid  = t_data["uid"]
            task = DownloadTask(
                uid=uid,
                url=t_data["url"],
                filename=t_data["filename"],
                priority=pri,
                state=DLState.QUEUED,
                total_size=t_data.get("total_size", 0),
                downloaded=t_data.get("downloaded", 0),
                arrival_time=t_data.get("arrival_time", time.time()),
            )
            self._rw_lock.acquire_write()
            self._tasks[uid] = task
            self._stats[uid] = {"arrival": task.arrival_time, "start": None,
                                 "finish": None, "wait": 0.0, "turnaround": 0.0}
            self._rw_lock.release_write()
            self._log_event(f"RESTORE [{uid}] '{task.filename}' ({_fmt_size(task.downloaded)} done)")

    def set_slots(self, n: int):
        n = max(1, n)
        diff = n - self.max_concurrent
        self.max_concurrent = n
        self._allocator.resize(n)
        if diff > 0:
            for _ in range(diff):
                self._semaphore.release()
        self._log_event(f"SLOTS   max_concurrent -> {n}")

    def add(self, url: str, priority: Priority = Priority.NORMAL, filename: str = "", yt_format: str = "") -> str:
        uid  = _next_uid()
        name = filename or self._guess_filename(url)
        fmt  = yt_format or "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
        task = DownloadTask(uid=uid, url=url, filename=name, priority=priority, yt_format=fmt)
        # Resolve file size immediately via HEAD request so that size-based
        # scheduling algorithms (SJF, SRTF, LJF, LRTF) always have correct
        # size information before the first dispatch decision — regardless of
        # how fast the previous download finishes.
        # YouTube URLs: skip HEAD (they don't serve direct content-length).
        if _is_youtube(url):
            self._log_event(f"YT-URL  [{uid}] detected — skipping HEAD probe")
        else:
            try:
                _head = (requests.head if REQUESTS else None)
                if _head:
                    _resp = _head(url, timeout=5, headers={"User-Agent": "PyDM/1.0"})
                    _size = int(_resp.headers.get("content-length", 0))
                else:
                    _req  = urllib.request.Request(url, method="HEAD",
                                                   headers={"User-Agent": "PyDM/1.0"})
                    with urllib.request.urlopen(_req, timeout=5) as _resp:
                        _size = int(_resp.headers.get("Content-Length", 0))
                if _size > 0:
                    task.total_size = _size
                    self._log_event(f"PROBE   [{uid}] size at queue time: {_fmt_size(_size)}")
            except Exception:
                pass  # size stays 0; graceful fallback, size will be set when download starts
        self._rw_lock.acquire_write()
        self._tasks[uid] = task
        self._stats[uid] = {"arrival": task.arrival_time, "start": None,
                             "finish": None, "wait": 0.0, "turnaround": 0.0}
        self._rw_lock.release_write()
        self._log_event(f"QUEUED  [{uid}] '{name}' | {priority.name} | sched={self.sched_mode.value}")
        return uid

    def enqueue_clip_url(self, url: str):
        try:
            self._clip_buffer.put_nowait(url)
            self._log_event(f"CLIPBUF [{url[:40]}] -> buf ({self._clip_buffer.qsize()}/{CLIP_BUF_MAX})")
        except queue.Full:
            self._log_event("CLIPBUF buffer full — URL dropped")

    def pause(self, uid: str):
        task = self._get(uid)
        if task and task.state == DLState.RUNNING:
            task.pause_event.clear()
            task.state = DLState.PAUSED
            self._log_event(f"PAUSED  [{uid}]")

    def resume(self, uid: str):
        task = self._get(uid)
        if task and task.state == DLState.PAUSED:
            task.pause_event.set()
            task.state = DLState.RUNNING
            self._log_event(f"RESUMED [{uid}]")

    def cancel(self, uid: str):
        task = self._get(uid)
        if task and task.state in (DLState.RUNNING, DLState.PAUSED, DLState.QUEUED):
            task.cancel_event.set()
            task.pause_event.set()
            task.state = DLState.CANCELLED
            self._allocator.free(uid)
            self._log_event(f"CANCEL  [{uid}]")

    def remove(self, uid: str):
        """Remove a finished/cancelled/failed task from the list entirely."""
        task = self._get(uid)
        if task is None:
            return
        # Cancel it first if still active
        if task.state in (DLState.RUNNING, DLState.PAUSED, DLState.QUEUED):
            self.cancel(uid)
        self._rw_lock.acquire_write()
        self._tasks.pop(uid, None)
        self._stats.pop(uid, None)
        self._rw_lock.release_write()
        self._log_event(f"REMOVE  [{uid}] '{task.filename}'")

    def set_priority(self, uid: str, priority: Priority):
        task = self._get(uid)
        if task and task.state == DLState.QUEUED:
            task.priority = priority
            self._log_event(f"REPRIO  [{uid}] -> {priority.name}")

    def set_sched_mode(self, mode: SchedMode):
        self.sched_mode  = mode
        self._rr_enabled = (mode == SchedMode.RR)
        self._log_event(f"SCHED   mode -> {mode.value}")

    def set_rr_quantum(self, sec: int):
        self._rr_quantum = max(1, sec)
        self._log_event(f"RR      quantum -> {self._rr_quantum}s")

    def set_mem_fit(self, mode: MemFitMode):
        self.mem_fit_mode    = mode
        self._allocator.mode = mode
        self._log_event(f"MEMFIT  -> {mode.value}")

    def set_disk_mode(self, mode: DiskSchedMode):
        self.disk_mode = mode
        self.disk.mode = mode
        self._log_event(f"DISK    -> {mode.value}")

    def snapshot(self) -> List[DownloadTask]:
        self._rw_lock.acquire_read()
        result = list(self._tasks.values())
        self._rw_lock.release_read()
        return result

    def slot_snapshot(self) -> List[Optional[str]]:
        return self._allocator.snapshot()

    def stats_snapshot(self) -> dict:
        return dict(self._stats)

    def context_switches(self) -> int:
        return self._context_switches

    def clip_buffer_size(self) -> int:
        return self._clip_buffer.qsize()

    def log(self, n=60) -> List[str]:
        return self._log[-n:]

    def stop(self):
        self._stop.set()

    def _clip_consumer(self):
        while not self._stop.is_set():
            try:
                url = self._clip_buffer.get(timeout=1.0)
                self._log_event(f"CONSUME [{url[:40]}] <- buffer")
                if self._clip_gui_cb:
                    self._clip_gui_cb(url)
            except queue.Empty:
                continue

    def _dispatch_loop(self):
        while not self._stop.is_set():
            time.sleep(0.4)
            self._preempt_for_srtf()   # no-op unless SRTF/LRTF mode
            queued = self._get_queued_sorted()
            if not queued:
                continue

            # ── Round Robin: start ALL queued tasks immediately (paused).
            # The semaphore/slot limit is bypassed — RR loop controls who
            # actually downloads via pause_event. This ensures every task
            # enters the rotation pool regardless of slot count.
            if self.sched_mode == SchedMode.RR:
                for t in queued:
                    if t.cancel_event.is_set():
                        continue
                    slot_idx = self._allocator.allocate(t.uid)
                    if slot_idx == -1:
                        # Resize allocator to fit if needed
                        self._allocator.resize(len(self._tasks))
                        slot_idx = self._allocator.allocate(t.uid)
                        if slot_idx == -1:
                            continue
                    t.state = DLState.PAUSED      # starts paused; RR loop activates one
                    t.pause_event.clear()
                    if t.started_at is None:
                        t.started_at = time.time()
                    t.slots_held = 1
                    self._context_switches += 1
                    if t.uid in self._stats:
                        self._stats[t.uid]["start"] = t.started_at
                        self._stats[t.uid]["wait"]  = round(
                            t.started_at - self._stats[t.uid]["arrival"], 2)
                    thread = threading.Thread(target=self._download_worker, args=(t,),
                                             daemon=True, name=f"dl-{t.uid}")
                    t.thread = thread
                    thread.start()
                    self._log_event(f"RR-INIT [{t.uid}] '{t.filename}' -> slot {slot_idx} (paused, awaiting quantum)")
                continue

            # ── All other algorithms: respect slot/semaphore limits ──────────
            task = queued[0]
            available = sum(1 for s in self._allocator.snapshot() if s is None)
            if available == 0:
                continue
            safe, reason = bankers_safe(available, self.snapshot())
            if not safe:
                self._log_event(f"BANKER  UNSAFE — holding [{task.uid}]: {reason}")
                continue
            slot_idx = self._allocator.allocate(task.uid)
            if slot_idx == -1:
                continue
            self._log_event(f"MEMFIT  [{task.uid}] -> slot {slot_idx} ({self._allocator.mode.value})")
            self._semaphore.acquire()
            if task.cancel_event.is_set():
                self._semaphore.release()
                self._allocator.free(task.uid)
                continue
            task.state      = DLState.RUNNING
            if task.started_at is None:   # first time starting
                task.started_at = time.time()
            task.slots_held = 1
            self._context_switches += 1
            if task.uid in self._stats:
                self._stats[task.uid]["start"] = task.started_at
                self._stats[task.uid]["wait"]  = round(
                    task.started_at - self._stats[task.uid]["arrival"], 2)
            t = threading.Thread(target=self._download_worker, args=(task,),
                                 daemon=True, name=f"dl-{task.uid}")
            task.thread = t
            t.start()
            self._log_event(f"STARTED [{task.uid}] '{task.filename}' thread={t.name}")

    def _get_queued_sorted(self) -> List[DownloadTask]:
        self._rw_lock.acquire_read()
        queued = [t for t in self._tasks.values() if t.state == DLState.QUEUED]
        self._rw_lock.release_read()
        if self.sched_mode == SchedMode.FCFS:
            queued.sort(key=lambda t: t.arrival_time)
        elif self.sched_mode in (SchedMode.SJF, SchedMode.SRTF):
            # Unknown size (0) treated as infinity so they sort last —
            # size is now resolved via HEAD in add(), so this is only a
            # safety fallback for servers that don't return Content-Length.
            queued.sort(key=lambda t: t.total_size if t.total_size > 0 else float('inf'))
        elif self.sched_mode == SchedMode.LJF:
            queued.sort(key=lambda t: -(t.total_size if t.total_size else 0))
        elif self.sched_mode == SchedMode.LRTF:
            queued.sort(key=lambda t: -(t.total_size - t.downloaded) if t.total_size else 0)
        else:  # PRIORITY (and default)
            queued.sort(key=lambda t: t.priority.value)
        return queued

    def _preempt_for_srtf(self):
        """SRTF/LRTF: preempt a running task if a better-priority queued task exists.
        SRTF — preempt the task with most remaining bytes if a shorter queued task exists.
        LRTF — preempt the task with least remaining bytes if a longer queued task exists.
        Preempted task is set back to QUEUED (not PAUSED) so the dispatcher picks it up
        again once the winning task finishes."""
        if self.sched_mode not in (SchedMode.SRTF, SchedMode.LRTF):
            return
        self._rw_lock.acquire_read()
        running = [t for t in self._tasks.values()
                   if t.state == DLState.RUNNING and t.total_size > 0]
        queued  = [t for t in self._tasks.values()
                   if t.state == DLState.QUEUED]
        self._rw_lock.release_read()
        if not running or not queued:
            return

        def remaining(t):
            return t.total_size - t.downloaded if t.total_size > 0 else 0

        if self.sched_mode == SchedMode.SRTF:
            # Preempt running task with MOST remaining if a SHORTER queued task exists
            worst_running = max(running, key=remaining)
            best_queued   = min(queued,  key=remaining)
            should_preempt = remaining(best_queued) < remaining(worst_running)
        else:  # LRTF
            # Preempt running task with LEAST remaining if a LONGER queued task exists
            worst_running = min(running, key=remaining)
            best_queued   = max(queued,  key=lambda t: t.total_size if t.total_size > 0 else 0)
            should_preempt = (best_queued.total_size > 0 and
                              remaining(best_queued) > remaining(worst_running))

        if should_preempt:
            wr_remaining = remaining(worst_running)
            bq_remaining = remaining(best_queued)
            algo = "SRTF" if self.sched_mode == SchedMode.SRTF else "LRTF"
            worst_running.pause_event.clear()
            worst_running.state      = DLState.QUEUED   # QUEUED so dispatcher resumes it later
            worst_running.slots_held = 0
            self._allocator.free(worst_running.uid)
            self._semaphore.release()
            self._log_event(
                f"{algo}    preempt [{worst_running.uid}] "
                f"({_fmt_size(wr_remaining)} left) → [{best_queued.uid}] "
                f"({_fmt_size(bq_remaining) if best_queued.total_size else '?'} left)"
            )

    def _rr_loop(self):
        while not self._stop.is_set():
            time.sleep(self._rr_quantum)
            if not self._rr_enabled:
                continue
            self._rw_lock.acquire_read()
            # Include PAUSED tasks too — they are part of the RR pool
            active = [t for t in self._tasks.values()
                      if t.state in (DLState.RUNNING, DLState.PAUSED)]
            self._rw_lock.release_read()
            if len(active) <= 1:
                # Only one task — make sure it is running (it may have been paused
                # by a previous RR tick when there were more tasks)
                if active and active[0].state == DLState.PAUSED:
                    active[0].pause_event.set()
                    active[0].state = DLState.RUNNING
                continue
            # Advance the round-robin pointer
            self._rr_index = (self._rr_index + 1) % len(active)
            next_uid = active[self._rr_index].uid
            for t in active:
                if t.uid == next_uid:
                    # Resume the chosen task
                    t.pause_event.set()
                    t.state = DLState.RUNNING
                else:
                    # Pause everyone else
                    t.pause_event.clear()
                    t.state = DLState.PAUSED
            self._log_event(f"RR      [{next_uid}] active for {self._rr_quantum}s")

    def _disk_step_loop(self):
        while not self._stop.is_set():
            time.sleep(0.5)
            self._rw_lock.acquire_read()
            running = [t for t in self._tasks.values() if t.state == DLState.RUNNING]
            self._rw_lock.release_read()
            for t in running:
                if t.total_size:
                    track = int((t.downloaded / t.total_size) * (DISK_TRACKS - 1))
                    if track != t.last_chunk_offset:
                        self.disk.add_request(track)
                        t.last_chunk_offset = track
            self.disk.step()

    def _download_worker(self, task: DownloadTask):
        try:
            if _is_youtube(task.url):
                self._do_yt_download(task)
            else:
                self._do_download(task)
        except Exception as e:
            if not task.cancel_event.is_set():
                task.error = str(e)
                if task.retries < RETRY_LIMIT:
                    task.retries += 1
                    task.state      = DLState.QUEUED
                    task.started_at = None   # reset so wait-time stat is recalculated correctly
                    self._log_event(f"RETRY   [{task.uid}] attempt {task.retries}/{RETRY_LIMIT}")
                else:
                    task.state = DLState.FAILED
                    self._log_event(f"FAILED  [{task.uid}] {e}")
        finally:
            # slots_held is set to 0 by SRTF/LRTF preemption when it releases early.
            # Only release here if we still hold the slot (normal completion path).
            # In RR mode the semaphore was never acquired, so only free the allocator slot.
            if task.slots_held > 0:
                if self.sched_mode != SchedMode.RR:
                    self._semaphore.release()
                self._allocator.free(task.uid)
                task.slots_held = 0

    def _do_yt_download(self, task: DownloadTask):
        """Download a YouTube (or yt-dlp-supported) URL."""
        if not YTDLP:
            raise RuntimeError(
                "yt-dlp is not installed. Run:  pip install yt-dlp"
            )
        os.makedirs(DOWNLOAD_DIR, exist_ok=True)

        def _progress_hook(d):
            if task.cancel_event.is_set():
                raise Exception("Cancelled")
            task.pause_event.wait()
            if d["status"] == "downloading":
                task.downloaded  = d.get("downloaded_bytes", 0)
                task.total_size  = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                task.speed_bps   = d.get("speed") or 0.0
                task.eta_sec     = d.get("eta") or 0.0
            elif d["status"] == "finished":
                # yt-dlp may post-process (merge audio+video); keep progress visible
                task.speed_bps = 0.0
                task.eta_sec   = 0.0

        ydl_opts = {
            "outtmpl":         os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s"),
            "progress_hooks":  [_progress_hook],
            "quiet":           True,
            "no_warnings":     True,
            "format":          task.yt_format,
            "merge_output_format": "mp4",
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(task.url, download=False)
            title = info.get("title", "yt_download")
            safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
            task.filename = safe_title + ".mp4"
            task.total_size = info.get("filesize") or info.get("filesize_approx") or 0
            self._log_event(f"YT      [{task.uid}] '{title}'")
            ydl.download([task.url])

        task.state       = DLState.DONE
        task.finished_at = time.time()
        task.speed_bps   = 0
        if task.uid in self._stats:
            arr = self._stats[task.uid]["arrival"]
            self._stats[task.uid]["finish"]     = task.finished_at
            self._stats[task.uid]["turnaround"] = round(task.finished_at - arr, 2)
        self._log_event(f"DONE    [{task.uid}] (YT) '{task.filename}' in {task.elapsed}s")

    def _do_download(self, task: DownloadTask):
        tmp_path   = os.path.join(DOWNLOAD_DIR, task.filename + TEMP_SUFFIX)
        final_path = os.path.join(DOWNLOAD_DIR, task.filename)
        if os.path.exists(final_path):
            base, ext  = os.path.splitext(task.filename)
            task.filename = f"{base}_{task.uid}{ext}"
            final_path    = os.path.join(DOWNLOAD_DIR, task.filename)
        headers     = {"User-Agent": "PyDM/1.0"}
        resume_from = 0
        if os.path.exists(tmp_path):
            resume_from = os.path.getsize(tmp_path)
            if resume_from > 0:
                headers["Range"] = f"bytes={resume_from}-"
                self._log_event(f"RESUME  [{task.uid}] from byte {resume_from}")

        if REQUESTS:
            resp  = requests.get(task.url, headers=headers, stream=True, timeout=30)
            total = int(resp.headers.get("content-length", 0)) + resume_from
            task.total_size = total
            mode  = "ab" if resume_from else "wb"
            speed_window: List[tuple] = []
            bytes_written = 0
            with open(tmp_path, mode) as f:
                for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                    if task.cancel_event.is_set():
                        task.state = DLState.CANCELLED; return
                    task.pause_event.wait()
                    if chunk:
                        f.write(chunk)
                        bytes_written += len(chunk)
                        now = time.time()
                        task.downloaded = resume_from + bytes_written
                        speed_window.append((now, len(chunk)))
                        speed_window = [(t2, b) for t2, b in speed_window if now - t2 < 2.0]
                        if speed_window:
                            ew = now - speed_window[0][0] or 0.001
                            task.speed_bps = sum(b for _, b in speed_window) / ew
                            task.eta_sec   = ((task.total_size - task.downloaded) / task.speed_bps
                                              if task.speed_bps > 0 else 0)
        else:
            req = urllib.request.Request(task.url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                total = int(resp.headers.get("Content-Length", 0)) + resume_from
                task.total_size = total
                mode  = "ab" if resume_from else "wb"
                speed_window = []
                bytes_written = 0
                with open(tmp_path, mode) as f:
                    while True:
                        if task.cancel_event.is_set():
                            task.state = DLState.CANCELLED; return
                        task.pause_event.wait()
                        chunk = resp.read(CHUNK_SIZE)
                        if not chunk: break
                        f.write(chunk)
                        bytes_written += len(chunk)
                        now = time.time()
                        task.downloaded = resume_from + bytes_written
                        speed_window.append((now, len(chunk)))
                        speed_window = [(t2, b) for t2, b in speed_window if now - t2 < 2.0]
                        if speed_window:
                            ew = now - speed_window[0][0] or 0.001
                            task.speed_bps = sum(b for _, b in speed_window) / ew
                            task.eta_sec   = ((task.total_size - task.downloaded) / task.speed_bps
                                              if task.speed_bps > 0 else 0)

        os.replace(tmp_path, final_path)
        task.state       = DLState.DONE
        task.finished_at = time.time()
        task.speed_bps   = 0
        if task.uid in self._stats:
            arr = self._stats[task.uid]["arrival"]
            self._stats[task.uid]["finish"]     = task.finished_at
            self._stats[task.uid]["turnaround"] = round(task.finished_at - arr, 2)
        self._log_event(f"DONE    [{task.uid}] '{task.filename}' in {task.elapsed}s")

    def _get(self, uid: str) -> Optional[DownloadTask]:
        self._rw_lock.acquire_read()
        result = self._tasks.get(uid)
        self._rw_lock.release_read()
        return result

    def _guess_filename(self, url: str) -> str:
        parsed = urllib.parse.urlparse(url)
        name   = os.path.basename(parsed.path) or "download"
        name   = urllib.parse.unquote(name)
        if "." not in name: name += ".bin"
        return re.sub(r'[<>:"/\\|?*]', '_', name)

    def _log_event(self, msg: str):
        ts = time.strftime("%H:%M:%S")
        self._log.append(f"[{ts}] {msg}")
        if len(self._log) > 500:
            self._log = self._log[-400:]

# ══════════════════════════════════════════════════════════════════════════════
#  CLIPBOARD WATCHER  (Producer — Week 10)
# ══════════════════════════════════════════════════════════════════════════════
class ClipboardWatcher(threading.Thread):
    URL_PATTERN = re.compile(
        r'https?://[^\s<>"{}|\\^`\[\]]+'
        r'(?:\.zip|\.pdf|\.mp4|\.mp3|\.exe|\.iso|\.tar|\.gz|\.rar|\.7z|\.apk|'
        r'\.jpg|\.jpeg|\.png|\.gif|\.mkv|\.avi|\.mov|\.dmg|\.msi|\.deb)',
        re.IGNORECASE
    )
    def __init__(self, engine: DownloadEngine):
        super().__init__(daemon=True)
        self.engine   = engine
        self._last    = ""
        self._enabled = True

    def run(self):
        try:
            root = tk.Tk(); root.withdraw()
            while True:
                if self._enabled:
                    try:
                        clip = root.clipboard_get().strip()
                        if clip != self._last:
                            self._last = clip
                            m = self.URL_PATTERN.search(clip)
                            if m:
                                self.engine.enqueue_clip_url(m.group(0))
                    except Exception:
                        pass
                time.sleep(CLIPBOARD_POLL)
        except Exception:
            pass

    def toggle(self):
        self._enabled = not self._enabled
        return self._enabled

# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def _fmt_size(b: int) -> str:
    if b < 1024:     return f"{b} B"
    if b < 1024**2:  return f"{b/1024:.1f} KB"
    if b < 1024**3:  return f"{b/1024**2:.1f} MB"
    return f"{b/1024**3:.2f} GB"

def _fmt_speed(bps: float) -> str:
    return "—" if bps <= 0 else _fmt_size(int(bps)) + "/s"

def _fmt_eta(sec: float) -> str:
    if sec <= 0: return "—"
    m, s = divmod(int(sec), 60)
    return f"{m}m {s:02d}s" if m else f"{s}s"

# ══════════════════════════════════════════════════════════════════════════════
#  COLOR PALETTE
# ══════════════════════════════════════════════════════════════════════════════
BG      = "#1e1e2e"
BG2     = "#27273a"
BG3     = "#313145"
ACCENT  = "#89b4fa"
GREEN   = "#a6e3a1"
YELLOW  = "#f9e2af"
RED     = "#f38ba8"
MUTED   = "#6c7086"
FG      = "#cdd6f4"
FG2     = "#bac2de"
PURPLE  = "#cba6f7"
TEAL    = "#94e2d5"
ORANGE  = "#fab387"

STATE_COLOR = {
    DLState.QUEUED:    YELLOW,
    DLState.RUNNING:   GREEN,
    DLState.PAUSED:    ACCENT,
    DLState.DONE:      TEAL,
    DLState.FAILED:    RED,
    DLState.CANCELLED: MUTED,
}

DEMO_URLS = [
    ("https://proof.ovh.net/files/10Mb.dat",  "10MB_test.dat",  Priority.HIGH),
    ("https://proof.ovh.net/files/100Mb.dat", "100MB_test.dat", Priority.NORMAL),
    ("https://proof.ovh.net/files/1Gb.dat",   "1GB_test.dat",   Priority.LOW),
]

# ══════════════════════════════════════════════════════════════════════════════
#  GUI
# ══════════════════════════════════════════════════════════════════════════════
class PyDMGui:
    def __init__(self, root: tk.Tk, sched_mode: SchedMode = SchedMode.PRIORITY,
                 back_cb=None):
        self.root     = root
        self._back_cb = back_cb          # called when user exits back to menu
        self.engine   = DownloadEngine(sched_mode)
        _ENGINE_REF[0] = self.engine     # expose to API server
        # Restore any saved session that matches this algorithm
        session = DownloadEngine.load_session()
        if session.get("tasks"):
            self.engine.restore_session(session)
        DownloadEngine.clear_session()
        self._clip  = ClipboardWatcher(self.engine)
        self.engine._clip_gui_cb = self._prompt_clip
        self._clip.start()
        self._alive   = True
        self._row_ids: Dict[str, str] = {}
        self._setup_window()
        self._build_ui()
        self._refresh()

    def _setup_window(self):
        algo = self.engine.sched_mode.value
        self.root.title(f"PyDM — {algo} Scheduling")
        self.root.configure(bg=BG)
        self.root.minsize(1100, 680)
        try:    self.root.state("zoomed")
        except: self.root.attributes("-zoomed", True)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.columnconfigure(1, weight=0)
        self.root.rowconfigure(1, weight=1)
        self._build_header()
        self._build_main_area()
        self._build_side_panel()
        self._build_input_bar()

    def _build_header(self):
        hdr = tk.Frame(self.root, bg=BG2, pady=8)
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew")
        hdr.columnconfigure(1, weight=1)

        tk.Label(hdr, text="PyDM", font=("Consolas", 20, "bold"),
                 fg=ACCENT, bg=BG2).grid(row=0, column=0, padx=(16, 6))

        # Algorithm badge
        algo = self.engine.sched_mode.value
        algo_frame = tk.Frame(hdr, bg=BG3, padx=8, pady=3)
        algo_frame.grid(row=0, column=1, sticky="w", padx=(0, 12))
        tk.Label(algo_frame, text="Algorithm:", fg=MUTED, bg=BG3,
                 font=("Consolas", 9)).pack(side="left")
        tk.Label(algo_frame, text=algo, fg=ACCENT, bg=BG3,
                 font=("Consolas", 10, "bold")).pack(side="left", padx=(6, 0))

        bf = tk.Frame(hdr, bg=BG2)
        bf.grid(row=0, column=2, padx=10)
        self._btn(bf, "➕ Add",     self._dlg_add,              ACCENT).pack(side="left", padx=3)
        self._btn(bf, "⬇ 10 MB",   lambda: self._queue_demo(0), GREEN ).pack(side="left", padx=2)
        self._btn(bf, "⬇ 100 MB",  lambda: self._queue_demo(1), YELLOW).pack(side="left", padx=2)
        self._btn(bf, "⬇ 1 GB",    lambda: self._queue_demo(2), ORANGE).pack(side="left", padx=2)
        self._btn(bf, "🗑 Clear Done", self._clear_done,         MUTED ).pack(side="left", padx=(8, 2))
        self._btn(bf, "📂 Folder",  self._open_dir,             MUTED ).pack(side="left", padx=2)
        if self._back_cb:
            self._btn(bf, "← Menu", self._on_close, PURPLE).pack(side="left", padx=(12, 3))

        sf = tk.Frame(hdr, bg=BG2)
        sf.grid(row=0, column=3, padx=14)
        tk.Label(sf, text="Slots:", fg=MUTED, bg=BG2, font=("Consolas", 10)).pack(side="left")
        self._slots_var = tk.IntVar(value=MAX_CONCURRENT)
        tk.Spinbox(sf, from_=1, to=10, width=3, textvariable=self._slots_var,
                   command=self._on_slots_change,
                   bg=BG3, fg=FG, insertbackground=FG, buttonbackground=BG3,
                   relief="flat", font=("Consolas", 11)).pack(side="left", padx=4)

    def _build_main_area(self):
        frame = tk.Frame(self.root, bg=BG)
        frame.grid(row=1, column=0, sticky="nsew", padx=(10, 4), pady=(6, 0))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        frame.rowconfigure(1, weight=0)
        self._build_table(frame)
        self._build_os_panels(frame)

    def _build_table(self, parent):
        frame = tk.Frame(parent, bg=BG)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
            background=BG2, foreground=FG, fieldbackground=BG2,
            rowheight=32, font=("Consolas", 10), borderwidth=0)
        style.configure("Treeview.Heading",
            background=BG3, foreground=ACCENT, font=("Consolas", 10, "bold"),
            relief="flat", padding=(6, 6))
        style.map("Treeview",
            background=[("selected", "#3d3d5c")], foreground=[("selected", ACCENT)])

        cols = ("uid", "filename", "state", "priority", "progress", "speed", "eta", "size")
        self.tree = ttk.Treeview(frame, columns=cols, show="headings",
                                 selectmode="browse", style="Treeview")
        widths = {"uid":44,"filename":200,"state":86,"priority":74,
                  "progress":210,"speed":92,"eta":76,"size":106}
        labels = {"uid":"ID","filename":"File","state":"State","priority":"Pri",
                  "progress":"Progress","speed":"Speed","eta":"ETA","size":"Size"}
        for c in cols:
            self.tree.heading(c, text=labels[c])
            self.tree.column(c, width=widths[c], minwidth=30, anchor="w")

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        self._ctx = tk.Menu(self.root, tearoff=0, bg=BG3, fg=FG,
                            activebackground=ACCENT, activeforeground=BG)
        self._ctx.add_command(label="Pause",          command=self._ctx_pause)
        self._ctx.add_command(label="Resume",         command=self._ctx_resume)
        self._ctx.add_command(label="Cancel",         command=self._ctx_cancel)
        self._ctx.add_separator()
        self._ctx.add_command(label="Remove from list", command=self._ctx_remove)
        if self.engine.sched_mode == SchedMode.PRIORITY:
            self._ctx.add_separator()
            self._ctx.add_command(label="Priority 1 (High)",   command=lambda: self._ctx_pri(Priority.HIGH))
            self._ctx.add_command(label="Priority 2 (Normal)", command=lambda: self._ctx_pri(Priority.NORMAL))
            self._ctx.add_command(label="Priority 3 (Low)",    command=lambda: self._ctx_pri(Priority.LOW))
        self.tree.bind("<Button-3>", self._show_ctx)
        self.tree.bind("<Button-2>", self._show_ctx)

        # Hide priority column in modes where it has no effect
        if self.engine.sched_mode != SchedMode.PRIORITY:
            self.tree.column("priority", width=0, minwidth=0)
            self.tree.heading("priority", text="")

    def _build_os_panels(self, parent):
        nb_frame = tk.Frame(parent, bg=BG, height=185)
        nb_frame.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        nb_frame.columnconfigure(0, weight=1)
        nb_frame.pack_propagate(False)

        style = ttk.Style()
        style.configure("OS.TNotebook",     background=BG,  borderwidth=0)
        style.configure("OS.TNotebook.Tab", background=BG3, foreground=MUTED,
                        font=("Consolas", 9, "bold"), padding=(10, 4))
        style.map("OS.TNotebook.Tab",
                  background=[("selected", BG2)],
                  foreground=[("selected", ACCENT)])

        nb = ttk.Notebook(nb_frame, style="OS.TNotebook")
        nb.pack(fill="both", expand=True)

        self._build_tab_sched(nb)
        self._build_tab_mem(nb)
        self._build_tab_disk(nb)
        self._build_tab_threads(nb)
        self._build_tab_banker(nb)
        self._build_tab_process(nb)
        self._build_tab_sync(nb)

    def _tab_frame(self, nb, title) -> tk.Frame:
        f = tk.Frame(nb, bg=BG2, padx=12, pady=8)
        nb.add(f, text=title)
        return f

    # ── Scheduler tab ─────────────────────────────────────────────────────────
    def _build_tab_sched(self, nb):
        f = self._tab_frame(nb, "  Scheduler  ")
        f.columnconfigure(4, weight=1)

        mode = self.engine.sched_mode

        tk.Label(f, text="Mode:", fg=MUTED, bg=BG2, font=("Consolas", 9)).grid(row=0, column=0, sticky="w")
        # Locked label — algorithm is fixed at startup
        tk.Label(f, text=mode.value, fg=ACCENT, bg=BG3,
                 font=("Consolas", 10, "bold"), padx=8, pady=2,
                 relief="flat").grid(row=0, column=1, padx=(4, 20), sticky="w")

        # Only show RR quantum when Round Robin is active
        if mode == SchedMode.RR:
            tk.Label(f, text="RR Quantum (s):", fg=MUTED, bg=BG2, font=("Consolas", 9)).grid(row=0, column=2, sticky="w")
            self._rr_var = tk.IntVar(value=RR_QUANTUM_SEC)
            tk.Spinbox(f, from_=2, to=60, width=4, textvariable=self._rr_var,
                       command=self._on_rr_change,
                       bg=BG3, fg=FG, insertbackground=FG, buttonbackground=BG3,
                       relief="flat", font=("Consolas", 10)).grid(row=0, column=3, padx=(4, 0), sticky="w")
        else:
            self._rr_var = tk.IntVar(value=RR_QUANTUM_SEC)

        # Only show priority selector for FCFS/Priority modes (not SJF/LJF where it's meaningless)
        size_based = mode in (SchedMode.SJF, SchedMode.SRTF, SchedMode.LJF, SchedMode.LRTF)
        if size_based:
            note = tk.Label(f, text="ℹ  Priority field is not used in size-based scheduling modes.",
                            fg=YELLOW, bg=BG2, font=("Consolas", 9))
            note.grid(row=0, column=2, columnspan=3, sticky="w")

        self._sched_var = tk.StringVar(value=mode.value)
        self._sched_info = tk.Label(f, text="", fg=FG2, bg=BG2, font=("Consolas", 9),
                                     wraplength=560, justify="left")
        self._sched_info.grid(row=1, column=0, columnspan=5, sticky="w", pady=(8, 0))
        self._update_sched_info()

    def _update_sched_info(self):
        q = self._rr_var.get() if hasattr(self, '_rr_var') else RR_QUANTUM_SEC
        tips = {
            SchedMode.PRIORITY.value: "Priority — HIGH tasks are dispatched first. Models priority-based CPU scheduling.",
            SchedMode.FCFS.value:     "FCFS — downloads dispatched strictly in arrival order. No preemption.",
            SchedMode.SJF.value:      "SJF — smallest known file size dispatched first (non-preemptive). Unknown sizes start immediately.",
            SchedMode.SRTF.value:     "SRTF — preemptive SJF. If a queued task has fewer bytes remaining than a running one, it preempts it.",
            SchedMode.LJF.value:      "LJF — largest known file dispatched first. Maximises big-file throughput.",
            SchedMode.LRTF.value:     "LRTF — task with most bytes remaining dispatched first. Re-evaluated every dispatch cycle.",
            SchedMode.RR.value:       f"Round Robin — each active download runs for {q}s then yields to the next. Adjust quantum above.",
        }
        if hasattr(self, '_sched_info'):
            self._sched_info.configure(text=tips.get(self._sched_var.get(), ""))

    # ── Memory tab ────────────────────────────────────────────────────────────
    def _build_tab_mem(self, nb):
        f = self._tab_frame(nb, "  Memory  ")
        f.columnconfigure(4, weight=1)

        tk.Label(f, text="Fit Mode:", fg=MUTED, bg=BG2, font=("Consolas", 9)).grid(row=0, column=0, sticky="w")
        self._mem_var = tk.StringVar(value=MemFitMode.BEST.value)
        om2 = tk.OptionMenu(f, self._mem_var, *[m.value for m in MemFitMode], command=self._on_mem_change)
        om2.configure(bg=BG3, fg=FG, activebackground=BG3, activeforeground=ACCENT,
                      highlightthickness=0, relief="flat", font=("Consolas", 9))
        om2["menu"].configure(bg=BG3, fg=FG, activebackground=ACCENT, activeforeground=BG)
        om2.grid(row=0, column=1, padx=(4, 24), sticky="w")

        tk.Label(f, text="Slot Map:", fg=MUTED, bg=BG2, font=("Consolas", 9)).grid(row=0, column=2, sticky="w", padx=(0,6))
        self._slot_canvas = tk.Canvas(f, bg=BG2, height=26, width=300, highlightthickness=0)
        self._slot_canvas.grid(row=0, column=3, sticky="w")

        self._mem_info = tk.Label(f, text="", fg=FG2, bg=BG2, font=("Consolas", 9), justify="left")
        self._mem_info.grid(row=1, column=0, columnspan=5, sticky="w", pady=(8, 0))

    def _draw_slot_map(self):
        c = self._slot_canvas
        c.delete("all")
        slots = self.engine.slot_snapshot()
        n  = max(len(slots), 1)
        W, H = 300, 24
        sw = W // n
        for i, uid in enumerate(slots):
            x0 = i * sw + 2
            x1 = x0 + sw - 4
            color = GREEN if uid else BG3
            c.create_rectangle(x0, 3, x1, H - 3, fill=color, outline="")
            if uid:
                c.create_text((x0 + x1) // 2, H // 2, text=uid, fill=BG,
                               font=("Consolas", 8, "bold"))
        tips = {"Best Fit": "Best Fit — allocates the lowest-index free slot.",
                "Worst Fit": "Worst Fit — allocates the highest-index free slot.",
                "Next Fit": "Next Fit — continues from the position of the last allocation."}
        if hasattr(self, '_mem_info'):
            self._mem_info.configure(text=tips.get(self._mem_var.get(), ""))

    # ── Disk tab ──────────────────────────────────────────────────────────────
    def _build_tab_disk(self, nb):
        f = self._tab_frame(nb, "  Disk  ")
        f.columnconfigure(4, weight=1)

        tk.Label(f, text="Algorithm:", fg=MUTED, bg=BG2, font=("Consolas", 9)).grid(row=0, column=0, sticky="w")
        self._disk_var = tk.StringVar(value=DiskSchedMode.SCAN.value)
        om3 = tk.OptionMenu(f, self._disk_var, *[m.value for m in DiskSchedMode], command=self._on_disk_change)
        om3.configure(bg=BG3, fg=FG, activebackground=BG3, activeforeground=ACCENT,
                      highlightthickness=0, relief="flat", font=("Consolas", 9))
        om3["menu"].configure(bg=BG3, fg=FG, activebackground=ACCENT, activeforeground=BG)
        om3.grid(row=0, column=1, padx=(4, 20), sticky="w")

        tk.Label(f, text="Head:", fg=MUTED, bg=BG2, font=("Consolas", 9)).grid(row=0, column=2, sticky="w", padx=(0,4))
        self._disk_head_lbl = tk.Label(f, text="0", fg=TEAL, bg=BG2, font=("Consolas", 9, "bold"), width=4)
        self._disk_head_lbl.grid(row=0, column=3, sticky="w")

        self._disk_canvas = tk.Canvas(f, bg=BG2, height=28, width=500, highlightthickness=0)
        self._disk_canvas.grid(row=1, column=0, columnspan=5, sticky="ew", pady=(8, 0))

        disk_tips = {
            DiskSchedMode.FCFS.value:  "FCFS — chunk requests served in arrival order.",
            DiskSchedMode.SCAN.value:  "SCAN — head sweeps back and forth (elevator algorithm).",
            DiskSchedMode.CSCAN.value: "C-SCAN — one-directional sweep; jumps back to track 0.",
            DiskSchedMode.LOOK.value:  "LOOK — like SCAN but reverses only at the last pending request.",
        }
        self._disk_info = tk.Label(f, text=disk_tips[DiskSchedMode.SCAN.value],
                                    fg=FG2, bg=BG2, font=("Consolas", 9))
        self._disk_info.grid(row=2, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _draw_disk_viz(self):
        head, pending, served = self.engine.disk.snapshot()
        c = self._disk_canvas
        c.delete("all")
        W, H = 500, 26
        c.create_rectangle(0, H//2-2, W, H//2+2, fill=BG3, outline="")
        def tx(t): return int(t / DISK_TRACKS * (W - 4)) + 2
        for t in served[-20:]:
            x = tx(t)
            c.create_oval(x-3, H//2-3, x+3, H//2+3, fill=MUTED, outline="")
        for t in pending:
            x = tx(t)
            c.create_oval(x-4, H//2-4, x+4, H//2+4, fill=ORANGE, outline="")
        hx = tx(head)
        c.create_polygon(hx, 2, hx-6, H-2, hx+6, H-2, fill=TEAL, outline="")
        self._disk_head_lbl.configure(text=str(head))

    # ── Threads tab ───────────────────────────────────────────────────────────
    def _build_tab_threads(self, nb):
        f = self._tab_frame(nb, "  Threads  ")
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self._thread_text = tk.Text(f, bg=BG2, fg=FG2, font=("Consolas", 9),
                                     height=7, relief="flat", state="disabled", wrap="none")
        self._thread_text.pack(fill="both", expand=True)

    def _refresh_thread_panel(self):
        tasks = self.engine.snapshot()
        sys_names = {"dispatcher", "rr-scheduler", "disk-sched", "clip-consumer"}
        lines = [f"  {'THREAD':<22} {'STATUS':<8} NOTE", "  " + "─" * 52]
        for t in threading.enumerate():
            if t.name in sys_names:
                lines.append(f"  {t.name:<22} {'alive':<8} system daemon")
        for task in tasks:
            if task.thread:
                st = "alive" if task.thread.is_alive() else "done"
                lines.append(f"  {task.thread.name:<22} {st:<8} [{task.state.value}] {task.filename[:22]}")
        self._thread_text.configure(state="normal")
        self._thread_text.delete("1.0", "end")
        self._thread_text.insert("end", "\n".join(lines))
        self._thread_text.configure(state="disabled")

    # ── Banker tab ────────────────────────────────────────────────────────────
    def _build_tab_banker(self, nb):
        f = self._tab_frame(nb, "  Banker  ")
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self._banker_text = tk.Text(f, bg=BG2, fg=FG2, font=("Consolas", 9),
                                     height=7, relief="flat", state="disabled", wrap="none")
        self._banker_text.pack(fill="both", expand=True)

    def _refresh_banker_panel(self):
        tasks     = self.engine.snapshot()
        available = sum(1 for s in self.engine.slot_snapshot() if s is None)
        running   = [t for t in tasks if t.state == DLState.RUNNING]
        queued    = [t for t in tasks if t.state == DLState.QUEUED]
        safe, reason = bankers_safe(available + 1, tasks)
        lines = [
            f"  {'Resource':<28} Value",
            "  " + "─" * 38,
            f"  {'Total slots':<28} {self.engine.max_concurrent}",
            f"  {'Allocated (running)':<28} {len(running)}",
            f"  {'Available':<28} {available}",
            f"  {'Waiting (queued)':<28} {len(queued)}",
            "",
            f"  Banker state:  {'SAFE' if safe else 'UNSAFE'}  — {reason}",
        ]
        self._banker_text.configure(state="normal")
        self._banker_text.delete("1.0", "end")
        self._banker_text.insert("end", "\n".join(lines))
        # colour the safe/unsafe line
        content = "\n".join(lines)
        idx = content.count("\n", 0, content.find("Banker state"))
        line_no = f"{idx + 1}.0"
        self._banker_text.tag_configure("safe",   foreground=GREEN)
        self._banker_text.tag_configure("unsafe", foreground=RED)
        tag = "safe" if safe else "unsafe"
        self._banker_text.tag_add(tag, f"{idx+1}.0", f"{idx+1}.end")
        self._banker_text.configure(state="disabled")

    # ── Process Lifecycle tab (Week 4) ──────────────────────────────────────────
    def _build_tab_process(self, nb):
        f = self._tab_frame(nb, "  Process  ")
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self._proc_text = tk.Text(f, bg=BG2, fg=FG2, font=("Consolas", 9),
                                   height=7, relief="flat", state="disabled", wrap="none")
        self._proc_text.pack(fill="both", expand=True)
        self._proc_text.tag_configure("hdr",     foreground=ACCENT)
        self._proc_text.tag_configure("running", foreground=GREEN)
        self._proc_text.tag_configure("paused",  foreground=ACCENT)
        self._proc_text.tag_configure("done",    foreground=TEAL)
        self._proc_text.tag_configure("queued",  foreground=YELLOW)
        self._proc_text.tag_configure("failed",  foreground=RED)
        self._proc_text.tag_configure("dim",     foreground=MUTED)

    def _refresh_process_tab(self):
        tasks  = self.engine.snapshot()
        stats  = self.engine.stats_snapshot()
        lines  = []   # list of (text, tag)
        hdr = "  {:<5} {:<22} {:<10} {:<10} {:<14} {}\n".format(
            "ID","File","State","Wait(s)","Turnaround(s)","Elapsed(s)")
        lines.append((hdr, "hdr"))
        lines.append(("  " + "\u2500" * 72 + "\n", "dim"))
        for t in tasks:
            s   = stats.get(t.uid, {})
            wt  = "{:.1f}".format(s.get("wait", 0)) if s.get("wait") else "\u2014"
            ta  = "{:.1f}".format(s.get("turnaround", 0)) if s.get("turnaround") else "\u2014"
            el  = "{:.1f}".format(t.elapsed) if t.elapsed else "\u2014"
            tag = t.state.value.lower() if t.state.value.lower() in ("running","paused","done","queued","failed") else "dim"
            line = "  {:<5} {:<22} {:<10} {:<10} {:<14} {}\n".format(
                t.uid, t.filename[:22], t.state.value, wt, ta, el)
            lines.append((line, tag))
        lines.append(("\n  Lifecycle: ", "dim"))
        lines.append(("QUEUED", "queued"))
        lines.append((" \u2192 ", "dim"))
        lines.append(("RUNNING", "running"))
        lines.append((" \u2192 ", "dim"))
        lines.append(("DONE", "done"))
        lines.append(("  |  PAUSED", "paused"))
        lines.append(("  |  FAILED", "failed"))
        lines.append(("\n", "dim"))
        self._proc_text.configure(state="normal")
        self._proc_text.delete("1.0", "end")
        for text, tag in lines:
            self._proc_text.insert("end", text, tag)
        self._proc_text.configure(state="disabled")

    def _build_tab_sync(self, nb):
        f = self._tab_frame(nb, "  Sync  ")
        f.columnconfigure(0, weight=1)
        f.rowconfigure(0, weight=1)
        self._sync_text = tk.Text(f, bg=BG2, fg=FG2, font=("Consolas", 9),
                                   height=7, relief="flat", state="disabled", wrap="none")
        self._sync_text.pack(fill="both", expand=True)
        self._sync_text.tag_configure("hdr",   foreground=ACCENT)
        self._sync_text.tag_configure("val",   foreground=GREEN)
        self._sync_text.tag_configure("warn",  foreground=YELLOW)
        self._sync_text.tag_configure("dim",   foreground=MUTED)
        self._sync_text.tag_configure("label", foreground=FG2)

    def _refresh_sync_tab(self):
        tasks    = self.engine.snapshot()
        running  = [t for t in tasks if t.state == DLState.RUNNING]
        paused   = [t for t in tasks if t.state == DLState.PAUSED]
        slots    = self.engine.slot_snapshot()
        used     = sum(1 for s in slots if s is not None)
        free_s   = sum(1 for s in slots if s is None)
        cs       = self.engine.context_switches()
        buf_sz   = self.engine.clip_buffer_size()
        sem_bar  = "\u2588" * used + "\u2591" * free_s
        lines = []
        lines.append(("  Synchronisation \u2014 Week 7\n", "hdr"))
        lines.append(("  " + "\u2500" * 50 + "\n", "dim"))
        lines.append(("  Semaphore slots   : ", "label"))
        col = "val" if used < self.engine.max_concurrent else "warn"
        lines.append(("{}  ({}/{} used)\n".format(sem_bar, used, self.engine.max_concurrent), col))
        lines.append(("  Active threads    : ", "label"))
        lines.append(("{}\n".format(len(running)), "val"))
        lines.append(("  Paused threads    : ", "label"))
        lines.append(("{}  (pause_event.clear() blocking them)\n".format(len(paused)), "dim"))
        lines.append(("  Context switches  : ", "label"))
        lines.append(("{}\n".format(cs), "val"))
        lines.append(("  RW-Lock mode      : ", "label"))
        lines.append(("Reader-Writer Lock (multiple readers OR one writer)\n", "dim"))
        lines.append(("  Clip buffer       : ", "label"))
        bar = "\u2588" * buf_sz + "\u2591" * (CLIP_BUF_MAX - buf_sz)
        lines.append(("{}/{} [{}] Producer-Consumer bounded queue\n".format(buf_sz, CLIP_BUF_MAX, bar), "val"))
        lines.append(("\n  Primitives in use:\n", "dim"))
        for prim in [
            "threading.Semaphore  \u2014 limits concurrent downloads",
            "threading.Event      \u2014 pause_event / cancel_event per task",
            "threading.Lock       \u2014 slot allocator, UID counter",
            "RWLock (custom)      \u2014 task dict (multi-read / single-write)",
            "queue.Queue          \u2014 bounded clipboard buffer (Producer-Consumer)",
        ]:
            lines.append(("  \u2022 " + prim + "\n", "dim"))
        self._sync_text.configure(state="normal")
        self._sync_text.delete("1.0", "end")
        for text, tag in lines:
            self._sync_text.insert("end", text, tag)
        self._sync_text.configure(state="disabled")
    # ── Side panel (commands + log) ───────────────────────────────────────────
    def _build_side_panel(self):
        outer = tk.Frame(self.root, bg=BG2, padx=12, pady=10, width=238)
        outer.grid(row=1, column=1, sticky="nsew", padx=(0, 10), pady=(6, 0))
        outer.columnconfigure(0, weight=1)
        outer.pack_propagate(False)

        tk.Label(outer, text="Commands", fg=ACCENT, bg=BG2,
                 font=("Consolas", 10, "bold")).grid(row=0, column=0, sticky="w")
        tk.Frame(outer, bg=BG3, height=1).grid(row=1, column=0, sticky="ew", pady=(4, 6))

        is_priority = self.engine.sched_mode == SchedMode.PRIORITY
        is_rr       = self.engine.sched_mode == SchedMode.RR

        COMMANDS = [
            ("add <url>" + (" [1|2|3]" if is_priority else ""), "Queue a download"),
            ("pause / resume <uid>", "Pause or resume"),
            ("cancel <uid>",         "Cancel"),
        ]
        if is_priority:
            COMMANDS.append(("pri <uid> 1|2|3", "Change priority (1=High)"))
        COMMANDS.append(("slots <n>", "Set concurrency"))
        if is_rr:
            COMMANDS.append(("quantum <n>", "RR time slice (s)"))
        COMMANDS += [
            ("demo",  "Queue 3 test files"),
            ("open",  "Open download folder"),
            ("exit",  "Quit"),
        ]
        for i, (cmd, desc) in enumerate(COMMANDS):
            r = i * 2 + 2
            tk.Label(outer, text=cmd, fg=ACCENT, bg=BG2,
                     font=("Consolas", 8, "bold"), anchor="w").grid(row=r,   column=0, sticky="w")
            tk.Label(outer, text=f"  {desc}", fg=MUTED, bg=BG2,
                     font=("Consolas", 8), anchor="w").grid(row=r+1, column=0, sticky="w", pady=(0,3))

        tk.Frame(outer, bg=BG3, height=1).grid(row=len(COMMANDS)*2+2, column=0,
                                                sticky="ew", pady=(4, 6))
        tk.Label(outer, text="Kernel Log", fg=YELLOW, bg=BG2,
                 font=("Consolas", 9, "bold")).grid(row=len(COMMANDS)*2+3, column=0, sticky="w")
        self.log_text = tk.Text(outer, bg=BG, fg=MUTED, font=("Consolas", 8),
                                 relief="flat", state="disabled", wrap="none")
        self.log_text.grid(row=len(COMMANDS)*2+4, column=0, sticky="nsew")
        outer.rowconfigure(len(COMMANDS)*2+4, weight=1)
        sb = tk.Scrollbar(outer, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        sb.grid(row=len(COMMANDS)*2+4, column=1, sticky="ns")

    # ── Input bar ─────────────────────────────────────────────────────────────
    def _build_input_bar(self):
        bar = tk.Frame(self.root, bg=BG2, pady=7)
        bar.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        bar.columnconfigure(1, weight=1)

        tk.Label(bar, text="pydm>", fg=ACCENT, bg=BG2,
                 font=("Consolas", 12, "bold")).grid(row=0, column=0, padx=(12, 6))
        self._input_var = tk.StringVar()
        entry = tk.Entry(bar, textvariable=self._input_var,
                         bg=BG3, fg=FG, insertbackground=FG,
                         font=("Consolas", 12), relief="flat",
                         highlightthickness=1, highlightcolor=ACCENT,
                         highlightbackground=BG3)
        entry.grid(row=0, column=1, sticky="ew", ipady=4)
        entry.bind("<Return>", self._on_enter)
        entry.bind("<Up>",     self._hist_up)
        entry.bind("<Down>",   self._hist_down)
        entry.focus_set()
        self._entry    = entry
        self._history: List[str] = []
        self._hist_pos = -1

        self._status_var = tk.StringVar(value="Ready")
        tk.Label(bar, textvariable=self._status_var, fg=MUTED, bg=BG2,
                 font=("Consolas", 10)).grid(row=0, column=2, padx=12)

    # ── Refresh ───────────────────────────────────────────────────────────────
    def _refresh(self):
        # Guard: stop firing after widgets are destroyed (back-to-menu)
        if not self._alive:
            return
        try:
            self._do_refresh()
        except tk.TclError:
            return  # widgets already destroyed — silently stop
        self.root.after(500, self._refresh)

    def _do_refresh(self):
        tasks = self.engine.snapshot()
        order = {DLState.RUNNING:0, DLState.PAUSED:1, DLState.QUEUED:2,
                 DLState.DONE:3, DLState.FAILED:4, DLState.CANCELLED:5}
        tasks_sorted = sorted(tasks, key=lambda x: order.get(x.state, 9))

        existing_uids = set(self._row_ids.keys())
        seen_uids     = set()

        for task in tasks_sorted:
            seen_uids.add(task.uid)
            pct  = task.progress
            filled = int(pct / 5)
            bar  = "▓" * filled + "░" * (20 - filled)
            sz   = (f"{_fmt_size(task.downloaded)} / {_fmt_size(task.total_size)}"
                    if task.total_size else _fmt_size(task.downloaded))
            vals = (task.uid, task.filename[:30], task.state.value,
                    str(task.priority.value), f"{bar} {pct:5.1f}%",
                    _fmt_speed(task.speed_bps), _fmt_eta(task.eta_sec), sz)
            color = STATE_COLOR.get(task.state, FG)
            if task.uid in self._row_ids:
                iid = self._row_ids[task.uid]
                self.tree.item(iid, values=vals, tags=(task.state.value,))
            else:
                iid = self.tree.insert("", "end", values=vals, tags=(task.state.value,))
                self._row_ids[task.uid] = iid
            self.tree.tag_configure(task.state.value, foreground=color)

        for uid in existing_uids - seen_uids:
            self.tree.delete(self._row_ids.pop(uid))

        log_lines = self.engine.log(60)
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", "\n".join(log_lines))
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

        self._draw_slot_map()
        self._draw_disk_viz()
        self._refresh_thread_panel()
        self._refresh_banker_panel()
        self._refresh_process_tab()
        self._refresh_sync_tab()

    # ── Clipboard ─────────────────────────────────────────────────────────────
    def _prompt_clip(self, url: str):
        self.root.after(0, lambda u=url: self._do_prompt_clip(u))

    def _do_prompt_clip(self, url: str):
        ans = messagebox.askyesno("Clipboard URL detected",
                                  f"Download?\n\n{url[:80]}", parent=self.root)
        if ans:
            uid = self.engine.add(url)
            self._status(f"Queued [{uid}]", GREEN)

    # ── Input ─────────────────────────────────────────────────────────────────
    def _on_enter(self, _=None):
        line = self._input_var.get().strip()
        if not line: return
        self._history.append(line)
        self._hist_pos = -1
        self._input_var.set("")
        self._cmd(line)

    def _hist_up(self, _=None):
        if not self._history: return
        self._hist_pos = min(self._hist_pos + 1, len(self._history) - 1)
        self._input_var.set(self._history[-(self._hist_pos + 1)])
        self._entry.icursor("end")

    def _hist_down(self, _=None):
        if self._hist_pos <= 0:
            self._hist_pos = -1; self._input_var.set(""); return
        self._hist_pos -= 1
        self._input_var.set(self._history[-(self._hist_pos + 1)])
        self._entry.icursor("end")

    def _cmd(self, line: str):
        parts = line.strip().split()
        if not parts: return
        cmd, args = parts[0].lower(), parts[1:]
        is_priority = self.engine.sched_mode == SchedMode.PRIORITY
        is_rr       = self.engine.sched_mode == SchedMode.RR

        if cmd in ("exit","quit","q"):
            self._on_close()
        elif cmd == "add":
            if not args: self._status("Usage: add <url> [1|2|3]" if is_priority else "Usage: add <url>", RED); return
            if is_priority and len(args) > 1:
                pri = {1: Priority.HIGH, 2: Priority.NORMAL, 3: Priority.LOW}.get(
                    int(args[1]) if args[1].isdigit() else 0, Priority.NORMAL)
            else:
                pri = Priority.NORMAL
            uid = self.engine.add(args[0], pri)
            self._status(f"Queued [{uid}]  {args[0][:36]}", GREEN)
        elif cmd == "pause":
            if not args: self._status("Usage: pause <uid>", RED); return
            self.engine.pause(args[0]); self._status(f"Paused [{args[0]}]", ACCENT)
        elif cmd == "resume":
            if not args: self._status("Usage: resume <uid>", RED); return
            self.engine.resume(args[0]); self._status(f"Resumed [{args[0]}]", GREEN)
        elif cmd == "cancel":
            if not args: self._status("Usage: cancel <uid>", RED); return
            self.engine.cancel(args[0]); self._status(f"Cancelled [{args[0]}]", YELLOW)
        elif cmd in ("remove", "rm"):
            if not args: self._status("Usage: remove <uid>", RED); return
            self.engine.remove(args[0]); self._status(f"Removed [{args[0]}]", MUTED)
        elif cmd == "pri":
            if not is_priority: self._status("'pri' is only available in Priority scheduling mode", RED); return
            if len(args)<2: self._status("Usage: pri <uid> 1|2|3", RED); return
            p = {1: Priority.HIGH, 2: Priority.NORMAL, 3: Priority.LOW}.get(
                int(args[1]) if args[1].isdigit() else 0)
            if p: self.engine.set_priority(args[0], p); self._status(f"Pri [{args[0]}]->{args[1]}", ACCENT)
            else: self._status("Priority must be 1 (high), 2 (normal), or 3 (low)", RED)
        elif cmd == "slots":
            if not args: self._status(f"Slots: {self.engine.max_concurrent}", ACCENT); return
            try:
                n = int(args[0]); self.engine.set_slots(n)
                self._slots_var.set(n); self._status(f"Slots -> {n}", ACCENT)
            except ValueError:
                self._status("slots requires a number", RED)
        elif cmd == "rr":
            if not is_rr: self._status("'rr' is only available in Round Robin mode", RED); return
            if not args: self._status("Usage: rr on|off", RED); return
            enabled = args[0].lower() == "on"
            self.engine._rr_enabled = enabled
            self._status(f"Round Robin {'ON' if enabled else 'OFF'}", GREEN if enabled else ACCENT)
        elif cmd == "quantum":
            if not is_rr: self._status("'quantum' is only available in Round Robin mode", RED); return
            if not args: self._status(f"Quantum: {self.engine._rr_quantum}s", ACCENT); return
            try:
                n = int(args[0]); self.engine.set_rr_quantum(n)
                self._rr_var.set(n); self._update_sched_info()
                self._status(f"RR quantum -> {n}s", ACCENT)
            except ValueError:
                self._status("quantum requires a number", RED)
        elif cmd == "demo":
            self._do_demo()
        elif cmd == "open":
            self._open_dir()
        elif cmd in ("help","?"):
            self._show_help()
        else:
            self._status(f"Unknown: '{cmd}'.  Try help", RED)

    def _dlg_yt_quality(self, url: str) -> Optional[str]:
        """Show a dialog listing available YT formats; return chosen format string or None to cancel."""
        if not YTDLP:
            messagebox.showerror("yt-dlp missing", "Install yt-dlp:  pip install yt-dlp", parent=self.root)
            return None

        # Fetch formats in background so UI doesn't freeze
        dlg = tk.Toplevel(self.root)
        dlg.title("YouTube Quality")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)

        tk.Label(dlg, text="Fetching available formats…", fg=FG2, bg=BG,
                 font=("Consolas", 10)).pack(padx=24, pady=20)
        dlg.update()

        formats = []
        err_msg = [""]
        try:
            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
                info = ydl.extract_info(url, download=False)
                title = info.get("title", "")
                for f in info.get("formats", []):
                    vcodec = f.get("vcodec", "none")
                    acodec = f.get("acodec", "none")
                    height = f.get("height")
                    fps    = f.get("fps")
                    ext    = f.get("ext", "?")
                    fsize  = f.get("filesize") or f.get("filesize_approx") or 0
                    fid    = f["format_id"]
                    # Only show video+audio combined or video-only formats with height
                    if vcodec != "none" and height:
                        has_audio = acodec != "none"
                        label = (f"{height}p"
                                 + (f"@{int(fps)}fps" if fps and fps > 30 else "")
                                 + f"  [{ext}]"
                                 + ("  ✓audio" if has_audio else "  +audio")
                                 + (f"  {_fmt_size(fsize)}" if fsize else ""))
                        formats.append((fid, label, has_audio, height))
                # Sort by resolution descending
                formats.sort(key=lambda x: x[3], reverse=True)
                # Deduplicate by resolution (keep first/best per height)
                seen_h = set()
                deduped = []
                for f in formats:
                    if f[3] not in seen_h:
                        seen_h.add(f[3])
                        deduped.append(f)
                formats = deduped
        except Exception as e:
            err_msg[0] = str(e)

        # Destroy the "fetching" label
        for w in dlg.winfo_children():
            w.destroy()

        if err_msg[0]:
            tk.Label(dlg, text=f"Error: {err_msg[0][:80]}", fg=RED, bg=BG,
                     font=("Consolas", 9)).pack(padx=16, pady=12)
            tk.Button(dlg, text="Close", command=dlg.destroy,
                      bg=BG3, fg=FG, relief="flat", font=("Consolas", 10),
                      cursor="hand2").pack(pady=(0, 12))
            dlg.wait_window()
            return None

        if not formats:
            # Fallback — no parseable formats, use best
            dlg.destroy()
            return "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"

        chosen = tk.StringVar(value="")

        # Header
        hdr = tk.Frame(dlg, bg=BG2, padx=16, pady=10)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Select Quality", fg=ACCENT, bg=BG2,
                 font=("Consolas", 12, "bold")).pack(anchor="w")
        short_title = title[:52] + "…" if len(title) > 52 else title
        tk.Label(hdr, text=short_title, fg=FG2, bg=BG2,
                 font=("Consolas", 9)).pack(anchor="w")

        # Format list
        list_frame = tk.Frame(dlg, bg=BG, padx=12, pady=8)
        list_frame.pack(fill="x")

        # Best quality shortcut at top
        best_var = tk.BooleanVar(value=True)

        def _pick(fid, has_audio):
            if has_audio:
                chosen.set(fid)
            else:
                # needs audio merged
                chosen.set(f"{fid}+bestaudio[ext=m4a]/best")
            dlg.destroy()

        def _pick_best():
            chosen.set("bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best")
            dlg.destroy()

        # Best option button
        best_btn = tk.Button(list_frame,
                             text="⭐  Best available (auto)",
                             command=_pick_best,
                             bg=ACCENT, fg=BG, relief="flat",
                             font=("Consolas", 10, "bold"),
                             padx=10, pady=5, cursor="hand2", anchor="w")
        best_btn.pack(fill="x", pady=(0, 6))

        for fid, label, has_audio, height in formats:
            btn = tk.Button(list_frame, text=label, anchor="w",
                            command=lambda f=fid, a=has_audio: _pick(f, a),
                            bg=BG3, fg=FG, activebackground=BG2, activeforeground=ACCENT,
                            relief="flat", font=("Consolas", 10),
                            padx=10, pady=4, cursor="hand2")
            btn.pack(fill="x", pady=1)

        # Cancel button
        tk.Frame(dlg, bg=BG3, height=1).pack(fill="x", pady=(8, 0))
        tk.Button(dlg, text="Cancel", command=dlg.destroy,
                  bg=BG, fg=MUTED, relief="flat",
                  font=("Consolas", 9), cursor="hand2").pack(pady=6)

        dlg.wait_window()
        return chosen.get() or None

    def _dlg_add(self):
        url = simpledialog.askstring("Add Download", "URL:", parent=self.root)
        if not url or not url.strip(): return
        url = url.strip()

        # YouTube quality picker
        yt_format = None
        if _is_youtube(url):
            yt_format = self._dlg_yt_quality(url)
            if yt_format is None:
                return   # user cancelled

        pri = Priority.NORMAL
        if self.engine.sched_mode == SchedMode.PRIORITY:
            pri_s = simpledialog.askstring("Priority", "Priority — 1 (High)  2 (Normal)  3 (Low):",
                                            initialvalue="2", parent=self.root) or "2"
            pri = {1: Priority.HIGH, 2: Priority.NORMAL, 3: Priority.LOW}.get(
                int(pri_s) if pri_s.isdigit() else 2, Priority.NORMAL)
        uid = self.engine.add(url, pri, yt_format=yt_format)
        self._status(f"Queued [{uid}]", GREEN)

    def _queue_demo(self, idx: int):
        url, fname, pri = DEMO_URLS[idx]
        uid = self.engine.add(url, pri, fname)
        label = fname.replace("_test.dat", "")
        self._status(f"Queued {label} [{uid}]", GREEN)

    def _do_demo(self):
        for i in range(3):
            self._queue_demo(i)
        self._status("3 demo downloads queued", YELLOW)

    def _open_dir(self):
        import subprocess
        if sys.platform=="win32":    subprocess.Popen(["explorer", DOWNLOAD_DIR])
        elif sys.platform=="darwin": subprocess.Popen(["open",     DOWNLOAD_DIR])
        else:                        subprocess.Popen(["xdg-open", DOWNLOAD_DIR])

    def _show_help(self):
        is_priority = self.engine.sched_mode == SchedMode.PRIORITY
        is_rr       = self.engine.sched_mode == SchedMode.RR
        lines = []
        lines.append("add <url>" + (" [1|2|3]" if is_priority else "") +
                     "          Queue a download")
        lines.append("pause / resume <uid>     Pause or resume")
        lines.append("cancel <uid>             Cancel")
        if is_priority:
            lines.append("pri <uid> 1|2|3          Change priority (1=High, 2=Normal, 3=Low)")
        lines.append("slots <n>                Set concurrency")
        if is_rr:
            lines.append("quantum <n>              Set RR time quantum (s)")
        lines += [
            "demo                     Queue 3 test downloads",
            "open                     Open download folder",
            "exit                     Quit",
            "",
            "Right-click any row for quick actions.",
            "OS panels: Scheduler · Memory · Disk · Threads · Banker",
        ]
        messagebox.showinfo("PyDM Help", "\n".join(lines), parent=self.root)

    def _selected_uid(self) -> Optional[str]:
        sel = self.tree.selection()
        if not sel: return None
        return self.tree.item(sel[0], "values")[0]

    def _show_ctx(self, event):
        row = self.tree.identify_row(event.y)
        if row:
            self.tree.selection_set(row)
            self._ctx.post(event.x_root, event.y_root)

    def _ctx_remove(self):
        uid = self._selected_uid()
        if uid:
            self.engine.remove(uid)
            self._status(f"Removed [{uid}]", MUTED)

    def _clear_done(self):
        tasks = self.engine.snapshot()
        removed = 0
        for t in tasks:
            if t.state in (DLState.DONE, DLState.FAILED, DLState.CANCELLED):
                self.engine.remove(t.uid)
                removed += 1
        self._status(f"Cleared {removed} finished task(s)", MUTED)

    def _ctx_pause(self):
        uid = self._selected_uid()
        if uid: self.engine.pause(uid); self._status(f"Paused [{uid}]", ACCENT)

    def _ctx_resume(self):
        uid = self._selected_uid()
        if uid: self.engine.resume(uid); self._status(f"Resumed [{uid}]", GREEN)

    def _ctx_cancel(self):
        uid = self._selected_uid()
        if uid: self.engine.cancel(uid); self._status(f"Cancelled [{uid}]", YELLOW)

    def _ctx_pri(self, pri: Priority):
        uid = self._selected_uid()
        if uid: self.engine.set_priority(uid, pri); self._status(f"Pri [{uid}]->{pri.value}", ACCENT)

    def _on_slots_change(self):
        try: self.engine.set_slots(self._slots_var.get())
        except: pass

    def _on_sched_change(self, val):
        mode = next((m for m in SchedMode if m.value == val), SchedMode.PRIORITY)
        self.engine.set_sched_mode(mode)
        self._update_sched_info()

    def _on_rr_change(self):
        try: self.engine.set_rr_quantum(self._rr_var.get())
        except: pass
        self._update_sched_info()

    def _on_mem_change(self, val):
        mode = next((m for m in MemFitMode if m.value == val), MemFitMode.BEST)
        self.engine.set_mem_fit(mode)

    def _on_disk_change(self, val):
        mode = next((m for m in DiskSchedMode if m.value == val), DiskSchedMode.SCAN)
        self.engine.set_disk_mode(mode)
        tips = {
            DiskSchedMode.FCFS.value:  "FCFS — chunk requests served in arrival order.",
            DiskSchedMode.SCAN.value:  "SCAN — head sweeps back and forth (elevator algorithm).",
            DiskSchedMode.CSCAN.value: "C-SCAN — one-directional sweep; jumps back to track 0.",
            DiskSchedMode.LOOK.value:  "LOOK — like SCAN but reverses only at the last pending request.",
        }
        self._disk_info.configure(text=tips.get(val, ""))

    def _btn(self, parent, text, cmd, color):
        return tk.Button(parent, text=text, command=cmd,
                         bg=BG3, fg=color, activebackground=BG, activeforeground=color,
                         relief="flat", font=("Consolas", 10), padx=10, pady=3, cursor="hand2")

    def _status(self, msg: str, color: str = FG2):
        self._status_var.set(msg)
        self._entry.configure(highlightbackground=color)
        self.root.after(3000, lambda: self._status_var.set("Ready"))

    def _on_close(self):
        # Warn if downloads are active
        if self._back_cb:
            active = [t for t in self.engine.snapshot()
                      if t.state in (DLState.RUNNING, DLState.PAUSED, DLState.QUEUED)]
            if active:
                msg = (f"{len(active)} download(s) are still active.\n\n"
                       "They will be saved and resumed next time you open this algorithm.\n\n"
                       "Return to menu?")
                if not messagebox.askyesno("Active downloads", msg, parent=self.root):
                    return
        self._alive = False          # stop the refresh loop before widgets die
        self.engine.save_session()
        self.engine.stop()
        if self._back_cb:
            for w in self.root.winfo_children():
                w.destroy()
            self.root.unbind("<Return>")
            self._back_cb()
        else:
            self.root.destroy()


# ══════════════════════════════════════════════════════════════════════════════
#  ALGORITHM PICKER  (shown on launch and after every session)
# ══════════════════════════════════════════════════════════════════════════════
ALGO_INFO = {
    SchedMode.FCFS:     ("First Come First Served",
                         "Downloads start in the order they were added.\n"
                         "Simple and fair. No starvation possible."),
    SchedMode.SJF:      ("Shortest Job First",
                         "Smallest file size goes first.\n"
                         "Non-preemptive: once started, runs to completion."),
    SchedMode.SRTF:     ("Shortest Remaining Time First",
                         "Preemptive SJF — if a shorter job arrives,\n"
                         "the current download is paused immediately."),
    SchedMode.LJF:      ("Longest Job First",
                         "Largest file size goes first.\n"
                         "Maximises big-file throughput."),
    SchedMode.LRTF:     ("Longest Remaining Time First",
                         "Task with most bytes left goes first.\n"
                         "Re-orders queue as progress changes."),
    SchedMode.PRIORITY: ("Priority Scheduling",
                         "Assign 1 (High), 2 (Normal), or 3 (Low) at queue time.\n"
                         "Lower number = higher priority. Models classic OS priority queues."),
    SchedMode.RR:       ("Round Robin",
                         "Each download gets a time quantum, then yields.\n"
                         "Fair time-sharing; quantum adjustable in-app."),
}

# ══════════════════════════════════════════════════════════════════════════════
#  FLASK API SERVER  (Chrome extension bridge)
#  Runs in a background daemon thread when Flask + flask-cors are installed.
#  The Chrome extension POSTs to http://localhost:8765/add
# ══════════════════════════════════════════════════════════════════════════════
def _start_api_server(engine_ref: list):
    """
    Start a tiny Flask REST server so the Chrome extension can push URLs.
    engine_ref is a 1-element list so we can swap the engine reference when
    the user switches scheduling algorithm (back to picker → new engine).
    """
    if not FLASK:
        return   # flask / flask-cors not installed — silently skip

    app = Flask("PyDM-API")
    CORS(app)   # allow requests from chrome-extension:// origin

    @app.route("/ping", methods=["GET"])
    def ping():
        return jsonify({"status": "ok", "app": "PyDM"})

    @app.route("/add", methods=["POST"])
    def add_download():
        data = flask_request.get_json(silent=True) or {}
        url  = (data.get("url") or "").strip()
        if not url:
            return jsonify({"error": "missing url"}), 400
        engine = engine_ref[0]
        if engine is None:
            return jsonify({"error": "engine not ready"}), 503
        uid = engine.add(url)
        return jsonify({"ok": True, "uid": uid, "url": url})

    @app.route("/status", methods=["GET"])
    def status():
        engine = engine_ref[0]
        if engine is None:
            return jsonify({"tasks": []})
        tasks = [
            {
                "uid":      t.uid,
                "filename": t.filename,
                "state":    t.state.value,
                "progress": round(t.progress, 1),
                "speed":    _fmt_speed(t.speed_bps),
                "eta":      _fmt_eta(t.eta_sec),
            }
            for t in engine.snapshot()
        ]
        return jsonify({"tasks": tasks})

    import logging
    log = logging.getLogger("werkzeug")
    log.setLevel(logging.ERROR)   # suppress Flask request logs in console
    threading.Thread(
        target=lambda: app.run(host="127.0.0.1", port=API_PORT, use_reloader=False),
        daemon=True, name="flask-api"
    ).start()


# Shared engine reference for the API server
_ENGINE_REF: list = [None]


def show_picker(root: tk.Tk):
    """Draw the algorithm picker screen inside root, return chosen SchedMode via callback."""

    # Check for a saved session and tell the user
    session      = DownloadEngine.load_session()
    saved_tasks  = session.get("tasks", [])
    saved_mode   = session.get("sched_mode", "")

    for w in root.winfo_children():
        w.destroy()

    root.title("PyDM — Choose Scheduling Algorithm")
    root.configure(bg=BG)
    try:    root.state("zoomed")
    except: root.attributes("-zoomed", True)

    # ── outer centering frame ──
    outer = tk.Frame(root, bg=BG)
    outer.place(relx=0.5, rely=0.5, anchor="center")

    tk.Label(outer, text="PyDM", font=("Consolas", 36, "bold"),
             fg=ACCENT, bg=BG).pack(pady=(0, 2))
    tk.Label(outer, text="OS Concepts Download Manager",
             font=("Consolas", 13), fg=FG2, bg=BG).pack(pady=(0, 6))
    tk.Label(outer, text="Choose a scheduling algorithm to demonstrate:",
             font=("Consolas", 11), fg=MUTED, bg=BG).pack(pady=(0, 20))

    # Saved-session notice
    if saved_tasks:
        notice_bg = BG3
        notice = tk.Frame(outer, bg=notice_bg, padx=12, pady=6)
        notice.pack(fill="x", pady=(0, 16))
        tk.Label(notice,
                 text=f"⚡  {len(saved_tasks)} download(s) from your last session will be restored"
                      f" (algorithm: {saved_mode}).",
                 fg=YELLOW, bg=notice_bg, font=("Consolas", 9)).pack(side="left")
        def _discard():
            DownloadEngine.clear_session()
            notice.destroy()
        tk.Button(notice, text="Discard", command=_discard,
                  bg=BG3, fg=RED, relief="flat",
                  font=("Consolas", 9), cursor="hand2").pack(side="right")

    # ── algorithm buttons ──
    btn_frame = tk.Frame(outer, bg=BG)
    btn_frame.pack()

    selected = tk.StringVar(value="")

    def launch(mode: SchedMode):
        selected.set(mode.value)
        # Rebuild the whole UI as the main app
        PyDMGui(root, sched_mode=mode, back_cb=lambda: show_picker(root))

    for i, (mode, (title, desc)) in enumerate(ALGO_INFO.items()):
        row, col = divmod(i, 2)
        card = tk.Frame(btn_frame, bg=BG2, padx=20, pady=16, relief="flat",
                        highlightthickness=1, highlightbackground=BG3)
        card.grid(row=row, column=col, padx=10, pady=8, sticky="nsew")
        btn_frame.columnconfigure(col, weight=1)

        tk.Label(card, text=title, font=("Consolas", 12, "bold"),
                 fg=ACCENT, bg=BG2).pack(anchor="w")
        tk.Label(card, text=mode.value, font=("Consolas", 9),
                 fg=PURPLE, bg=BG2).pack(anchor="w", pady=(0, 6))
        tk.Label(card, text=desc, font=("Consolas", 9),
                 fg=FG2, bg=BG2, justify="left", wraplength=320).pack(anchor="w")
        btn = tk.Button(card, text="Select →",
                        command=lambda m=mode: launch(m),
                        bg=ACCENT, fg=BG, activebackground=FG, activeforeground=BG,
                        relief="flat", font=("Consolas", 10, "bold"),
                        padx=12, pady=4, cursor="hand2")
        btn.pack(anchor="e", pady=(10, 0))

        # Hover highlight
        def _enter(e, f=card): f.configure(highlightbackground=ACCENT)
        def _leave(e, f=card): f.configure(highlightbackground=BG3)
        card.bind("<Enter>", _enter)
        card.bind("<Leave>", _leave)

    tk.Label(outer, text="Downloads are saved on exit and restored next session.",
             font=("Consolas", 9), fg=MUTED, bg=BG).pack(pady=(22, 0))


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    _start_api_server(_ENGINE_REF)
    root = tk.Tk()
    show_picker(root)
    root.mainloop()
