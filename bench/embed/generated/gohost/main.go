// A Go host for the library `geng make` generates from bench/embed/generated
// (docs/m3-embed.md §EM17): the generated header read by cgo, every export
// called from 32 goroutines on as many threads with Go's collector running
// beside them, and a Go function handed in as a host function. It exits 1 on
// the first failure.
package main

/*
#cgo CFLAGS: -std=c11
#cgo LDFLAGS: -lgen
#include <stdlib.h>
#include <string.h>
#include "gen.h"

geng_status goTimes3(void *ctx, int32_t n, int32_t *out);

static geng_status callTimes3(void *ctx, int32_t n, int32_t *out) { return goTimes3(ctx, n, out); }
static geng_status makeTimes3(geng_handle *out) { return gen_fn1_Int_Int_new(callTimes3, NULL, out); }
*/
import "C"

import (
	"fmt"
	"os"
	"runtime"
	"sync"
	"sync/atomic"
	"unsafe"
)

var callbacks atomic.Int64

//export goTimes3
func goTimes3(ctx unsafe.Pointer, n C.int32_t, out *C.int32_t) C.geng_status {
	callbacks.Add(1)
	*out = n * 3
	return C.GENG_OK
}

func must(s C.geng_status, what string) {
	if s != C.GENG_OK {
		var m *C.char
		var n C.size_t
		C.gen_last_error(&m, &n)
		fmt.Printf("FAIL %s: status %d: %s\n", what, s, C.GoStringN(m, C.int(n)))
		os.Exit(1)
	}
}

func check(ok bool, what string) {
	if !ok {
		fmt.Printf("FAIL %s\n", what)
		os.Exit(1)
	}
}

func round(i int) {
	var n C.int32_t
	must(C.gen_add1(C.int32_t(i), &n), "add1")
	check(int(n) == i+1, "add1's answer")

	text := fmt.Sprintf("go %d", i)
	bytes := C.CString(text)
	defer C.free(unsafe.Pointer(bytes))
	var name, greeting C.geng_handle
	must(C.gen_string_from_utf8((*C.uint8_t)(unsafe.Pointer(bytes)), C.size_t(len(text)), &name), "string_from_utf8")
	must(C.gen_greet(name, &greeting), "greet")
	var p *C.uint8_t
	var length C.size_t
	must(C.gen_string_to_utf8(greeting, &p, &length), "string_to_utf8")
	got := C.GoStringN((*C.char)(unsafe.Pointer(p)), C.int(length))
	check(got == "Hello, "+text+"!", "greet's answer: "+got)

	var f C.geng_handle
	must(C.makeTimes3(&f), "fn1_Int_Int_new")
	must(C.gen_applyTwice(f, C.int32_t(i%1000), &n), "applyTwice")
	check(int(n) == (i%1000)*9, "applyTwice's answer")

	var table, answer C.geng_handle
	must(C.gen_table(&table), "table")
	must(C.gen_lookup(table, C.int32_t(i%1000), &answer), "lookup")
	var even C.bool
	must(C.gen_isEven(C.int32_t(i), &even), "isEven")
	check(bool(even) == (i%2 == 0), "isEven's answer")

	for _, h := range []C.geng_handle{name, greeting, f, table, answer} {
		must(C.gen_release(h), "release")
	}
}

func main() {
	runtime.GOMAXPROCS(32)
	must(C.gen_init(), "init")
	var wg sync.WaitGroup
	stop := make(chan struct{})
	go func() {
		for {
			select {
			case <-stop:
				return
			default:
				runtime.GC()
			}
		}
	}()
	for g := 0; g < 32; g++ {
		wg.Add(1)
		go func(g int) {
			defer wg.Done()
			runtime.LockOSThread()
			for i := 0; i < 2000; i++ {
				round(g*2000 + i)
			}
		}(g)
	}
	wg.Wait()
	close(stop)
	fmt.Printf("ok: %d rounds, %d callbacks into Go\n", 32*2000, callbacks.Load())
}
