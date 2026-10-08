// A Go host for the library `geng make` generates from bench/embed/generated
// (docs/m3-embed.md §EM17, §EM18): the generated header read by cgo, exports,
// makers, readers and callers called from 32 goroutines on as many threads
// with Go's collector running beside them, and Go functions handed in as host
// functions, one of which reads the String it is handed (D633). It exits 1 on
// the first failure.
package main

/*
#cgo CFLAGS: -std=c11
#cgo LDFLAGS: -lgen
#include <stdlib.h>
#include <string.h>
#include "gen.h"

geng_status goTimes3(void *ctx, int32_t n, int32_t *out);
geng_status goCount(void *ctx, geng_handle s, int32_t *out);

static geng_status callTimes3(void *ctx, int32_t n, int32_t *out) { return goTimes3(ctx, n, out); }
static geng_status makeTimes3(geng_handle *out) { return gen_fn1_Int_Int_new(callTimes3, NULL, out); }
static geng_status callCount(void *ctx, geng_handle s, int32_t *out) { return goCount(ctx, s, out); }
static geng_status makeCount(geng_handle *out) { return gen_fn1_String_Int_new(callCount, NULL, out); }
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

// Reads the String it is handed and releases it, from inside the call.
//
//export goCount
func goCount(ctx unsafe.Pointer, s C.geng_handle, out *C.int32_t) C.geng_status {
	callbacks.Add(1)
	var p *C.uint8_t
	var length C.size_t
	if C.gen_string_to_utf8(s, &p, &length) != C.GENG_OK || C.gen_release(s) != C.GENG_OK {
		return C.GENG_CRASH
	}
	*out = C.int32_t(length)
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

	var tag C.int32_t
	must(C.gen_Maybe_Int_tag(answer, &tag), "Maybe_Int_tag")
	must(C.gen_Maybe_Int_Just_0(answer, &n), "Maybe_Int_Just_0")
	check(tag == C.gen_Maybe_Int_Just && int(n) == (i%1000)*(i%1000), "lookup's answer")

	var item, label, point C.geng_handle
	must(C.gen_item(C.int32_t(2+2*(i%50)), &item), "item")
	must(C.gen_Item_Named_label(item, &label), "Item_Named_label")
	must(C.gen_string_to_utf8(label, &p, &length), "string_to_utf8")
	check(C.GoStringN((*C.char)(unsafe.Pointer(p)), C.int(length)) == fmt.Sprintf("item %d", 2+2*(i%50)), "Named's label")
	must(C.gen_Point_new(C.int32_t(i), 0.5, &point), "Point_new")
	must(C.gen_pointX(point, &n), "pointX")
	check(int(n) == i, "pointX's answer")

	var ops, add, counter C.geng_handle
	must(C.gen_ops(C.int32_t(i%100), &ops), "ops")
	must(C.gen_rec3_add_fn1_Int_Int_name_String_twice_Maybe_fn1_Int_Int_add(ops, &add), "ops's add")
	must(C.gen_fn1_Int_Int_call(add, 1, &n), "fn1_Int_Int_call")
	check(int(n) == 1+i%100, "add's answer")
	must(C.makeCount(&counter), "fn1_String_Int_new")
	must(C.gen_measure(counter, name, &n), "measure")
	check(int(n) == 2*len(text)+1, "measure's answer")

	for _, h := range []C.geng_handle{name, greeting, f, table, answer, item, label, point, ops, add, counter} {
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
