#!/usr/bin/env node
// The front end's first build, without a front end (geng-lang releasing.md
// §RL22.26). `build_front_end.sh` builds `app` with the `app` it already has;
// a checkout has none, since `app` is built, not kept. This script is the
// little of the front end that one build of `compiler/` needs: it reads the
// manifests, finds the standard packages the sources import, reads every
// source, and hands the backend the command the front end would, as
// GENG_BOOTSTRAP's unchecked build. `build_front_end.sh` then has the `app` it
// wants, and builds the checked one with it.
//
//   node bootstrap.js OUTPUT          # build compiler/'s Main into OUTPUT
//   node bootstrap.js --command       # print the backend's command instead
//
// It knows one project, compiler/, built for node: a manifest it does not
// read is refused, not guessed at. `harness/bootstrap.py` holds its command to
// the front end's own, value for value.
"use strict";
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const COMPILER = __dirname;
const STD = process.env.GENG_STD || path.resolve(COMPILER, "../std");

function fail(message) {
  process.stderr.write(`bootstrap.js: ${message}\n`);
  process.exit(1);
}

// --- TOML: the subset the manifests are written in -------------------------
// Tables, `key = value`, comments, and values that are strings, arrays of
// them (over several lines too) and inline tables of strings.

function parseToml(text, file) {
  const out = {};
  let table = out;
  let i = 0;
  const bad = (what) => fail(`${file}: ${what} at offset ${i}`);
  const skip = () => {
    for (;;) {
      while (i < text.length && " \t\r\n".includes(text[i])) i++;
      if (text[i] === "#") while (i < text.length && text[i] !== "\n") i++;
      else return;
    }
  };
  const inline = () => {
    while (i < text.length && (text[i] === " " || text[i] === "\t")) i++;
  };
  const string = () => {
    if (text[i] !== '"') bad("a string expected");
    i++;
    let s = "";
    while (text[i] !== '"') {
      if (i >= text.length || text[i] === "\n") bad("an unterminated string");
      if (text[i] === "\\") {
        const c = text[i + 1];
        const simple = { '"': '"', "\\": "\\", n: "\n", t: "\t", r: "\r", b: "\b", f: "\f" };
        if (c in simple) { s += simple[c]; i += 2; }
        else if (c === "u" || c === "U") {
          const n = c === "u" ? 4 : 8;
          s += String.fromCodePoint(parseInt(text.slice(i + 2, i + 2 + n), 16));
          i += 2 + n;
        } else bad("an escape it does not know");
      } else s += text[i++];
    }
    i++;
    return s;
  };
  const key = () => {
    if (text[i] === '"') return string();
    const m = /^[A-Za-z0-9_-]+/.exec(text.slice(i));
    if (!m) bad("a key expected");
    i += m[0].length;
    return m[0];
  };
  const value = () => {
    if (text[i] === '"') return string();
    if (text[i] === "[") {
      i++;
      const items = [];
      for (;;) {
        skip();
        if (text[i] === "]") { i++; return items; }
        items.push(value());
        skip();
        if (text[i] === ",") i++;
        else if (text[i] !== "]") bad("',' or ']' expected");
      }
    }
    if (text[i] === "{") {
      i++;
      const t = {};
      for (;;) {
        inline();
        if (text[i] === "}") { i++; return t; }
        const k = key();
        inline();
        if (text[i] !== "=") bad("'=' expected");
        i++;
        inline();
        t[k] = value();
        inline();
        if (text[i] === ",") i++;
      }
    }
    if (text.startsWith("true", i)) { i += 4; return true; }
    if (text.startsWith("false", i)) { i += 5; return false; }
    bad("a value it does not read");
  };
  for (;;) {
    skip();
    if (i >= text.length) return out;
    if (text[i] === "[") {
      i++;
      table = out;
      for (;;) {
        const name = key();
        table = table[name] = table[name] || {};
        if (text[i] !== ".") break;
        i++;
      }
      if (text[i] !== "]") bad("']' expected");
      i++;
      continue;
    }
    const k = key();
    inline();
    if (text[i] !== "=") bad("'=' expected");
    i++;
    inline();
    table[k] = value();
  }
}

function manifest(dir) {
  const file = path.join(dir, "geng.toml");
  if (!fs.existsSync(file)) fail(`${file} is missing`);
  return parseToml(fs.readFileSync(file, "utf8"), file);
}

// --- runtimes, as std/compiler's Compiler.Runtime has them -----------

