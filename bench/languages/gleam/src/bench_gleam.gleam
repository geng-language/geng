//// The Gleam side of m2-beam-toptier.md §TT10's benchmark: each workload as a
//// Gleam program would write it.

import gleam/dict.{type Dict}
import gleam/erlang/process.{type Subject}
import gleam/list
import gleam/option.{None, Some}
import gleam/otp/actor
import gleam/string

pub fn fib(n: Int) -> Int {
  case n < 2 {
    True -> n
    False -> fib(n - 1) + fib(n - 2)
  }
}

pub fn map_sum(n: Int) -> Int {
  fill(1, n, dict.new())
  |> dict.fold(0, fn(s, _, v) { s + v })
}

fn fill(i: Int, n: Int, d: Dict(Int, Int)) -> Dict(Int, Int) {
  case i > n {
    True -> d
    False -> fill(i + 1, n, dict.insert(d, i, i % 1000))
  }
}

pub fn word_count(text: String) -> Int {
  string.split(text, " ")
  |> list.fold(dict.new(), fn(d, w) {
    dict.upsert(d, w, fn(c) {
      case c {
        Some(c) -> c + 1
        None -> 1
      }
    })
  })
  |> dict.size
}

pub type Message {
  Add(reply: Subject(Nil))
  Get(reply: Subject(Int))
}

fn handle(count: Int, message: Message) -> actor.Next(Int, Message) {
  case message {
    Add(reply) -> {
      process.send(reply, Nil)
      actor.continue(count + 1)
    }
    Get(reply) -> {
      process.send(reply, count)
      actor.continue(count)
    }
  }
}

pub fn server_calls(n: Int) -> Int {
  let assert Ok(started) =
    actor.new(0)
    |> actor.on_message(handle)
    |> actor.start
  calls(started.data, n)
}

fn calls(subject: Subject(Message), n: Int) -> Int {
  case n {
    0 -> actor.call(subject, waiting: 5000, sending: Get)
    _ -> {
      actor.call(subject, waiting: 5000, sending: Add)
      calls(subject, n - 1)
    }
  }
}
