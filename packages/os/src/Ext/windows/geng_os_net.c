/* `Os.Net`'s rows on Windows (geng-lang docs/m4-puritty.md §VA66, Dnene41),
 * Linux's (`../linux/geng_os_net.c`) restated for completions.
 *
 * A name is looked up by GetAddrInfoW on a thread of its own, which hands
 * the addresses back through a post, as on Linux. A connection's socket is
 * made for overlapped I/O and bound to the loop's completion port; ConnectEx
 * connects it and AcceptEx accepts one, each answered when it completes. A
 * connected socket becomes a `geng_os_handle` with `pipe` and `socket` set:
 * `Os.File`'s overlapped ReadFile and WriteFile serve it, as they serve a
 * child's pipe, and its close is closesocket.
 *
 * ConnectEx and AcceptEx are asked of Winsock through WSAIoctl, so nothing
 * but `ws2_32` is linked. Winsock is started once, by the first row that
 * needs it. */

#include <mswsock.h>
#include <stdlib.h>
#include <ws2tcpip.h>

#include "geng_os.h"

/* An address as `Os.Net` holds it: its family (4 or 6), then 16 bytes, an
 * IPv4 address in the first 4, then an IPv6 address's scope, the
 * interface a link-local one is on (`fe80::1%eth0`), 4 bytes in the
 * machine's order, 0 for none (m3-os.md §OS51). A lookup answers at most
 * `MOST` of them. */
#define ENTRY 21
#define MOST 32

static int started;
static LPFN_CONNECTEX connect_ex;
static LPFN_ACCEPTEX accept_ex;

/* Winsock started, or its error. */
static int start(void) {
    if (started) return 0;
    WSADATA data;
    int e = WSAStartup(MAKEWORD(2, 2), &data);
    if (e != 0) return e;
    started = 1;
    return 0;
}

/* An overlapped socket of the family, bound to the completion port, which
 * the loop then answers its operations through; INVALID_SOCKET with the
 * error in `*error` when it cannot be made. */
static SOCKET overlapped_socket(int family, int *error) {
    SOCKET s = WSASocketW(family, SOCK_STREAM, IPPROTO_TCP, NULL, 0, WSA_FLAG_OVERLAPPED | WSA_FLAG_NO_HANDLE_INHERIT);
    if (s == INVALID_SOCKET) {
        *error = WSAGetLastError();
        return s;
    }
    if (!geng_overlapped_bind((HANDLE) s)) {
        *error = (int) GetLastError();
        closesocket(s);
        return INVALID_SOCKET;
    }
    return s;
}

/* An extension function's pointer, asked of the socket's provider. */
static void *extension(SOCKET s, GUID id) {
    void *f = NULL;
    DWORD n = 0;
    if (WSAIoctl(s, SIO_GET_EXTENSION_FUNCTION_POINTER, &id, sizeof id, &f, sizeof f, &n, NULL, NULL) != 0) return NULL;
    return f;
}

/* `entry`'s address at `port`, and its family. */
static int address_of(geng_bytes *e, int port, struct sockaddr_storage *to, int *length) {
    memset(to, 0, sizeof *to);
    if (e->data[0] == 4) {
        struct sockaddr_in *in = (struct sockaddr_in *) to;
        in->sin_family = AF_INET;
        in->sin_port = htons((u_short) port);
        memcpy(&in->sin_addr, e->data + 1, 4);
        *length = sizeof *in;
        return AF_INET;
    }
    struct sockaddr_in6 *in = (struct sockaddr_in6 *) to;
    in->sin6_family = AF_INET6;
    in->sin6_port = htons((u_short) port);
    memcpy(&in->sin6_addr, e->data + 1, 16);
    memcpy(&in->sin6_scope_id, e->data + 17, 4);
    *length = sizeof *in;
    return AF_INET6;
}

/* A connected socket as a handle, with Nagle's delay off. */
static geng_os_handle *socket_handle(SOCKET s) {
    BOOL on = TRUE;
    setsockopt(s, IPPROTO_TCP, TCP_NODELAY, (const char *) &on, sizeof on);
    geng_os_handle *h = geng_os_handle_new((HANDLE) s, 1);
    h->socket = 1;
    return h;
}


