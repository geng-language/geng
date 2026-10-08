// A Go host for docs/m3-embed.md's prototypes: ffi.md F4 says Go is the host
// to prove the embedding against.
//
//	gohost check      every status from goroutines on many threads, with
//	                  Go's collector running beside them
//	gohost signals    the process's handlers before and after init
//	gohost time       the cost of a call, and of a callback into Go
//
// It exits 1 on the first failure.
package main

/*
#cgo CFLAGS: -I${SRCDIR}/..
#cgo LDFLAGS: -lprobe -lpthread
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include "probe.h"

geng_status goTriple(void *ctx, int32_t arg, int32_t *out);

static geng_status callTriple(void *ctx, int32_t arg, int32_t *out) { return goTriple(ctx, arg, out); }
static geng_status makeTriple(geng_handle *out) { return probe_fn_of_i32_i32(callTriple, NULL, out); }

// The handler a signal has now, and its flags, as two words.
static void handler_of(int sig, unsigned long *handler, unsigned long *flags) {
	struct sigaction now;
	sigaction(sig, NULL, &now);
	*handler = (unsigned long) now.sa_sigaction;
	*flags = (unsigned long) now.sa_flags;
}
*/
import "C"

import (
	"fmt"
	"os"
	"runtime"
	"runtime/debug"
	"sync"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

var failures atomic.Int32

func check(ok bool, format string, args ...any) {
	if !ok {
		fmt.Printf("FAIL "+format+"\n", args...)
		failures.Add(1)
	}
}

var callbacks atomic.Int64

//export goTriple
func goTriple(ctx unsafe.Pointer, arg C.int32_t, out *C.int32_t) C.geng_status {
	callbacks.Add(1)
	// Go work inside the callback: an allocation, so that Go's collector may
	// run while Geng is under it on the stack.
	buf := make([]byte, 1024)
	buf[0] = byte(arg)
	*out = arg * 3
	return C.GENG_OK
}

func lastError() string {
	var m *C.char
	var n C.size_t
	C.probe_last_error(&m, &n)
	return C.GoStringN(m, C.int(n))
}

// A nil dereference in Go, after the library's fault handler is installed:
// still Go's panic, recovered.
func nilPanics() (recovered bool) {
	defer func() { recovered = recover() != nil }()
	var p *int
	return *p == 0
}

func signals(when string) {
	names := map[C.int]string{C.SIGSEGV: "SIGSEGV", C.SIGBUS: "SIGBUS", C.SIGPWR: "SIGPWR", C.SIGXCPU: "SIGXCPU", C.SIGURG: "SIGURG", C.SIGPROF: "SIGPROF"}
	for _, sig := range []C.int{C.SIGSEGV, C.SIGBUS, C.SIGPWR, C.SIGXCPU, C.SIGURG, C.SIGPROF} {
		var h, f C.ulong
		C.handler_of(sig, &h, &f)
		fmt.Printf("signals %s: %-8s handler %#x flags %#x\n", when, names[sig], uint64(h), uint64(f))
	}
}

func checkAll() {
	debug.SetGCPercent(1)
	check(C.probe_init() == C.GENG_OK, "init")
	check(nilPanics(), "a nil dereference in Go after init is Go's panic")
	var kept C.geng_handle
	check(C.probe_build(100000, &kept) == C.GENG_OK, "build")

	// Go's collector, all the time, beside every call.
	stop := make(chan struct{})
	go func() {
		for {
			select {
			case <-stop:
				return
			default:
				runtime.GC()
				_ = make([]byte, 1<<20)
			}
		}
	}()

	var wg sync.WaitGroup
	for g := 0; g < 32; g++ {
		wg.Add(1)
		go func(g int) {
			defer wg.Done()
			var v C.int32_t
			for i := 0; i < 400; i++ {
				check(C.probe_add1(C.int32_t(i), &v) == C.GENG_OK && int(v) == i+1, "add1")
				check(C.probe_lookup(kept, C.int32_t(g+1), &v) == C.GENG_OK && int(v) == 2*(g+1), "lookup: %d", v)
				if i%50 == 0 {
					check(C.probe_churn(5000, &v) == C.GENG_OK && v == 4096, "churn")
					s := C.probe_check(-1, &v)
					check(s == C.GENG_CRASH, "Debug.todo: %d", s)
					s = C.probe_deepAlloc(100000000, &v)
					check(s == C.GENG_CRASH, "the stack exhausted while allocating: %d (%s)", s, lastError())
					var f C.geng_handle
					check(C.makeTriple(&f) == C.GENG_OK, "fn_of_i32_i32")
					check(C.probe_applyTwice(f, 2, &v) == C.GENG_OK && v == 18, "applyTwice: %d", v)
					check(C.probe_release(f) == C.GENG_OK, "release")
				}
				if i%100 == 0 {
					runtime.Gosched()
					check(nilPanics(), "a nil dereference in Go beside the calls")
				}
			}
		}(g)
	}
	wg.Wait()
	close(stop)
	var v C.int32_t
	check(C.probe_lookup(kept, 777, &v) == C.GENG_OK && v == 1554, "the kept handle at the end: %d", v)
	var minors, majors, live C.uint64_t
	C.probe_stats(&minors, &majors, &live)
	state := "ok"
	if failures.Load() > 0 {
		state = "FAIL"
	}
	fmt.Printf("check: %s, %d failed; %d callbacks into Go, %d minor and %d whole collections, %d threads\n", state, failures.Load(), callbacks.Load(), minors, majors, threadCount())
}

func threadCount() int {
	entries, _ := os.ReadDir("/proc/self/task")
	return len(entries)
}

func timing() {
	C.probe_init()
	var v C.int32_t
	for i := 0; i < 100000; i++ {
		C.probe_add1(C.int32_t(i), &v)
	}
	n := 1000000
	start := time.Now()
	for i := 0; i < n; i++ {
		C.probe_add1(C.int32_t(i), &v)
	}
	fmt.Printf("time: add1 %.0f ns a call\n", float64(time.Since(start).Nanoseconds())/float64(n))
	var f C.geng_handle
	C.makeTriple(&f)
	n = 200000
	start = time.Now()
	for i := 0; i < n; i++ {
		C.probe_applyTwice(f, 1, &v)
	}
	fmt.Printf("time: applyTwice with a Go function %.0f ns a call\n", float64(time.Since(start).Nanoseconds())/float64(n))
}

func main() {
	switch os.Args[1] {
	case "check":
		checkAll()
	case "signals":
		signals("before")
		C.probe_init()
		signals("after ")
		check(nilPanics(), "a nil dereference in Go after init is Go's panic")
	case "time":
		timing()
	case "sigpwr":
		// A SIGPWR from outside, which Boehm's handler now receives on
		// whichever thread the kernel picks: often a Go one.
		C.probe_init()
		for i := 0; i < 20; i++ {
			syscall.Kill(os.Getpid(), syscall.SIGPWR)
			time.Sleep(10 * time.Millisecond)
		}
		var v C.int32_t
		check(C.probe_add1(1, &v) == C.GENG_OK && v == 2, "a call after SIGPWR")
		fmt.Println("sigpwr: survived")
	}
	if failures.Load() > 0 {
		os.Exit(1)
	}
}
