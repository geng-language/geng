# Packages: where they come from

Where a package comes from, how `[sources]` and your own configuration change
that, how to add and upgrade one, and how to publish one.

There is no registry. A package is named by where it lives, such as
`github.com/someone/textdiff`, and comes from that git repository. Its
versions are the repository's tags, and `geng.lock` records the commit each
tag named, so a later build gets the same code.

## Finding the repository

The name is a host and a path, and the repository is some prefix of it. A
package can sit at the root of its repository or in a directory below it:
`git.example.com/tools/checks/verify` may be the directory `verify` of the
repository `git.example.com/tools/checks`. Geng settles where the
repository ends in this order:

1. **A `[sources]` entry** for the name or a prefix of it, described below.
2. **A path element ending in `.git`** ends the repository there:
   `git.example.com/tools/checks.git/verify` is the directory `verify` of
   `git.example.com/tools/checks.git`. Nothing is probed.
3. **A well-known host** has its repositories at the first three elements:
   `github.com`, `bitbucket.org`, `codeberg.org`, `gitea.com`, `opendev.org`
   and `git.sr.ht` (SourceHut, whose owners are written `~user`, as in
   `git.sr.ht/~someone/tools`). `gitlab.com`
   is not one: a GitLab group can hold subgroups, so a repository there may
   be deeper, and it is found by asking. GitLab refuses a prefix that is not
   a repository at once, so that costs about a second.
4. **Otherwise Geng asks the server**, shortest prefix first, and the first
   prefix that answers is the repository. For each prefix it tries
   `https://<prefix>` and then `ssh://git@<host>/<rest of the prefix>`, so for
   `git.example.com/tools/checks/verify` it lists the tags of

   ```
   https://git.example.com/tools
   ssh://git@git.example.com/tools
   https://git.example.com/tools/checks
   ssh://git@git.example.com/tools/checks
   ```

   and stops at the first that answers. `geng.lock` records the repository it
   found, so the next build does not ask again.

Probing costs a `git ls-remote` for each URL tried. Each may take up to 30
seconds before Geng gives up on it, and an `ssh://` URL whose host does not
answer takes up to 15. A `.git` element in the name, or a `[sources]` entry,
spares a server that is slow to say no.

## Versions are tags

A package at the root of its repository is tagged `v1.2.0`. One in a
directory is tagged with the directory first: `verify/v1.2.0`. One
repository can hold several packages, each with its own tags.

A tag is never followed if it moves. `geng.lock` keeps the commit each tag
named, and a build refuses a tag that names another commit now.

## `[sources]`: taking a package from somewhere else

`[sources]` says where packages come from, instead of what their names say.
A key is a name or a prefix of names, and the longest key that is a prefix
of a package's name is the one that applies. A key with no `/`, such as
`core`, is refused: those names belong to the standard library. There are
four forms:

```toml
[sources]
# A directory: the package is there, at whatever version its geng.toml says.
"github.com/someone/textdiff" = { path = "../textdiff" }

# A repository at another URL: the key is where the repository ends.
"github.com/someone/platforms" = "https://mirror.example.com/platforms.git"

# Every repository under a prefix, at another URL. The key and the value
# both end in a slash; the rest of the repository's path is appended to the
# value. Where a repository ends is still found by asking, as above, but
# with this one URL for each prefix.
"git.example.com/" = "ssh://git@git.example.com:7999/"

# A repository at a commit, rather than at a tag. The rev is a commit hash,
# at least seven hexadecimal digits.
"codeberg.org/someone/toml" = { git = "https://codeberg.org/someone/toml", rev = "3f2a9c1" }
```

`[sources]` can be in three places. When two have the same key, the first
of them is used:

1. the project's `geng.toml`;
2. the workspace's root `geng.toml`, for every member;
3. your own `~/.config/geng/config.toml` (or `$XDG_CONFIG_HOME/geng/config.toml`),
   for every project you build. A `path` there is relative to the file.

The third is where to say how your organization's server is reached, once
for every project:

```toml
# ~/.config/geng/config.toml
[sources]
"git.example.com/" = "ssh://git@git.example.com:7999/"
```

