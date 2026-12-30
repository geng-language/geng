# A Geng library for Java

A Geng module can be a JAR that a Java program, or a plugin host such as Ghidra or
Jenkins, loads and calls. It needs Java 21 or later to run.

## The project

```toml
[application]
geng = "0.2.0 <= v < 0.3.0"
runtime = "host"
target = "jvm"
java-package = "org.example.shapes"
```

`runtime = "host"` says it is a library: it has no `main`, and everything the module
exposes is what Java may call. `java-package` is required. Every class in the JAR is in
that package, Geng's own runtime too, so two Geng libraries can be in one Java
program and not meet.

```
geng make Library --output=shapes.jar
```

Only a build with Java source in it needs a JDK.

## Calling it

```elm
module Library exposing (Shape(..), area, longest)

type Shape
    = Circle { radius : Float }
    | Rect { width : Float, height : Float }
    | Empty

area : Shape -> Float

longest : Array String -> Maybe String
```

```java
import org.example.shapes.*;

double a = Library.area(new Shape.Rect(2, 5));

String said = switch (Library.longest(words)) {
  case Maybe_String.Just it -> it.value();
  case Maybe_String.Nothing none -> "no words";
};
```

- A **number, `String`, `Bool`, `Bytes` or array** is Java's own. An array is copied each
  way, so you may write to yours afterwards.
- A **record** is a class with a constructor and a method for each field.
- A **custom type** is a sealed class with a class inside it for each constructor, so
  a `switch` needs no `default`. One whose constructors hold nothing is an `enum`,
  and one with a single constructor is just that class.
- A **type with an argument** is a class for each use: `Maybe_Int`, `Result_String_Point`.
- A **function** is an interface with one method, `call`. Pass a lambda.
- A type whose constructors the module does not expose can be held and handed back.
- `{}` is not an argument, and as an answer is `void`.

A name that is one of Java's words, or a method every object has, gets an underscore:
`new_`, `hashCode_`. The module's class and its types share one package, so a module
`Shape` cannot expose a type `Shape`.

`equals` on these classes is not Geng's `==`. Compare in Geng, or by the fields.

## What to know

- **A call costs about 3 µs**, since it runs on a thread of Geng's with a deep stack
  while yours waits. Hand over a whole buffer, not a byte at a time. Making a record or
  reading a field costs nothing of the kind.
- **A function you pass is called on Geng's thread, not yours.** That matters to Swing
  and to anything kept by thread.
- **Several threads may call at once.**
- **A crash is a `GengException`**, unchecked, and so is a `null` where Geng wants a value.
  The library goes on working. An exception your own function throws comes back to
  you as it was.
- **No `Task` crosses**: Java acts, and Geng computes. An export has one type, with no
  type variable.

## Java of the library's own

A host often wants a Java class by name: Ghidra looks for one that ends in
`Analyzer`. Write it in the project's `src/Ext`, at its package's path, and it is
compiled into the JAR against the finished library:

```java
// src/Ext/org/example/shapes/ShapesPlugin.java
package org.example.shapes;

public final class ShapesPlugin implements some.host.Plugin {
  public double run() { return Library.area(new Shape.Empty()); }
}
```

What the host provides is named in the manifest, as JARs or directories of them, by
the project's directory. They are used to compile and are not put in the JAR:

```toml
java-libraries = ["host/lib", "host/api.jar"]
```
