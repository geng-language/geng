/* `Os.Net`'s rows on Linux (geng-lang docs/m4-puritty.md §VA66, Dnene41).
 *
 * A name is looked up by getaddrinfo(3) on a thread of its own (D897), which
 * hands the addresses back through a post: the lookup blocks, and the rest of
 * the program runs meanwhile. A lookup whose task is cancelled closes its
 * post, and the thread's answer is dropped when it comes.
 *
 * A connection is an attempt to one address: a non-blocking socket whose
 * connect(2) is in flight. `Os.Net` races several (Happy Eyeballs, RFC
 * 8305), so waiting on one (`attemptDone`) never stops it: a race that
 * cancels the wait leaves the attempt as it was, and only `attemptClose`
 * ends it. A connected attempt's socket becomes a handle (`attemptTake`),
 * the same `geng_os_handle` a pipe to a child is: `Os.File`'s read, write,
 * writable and close serve it, waiting in the scheduler's `poll`, with
 * `SIGPIPE` blocked around its writes. */

#define _GNU_SOURCE

#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <unistd.h>

#include "geng_os.h"

/* An address as `Os.Net` holds it: its family (4 or 6), then 16 bytes, an
 * IPv4 address in the first 4, then an IPv6 address's scope, the
 * interface a link-local one is on (`fe80::1%eth0`), 4 bytes in the
 * machine's order, 0 for none (m3-os.md §OS51). A lookup answers at most
 * `MOST` of them. */
#define ENTRY 21
#define MOST 32


/* LOOKUP */

typedef struct {
    geng_post *post;
    int code;
    int count;
    uint8_t entries[MOST * ENTRY];
} looked_up;

typedef struct {
    geng_post *post;
    char *host;
} lookup;

