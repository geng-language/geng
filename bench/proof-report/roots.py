"""Where each module of puritty's program is, for the HTML report."""
import pathlib, re
H = pathlib.Path.home() / "prj"
LINE = re.compile(r"^((?:[A-Z]\w*\.)*[A-Z]\w*)\.(\S+) (\d+):(\d+) (.*?): (proved|refuted|undecided|not checked|inferred)(.*)$")


def roots():
    r = {"puritty vt": H / "puritty/vt/src", "puritty app": H / "puritty/app/src",
         "puritty x11": H / "puritty/packages/x11/src", "core": H / "geng-lang/vendor/gren-lang/core/src"}
    for p in sorted((H / "geng-lang/packages").iterdir()):
        if (p / "src").is_dir():
            r["geng-language/" + p.name] = p / "src"
    for p in sorted((H / "geng-lang/vendor/gilramir").rglob("geng.toml")):
        if (p.parent / "src").is_dir() and "tests" not in p.parts:
            r["gilramir/" + str(p.parent.relative_to(H / "geng-lang/vendor/gilramir"))] = p.parent / "src"
    return r
