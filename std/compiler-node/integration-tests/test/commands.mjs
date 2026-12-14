import * as path from "node:path";
import * as os from "node:os";
import * as fs from "node:fs";
import { describe, it } from "node:test";
import { runner } from "clet";

const rootDir = path.resolve();
const packageDir = path.resolve("..");
const appDir = path.resolve("bin");
const homeDir = os.homedir();

describe("compiler-node", () => {
  describe("finding geng.toml", () => {
    it("Finds correct geng.toml path", () => {
      return runner()
        .cwd(rootDir)
        .fork("bin/app", ["find geng.toml"], {})
        .stdout(path.join(rootDir, "geng.toml"));
    });

    it("Finds correct geng.toml path from sub-folder", () => {
      return runner()
        .cwd(appDir)
        .fork("app", ["find geng.toml"], {})
        .stdout(path.join(rootDir, "geng.toml"));
    });

    it("Outputs error message if geng.toml couldn't be found", () => {
      return runner()
        .cwd(homeDir)
        .fork(path.join(appDir, "app"), ["find geng.toml"], {})
        .stdout("ENOENT");
    });
  });

  // Node has no TOML reader, and these manifests are written one entry to a
  // line, so the expectation is read from the file with a pattern per line.
  const expectedOf = (file) => {
    const text = fs.readFileSync(file, "utf-8");
    const expected = { dependencies: {}, sources: [] };
    let table = "";
    for (const line of text.split("\n")) {
      const header = line.match(/^\[([a-z.]+)\]$/);
      const entry = line.match(/^"?([^"=]+?)"? = (.*)$/);
      if (header) {
        table = header[1];
        if (table === "application" || table === "package") expected.type = table;
      } else if (entry && table === "package" && (entry[1] === "name" || entry[1] === "version")) {
        expected[entry[1]] = JSON.parse(entry[2]);
      } else if (entry && table === "dependencies") {
        expected.dependencies[entry[1]] = JSON.parse(entry[2]);
      } else if (entry && table === "sources") {
        expected.sources.push(entry[1]);
      }
    }
    expected.sources.sort();
    return expected;
  };

  describe("parsing geng.toml", () => {
    it("Correctly parses the integration test project's geng.toml", () => {
      const expected = expectedOf(path.join(rootDir, "geng.toml"));
      return runner()
        .cwd(rootDir)
        .fork("bin/app", ["parse geng.toml"], {})
        .expect(({ assert, result }) => {
          assert.deepStrictEqual(JSON.parse(result.stdout), expected);
        });
    });

    it("Correctly parses the package's geng.toml", () => {
      const expected = expectedOf(path.join(packageDir, "geng.toml"));
      return runner()
        .cwd(packageDir)
        .fork("integration-tests/bin/app", ["parse geng.toml"], {})
        .expect(({ assert, result }) => {
          assert.deepStrictEqual(JSON.parse(result.stdout), expected);
        });
    });

    it("A source whose key has no / in it is told how a package from elsewhere is named", () => {
      return runner()
        .cwd(path.join(rootDir, "test/bare-source"))
        .fork(path.join(appDir, "app"), ["parse geng.toml"], {})
        .stdout(/inventory has no \/ in it/)
        .stdout(/github\.com\/someone\/inventory/)
        .notStdout(/comes with the toolchain, in its standard library/);
    });
  });

});