/* LOOKUP */

typedef struct {
    geng_post *post;
    int code;
    int count;
    uint8_t entries[MOST * ENTRY];
} looked_up;

typedef struct {
    geng_post *post;
    wchar_t *host;
} lookup;

static void *lookup_run(void *arg) {
    lookup *l = arg;
    looked_up *answer = calloc(1, sizeof *answer);
    if (answer == NULL) geng_crash("out of memory for a name lookup");
    answer->post = l->post;
    ADDRINFOW hints = {0}, *found = NULL;
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    /* No AI_ADDRCONFIG (m3-os.md §OS41): with it, a machine whose only
     * address besides loopback is IPv6 refuses an IPv4 literal, 127.0.0.1
     * included, and answers localhost with ::1 alone. Every address is
     * tried instead, and Happy Eyeballs makes a family the machine cannot
     * reach cost one failed attempt. */
    hints.ai_flags = 0;
    int r = GetAddrInfoW(l->host, NULL, &hints, &found);
    if (r != 0) answer->code = r;
    else {
        for (ADDRINFOW *a = found; a != NULL && answer->count < MOST; a = a->ai_next) {
            uint8_t *e = answer->entries + answer->count * ENTRY;
            if (a->ai_family == AF_INET) {
                memset(e, 0, ENTRY);
                e[0] = 4;
                memcpy(e + 1, &((struct sockaddr_in *) a->ai_addr)->sin_addr, 4);
            } else if (a->ai_family == AF_INET6) {
                e[0] = 6;
                memcpy(e + 1, &((struct sockaddr_in6 *) a->ai_addr)->sin6_addr, 16);
                memcpy(e + 17, &((struct sockaddr_in6 *) a->ai_addr)->sin6_scope_id, 4);
            } else continue;
            answer->count++;
        }
        FreeAddrInfoW(found);
        if (answer->count == 0) answer->code = WSAHOST_NOT_FOUND;
    }
    if (!geng_post_send(l->post, answer)) free(answer);
    geng_post_done(l->post);
    free(l->host);
    free(l);
    return NULL;
}

static void looked_up_ready(void *env, void *message) {
    looked_up *answer = message;
    geng_post_close(answer->post);
    if (answer->code != 0) geng_os_fail(env, answer->code);
    else geng_os_succeed(env, geng_slot_P(geng_os_bytes(answer->entries, (size_t) answer->count * ENTRY)));
    free(answer);
}

static geng_task *lookup_stop(void *env) {
    geng_post_close(env);
    return NULL;
}

geng_cancel geng_os_net_lookup(void *host, geng_wait *wait) {
    int e = start();
    if (e != 0) return geng_os_fail(wait, e);
    GENG_OS_WPATH(name, host, wait);
    lookup *l = malloc(sizeof *l);
    wchar_t *copy = _wcsdup(name);
    if (l == NULL || copy == NULL) geng_crash("out of memory for a name lookup");
    l->host = copy;
    l->post = geng_post_open(looked_up_ready, free, wait);
    if (l->post == NULL) {
        free(copy);
        free(l);
        return geng_os_fail(wait, ERROR_NOT_ENOUGH_MEMORY);
    }
    /* The post is read before the thread starts: the thread frees `l` when
     * it ends, which can be before `geng_thread_start` answers, and `l->post`
     * read after it was freed memory, a cancel with a garbage post (§OS34). */
    geng_post *post = l->post;
    if (geng_thread_start(lookup_run, l) != 0) {
        geng_post_close(post);
        geng_post_done(post);
        free(copy);
        free(l);
        return geng_os_fail(wait, ERROR_NOT_ENOUGH_MEMORY);
    }
    return (geng_cancel) {lookup_stop, post};
}


/* ATTEMPTS */

/* `state` is 0 while ConnectEx is in flight, 1 once connected, or the
 * failure's code; `s` is INVALID_SOCKET once the attempt is closed or taken.
 * `op` is the ConnectEx in flight. */
typedef struct {
    geng_wait *wait;
    geng_overlapped *op;
    SOCKET s;
    int state;
    int pad;
} attempt;

#define ATTEMPT_HEADER (GENG_HEADER_WORDS(attempt) | GENG_HEADER_POINTER(attempt, wait))

