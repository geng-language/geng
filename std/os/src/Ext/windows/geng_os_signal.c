/* `Os.Signal`'s rows on Windows (geng-lang docs/m4-windows.md §WN18, D1077).
 *
 * Windows has no signals a program sends another. It has a console's control
 * events, which the system hands a handler on a thread of its own, and those
 * are `Os.Signal`'s on Windows: Ctrl-C and Ctrl-Break are `Interrupt`, the
 * console closing and the system shutting down are `Terminate`, and the user
 * logging off is `Hangup`. `Quit`, `User1`, `User2`, `WindowChange`, `Suspend`
 * and `Continue` have no event, and listening for one fails, naming it.
 *
 * While anything listens, one handler is installed. An event a listener
 * wants is added to `pending`, and the first one since the loop last read it
 * posts an operation to the loop's port (`geng_overlapped_post`, §WN17), so
 * events are counted by kind and not by sending, as Linux's signals are. The
 * handler answers TRUE, and the system does nothing more with Ctrl-C or
 * Ctrl-Break. For the other three the system ends the program once the
 * handler returns, whatever it answers, so the handler does not return: the
 * program's own end ends its thread, or the system does once its time is up
 * (five seconds for a console closing). An event nobody listens for is
 * answered FALSE, and the next handler, in the end the system's, does what it
 * always does: Ctrl-C ends the program with `STATUS_CONTROL_C_EXIT`.
 *
 * A program started with Ctrl-C ignored (a child created with
 * `CREATE_NEW_PROCESS_GROUP`, or of a parent that ignores it) is not handed
 * Ctrl-C by the system at all, so it stays ignored, as on Linux.
 *
 * `Os.Terminal.onResize` is a listener here too (m4-terminal.md §TU18), for
 * a bit of its own, `WINDOW_CHANGE`, which no console event raises: the raw
 * console's reader raises it when it reads a size record
 * (`geng_os_signal_resized`), and its message is the window's size then,
 * packed, not the signal's number. `Os.Signal.listen` still refuses
 * `WindowChange`, which Windows has no event for.
 *
 * The handler's thread, and the reader's, touch only `want`, `pending` and
 * `armed`, under `lock`; the listeners are the loop's alone. */

#include "geng_os.h"

typedef struct listener {
    void *source;
    void *build;
    void *adapter;
    struct listener *next;
    uint32_t set;
    int32_t resize;
    int32_t stopped;
} listener;

/* Every signal `Os.Signal.number` gives, and the ones Windows has an event
 * for. */
#define HANGUP 1
#define INTERRUPT 2
#define TERMINATE 15
#define WINDOW_CHANGE 28
#define HAS_EVENT (((uint32_t) 1 << HANGUP) | ((uint32_t) 1 << INTERRUPT) | ((uint32_t) 1 << TERMINATE))

static listener *listeners;
static int installed;

static SRWLOCK lock = SRWLOCK_INIT;
static uint32_t want;
static uint32_t pending;
/* The operation the next event posts, made by the loop; NULL while one is
 * posted and not yet read, or while nothing listens. */
static geng_overlapped *armed;
static int posted;

static int signal_of(DWORD event) {
    switch (event) {
    case CTRL_C_EVENT:
    case CTRL_BREAK_EVENT: return INTERRUPT;
    case CTRL_CLOSE_EVENT:
    case CTRL_SHUTDOWN_EVENT: return TERMINATE;
    case CTRL_LOGOFF_EVENT: return HANGUP;
    default: return 0;
    }
}

/* Adds `bit` to `pending` if a listener wants it, and posts the armed
 * operation if it is the first since the loop last read; answers whether one
 * wanted it. On any thread. */
static int raise_bit(uint32_t bit) {
    AcquireSRWLockExclusive(&lock);
    int taken = (want & bit) != 0;
    if (taken) {
        pending |= bit;
        if (armed != NULL) {
            geng_overlapped *o = armed;
            armed = NULL;
            posted = 1;
            geng_overlapped_post(o, 0, 0);
        }
    }
    ReleaseSRWLockExclusive(&lock);
    return taken;
}

int geng_os_signal_takes(DWORD event) {
    int n = signal_of(event);
    if (n == 0) return 0;
    AcquireSRWLockExclusive(&lock);
    int taken = (want & ((uint32_t) 1 << n)) != 0;
    ReleaseSRWLockExclusive(&lock);
    return taken;
}

void geng_os_signal_resized(void) { raise_bit((uint32_t) 1 << WINDOW_CHANGE); }

static BOOL WINAPI on_event(DWORD event) {
    int n = signal_of(event);
    if (n == 0) return FALSE;
    if (!raise_bit((uint32_t) 1 << n)) return FALSE;
    if (event == CTRL_C_EVENT || event == CTRL_BREAK_EVENT) return TRUE;
    Sleep(INFINITE);
    return TRUE;
}