A published package may not take a dependency from a `path`, since nobody
who installs it has the directory. `geng package validate` refuses one.

## How git runs

Geng runs your `git`, so your `~/.gitconfig` and `~/.ssh/config` apply. An
`insteadOf` rule works as it does for any other git command:

```
[url "ssh://git@git.example.com:7999/"]
    insteadOf = https://git.example.com/
```

turns the `https://` URLs Geng tries into `ssh://` ones on another port, and
a `Host` entry in `~/.ssh/config` can give a host its port, user and key.
The default `ssh://` URL uses port 22 and the user `git`; a server that
listens elsewhere, as Bitbucket Server often does on 7999, needs one of
these, or a `[sources]` prefix as above.

Nothing is at git's terminal to answer a question, so Geng sets, unless you
have set them yourself:

- `GIT_TERMINAL_PROMPT=0`: a password prompt fails rather than waits;
- `GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=15'`: ssh asks for
  no passphrase or host key, and gives up on a host that does not answer;
- `GIT_ALLOW_PROTOCOL=file:git:http:https:ssh`: git's own transports only.

So credentials have to work without a prompt: an ssh key the agent holds, or
a credential helper for `https`. A host's key has to be in `known_hosts`
already; `ssh git@<host>` once by hand adds it.

When no URL answers, the report lists each one Geng tried and the first line
git wrote about it.

## Using a package

```
geng package install github.com/someone/textdiff
```

adds it to `[dependencies]` at its newest release, as the range from that
release up to the next breaking one (`0.3.1 <= v < 0.4.0`, or
`1.2.0 <= v < 2.0.0`), and writes `geng.lock`. Each package is built at the
highest version anything asks for, and the version a range asks for is its
lower bound, so a newer release is never taken by itself. `geng package outdated` lists the dependencies that
have one, and `geng package upgrade` moves them to it, each to the range from
its newest release, after showing the plan; `geng package upgrade NAME` moves
one. A move to a new major version can break your code, and the plan says
which; `geng package diff NAME 1.2.0 2.0.0` shows what changed.
`geng package uninstall NAME` takes one out.

## Publishing a package

`geng init --package` in a clone names the package from the clone's `origin`
remote and the directory it is run in, so that the name is where `install`
will find it: in the directory `verify` of a clone of
`git@git.example.com:tools/checks.git`, it is
`git.example.com/tools/checks/verify`.

Before publishing, `geng package preview` shows the package's documentation in
a browser as it will look once published, at `http://127.0.0.1:8000/`, with
every dependency's beside it so their types are links. It draws the pages
again whenever a source file, the README or `geng.toml` changes, and an open
page reloads itself. It shows the documentation as it is, gaps and all, and
lists what `geng package validate` will refuse in a banner on each page and in
the terminal. `--port` chooses the port, and `--host=0.0.0.0` serves it on
every interface, for a browser on another machine.

Publishing is tagging. With the version in `geng.toml`:

```
geng package validate          # checks it is ready
git tag verify/v1.2.0          # or v1.2.0 at the repository's root
git push origin verify/v1.2.0
```

`geng package validate` finds the package's repository as above and lists
its tags, to check that the version is new, that a first version is `0.1.0`
or `1.0.0`, and that the number matches how the API changed; it says which
URLs it will try before it asks. `geng package validate --offline` asks
nothing and checks the rest: the manifest, the README and license, the tag,
that nothing changed in the package's directory since the tag, and that the
package builds. `geng package bump` works out the next version from the API's
changes, refusing one that is published already, and `geng package diff`
shows them.

A change is the largest of these:

| the change                                                  |       |
|-------------------------------------------------------------|-------|
| a module, type, alias, class or value removed or changed    | MAJOR |
| a type loses an instance: without `Eq` it is no `Dict` key  | MAJOR |
| an instance, or a signature, asks more of a type variable   | MAJOR |
| a module builds for fewer targets                           | MAJOR |
| any of these added, a type's constructors exposed, an       |       |
| instance gained or one that asks less, more targets         | MINOR |
| anything else                                               | PATCH |

A refinement or an ownership fact that changed is weighed by what it asks of
a caller: see `geng help refinements` and `geng help ownership`.