static void answer_done(attempt *a) {
    geng_wait *w = a->wait;
    if (w == NULL || a->state == 0) return;
    a->wait = NULL;
    if (a->state == 1) geng_os_succeed(w, geng_slot_U(0));
    else geng_os_fail(w, a->state);
}

static void connect_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    (void) buffer;
    (void) bytes;
    attempt *a = env;
    a->op = NULL;
    if (a->state == 0) a->state = error == 0 ? 1 : (int) error;
    answer_done(a);
}

geng_cancel geng_os_net_attempt(void *entry, int32_t port, geng_wait *wait) {
    geng_bytes *e = entry;
    if (e->length != ENTRY) return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    int error = start();
    if (error != 0) return geng_os_fail(wait, error);
    struct sockaddr_storage to;
    int length;
    int family = address_of(e, port, &to, &length);
    SOCKET s = overlapped_socket(family, &error);
    if (s == INVALID_SOCKET) return geng_os_fail(wait, error);
    /* ConnectEx connects only a bound socket. */
    struct sockaddr_storage any = {0};
    any.ss_family = (ADDRESS_FAMILY) family;
    if (bind(s, (struct sockaddr *) &any, length) != 0) {
        error = WSAGetLastError();
        closesocket(s);
        return geng_os_fail(wait, error);
    }
    if (connect_ex == NULL) connect_ex = (LPFN_CONNECTEX) extension(s, (GUID) WSAID_CONNECTEX);
    if (connect_ex == NULL) {
        error = WSAGetLastError();
        closesocket(s);
        return geng_os_fail(wait, error);
    }
    attempt *a = geng_alloc(sizeof *a, ATTEMPT_HEADER);
    *a = (attempt) {.wait = NULL, .op = NULL, .s = s, .state = 0, .pad = 0};
    geng_overlapped *op = geng_overlapped_new(16, connect_done, a);
    if (!connect_ex(s, (struct sockaddr *) &to, length, NULL, 0, NULL, geng_overlapped_os(op))) {
        error = WSAGetLastError();
        if (error != ERROR_IO_PENDING) {
            geng_overlapped_drop(op);
            closesocket(s);
            a->s = INVALID_SOCKET;
            return geng_os_fail(wait, error);
        }
    }
    /* Completed or pending, its completion comes through the port. Nothing
     * waits on it until `attemptDone` does. */
    a->op = op;
    geng_overlapped_quiet(op, 1);
    return geng_os_succeed(wait, geng_slot_P(a));
}

static geng_task *done_stop(void *env) {
    attempt *a = env;
    a->wait = NULL;
    if (a->op != NULL) geng_overlapped_quiet(a->op, 1);
    return NULL;
}

geng_cancel geng_os_net_attemptDone(void *handle, geng_wait *wait) {
    attempt *a = handle;
    if (a->s == INVALID_SOCKET && a->state <= 1) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    a->wait = wait;
    geng_write_barrier(a, &a->wait, wait);
    if (a->state != 0) {
        answer_done(a);
        return (geng_cancel) {0};
    }
    geng_overlapped_quiet(a->op, 0);
    return (geng_cancel) {done_stop, a};
}

geng_cancel geng_os_net_attemptTake(void *handle, geng_wait *wait) {
    attempt *a = handle;
    if (a->state != 1 || a->s == INVALID_SOCKET)
        return geng_os_fail(wait, a->state > 1 ? a->state : WSAENOTCONN);
    SOCKET s = a->s;
    a->s = INVALID_SOCKET;
    /* What getpeername and shutdown need of a socket ConnectEx connected. */
    setsockopt(s, SOL_SOCKET, SO_UPDATE_CONNECT_CONTEXT, NULL, 0);
    return geng_os_succeed(wait, geng_slot_P(socket_handle(s)));
}

geng_cancel geng_os_net_attemptClose(void *handle, geng_wait *wait) {
    attempt *a = handle;
    if (a->state == 0) a->state = ERROR_OPERATION_ABORTED;
    if (a->s != INVALID_SOCKET) {
        if (a->op != NULL) CancelIoEx((HANDLE) a->s, geng_overlapped_os(a->op));
        closesocket(a->s);
        a->s = INVALID_SOCKET;
    }
    if (a->op != NULL) geng_overlapped_quiet(a->op, 1);
    answer_done(a);
    return geng_os_succeed(wait, geng_slot_U(0));
}


