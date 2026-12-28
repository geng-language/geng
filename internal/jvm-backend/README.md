# The JVM backend

Class files from Core, by way of `Geng.C.Low`, the C backend's first stage
(Dnene244, `docs/m6-jvm.md` §JV11). It runs a program with a `main`, or one
whose root is a value to print, that needs no rows but `core`'s (§JV15). No `geng
make` target uses it.

- `Geng.Jvm.Emit`: `Low` to classes. It says what each thing is on the JVM.
- `Geng.Jvm.Prim`: each primitive, as instructions, a test or a runtime call.
- `Geng.Jvm.ClassFile`: the constant pool, labels, frames and bytes.
- `Geng.Jvm.Build`: a linked program to files, or a refusal naming everything it
  cannot write.
- `runtime/geng/`: the Java every program carries, held to Android's API 26.

`harness/jvm-backend` is its driver, `harness/jvm.py` its check, and
`bench/jvm/run.py` its timings.