static uint32_t wanted(void) {
    uint32_t bits = 0;
    for (listener *l = listeners; l != NULL; l = l->next)
        if (!l->stopped) bits |= l->set;
    return bits;
}

/* Each of these signals, lowest first, to each listener for it. A listener
 * whose source is closed is stopped. */
static void deliver(uint32_t bits) {
    for (int n = 1; n < 32; n++) {
        uint32_t bit = (uint32_t) 1 << n;
        if (!(bits & bit)) continue;
        for (listener *l = listeners; l != NULL; l = l->next) {
            if (l->stopped || !(l->set & bit)) continue;
            int32_t value = l->resize ? geng_os_terminal_packed_size() : n;
            geng_slot msg = geng_call(l->build, l->adapter, (geng_slot[]) {geng_slot_I4(value)});
            if (!geng_source_emit(l->source, msg)) l->stopped = 1;
        }
    }
}

static uint32_t take_pending(void) {
    AcquireSRWLockExclusive(&lock);
    uint32_t bits = pending;
    pending = 0;
    ReleaseSRWLockExclusive(&lock);
    return bits;
}

static void prune(void) {
    listener **at = &listeners;
    while (*at != NULL) {
        if ((*at)->stopped) *at = (*at)->next;
        else at = &(*at)->next;
    }
}

static void arrived(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error);

/* Installs the handler and arms an operation while anything listens, and
 * gives both up when nothing does, after delivering what is pending. Answers
 * 0, or the error `SetConsoleCtrlHandler` gave, with nothing changed. */
static int update(void) {
    uint32_t now = wanted();
    if (want & ~now) deliver(take_pending());
    prune();
    now = wanted();
    if ((now & HAS_EVENT) != 0 && !installed) {
        if (!SetConsoleCtrlHandler(on_event, TRUE)) return (int) GetLastError();
        installed = 1;
    }
    geng_overlapped *dropped = NULL;
    AcquireSRWLockExclusive(&lock);
    want = now;
    if (now == 0) {
        dropped = armed;
        armed = NULL;
        pending = 0;
    }
    ReleaseSRWLockExclusive(&lock);
    if (dropped != NULL) geng_overlapped_drop(dropped);
    if ((now & HAS_EVENT) == 0 && installed) {
        SetConsoleCtrlHandler(on_event, FALSE);
        installed = 0;
    }
    if (now != 0 && !posted) {
        AcquireSRWLockExclusive(&lock);
        int need = armed == NULL;
        ReleaseSRWLockExclusive(&lock);
        if (need) {
            geng_overlapped *o = geng_overlapped_new(0, arrived, NULL);
            AcquireSRWLockExclusive(&lock);
            armed = o;
            ReleaseSRWLockExclusive(&lock);
        }
    }
    return 0;
}

static void arrived(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    (void) env;
    (void) buffer;
    (void) bytes;
    (void) error;
    posted = 0;
    deliver(take_pending());
    update();
}

static geng_cancel listen_for(uint32_t set, int32_t resize, void *source, void *build, void *adapter, geng_wait *wait) {
    listener *l = geng_alloc_old(sizeof *l, GENG_HEADER_WORDS(listener) | GENG_HEADER_POINTER(listener, source) |
                                                GENG_HEADER_POINTER(listener, build) |
                                                GENG_HEADER_POINTER(listener, next));
    l->source = source;
    geng_write_barrier(l, &l->source, source);
    l->build = build;
    geng_write_barrier(l, &l->build, build);
    l->adapter = adapter;
    l->set = set;
    l->resize = resize;
    l->stopped = 0;
    l->next = listeners;
    geng_write_barrier(l, &l->next, listeners);
    listeners = l;
    int error = update();
    if (error != 0) {
        l->stopped = 1;
        prune();
        return geng_os_fail(wait, error);
    }
    return geng_os_succeed(wait, geng_slot_P(l));
}

geng_cancel geng_os_signal_listen(int32_t set, void *source, void *build, void *adapter, geng_wait *wait) {
    uint32_t missing = (uint32_t) set & ~HAS_EVENT;
    for (int n = 1; n < 32; n++)
        if (missing & ((uint32_t) 1 << n)) return geng_os_fail(wait, GENG_OS_NO_SIGNAL - n);
    return listen_for((uint32_t) set, 0, source, build, adapter, wait);
}

/* `Os.Terminal.onResize`'s: its permission is the proof the console is one. */
geng_cancel geng_os_signal_listen_resize(void *source, void *build, void *adapter, geng_wait *wait) {
    return listen_for((uint32_t) 1 << WINDOW_CHANGE, 1, source, build, adapter, wait);
}

geng_cancel geng_os_signal_stop(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (!l->stopped) {
        l->stopped = 1;
        update();
    }
    return geng_os_succeed(wait, geng_slot_U(0));
}