/* LISTENERS */

typedef struct accepted {
    struct accepted *next;
    geng_os_handle *handle;
} accepted;

#define ACCEPTED_HEADER \
    (GENG_HEADER_WORDS(accepted) | GENG_HEADER_POINTER(accepted, next) | GENG_HEADER_POINTER(accepted, handle))

typedef struct {
    accepted *kept;
    SOCKET s;
    int family;
    int pad;
} listener;

#define LISTENER_HEADER (GENG_HEADER_WORDS(listener) | GENG_HEADER_POINTER(listener, kept))

geng_cancel geng_os_net_listen(void *entry, int32_t port, geng_wait *wait) {
    geng_bytes *e = entry;
    if (e->length != ENTRY) return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    int error = start();
    if (error != 0) return geng_os_fail(wait, error);
    struct sockaddr_storage at;
    int length;
    int family = address_of(e, port, &at, &length);
    SOCKET s = overlapped_socket(family, &error);
    if (s == INVALID_SOCKET) return geng_os_fail(wait, error);
    /* Not SO_REUSEADDR, which on Windows lets another socket take the port
     * from this one. */
    BOOL on = TRUE;
    setsockopt(s, SOL_SOCKET, SO_EXCLUSIVEADDRUSE, (const char *) &on, sizeof on);
    if (bind(s, (struct sockaddr *) &at, length) != 0 || listen(s, SOMAXCONN) != 0) {
        error = WSAGetLastError();
        closesocket(s);
        return geng_os_fail(wait, error);
    }
    if (accept_ex == NULL) accept_ex = (LPFN_ACCEPTEX) extension(s, (GUID) WSAID_ACCEPTEX);
    if (accept_ex == NULL) {
        error = WSAGetLastError();
        closesocket(s);
        return geng_os_fail(wait, error);
    }
    listener *l = geng_alloc(sizeof *l, LISTENER_HEADER);
    *l = (listener) {.kept = NULL, .s = s, .family = family, .pad = 0};
    return geng_os_succeed(wait, geng_slot_P(l));
}

geng_cancel geng_os_net_listenerPort(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (l->s == INVALID_SOCKET) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    struct sockaddr_storage at;
    int length = sizeof at;
    if (getsockname(l->s, (struct sockaddr *) &at, &length) != 0) return geng_os_fail(wait, WSAGetLastError());
    int port = at.ss_family == AF_INET ? ntohs(((struct sockaddr_in *) &at)->sin_port)
                                       : ntohs(((struct sockaddr_in6 *) &at)->sin6_port);
    return geng_os_succeed(wait, geng_slot_I4(port));
}

/* An AcceptEx in flight: the socket it accepts into, and whether the task
 * waiting on it was cancelled, in which case a connection it took is kept
 * for the next accept. */
typedef struct {
    listener *listener;
    geng_wait *wait;
    geng_overlapped *op;
    SOCKET s;
    int cancelled;
    int pad;
} accepting;

#define ACCEPTING_HEADER \
    (GENG_HEADER_WORDS(accepting) | GENG_HEADER_POINTER(accepting, listener) | GENG_HEADER_POINTER(accepting, wait))

static void keep_accepted(listener *l, geng_os_handle *h) {
    if (l->s == INVALID_SOCKET) {
        closesocket((SOCKET) h->handle);
        h->handle = NULL;
        return;
    }
    accepted *k = geng_alloc(sizeof *k, ACCEPTED_HEADER);
    k->next = NULL;
    k->handle = h;
    geng_write_barrier(k, &k->handle, h);
    accepted **end = &l->kept;
    void *owner = l;
    while (*end != NULL) {
        owner = *end;
        end = &(*end)->next;
    }
    *end = k;
    geng_write_barrier(owner, end, k);
}

static void accept_given_back(void *env, geng_slot value) { keep_accepted(env, geng_get_P(value)); }

