// Idiomatic Go for bench/js-languages/geng/src/Work.geng's workloads: the peer
// of docs/m3-native.md §NA14, a garbage-collected native language. Go's map
// is a hash map where Geng's Dict is an ordered tree (D444), and
// strings.Split's words share the text where Geng's are strings of their own.
// `./ref-go WORKLOAD` runs it `rounds` times, as geng/src/<WORKLOAD>.geng does.
package main

import (
	"fmt"
	"os"
	"strconv"
	"strings"
)

const rounds = 20

func text(n int32) string {
	ws := make([]string, 0, n)
	for i := int32(0); i < n; i++ {
		ws = append(ws, "w"+strconv.Itoa(int((i*7919)%5000+1)))
	}
	return strings.Join(ws, " ")
}

func fib(n int32) int32 {
	if n < 2 {
		return n
	}
	return fib(n-1) + fib(n-2)
}

func mapSum() int32 {
	m := map[int32]int32{}
	for i := int32(1); i <= 200000; i++ {
		m[i] = i % 1000
	}
	var s int32
	for _, v := range m {
		s += v
	}
	return s
}

func wordCount(t string) int32 {
	m := map[string]int32{}
	for _, w := range strings.Split(t, " ") {
		m[w]++
	}
	return int32(len(m))
}

func main() {
	name := os.Args[1]
	t := text(200000)
	var acc int32
	if name == "Base" {
		acc = int32(len(t))
	} else {
		for r := 0; r < rounds; r++ {
			switch name {
			case "Fib":
				acc += fib(32)
			case "MapSum":
				acc += mapSum()
			case "SplitCount":
				acc += int32(len(strings.Split(t, " ")))
			case "WordCount":
				acc += wordCount(t)
			default:
				os.Exit(2)
			}
		}
	}
	fmt.Println(acc)
}