static void *lookup_run(void *arg) {
    lookup *l = arg;
    looked_up *answer = calloc(1, sizeof *answer);
    if (answer == NULL) geng_crash("out of memory for a name lookup");
    answer->post = l->post;
    struct addrinfo hints = {0}, *found = NULL;
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    /* No AI_ADDRCONFIG (m3-os.md §OS41): with it, a machine whose only
     * address besides loopback is IPv6 refuses an IPv4 literal, 127.0.0.1
     * included, and answers localhost with ::1 alone. Every address is
     * tried instead, and Happy Eyeballs makes a family the machine cannot
     * reach cost one failed attempt. */
    hints.ai_flags = 0;
    int r = getaddrinfo(l->host, NULL, &hints, &found);
    if (r == EAI_SYSTEM) answer->code = errno;
    else if (r != 0) answer->code = GENG_OS_GAI + r;
    else {
        for (struct addrinfo *a = found; a != NULL && answer->count < MOST; a = a->ai_next) {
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
        freeaddrinfo(found);
        if (answer->count == 0) answer->code = GENG_OS_GAI + EAI_NONAME;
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

/* The addresses `host` names, `ENTRY` bytes each, in getaddrinfo's order. */
geng_cancel geng_os_net_lookup(void *host, geng_wait *wait) {
    GENG_OS_CPATH(name, host, wait);
    lookup *l = malloc(sizeof *l);
    char *copy = strdup(name);
    if (l == NULL || copy == NULL) geng_crash("out of memory for a name lookup");
    l->host = copy;
    l->post = geng_post_open(looked_up_ready, free, wait);
    if (l->post == NULL) {
        int e = errno;
        free(copy);
        free(l);
        return geng_os_fail(wait, e);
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
        return geng_os_fail(wait, EAGAIN);
    }
    return (geng_cancel) {lookup_stop, post};
}


/* ATTEMPTS */

/* `state` is 0 while connect(2) is in flight, 1 once connected, or the
 * failure's `errno`; `fd` is -1 once the attempt is closed or taken. `wait`
 * is the `attemptDone` waiting on it, if one is. */
typedef struct {
    geng_wait *wait;
    geng_io *io;
    int fd;
    int state;
} attempt;

#define ATTEMPT_HEADER \
    (GENG_HEADER_WORDS(attempt) | GENG_HEADER_POINTER(attempt, wait) | GENG_HEADER_POINTER(attempt, io))

static void answer_done(attempt *a) {
    geng_wait *w = a->wait;
    if (w == NULL || a->state == 0) return;
    a->wait = NULL;
    if (a->state == 1) geng_os_succeed(w, geng_slot_U(0));
    else geng_os_fail(w, a->state);
}

static void connected(void *env, short revents) {
    (void) revents;
    attempt *a = env;
    a->io = NULL;
    int error = 0;
    socklen_t length = sizeof error;
    if (getsockopt(a->fd, SOL_SOCKET, SO_ERROR, &error, &length) < 0) error = errno;
    a->state = error == 0 ? 1 : error;
    answer_done(a);
}

/* An attempt to connect to `entry`'s address at `port`, started: it answers
 * at once, and `attemptDone` waits for the connection. A socket that cannot
 * be made, or a connect(2) that fails at once, is the answer's failure. */
geng_cancel geng_os_net_attempt(void *entry, int32_t port, geng_wait *wait) {
    geng_bytes *e = entry;
    if (e->length != ENTRY) return geng_os_fail(wait, EINVAL);
    struct sockaddr_storage to = {0};
    socklen_t length;
    int family;
    if (e->data[0] == 4) {
        struct sockaddr_in *in = (struct sockaddr_in *) &to;
        in->sin_family = family = AF_INET;
        in->sin_port = htons((uint16_t) port);
        memcpy(&in->sin_addr, e->data + 1, 4);
        length = sizeof *in;
    } else {
        struct sockaddr_in6 *in = (struct sockaddr_in6 *) &to;
        in->sin6_family = family = AF_INET6;
        in->sin6_port = htons((uint16_t) port);
        memcpy(&in->sin6_addr, e->data + 1, 16);
        memcpy(&in->sin6_scope_id, e->data + 17, 4);
        length = sizeof *in;
    }
    int fd = socket(family, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0);
    if (fd < 0) return geng_os_fail(wait, errno);
    attempt *a = geng_alloc(sizeof *a, ATTEMPT_HEADER);
    *a = (attempt) {.wait = NULL, .io = NULL, .fd = fd, .state = 0};
    int r;
    do r = connect(fd, (struct sockaddr *) &to, length);
    while (r < 0 && errno == EINTR);
    if (r == 0) a->state = 1;
    else if (errno == EINPROGRESS) {
        a->io = geng_io_wait(fd, POLLOUT, connected, a);
        geng_write_barrier(a, &a->io, a->io);
        /* Nothing waits on it until `attemptDone` does. */
        geng_io_quiet(a->io, 1);
    } else {
        int error = errno;
        close(fd);
        return geng_os_fail(wait, error);
    }
    return geng_os_succeed(wait, geng_slot_P(a));
}

static geng_task *done_stop(void *env) {
    attempt *a = env;
    a->wait = NULL;
    if (a->io != NULL) geng_io_quiet(a->io, 1);
    return NULL;
}

/* Waits until the attempt has connected or failed. Cancelling the wait
 * leaves the attempt in flight. */
geng_cancel geng_os_net_attemptDone(void *handle, geng_wait *wait) {
    attempt *a = handle;
    if (a->fd < 0 && a->state <= 1) return geng_os_fail(wait, EBADF);
    a->wait = wait;
    geng_write_barrier(a, &a->wait, wait);
    if (a->state != 0) {
        answer_done(a);
        return (geng_cancel) {0};
    }
    geng_io_quiet(a->io, 0);
    return (geng_cancel) {done_stop, a};
}

/* A connected attempt's socket, as a handle, with Nagle's delay off: an
 * interactive session's keys go at once. */
geng_cancel geng_os_net_attemptTake(void *handle, geng_wait *wait) {
    attempt *a = handle;
    if (a->state != 1 || a->fd < 0) return geng_os_fail(wait, a->state > 1 ? a->state : ENOTCONN);
    int fd = a->fd;
    a->fd = -1;
    int on = 1;
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &on, sizeof on);
    geng_os_handle *h = geng_os_handle_new(fd, GENG_OS_SOCKET);
    return geng_os_succeed(wait, geng_slot_P(h));
}

/* `Os.Net.limitUnsent` (Dnene62): at most about `bytes` unsent in the
 * socket's buffer before `poll` says it is writable again. */
geng_cancel geng_os_net_limitUnsent(void *handle, int32_t bytes, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->fd < 0) return geng_os_fail(wait, EBADF);
    int v = bytes;
    if (setsockopt(h->fd, IPPROTO_TCP, TCP_NOTSENT_LOWAT, &v, sizeof v) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* An attempt given up: its connect stopped and its socket closed, unless it
 * was taken. Closing one twice is not an error. */
geng_cancel geng_os_net_attemptClose(void *handle, geng_wait *wait) {
    attempt *a = handle;
    if (a->io != NULL) geng_io_cancel(a->io);
    a->io = NULL;
    if (a->fd >= 0) close(a->fd);
    a->fd = -1;
    if (a->state == 0) a->state = ECANCELED;
    answer_done(a);
    return geng_os_succeed(wait, geng_slot_U(0));
}


/* LISTENERS */

/* A listening socket, and the connections an accept took and then gave
 * back because it lost a race before its answer was read (D1045's rule for
 * reads, kept for accepts): the next accept answers them first. */
typedef struct accepted {
    struct accepted *next;
    geng_os_handle *handle;
} accepted;

#define ACCEPTED_HEADER \
    (GENG_HEADER_WORDS(accepted) | GENG_HEADER_POINTER(accepted, next) | GENG_HEADER_POINTER(accepted, handle))

/* `parked` lists the accepts waiting in `poll` on the descriptor, so that
 * `listenerClose` can fail them, as a handle's close does its reads
 * (m3-os.md §OS52, §OS56). */
struct accepting;

typedef struct {
    accepted *kept;
    struct accepting *parked;
    int fd;
    int pad;
} listener;

#define LISTENER_HEADER \
    (GENG_HEADER_WORDS(listener) | GENG_HEADER_POINTER(listener, kept) | GENG_HEADER_POINTER(listener, parked))

/* A socket listening at `entry`'s address and `port`, 0 for one the system
 * chooses. */
geng_cancel geng_os_net_listen(void *entry, int32_t port, geng_wait *wait) {
    geng_bytes *e = entry;
    if (e->length != ENTRY) return geng_os_fail(wait, EINVAL);
    struct sockaddr_storage at = {0};
    socklen_t length;
    int family;
    if (e->data[0] == 4) {
        struct sockaddr_in *in = (struct sockaddr_in *) &at;
        in->sin_family = family = AF_INET;
        in->sin_port = htons((uint16_t) port);
        memcpy(&in->sin_addr, e->data + 1, 4);
        length = sizeof *in;
    } else {
        struct sockaddr_in6 *in = (struct sockaddr_in6 *) &at;
        in->sin6_family = family = AF_INET6;
        in->sin6_port = htons((uint16_t) port);
        memcpy(&in->sin6_addr, e->data + 1, 16);
        memcpy(&in->sin6_scope_id, e->data + 17, 4);
        length = sizeof *in;
    }
    int fd = socket(family, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0);
    if (fd < 0) return geng_os_fail(wait, errno);
    int on = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
    if (bind(fd, (struct sockaddr *) &at, length) < 0 || listen(fd, SOMAXCONN) < 0) {
        int error = errno;
        close(fd);
        return geng_os_fail(wait, error);
    }
    listener *l = geng_alloc(sizeof *l, LISTENER_HEADER);
    *l = (listener) {.kept = NULL, .parked = NULL, .fd = fd, .pad = 0};
    return geng_os_succeed(wait, geng_slot_P(l));
}

/* The port the listener is at. */
geng_cancel geng_os_net_listenerPort(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (l->fd < 0) return geng_os_fail(wait, EBADF);
    struct sockaddr_storage at;
    socklen_t length = sizeof at;
    if (getsockname(l->fd, (struct sockaddr *) &at, &length) < 0) return geng_os_fail(wait, errno);
    int port = at.ss_family == AF_INET ? ntohs(((struct sockaddr_in *) &at)->sin_port)
                                       : ntohs(((struct sockaddr_in6 *) &at)->sin6_port);
    return geng_os_succeed(wait, geng_slot_I4(port));
}

typedef struct accepting {
    listener *listener;
    geng_wait *wait;
    geng_io *io;
    struct accepting *before;
    struct accepting *after;
    int listed;
    int pad;
} accepting;

#define ACCEPTING_HEADER                                                                         \
    (GENG_HEADER_WORDS(accepting) | GENG_HEADER_POINTER(accepting, listener) |                    \
     GENG_HEADER_POINTER(accepting, wait) | GENG_HEADER_POINTER(accepting, io) |                  \
     GENG_HEADER_POINTER(accepting, before) | GENG_HEADER_POINTER(accepting, after))

/* On the listener's `parked` list while it waits in `poll`. */
static void accept_park(accepting *a) {
    if (a->listed) return;
    listener *l = a->listener;
    accepting *first = l->parked;
    a->before = NULL;
    a->after = first;
    geng_write_barrier(a, &a->after, first);
    if (first != NULL) {
        first->before = a;
        geng_write_barrier(first, &first->before, a);
    }
    l->parked = a;
    geng_write_barrier(l, &l->parked, a);
    a->listed = 1;
}

static void accept_unpark(accepting *a) {
    if (!a->listed) return;
    listener *l = a->listener;
    if (a->before != NULL) {
        a->before->after = a->after;
        geng_write_barrier(a->before, &a->before->after, a->after);
    } else {
        l->parked = a->after;
        geng_write_barrier(l, &l->parked, a->after);
    }
    if (a->after != NULL) {
        a->after->before = a->before;
        geng_write_barrier(a->after, &a->after->before, a->before);
    }
    a->before = NULL;
    a->after = NULL;
    a->listed = 0;
}

/* A connection an accept lost a race with, kept for the next accept. */
static void accept_given_back(void *env, geng_slot value) {
    listener *l = env;
    geng_os_handle *h = geng_get_P(value);
    if (l->fd < 0) {
        close(h->fd);
        h->fd = -1;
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

/* One connection taken, answered; 0 when none is waiting yet. */
static int try_accept(accepting *a) {
    int fd;
    do fd = accept4(a->listener->fd, NULL, NULL, SOCK_NONBLOCK | SOCK_CLOEXEC);
    while (fd < 0 && errno == EINTR);
    if (fd < 0 && (errno == EAGAIN || errno == ECONNABORTED)) return 0;
    if (fd < 0) {
        geng_os_fail(a->wait, errno);
        return 1;
    }
    int on = 1;
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &on, sizeof on);
    geng_succeed_giving_back(a->wait, geng_slot_P(geng_os_handle_new(fd, GENG_OS_SOCKET)), accept_given_back, a->listener);
    return 1;
}

static void accept_ready(void *env, short revents) {
    (void) revents;
    accepting *a = env;
    a->io = NULL;
    if (!try_accept(a)) {
        a->io = geng_io_wait(a->listener->fd, POLLIN, accept_ready, a);
        geng_write_barrier(a, &a->io, a->io);
    } else {
        accept_unpark(a);
    }
}

static geng_task *accept_stop(void *env) {
    accepting *a = env;
    if (a->io != NULL) geng_io_cancel(a->io);
    a->io = NULL;
    accept_unpark(a);
    return NULL;
}

/* The next connection made to the listener, waiting until one is. */
geng_cancel geng_os_net_accept(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (l->fd < 0) return geng_os_fail(wait, EBADF);
    if (l->kept != NULL) {
        accepted *k = l->kept;
        l->kept = k->next;
        geng_write_barrier(l, &l->kept, k->next);
        geng_succeed_giving_back(wait, geng_slot_P(k->handle), accept_given_back, l);
        return (geng_cancel) {0};
    }
    accepting *a = geng_alloc(sizeof *a, ACCEPTING_HEADER);
    *a = (accepting) {.listener = l, .wait = wait, .io = NULL, .before = NULL, .after = NULL, .listed = 0, .pad = 0};
    if (try_accept(a)) return (geng_cancel) {0};
    a->io = geng_io_wait(l->fd, POLLIN, accept_ready, a);
    geng_write_barrier(a, &a->io, a->io);
    accept_park(a);
    return (geng_cancel) {accept_stop, a};
}

/* The listener closed, and the connections it kept with it. */
geng_cancel geng_os_net_listenerClose(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (l->fd < 0) return geng_os_fail(wait, EBADF);
    for (accepted *k = l->kept; k != NULL; k = k->next)
        if (k->handle->fd >= 0) {
            close(k->handle->fd);
            k->handle->fd = -1;
        }
    l->kept = NULL;
    /* the accepts waiting on it fail first, with EBADF: their wait holds
     * the descriptor's number, which the next socket, pipe or file may be
     * given (a security review's N7, §OS52's kind) */
    for (accepting *a = l->parked, *next; a != NULL; a = next) {
        next = a->after;
        a->before = NULL;
        a->after = NULL;
        a->listed = 0;
        if (a->io != NULL) geng_io_cancel(a->io);
        a->io = NULL;
        geng_os_fail(a->wait, EBADF);
    }
    l->parked = NULL;
    close(l->fd);
    l->fd = -1;
    return geng_os_succeed(wait, geng_slot_U(0));
}


/* LOCAL CONNECTIONS */

#include <sys/un.h>

/* A connection to a Unix-domain stream socket at `path`, as ssh-agent's
 * (SSH_AUTH_SOCK) is. connect(2) on one is answered at once, so it is made
 * in place; a socket whose listener's queue is full answers EAGAIN, which
 * is the failure. */
geng_cancel geng_os_net_connectLocal(void *path, geng_wait *wait) {
    GENG_OS_CPATH(name, path, wait);
    struct sockaddr_un to = {0};
    size_t n = strlen(name);
    if (n == 0 || n >= sizeof to.sun_path) return geng_os_fail(wait, ENAMETOOLONG);
    to.sun_family = AF_UNIX;
    memcpy(to.sun_path, name, n);
    int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0);
    if (fd < 0) return geng_os_fail(wait, errno);
    int r;
    do r = connect(fd, (struct sockaddr *) &to, sizeof to);
    while (r < 0 && errno == EINTR);
    if (r < 0) {
        int error = errno;
        close(fd);
        return geng_os_fail(wait, error);
    }
    return geng_os_succeed(wait, geng_slot_P(geng_os_handle_new(fd, GENG_OS_SOCKET)));
}
