// harness/embed.py's Go host (docs/m3-embed.md §EM19): a corpus case's
// `results` as the library `corpus`'s one export, `output`, read through cgo
// and written to standard output, which the gate compares with the case's
// expected.txt. Then GOROUTINES goroutines make the call ROUNDS times each,
// with Go's collector running beside them, and every answer must be the
// first's bytes; a failure is written to standard error with the exit status
// 1. The library is found by LD_LIBRARY_PATH, so one host serves every case.
//
//	./gohost GOROUTINES ROUNDS
package main

/*
#cgo LDFLAGS: -lcorpus
#include <stdlib.h>
#include "corpus.h"
*/
import "C"

import (
	"bytes"
	"fmt"
	"os"
	"runtime"
	"strconv"
	"sync"
	"unsafe"
)

func call() ([]byte, error) {
	var s C.geng_handle
	if status := C.corpus_output(&s); status != C.GENG_OK {
		var message *C.char
		var length C.size_t
		C.corpus_last_error(&message, &length)
		return nil, fmt.Errorf("output answered status %d: %s", status, C.GoStringN(message, C.int(length)))
	}
	var data *C.uint8_t
	var length C.size_t
	if status := C.corpus_string_to_utf8(s, &data, &length); status != C.GENG_OK {
		return nil, fmt.Errorf("string_to_utf8 answered status %d", status)
	}
	answer := C.GoBytes(unsafe.Pointer(data), C.int(length))
	if status := C.corpus_release(s); status != C.GENG_OK {
		return nil, fmt.Errorf("release answered status %d", status)
	}
	return answer, nil
}

func fail(err error) {
	fmt.Fprintln(os.Stderr, err)
	os.Exit(1)
}

func main() {
	if len(os.Args) != 3 {
		fmt.Fprintln(os.Stderr, "usage: gohost GOROUTINES ROUNDS")
		os.Exit(2)
	}
	goroutines, _ := strconv.Atoi(os.Args[1])
	rounds, _ := strconv.Atoi(os.Args[2])
	if status := C.corpus_init(); status != C.GENG_OK {
		fail(fmt.Errorf("init answered status %d", status))
	}
	first, err := call()
	if err != nil {
		fail(err)
	}
	os.Stdout.Write(first)

	var wait sync.WaitGroup
	errs := make(chan error, goroutines)
	for g := 0; g < goroutines; g++ {
		wait.Add(1)
		go func() {
			defer wait.Done()
			for i := 0; i < rounds; i++ {
				answer, err := call()
				if err == nil && !bytes.Equal(answer, first) {
					err = fmt.Errorf("a goroutine was answered %d bytes that are not the first call's %d", len(answer), len(first))
				}
				if err != nil {
					errs <- err
					return
				}
				if i%8 == 0 {
					runtime.GC()
				}
			}
		}()
	}
	wait.Wait()
	close(errs)
	for err := range errs {
		fail(err)
	}
}
