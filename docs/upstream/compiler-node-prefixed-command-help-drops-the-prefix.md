# A `package` command's `--help` gives its usage without `package`

**Repository:** `gren-lang/compiler-node`
**Found against:** `gren` 0.6.6
**Filed:** [compiler-node#19](https://github.com/gren-lang/compiler-node/issues/19), 2026-12-04.

The help text of every command under the `package` prefix shows how to run it
without the prefix, so the line meant to be copied does not work:

| command | usage line it prints | what runs it |
|---|---|---|
| `gren package validate --help` | `gren validate` | `gren package validate` |
| `gren package diff --help` | `gren diff <one-of>` | `gren package diff …` |
| `gren package install --help` | `gren install <one-of>` | `gren package install …` |

`gren validate` is refused (`I don't recognize this command: validate`).

`gren package` alone lists the commands with the prefix, so only the help of a
single command is wrong. The usage line is built from the program's name and
the command's word, and for a command reached through `Cli.Parser.withPrefix`
the prefix is not part of either.

## Reproduction

```
$ gren package validate --help
The `validate` command checks that you've done everything necessary for others in
the Gren community to use your package as a dependency:

    gren validate
…
$ gren validate
I don't recognize this command: validate
```

Related, and separate: [compiler-node#18](https://github.com/gren-lang/compiler-node/issues/18),
the flags heading printed for a command with no flags, which `gren package diff
--help` also shows.