static void accept_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    (void) buffer;
    (void) bytes;
    accepting *a = env;
    a->op = NULL;
    listener *l = a->listener;
    if (error != 0 || l->s == INVALID_SOCKET) {
        closesocket(a->s);
        if (!a->cancelled) geng_os_fail(a->wait, error != 0 ? (int) error : ERROR_INVALID_HANDLE);
        return;
    }
    setsockopt(a->s, SOL_SOCKET, SO_UPDATE_ACCEPT_CONTEXT, (const char *) &l->s, sizeof l->s);
    if (!geng_overlapped_bind((HANDLE) a->s)) {
        int e = (int) GetLastError();
        closesocket(a->s);
        if (!a->cancelled) geng_os_fail(a->wait, e);
        return;
    }
    geng_os_handle *h = socket_handle(a->s);
    if (a->cancelled) keep_accepted(l, h);
    else geng_succeed_giving_back(a->wait, geng_slot_P(h), accept_given_back, l);
}

static geng_task *accept_stop(void *env) {
    accepting *a = env;
    a->cancelled = 1;
    if (a->op != NULL) {
        if (a->listener->s != INVALID_SOCKET) CancelIoEx((HANDLE) a->listener->s, geng_overlapped_os(a->op));
        geng_overlapped_quiet(a->op, 1);
    }
    return NULL;
}

/* Room AcceptEx writes the two addresses into. */
#define ADDRESS_ROOM (sizeof(struct sockaddr_storage) + 16)

geng_cancel geng_os_net_accept(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (l->s == INVALID_SOCKET) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    if (l->kept != NULL) {
        accepted *k = l->kept;
        l->kept = k->next;
        geng_write_barrier(l, &l->kept, k->next);
        geng_succeed_giving_back(wait, geng_slot_P(k->handle), accept_given_back, l);
        return (geng_cancel) {0};
    }
    SOCKET s = WSASocketW(l->family, SOCK_STREAM, IPPROTO_TCP, NULL, 0, WSA_FLAG_OVERLAPPED | WSA_FLAG_NO_HANDLE_INHERIT);
    if (s == INVALID_SOCKET) return geng_os_fail(wait, WSAGetLastError());
    accepting *a = geng_alloc(sizeof *a, ACCEPTING_HEADER);
    *a = (accepting) {.listener = l, .wait = wait, .op = NULL, .s = s, .cancelled = 0, .pad = 0};
    geng_overlapped *op = geng_overlapped_new(2 * ADDRESS_ROOM, accept_done, a);
    DWORD n = 0;
    if (!accept_ex(l->s, s, geng_overlapped_buffer(op), 0, ADDRESS_ROOM, ADDRESS_ROOM, &n, geng_overlapped_os(op))) {
        int error = WSAGetLastError();
        if (error != ERROR_IO_PENDING) {
            geng_overlapped_drop(op);
            closesocket(s);
            return geng_os_fail(wait, error);
        }
    }
    a->op = op;
    return (geng_cancel) {accept_stop, a};
}

geng_cancel geng_os_net_listenerClose(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (l->s == INVALID_SOCKET) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    for (accepted *k = l->kept; k != NULL; k = k->next)
        if (k->handle->handle != NULL) {
            closesocket((SOCKET) k->handle->handle);
            k->handle->handle = NULL;
        }
    l->kept = NULL;
    SOCKET s = l->s;
    l->s = INVALID_SOCKET;
    /* An AcceptEx in flight completes as aborted, and closes its socket. */
    closesocket(s);
    return geng_os_succeed(wait, geng_slot_U(0));
}



/* LOCAL CONNECTIONS */

/* A Unix-domain connection is POSIX's here: Windows' agents and servers
 * listen on named pipes, which `Os.File.open` opens (Dnene42). */
geng_cancel geng_os_net_connectLocal(void *path, geng_wait *wait) {
    (void) path;
    return geng_os_fail(wait, ERROR_NOT_SUPPORTED);
}


/* `Os.Net.limitUnsent` (Dnene62): nothing yet on Windows, which has no
 * `TCP_NOTSENT_LOWAT`; the register's item says what might stand for it. */
geng_cancel geng_os_net_limitUnsent(void *handle, int32_t bytes, geng_wait *wait) {
    (void) handle;
    (void) bytes;
    return geng_os_succeed(wait, geng_slot_U(0));
}