const PLATFORM = { any: "common", browser: "browser", node: "node", beam: "node", os: "node", linux: "node", windows: "node", host: "host" };
const TARGETS = {
  any: ["beam", "js", "native", "wasm"], browser: ["js", "wasm"], node: ["js", "wasm"],
  beam: ["beam"], os: ["native"], linux: ["native"], darwin: ["native"], windows: ["native"], host: ["native"],
};
// what a node build can use: a package for any runtime, or for node
const usable = (runtime) => runtime === "any" || runtime === "node";

function nextMinor(version) {
  const [major, minor] = version.split(".").map(Number);
  return major === 0 ? `0.${minor + 1}.0` : `${major + 1}.0.0`;
}

// The range a standard dependency is given, as the front end's
// SemanticVersionRange.compatibleWith gives it: from the version's series,
// patch 0, so that 0.1.1's packages ask for 0.1.0 <= v < 0.2.0, as the
// front end's do (releasing.md §RL23 item 11).
function compatibleWith(version) {
  const [major, minor] = version.split(".").map(Number);
  return `${major}.${minor}.0 <= v < ${nextMinor(version)}`;
}

// --- sources ------------------------------------------------------------------

// Every module under a source directory, by name: `.geng` files, and the `.js`
// a JavaScript build's externs are, as the front end reads them. A path is
// the directory as written and the file below it, not normalized: the front
// end's are `compiler/../std/format/src/...`.
function sourcesIn(dir) {
  const found = {};
  const walk = (d) => {
    for (const entry of fs.readdirSync(d, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
      const p = path.join(d, entry.name);
      if (entry.isDirectory()) walk(p);
      else if (/\.(geng|js)$/.test(entry.name)) {
        const name = path.relative(dir, p).replace(/\.(geng|js)$/, "").split(path.sep).join(".");
        found[name] = [dir, ...path.relative(dir, p).split(path.sep)].join("/");
      }
    }
  };
  walk(dir);
  return found;
}

// The modules a source imports: the `import` lines at column zero between
// `module` and the first declaration, outside comments
// (Terminal.StandardLibrary.importsOf).
function importsOf(source) {
  const imports = [];
  let depth = 0;
  let header = false;
  const count = (needle, line) => line.split(needle).length - 1;
  for (const line of source.split("\n")) {
    const after = Math.max(0, depth + count("{-", line) - count("-}", line));
    const atZero = line !== "" && !" \t\r".includes(line[0]);
    if (depth > 0 || !atZero || line.startsWith("--") || line.startsWith("{-")) { depth = after; continue; }
    if (/^(port |effect )?module /.test(line)) { header = true; depth = after; continue; }
    if (!header) { depth = after; continue; }
    const m = /^import\s+([A-Za-z0-9_.]+)/.exec(line);
    if (!m) break;
    imports.push(m[1]);
    depth = after;
  }
  return imports;
}

// --- the standard library and the packages -----------------------------------

function exposedOf(pkg) {
  const e = (pkg.modules || {}).exposed;
  if (Array.isArray(e)) return e;
  if (e && typeof e === "object") return Object.values(e).flat();
  return [];
}

function standardIndex() {
  const owners = {};
  for (const name of fs.readdirSync(STD).sort()) {
    const dir = path.join(STD, name);
    if (name === "core" || !fs.existsSync(path.join(dir, "geng.toml"))) continue;
    const m = manifest(dir);
    if (!usable(m.platform.runtime)) continue;
    for (const mod of exposedOf(m)) (owners[mod] = owners[mod] || []).push(m.package.name);
  }
  return owners;
}

function main() {
  const args = process.argv.slice(2);
  const printOnly = args[0] === "--command";
  const output = printOnly ? null : args[0];
  if (!printOnly && !output) fail("usage: node bootstrap.js OUTPUT | --command");

  const app = manifest(COMPILER).application;
  if (!app || app.runtime !== "node") fail("compiler/geng.toml is not a node application");
  const appManifest = manifest(COMPILER);
  const pathSources = appManifest.sources || {};
  const owners = standardIndex();

  // the packages, loaded as they are reached
  const packages = {};
  const load = (name) => {
    if (packages[name]) return packages[name];
    let dir, local;
    if (pathSources[name]) { dir = path.resolve(COMPILER, pathSources[name].path); local = true; }
    else if (!name.includes("/") && fs.existsSync(path.join(STD, name, "geng.toml"))) { dir = path.join(STD, name); local = false; }
    else fail(`no way to find ${name}: not standard, and no [sources] path`);
    const m = manifest(dir);
    if (m.package.name !== name) fail(`${dir}/geng.toml names ${m.package.name}, not ${name}`);
    const files = sourcesIn(path.join(dir, "src"));
    const texts = {};
    for (const [mod, file] of Object.entries(files)) texts[mod] = fs.readFileSync(file, "utf8");
    const pkg = { dir, local, manifest: m, texts, listed: Object.assign({}, m.dependencies || {}) };
    packages[name] = pkg;
    for (const dep of Object.keys(pkg.listed)) load(dep);
    pkg.standard = standardFor(texts, Object.keys(pkg.listed));
    for (const dep of pkg.standard) load(dep);
    return pkg;
  };

  // the standard packages a set of modules imports, which neither they nor
  // the dependencies listed provide (Terminal.StandardLibrary.include)
  const standardFor = (texts, listed) => {
    const provided = new Set(Object.keys(texts));
    for (const dep of listed) for (const mod of exposedOf(load(dep).manifest)) provided.add(mod);
    const found = new Set();
    for (const text of Object.values(texts)) {
      for (const mod of importsOf(text)) {
        if (provided.has(mod) || !owners[mod]) continue;
        found.add(owners[mod][0]);
      }
    }
    return [...found].sort();
  };

  // the project
  const dirs = app["source-directories"] || ["src"];
  const projectFiles = {};
  for (const d of dirs) Object.assign(projectFiles, sourcesIn(`${COMPILER}/${d}`));
  const projectTexts = {};
  for (const [mod, file] of Object.entries(projectFiles)) projectTexts[mod] = fs.readFileSync(file, "utf8");
  const direct = Object.keys(appManifest.dependencies || {});
  for (const dep of direct) load(dep);
  const projectStandard = standardFor(projectTexts, direct);
  for (const dep of projectStandard) load(dep);
  load("core");

  const directSet = new Set([...direct, ...projectStandard]);
  const chosen = (names) => Object.fromEntries(names.sort().map((n) => [n, packages[n].manifest.package.version]));
  const all = Object.keys(packages).sort();

  const outline = (pkg) => {
    const p = pkg.manifest.package;
    const platform = pkg.manifest.platform || {};
    const deps = Object.assign({}, pkg.listed);
    for (const s of pkg.standard) {
      const v = packages[s].manifest.package.version;
      deps[s] = compatibleWith(v);
    }
    const o = {
      type: "package",
      platform: PLATFORM[platform.runtime] || platform.runtime,
      name: p.name,
      summary: p.summary,
      license: p.license,
      version: p.version,
      "exposed-modules": pkg.manifest.modules.exposed,
      "gren-version": p.geng,
      dependencies: Object.fromEntries(Object.keys(deps).sort().map((k) => [k, deps[k]])),
    };
    if (platform.target === undefined) {
      o.runtime = platform.runtime;
      o["runtime-targets"] = TARGETS[platform.runtime];
    } else o.target = platform.target;
    return o;
  };

  const command = {
    command: "make",
    optimize: false,
    sourcemaps: false,
    output: output ? { type: "exe", path: path.resolve(output) } : null,
    "report-json": false,
    "project-path": COMPILER,
    "entry-points": ["Main"],
    "project-outline": {
      type: "application",
      platform: PLATFORM[app.runtime],
      target: TARGETS[app.runtime][0],
      "source-directories": dirs,
      "gren-version": app.geng.split(" ")[0],
      dependencies: {
        direct: chosen(all.filter((n) => directSet.has(n))),
        indirect: chosen(all.filter((n) => !directSet.has(n))),
      },
    },
    sources: Object.fromEntries(Object.keys(projectFiles).sort().map((m) => [m, { path: projectFiles[m], data: projectTexts[m] }])),
    dependencies: Object.fromEntries(all.map((n) => [n, {
      path: packages[n].dir,
      outline: outline(packages[n]),
      sources: packages[n].texts,
      local: packages[n].local,
    }])),
    simulate: false,
  };

  const json = JSON.stringify(command) + "\n";
  if (printOnly) { process.stdout.write(json); return; }

  // The backend takes a build as unchecked only when GENG_BOOTSTRAP is its own
  // directory and it runs from there (review R13).
  const backend = path.join(COMPILER, "geng");
  const run = spawnSync(backend, [], {
    cwd: COMPILER, input: json, stdio: ["pipe", "inherit", "inherit"],
    env: Object.assign({}, process.env, { GENG_BOOTSTRAP: COMPILER, NO_COLOR: "1" }),
    maxBuffer: 1 << 30,
  });
  if (run.error) fail(`could not run ${backend}: ${run.error.message}`);
  process.exit(run.status === null ? 1 : run.status);
}

main();
