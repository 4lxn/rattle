# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""Command line entry. Every command prints its findings and exits 0 only when there is none."""

from __future__ import annotations

import argparse
import datetime
import importlib
import json
import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from types import ModuleType

from . import (advisories, before_push, bootstrap_record, checkout, citations, compiler_corrections, corrections, features, figures,
               follow, identity, mutation_gate, original_tests, outside_tests, ports, programs_record, provenance, recheck_record,
               records, registry, same_answers, same_digests, same_facts, same_limits, same_lines, sbom, scan, toolchain, upstream_tests, watch,
               windows_paths)

DEFAULT_ROOT = Path(__file__).resolve().parents[3]


def _fail(title: str, problems: list[str]) -> int:
    if not problems:
        print(f"{title}: ok")
        return 0
    print(f"{title}: {len(problems)} problem(s)", file=sys.stderr)
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)
    return 1


def _tracked(root: Path, prefixes: list[str], worktree: bool) -> list[str]:
    """The files under the given paths: tracked ones, and with `worktree` also the new ones."""
    command = ["git", "-C", str(root), "ls-files", "-z", "--cached"]
    if worktree:
        command += ["--others", "--exclude-standard"]
    done = subprocess.run([*command, "--", *prefixes], capture_output=True, check=True)
    return sorted({name for name in done.stdout.decode("utf-8", "replace").split("\0") if name})


def _policy_document(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def cmd_check(args: argparse.Namespace) -> int:
    failed = before_push.run(before_push.STEPS, before_push.ask(args.root), lambda line: print(line, flush=True))

    def said(*command: str) -> str:
        done = subprocess.run(["git", "-C", str(args.root), *command], capture_output=True, check=True)
        return done.stdout.decode("utf-8", "replace").strip()

    print(before_push.verdict(before_push.STEPS, failed, said("rev-parse", "--short=9", "HEAD"), bool(said("status", "--porcelain"))))
    return 1 if failed else 0


def cmd_registry_check(args: argparse.Namespace) -> int:
    entries, errors = registry.load(args.root / args.file, require_base=not args.no_base)
    code = _fail(f"registry {args.file}", errors)
    if code == 0:
        print(f"  {len(entries)} upstream(s), {sum(1 for entry in entries if entry.repo)} with a repository")
    found, errors = ports.load(args.root / args.ports, entries, args.root)
    code |= _fail(f"ports {args.ports}", errors)
    if not errors:
        print(f"  {len(found)} port(s), {sum(1 for port in found if port.used_by)} used by another crate")
    _, rows, errors = features.load(args.root, found)
    code |= _fail(f"features {features.FILE}", errors)
    if not errors:
        print(f"  {len(rows)} feature(s), {features.count(rows, 'works')} that work, each with a test that passed")
    try:
        taken = corrections.load(args.root)
        policy = _policy_document(args.root / args.policy)
        errors = corrections.check(args.root, taken, provenance.reasons_of(policy), policy["base_commit"])
    except (OSError, ValueError) as error:
        taken, errors = [], [str(error)]
    code |= _fail(f"corrections {corrections.REGISTRY}", errors)
    if not errors:
        print(f"  {len(taken)} correction(s), each with its commit, its files and its tests")
    if (args.root / args.followed).is_file():
        plan, errors = follow.parse(tomllib.loads((args.root / args.followed).read_text(encoding="utf-8")))
        errors += follow.check(plan, entries)
        code |= _fail(f"followed {args.followed}", errors)
        if not errors:
            print(f"  {len(plan.followed)} project(s) read commit by commit, {len(plan.left)} commit(s) read and not taken")
    return code


def cmd_corrections(args: argparse.Namespace) -> int:
    try:
        part = corrections.part_of(corrections.asked_of(corrections.load(args.root), corrections.CARGO), args.part)
        results = corrections.measure(args.root, part, args.out, limit=args.limit)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        return _fail("corrections", [str(error)])

    def said(*command: str) -> str:
        return subprocess.run(command, cwd=args.root / "antt", capture_output=True, check=True, text=True).stdout.strip()

    made = {
        "part": args.part,
        "commit": said("git", "rev-parse", "HEAD"),
        "antt_tree": said("git", "rev-parse", "HEAD:antt"),
        "toolchain": said("rustc", "--version"),
        "corrections": results,
    }
    text = json.dumps(made, indent=2, ensure_ascii=False) + "\n"
    (args.out / "part.json").write_text(text, encoding="utf-8", newline="\n")
    if args.markdown:
        Path(args.markdown).write_text(corrections.markdown(results), encoding="utf-8", newline="\n")
    return _fail("corrections", [f"{it['id']}: {problem}" for it in results for problem in it["problems"]])


def cmd_corrections_record(args: argparse.Namespace) -> int:
    run = json.loads(args.run_json.read_text(encoding="utf-8")) if args.run_json else None
    try:
        parts = [json.loads(path.read_text(encoding="utf-8")) for path in args.part]
        new = corrections.record(parts, corrections.asked_of(corrections.load(args.root), corrections.CARGO), run)
    except (OSError, ValueError) as error:
        return _fail("corrections record", [str(error)])
    text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
    Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    return _fail("corrections record", [f"{it['id']}: {problem}" for it in new["corrections"] for problem in it["problems"]])


def cmd_compiler_corrections(args: argparse.Namespace) -> int:
    try:
        taken = corrections.asked_of(corrections.load(args.root), corrections.BAZEL)
        if args.half is None:
            print("\n".join(compiler_corrections.labels(taken)))
            return 0
        events = compiler_corrections.read(args.events)
        results = compiler_corrections.results(taken, args.half, events)
    except (OSError, ValueError) as error:
        return _fail("corrections of the compiler", [str(error)])
    if args.out:
        text = json.dumps(results, indent=2, ensure_ascii=False) + "\n"
        args.out.write_text(text, encoding="utf-8", newline="\n")
    if args.markdown:
        args.markdown.write_text(compiler_corrections.markdown(results), encoding="utf-8", newline="\n")
    return _fail("corrections of the compiler", [f"{it['id']}: {problem}" for it in results for problem in it["problems"]])


def cmd_provenance_check(args: argparse.Namespace) -> int:
    policy, errors = provenance.load_policy(args.root / args.policy)
    if policy is None:
        return _fail("provenance policy", errors)
    return _fail("provenance", provenance.run(args.root, policy, None if args.worktree else args.head))


def _owned_prefixes(document: dict) -> list[str]:
    prefixes = [entry.rstrip("/") for entry in document.get("owned", [])]
    present = [item for item in document.get("divergence", []) if item.get("kind") != "deleted"]
    return prefixes + [path for item in present for path in provenance.paths_of(item)]


def _owned_files(args: argparse.Namespace) -> list[str]:
    document = _policy_document(args.root / args.policy)
    names = _tracked(args.root, _owned_prefixes(document), args.worktree)
    return [name for name in names if (args.root / name).is_file()]


def _git_log(root: Path, *arguments: str) -> str:
    command = ["git", "-C", str(root), "log", *arguments]
    return subprocess.run(command, capture_output=True, check=True).stdout.decode("utf-8", "replace")


def _git_blob(root: Path, commit: str, path: str) -> bytes:
    """The bytes of a file in a commit, or a NUL byte, which nothing reads, where git does not find it."""
    done = subprocess.run(["git", "-C", str(root), "cat-file", "blob", f"{commit}:{path}"], capture_output=True, check=False)
    return done.stdout if done.returncode == 0 else b"\0"


def _leak_scan_of_commits(args: argparse.Namespace, document: dict) -> int:
    domains = document.get("allowed_email_domains", [])
    base = args.base if args.base is not None else document.get("base_commit", "")
    if not base:
        return _fail("leak scan of commits", ["the policy has no base_commit, and --base was not given"])
    try:
        changes = _git_log(args.root, *scan.LOG_OPTIONS, f"{base}..{args.head}", "--", *_owned_prefixes(document))
        messages = _git_log(args.root, *scan.MESSAGE_OPTIONS, f"{base}..{args.head}", "--")
    except subprocess.CalledProcessError as error:
        return _fail("leak scan of commits", [f"git log failed: {error.stderr.decode('utf-8', 'replace').strip()}"])
    found = scan.scan_commits(changes, domains, lambda commit, path: _git_blob(args.root, commit, path)) + scan.scan_messages(messages, domains)
    problems = [finding for finding in found if finding not in scan.KNOWN_COMMIT_LEAKS]
    if base == document.get("base_commit", ""):
        # Only a scan of the whole history can tell that a known finding is gone.
        problems += [f"{known}: known, and not found: take it out of KNOWN_COMMIT_LEAKS"
                     for known in sorted(scan.KNOWN_COMMIT_LEAKS - set(found))]
    code = _fail("leak scan of commits", problems)
    if code == 0:
        print(f"  the changes of {changes.count(scan.COMMIT_MARK)} commit(s) after the base scanned, line by line,"
              f" and the messages of {messages.count(scan.COMMIT_MARK)}")
    return code


def cmd_leak_scan(args: argparse.Namespace) -> int:
    document = _policy_document(args.root / args.policy)
    if args.commits:
        return _leak_scan_of_commits(args, document)
    domains = document.get("allowed_email_domains", [])
    findings: list[str] = []
    names = _owned_files(args)
    for name in names:
        findings += scan.scan_file(name, (args.root / name).read_bytes(), domains)
    code = _fail("leak scan", findings)
    if code == 0:
        print(f"  {len(names)} file(s) scanned")
    return code


def cmd_identity_check(args: argparse.Namespace) -> int:
    document = _policy_document(args.root / args.policy)
    domains = tuple(domain.lower() for domain in document.get("commit_email_domains", []))
    addresses = tuple(address.lower() for address in document.get("commit_addresses", []))
    if not domains:
        return _fail("commit identities", ["the policy has no commit_email_domains"])
    base = args.base if args.base is not None else document.get("base_commit", "")
    try:
        commits = identity.git_commits(args.root, base, args.head)
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["no output"]
        return _fail("commit identities", [f"git log failed: {detail[0]}"])
    code = _fail("commit identities", identity.check(commits, domains, addresses))
    if code == 0:
        print(f"  {len(commits)} commit(s) checked")
    return code


def _written() -> ModuleType:
    """guizo/site/written.py, which writes the pages that say what other files say first."""
    folder = str(DEFAULT_ROOT / "guizo/site")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    return importlib.import_module("written")


def cmd_refresh(args: argparse.Namespace) -> int:
    changed = _written().write(args.root)
    print("\n".join(changed) if changed else "every page says what the repository says")
    return _fail("docs numbers", figures.problems(args.root, figures.load(args.root)))


def cmd_newest(args: argparse.Namespace) -> int:
    name, record = records.newest(args.root, args.kind, args.has)
    print(record["run"]["databaseId"] if args.run_number else f"{records.FOLDER}/{name}")
    return 0


def cmd_docs_check(args: argparse.Namespace) -> int:
    findings: list[str] = []
    names = [name for name in _owned_files(args) if name.endswith(".md")]
    for name in names:
        text = (args.root / name).read_text(encoding="utf-8", errors="replace")
        findings += scan.broken_links(name, text, lambda target: (args.root / target).exists())
    code = _fail("docs links", findings)
    if code == 0:
        print(f"  {len(names)} Markdown file(s) checked")
    code |= _fail("docs numbers", figures.problems(args.root, figures.load(args.root)))
    behind = sorted(_written().behind(args.root))
    return code | _fail("docs pages", [f"{name} fell behind: python3 guizo/tools/run.py refresh writes it again" for name in behind])


def cmd_advisories(args: argparse.Namespace) -> int:
    locks = [name for name in _tracked(args.root, [], False) if name.rsplit("/", 1)[-1] == "Cargo.lock"]
    try:
        packages = sorted({it for name in locks for it in advisories.pinned((args.root / name).read_text(encoding="utf-8"))})
        found = advisories.fitting(packages)
    except (OSError, ValueError) as error:
        return _fail("advisories", [f"osv.dev gave no answer that can be used: {error}"])
    code = _fail("advisories", advisories.problems(found, advisories.load(args.root)))
    print(f"  {len(packages)} package(s) of {len(locks)} lock file(s) asked about at osv.dev")
    return code


def cmd_citation_check(args: argparse.Namespace) -> int:
    done = subprocess.run(["git", "-C", str(args.root), "ls-files", "-s", "-z"], capture_output=True, check=True)
    entries = done.stdout.decode("utf-8", "replace")
    trees = {None: citations.tree_of(args.root, entries)}
    pages = args.page or [name for name in _tracked(args.root, args.under, args.worktree) if name.endswith(".md")]
    report = citations.Report()
    for name in pages:
        text = (args.root / name).read_text(encoding="utf-8", errors="replace")
        commit = citations.baseline_of(text)
        if commit not in trees:
            try:
                trees[commit] = citations.tree_at(args.root, commit, entries)
            except subprocess.CalledProcessError:
                return _fail("citations", [f"{name}: its baseline commit {commit} is not in this clone"])
        citations.check_page(name, text, trees[commit], report)
    if args.out:
        Path(args.out).write_text("".join(json.dumps(finding.as_dict(), ensure_ascii=False) + "\n"
                                          for finding in report.findings), encoding="utf-8")
    code = _fail("citations", [str(finding) for finding in report.defects()])
    print(f"  {report.pages} page(s), {report.citations} citation(s); {report.quotes_found} of {report.quotes} quoted "
          f"text(s) found in the lines cited beside them; {len(report.candidates())} candidate(s) for a reader")
    return code


def cmd_windows_paths(args: argparse.Namespace) -> int:
    paths = _tracked(args.root, [], args.worktree)
    spelling = None
    if args.program and paths:
        try:
            spelling = windows_paths.asked([str(args.program.resolve())], paths)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            return _fail("windows paths", [f"{args.program}: {error}"])
    code = _fail("windows paths", windows_paths.problems(paths, spelling=spelling))
    if code == 0:
        by = f" The proved program {args.program.name} said what is wrong with a spelling." if args.program else ""
        print(f"  {len(paths)} path(s) checked.{by}")
    return code


def cmd_checkout_check(args: argparse.Namespace) -> int:
    listing = subprocess.run(["git", "-C", str(args.root), "ls-files", "--stage", "-z"], capture_output=True, check=True).stdout
    code = _fail("checkout", checkout.problems(args.root, listing))
    if code == 0:
        print(f"  {len(checkout.recorded(listing))} file(s) read, each with the bytes that git recorded")
    return code


def cmd_same_answers(args: argparse.Namespace) -> int:
    program = [str(args.program.resolve())]
    code = 0
    for name, lists in same_answers.lists(args.root, args.rounds, args.seed):
        count, found = same_answers.differences(program, lists)
        code |= _fail(f"same answers, {name}", found)
        print(f"  {count} list(s) compared")
    return code


def cmd_same_digests(args: argparse.Namespace) -> int:
    program = [str(args.program.resolve())]
    code = 0
    for name, messages in same_digests.messages(args.rounds, args.seed):
        count, found = same_digests.differences(program, messages)
        code |= _fail(f"same digests, {name}", found)
        print(f"  {count} message(s) compared")
    return code


def cmd_same_lines(args: argparse.Namespace) -> int:
    program = [str(args.program.resolve())]
    code = _fail("same lines, no pattern", same_lines.not_refused(program))
    for name, asked in same_lines.questions(args.rounds, args.seed):
        count, found = same_lines.differences(program, asked)
        code |= _fail(f"same lines, {name}", found)
        print(f"  {count} question(s) compared")
    return code


def cmd_same_limits(args: argparse.Namespace) -> int:
    code = 0
    for name, found, note in same_limits.comparisons(str(args.program.resolve()), args.rounds):
        code |= _fail(f"same limits, {name}", found)
        if note:
            print(f"  {note}")
    return code


def cmd_same_facts(args: argparse.Namespace) -> int:
    programs = same_facts.Programs(*([str(path.resolve())] for path in (args.report, args.usage, args.sysinfo)))

    def again() -> int:
        sys.stdout.flush()
        command = [*same_facts.ALONE, sys.executable, "-B", "-W", "error", *sys.argv, "--alone"]
        return subprocess.run(command, check=False).returncode

    code = 0
    for name, found, note in same_facts.comparisons(programs, args.rounds, args.seed, args.alone, again):
        code |= _fail(f"same facts, {name}", found)
        if note:
            print(f"  {note}")
    return code


def cmd_toolchain_freeze(args: argparse.Namespace) -> int:
    try:
        count, missing = toolchain.freeze(toolchain.load(args.actions), args.execroot, args.out, args.package, args.name)
    except (KeyError, OSError, ValueError, toolchain.Broken) as error:
        return _fail("toolchain freeze", [f"{type(error).__name__}: {error}"])
    code = _fail("toolchain freeze", [f"{path} is named and is not there" for path in missing])
    if code == 0:
        print(f"  {count} file(s) and folder(s) that the three steps read")
    return code


def cmd_toolchain_check(args: argparse.Namespace) -> int:
    return _fail("toolchain", toolchain.problems(args.home))


def cmd_toolchain_sbom(args: argparse.Namespace) -> int:
    try:
        made = sbom.of(args.home, args.lock)
    except (IndexError, KeyError, OSError, ValueError, sbom.Unknown) as error:
        return _fail("toolchain sbom", [f"{type(error).__name__}: {error}"])
    args.out.write_text(json.dumps(made, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"toolchain sbom: {len(made['components'])} parts of {made['metadata']['component']['version']}")
    return 0


def cmd_toolchain_record(args: argparse.Namespace) -> int:
    try:
        new = toolchain.record(args.package, args.tried, toolchain.load(args.run_json))
    except (KeyError, OSError, ValueError, toolchain.Broken) as error:
        return _fail("toolchain record", [f"{type(error).__name__}: {error}"])
    Path(args.out).write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"toolchain record: {new['build_info']['version']}, tried on {len(new['tried'])} system(s)")
    return 0


def cmd_programs_record(args: argparse.Namespace) -> int:
    try:
        run = json.loads(args.run_json.read_text(encoding="utf-8"))
        new = programs_record.record(args.root, args.folder, run, args.compiler)
    except (KeyError, OSError, ValueError) as error:
        return _fail("programs record", [f"{type(error).__name__}: {error}"])
    Path(args.out).write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"programs record: {len(new['steps'])} step(s), {len(new['mistakes'])} mistake(s) refused")
    return 0


def cmd_mutation_gate(args: argparse.Namespace) -> int:
    rows: list[mutation_gate.Row] = []
    found: list[str] = []
    for table in args.table:
        try:
            read = mutation_gate.parse_table(table)
        except ValueError as error:
            found.append(f"{table.name}: {error}")
            continue
        found += [f"{table.name}: {problem}" for problem in mutation_gate.validate_rows(args.root, read)]
        rows += read
    if found or args.check:
        return _fail("mutation tables", found)
    try:
        results = mutation_gate.run_rows(args.root, rows, args.timeout, args.jobs)
    except OSError as error:
        return _fail("mutation gate", [str(error)])
    if args.markdown:
        with open(args.markdown, "a", encoding="utf-8", newline="\n") as out:
            out.write(mutation_gate.render_markdown(results))
    code = _fail("mutation gate", mutation_gate.problems(results))
    if code == 0:
        print(f"  {len(results)} mutation(s), each noticed")
    return code


def _transport(args: argparse.Namespace) -> watch.Transport | None:
    if args.via_gh:
        return watch.gh_cli_transport()
    token = os.environ.get(args.token_env, "")
    if not token:
        print(f"the environment variable {args.token_env} is empty", file=sys.stderr)
        return None
    return watch.urllib_transport(token)


def cmd_follow(args: argparse.Namespace) -> int:
    transport = _transport(args)
    if transport is None:
        return 2
    now = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with tempfile.TemporaryDirectory(prefix="follow-", ignore_cleanup_errors=True) as scratch:
        try:
            plan = follow.load(args.root / args.file)
            marks = follow.load_marks(args.root / args.marks)
            report = follow.run(args.root, plan, marks, transport, follow.https_reader, args.objects or Path(scratch), now)
        except (OSError, ValueError, RuntimeError) as error:
            _fail("follow", [str(error)])
            return 2
    text = follow.render(plan, report, now)
    if args.markdown:
        Path(args.markdown).write_text(text, encoding="utf-8", newline="\n")
    if args.out:
        Path(args.out).write_text(json.dumps(follow.as_json(report), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if args.mark:
        (args.root / args.marks).write_text(json.dumps(report.marks, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(text)
    # News is no failure. What the list could not see is one, and so is a list that nobody reads.
    return 1 if report.seen.problems or report.warnings or report.overdue else 0


def cmd_watch(args: argparse.Namespace) -> int:
    entries, errors = registry.load(args.root / args.file, require_base=not args.no_base)
    if errors:
        return _fail(f"registry {args.file}", errors)
    transport = _transport(args)
    if transport is None:
        return 2
    stamp = datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    new = watch.snapshot(entries, transport, stamp)
    previous = args.root / args.previous
    old = json.loads(previous.read_text(encoding="utf-8")) if previous.is_file() else None
    events = watch.diff(entries, old, new)
    report = watch.render_markdown(entries, new, events)
    if args.out:
        Path(args.out).write_text(json.dumps(new, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.markdown:
        Path(args.markdown).write_text(report, encoding="utf-8")
    print(report)
    blocking = [event for event in events if event.kind in set(args.fail_on.split(",")) - {""}]
    return 1 if blocking else 0


def cmd_bootstrap_record(args: argparse.Namespace) -> int:
    run = json.loads(args.run_json.read_text(encoding="utf-8")) if args.run_json else None
    try:
        new = bootstrap_record.draft(args.log.read_text(encoding="utf-8", errors="replace"), args.artifact, run)
        if args.other_list:
            mine = (args.artifact / "guizo-bootstrap" / "files.sha256").read_text(encoding="utf-8")
            new["compared_with_another_list"] = bootstrap_record.compare_checksums(
                bootstrap_record.read_checksums(mine),
                bootstrap_record.read_checksums(args.other_list.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        return _fail("bootstrap record", [str(error)])
    text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    if args.compare is None:
        return 0
    record = json.loads(args.compare.read_text(encoding="utf-8"))
    return _fail(f"bootstrap record against {args.compare.name}", bootstrap_record.differences(new, record))


def cmd_recheck_record(args: argparse.Namespace) -> int:
    try:
        run = json.loads(args.run_json.read_text(encoding="utf-8"))
        new = recheck_record.draft(args.log.read_text(encoding="utf-8", errors="replace"), args.artifact, run,
                                   args.job, args.lane)
    except (OSError, ValueError) as error:
        return _fail("recheck record", [str(error)])
    text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    if args.compare is None:
        return 0
    record = json.loads(args.compare.read_text(encoding="utf-8"))
    return _fail(f"recheck record against {args.compare.name}", recheck_record.differences(new, record))


def cmd_upstream_hunks(args: argparse.Namespace) -> int:
    try:
        wanted = upstream_tests.parse_selection(args.select)
        # Read as bytes: a change to a file with other line ends must stay as it is.
        text = upstream_tests.select_hunks(args.diff.read_bytes().decode("utf-8"), wanted)
    except (OSError, ValueError) as error:
        return _fail("upstream hunks", [str(error)])
    Path(args.out).write_bytes(text.encode("utf-8"))
    print(f"upstream hunks: ok, {sum(len(set(numbers)) for numbers in wanted.values())} hunk(s) of {len(wanted)} file(s)")
    return 0


def cmd_upstream_tests(args: argparse.Namespace) -> int:
    run = json.loads(args.run_json.read_text(encoding="utf-8")) if args.run_json else None
    try:
        new = upstream_tests.record(args.folder, run)
    except (OSError, ValueError) as error:
        return _fail("upstream tests", [str(error)])
    text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
    if args.markdown:
        Path(args.markdown).write_text(upstream_tests.markdown(new), encoding="utf-8", newline="\n")
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    if args.compare is None:
        return 0
    record = json.loads(args.compare.read_text(encoding="utf-8"))
    return _fail(f"upstream tests against {args.compare.name}", upstream_tests.differences(new, record))


def cmd_original_tests(args: argparse.Namespace) -> int:
    run = json.loads(args.run_json.read_text(encoding="utf-8")) if args.run_json else None
    try:
        new = original_tests.record(args.folder, run)
    except (OSError, ValueError) as error:
        return _fail("original tests", [str(error)])
    text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
    if args.markdown:
        Path(args.markdown).write_text(original_tests.markdown(new), encoding="utf-8", newline="\n")
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)
    if args.compare is None:
        return 0
    record = json.loads(args.compare.read_text(encoding="utf-8"))
    return _fail(f"original tests against {args.compare.name}", original_tests.differences(new, record))


def cmd_outside_faults(args: argparse.Namespace) -> int:
    try:
        found = outside_tests.faults(args.items, outside_tests.Builds(args.home))
    except (OSError, ValueError, RuntimeError) as error:
        return _fail("outside faults", [str(error)])
    args.out.write_text(json.dumps(found, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"outside faults: {found['shows_here']} of {found['asked']} show, and {found['showed_in_the_base']} did in the base")
    return 0


def cmd_outside_tests(args: argparse.Namespace) -> int:
    try:
        run = json.loads(args.run_json.read_text(encoding="utf-8")) if args.run_json else None
        new = outside_tests.record(args.folder, run)
    except (OSError, ValueError, KeyError) as error:
        return _fail("outside tests", [f"{type(error).__name__}: {error}"])
    if args.markdown:
        args.markdown.write_text(outside_tests.markdown(new), encoding="utf-8", newline="\n")
    if args.out:
        args.out.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    found = outside_tests.problems(new)
    if args.compare:
        found += outside_tests.back_again(new, json.loads(args.compare.read_text(encoding="utf-8")))
    return _fail("outside tests", found)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="guizo-tools", description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="repository root")
    commands = parser.add_subparsers(dest="command", required=True)

    def with_registry(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--file", default="guizo/registry/upstreams.toml")
        sub.add_argument("--no-base", action="store_true", help="the registry has no base upstream")

    def with_policy(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("--policy", default="guizo/registry/policy.toml")
        sub.add_argument("--worktree", action="store_true", help="include uncommitted and untracked files")

    sub = commands.add_parser("check", help="run every check that a change needs before it is pushed, and say what to do "
                                            "about each one that fails")
    sub.set_defaults(run=cmd_check)

    sub = commands.add_parser("registry-check", help="validate the registries of upstreams, of ports, of features and of corrections")
    with_registry(sub)
    sub.add_argument("--ports", default="guizo/registry/ports.toml", help="the registry of ports")
    sub.add_argument("--policy", default="guizo/registry/policy.toml")
    sub.add_argument("--followed", default=follow.REGISTRY, help="the registry of the projects that are read commit by commit")
    sub.set_defaults(run=cmd_registry_check)

    sub = commands.add_parser("corrections", help="run the tests of the corrections with each of them and without it")
    sub.add_argument("--part", default="1/1", help="which of so many parts of the registry, such as 2/4")
    sub.add_argument("--out", type=Path, required=True, help="a folder for what the tests print, and for part.json")
    sub.add_argument("--markdown", help="write the results as a table here")
    sub.add_argument("--limit", type=int, default=1800, help="the seconds that one run of cargo may take")
    sub.set_defaults(run=cmd_corrections)

    sub = commands.add_parser("corrections-record", help="put the parts of a run of the corrections into one record")
    sub.add_argument("part", nargs="+", type=Path, help="the part.json of one part")
    sub.add_argument("--run-json", type=Path,
                     help=f"the output of gh run view --json {corrections.RUN_JSON_FIELDS}")
    sub.add_argument("--out", required=True, help="write the record here")
    sub.set_defaults(run=cmd_corrections_record)

    sub = commands.add_parser("compiler-corrections", help="judge the tests of the corrections of the compiler")
    sub.add_argument("--half", choices=compiler_corrections.HALVES,
                     help="whether the tests ran with the corrections or without them. Without it, their labels are printed")
    sub.add_argument("--events", type=Path, help="the file of --build_event_json_file of that run, on the machine of the run")
    sub.add_argument("--out", type=Path, help="write how each test ended here, as JSON")
    sub.add_argument("--markdown", type=Path, help="write a table of it here")
    sub.set_defaults(run=cmd_compiler_corrections)

    sub = commands.add_parser("provenance-check", help="check every divergence from the upstream base")
    with_policy(sub)
    sub.add_argument("--head", default="HEAD")
    sub.set_defaults(run=cmd_provenance_check)

    sub = commands.add_parser("leak-scan", help="look for credentials, local paths and personal data")
    with_policy(sub)
    sub.add_argument("--commits", action="store_true",
                     help="scan each line that each commit after the base adds, not the files as they are")
    sub.add_argument("--base", help="with --commits: where to start, by default the policy's base_commit")
    sub.add_argument("--head", default="HEAD", help="with --commits: where to end")
    sub.set_defaults(run=cmd_leak_scan)

    sub = commands.add_parser("identity-check", help="check the author and committer addresses of the fork's commits")
    sub.add_argument("--policy", default="guizo/registry/policy.toml")
    sub.add_argument("--head", default="HEAD")
    sub.add_argument("--base", help="the commit to start after; by default the base commit of the policy")
    sub.set_defaults(run=cmd_identity_check)

    sub = commands.add_parser("docs-check", help="check the relative links of the project's Markdown files, and the numbers "
                                                 "that pages repeat")
    with_policy(sub)
    sub.set_defaults(run=cmd_docs_check)

    sub = commands.add_parser("refresh", help="write the pages again that say what other files of the repository say first")
    sub.set_defaults(run=cmd_refresh)

    sub = commands.add_parser("newest", help="name the last record of a kind, or the run that it is of")
    sub.add_argument("kind", help="the kind, such as antt-suite")
    sub.add_argument("--has", help="a place, such as suites.fork, at which the record has something")
    sub.add_argument("--run-number", action="store_true", help="print the number of its run, and not the name of the file")
    sub.set_defaults(run=cmd_newest)

    sub = commands.add_parser("advisories", help="ask osv.dev which security advisories fit the Rust packages that the tree pins")
    sub.set_defaults(run=cmd_advisories)

    sub = commands.add_parser("citation-check",
                              help="check that each cited file exists, holds the cited lines and the quoted text")
    sub.add_argument("page", nargs="*", help="the Markdown pages to check; by default those under --under")
    sub.add_argument("--under", nargs="+", default=["guizo/docs"], help="folders whose Markdown pages are checked")
    sub.add_argument("--worktree", action="store_true", help="also the pages that are not tracked yet")
    sub.add_argument("--out", help="write every finding, the candidates too, here as JSON lines")
    sub.set_defaults(run=cmd_citation_check)

    sub = commands.add_parser("windows-paths", help="refuse a tracked path that Git for Windows cannot check out")
    sub.add_argument("--worktree", action="store_true", help="also the files that are not tracked yet")
    sub.add_argument("--program", type=Path, help="ask check_windows_paths, built from guizo/programs, what is wrong with a spelling")
    sub.set_defaults(run=cmd_windows_paths)

    sub = commands.add_parser("checkout-check", help="read each file of the checkout and compare it with the one that git recorded")
    sub.set_defaults(run=cmd_checkout_check)

    sub = commands.add_parser("same-answers", help="compare check_windows_paths with the Python rule it was written from")
    sub.add_argument("program", type=Path, help="the program, as Bazel built it")
    sub.add_argument("--rounds", type=int, default=same_answers.ROUNDS, help="how many lists of paths to draw")
    sub.add_argument("--seed", type=int, default=same_answers.SEED, help="the same seed draws the same lists")
    sub.set_defaults(run=cmd_same_answers)

    sub = commands.add_parser("same-digests", help="compare print_sha256 with published digests and with Python's hashlib")
    sub.add_argument("program", type=Path, help="the program, as Bazel built it")
    sub.add_argument("--rounds", type=int, default=same_digests.ROUNDS, help="how many messages to draw")
    sub.add_argument("--seed", type=int, default=same_digests.SEED, help="the same seed draws the same messages")
    sub.set_defaults(run=cmd_same_digests)

    sub = commands.add_parser("same-lines", help="compare print_matching_lines with grep -E")
    sub.add_argument("program", type=Path, help="the program, as Bazel built it")
    sub.add_argument("--rounds", type=int, default=same_lines.ROUNDS, help="how many patterns and texts to draw")
    sub.add_argument("--seed", type=int, default=same_lines.SEED, help="the same seed draws the same ones")
    sub.set_defaults(run=cmd_same_lines)

    sub = commands.add_parser("same-limits", help="compare run_with_limit with timeout and flock, on the same commands")
    sub.add_argument("program", type=Path, help="run_with_limit, as Bazel built it")
    sub.add_argument("--rounds", type=int, default=same_limits.ROUNDS, help="how often a command ends just in time")
    sub.set_defaults(run=cmd_same_limits)

    sub = commands.add_parser("same-facts", help="compare report_host and report_usage with the crate sysinfo")
    sub.add_argument("report", type=Path, help="report_host, as Bazel built it")
    sub.add_argument("usage", type=Path, help="report_usage, as Bazel built it")
    sub.add_argument("sysinfo", type=Path, help="the program of report_host/original, as Cargo built it")
    sub.add_argument("--rounds", type=int, default=same_facts.ROUNDS, help="how many pairs of readings to draw")
    sub.add_argument("--seed", type=int, default=same_facts.SEED, help="the same seed draws the same pairs")
    sub.add_argument("--alone", action="store_true", help="for the namespace that this command makes for itself")
    sub.set_defaults(run=cmd_same_facts)

    sub = commands.add_parser("toolchain-freeze", help="keep what proves and builds a probe program, to do it without Bazel")
    sub.add_argument("--actions", type=Path, required=True, help="what `bazel aquery --output=jsonproto` said of the probe")
    sub.add_argument("--execroot", type=Path, required=True, help="the folder in which Bazel runs its actions")
    sub.add_argument("--package", required=True, help="the package of the probe")
    sub.add_argument("--name", required=True, help="the target of the probe")
    sub.add_argument("--out", type=Path, required=True, help="the new folder to fill")
    sub.set_defaults(run=cmd_toolchain_freeze)

    sub = commands.add_parser("toolchain-check", help="say what a toolchain lacks to prove, build and run a program")
    sub.add_argument("home", type=Path)
    sub.set_defaults(run=cmd_toolchain_check)

    sub = commands.add_parser("toolchain-sbom", help="write what the compiler of a toolchain is made of, in CycloneDX")
    sub.add_argument("home", type=Path)
    sub.add_argument("--lock", type=Path, required=True, metavar="CARGO_LOCK", help="antt/Cargo.lock of the same commit")
    sub.add_argument("--out", type=Path, required=True, metavar="FILE")
    sub.set_defaults(run=cmd_toolchain_sbom)

    sub = commands.add_parser("toolchain-record", help="read what a run of the workflow toolchain left into one record")
    sub.add_argument("package", type=Path, metavar="PACKAGE", help="the folder of the artifact toolchain-record")
    sub.add_argument("tried", type=Path, nargs="+", metavar="TRIED", help="the folder of each artifact toolchain-tried-N")
    sub.add_argument("--run-json", type=Path, required=True, metavar="JSON",
                     help=f"the output of gh run view --json {toolchain.RUN_JSON_FIELDS}")
    sub.add_argument("--out", required=True, metavar="FILE", help="where to write the record")
    sub.set_defaults(run=cmd_toolchain_record)

    sub = commands.add_parser("programs-record", help="read what a run of guizo/ci/programs.sh left into one record")
    sub.add_argument("folder", type=Path, metavar="FOLDER", help="the folder of the artifact programs")
    sub.add_argument("--run-json", type=Path, required=True, metavar="JSON",
                     help=f"the output of gh run view --json {toolchain.RUN_JSON_FIELDS}")
    sub.add_argument("--compiler", default="guizo/measurements/compiler-correction-run-51764204472.json", metavar="RECORD",
                     help="the record of the compiler that proved them")
    sub.add_argument("--out", required=True, metavar="FILE", help="where to write the record")
    sub.set_defaults(run=cmd_programs_record)

    sub = commands.add_parser("mutation-gate", help="check that each targeted mutation of a table is noticed")
    sub.add_argument("table", nargs="+", type=Path, help="a table of guizo/ci/mutations")
    sub.add_argument("--check", action="store_true", help="only check the tables against the code")
    sub.add_argument("--timeout", type=int, default=60, help="seconds that one run of a check may take")
    sub.add_argument("--jobs", type=int, default=os.cpu_count() or 1,
                     help="how many rows may run at once (default: one for each processor)")
    sub.add_argument("--markdown", help="add the verdicts as a table at the end of this file")
    sub.set_defaults(run=cmd_mutation_gate)

    sub = commands.add_parser("watch", help="snapshot the tracked repositories and report changes")
    with_registry(sub)
    sub.add_argument("--previous", default="guizo/registry/snapshots/latest.json")
    sub.add_argument("--out", help="write the new snapshot here")
    sub.add_argument("--markdown", help="write the report here")
    sub.add_argument("--via-gh", action="store_true", help="use the gh command line tool")
    sub.add_argument("--token-env", default="GITHUB_TOKEN")
    sub.add_argument("--fail-on", default="", help="comma separated event kinds that make the command fail")
    sub.set_defaults(run=cmd_watch)

    sub = commands.add_parser("follow", help="list the new commits of the followed projects that nobody here has read")
    sub.add_argument("--file", default=follow.REGISTRY)
    sub.add_argument("--marks", default=follow.MARKS, help="how far the list was read")
    sub.add_argument("--objects", type=Path, help="keep the fetched commits in this folder, outside the repository")
    sub.add_argument("--out", help="write the whole list as JSON here")
    sub.add_argument("--markdown", help="write the list for a person here")
    sub.add_argument("--mark", action="store_true", help="say that the list was read: move the marks to where the projects are now")
    sub.add_argument("--via-gh", action="store_true", help="use the gh command line tool")
    sub.add_argument("--token-env", default="GITHUB_TOKEN")
    sub.set_defaults(run=cmd_follow)

    sub = commands.add_parser("bootstrap-record",
                              help="draft the measured fields of the record of a bootstrap-probe run")
    sub.add_argument("--log", type=Path, required=True, help="the output of gh run view --log")
    sub.add_argument("--artifact", type=Path, required=True, help="the folder the artifact was unpacked into")
    sub.add_argument("--run-json", type=Path,
                     help=f"the output of gh run view --json {bootstrap_record.RUN_JSON_FIELDS}")
    sub.add_argument("--other-list", type=Path, help="the files.sha256 of another run, compared path by path")
    sub.add_argument("--compare", type=Path, help="a written record that must agree with the draft")
    sub.add_argument("--out", help="write the draft here instead of printing it")
    sub.set_defaults(run=cmd_bootstrap_record)

    sub = commands.add_parser("recheck-record", help="draft the record of one job of an antt-recheck run")
    sub.add_argument("--log", type=Path, required=True, help="the output of gh run view --log")
    sub.add_argument("--artifact", type=Path, required=True, help="the folder the job's artifact was unpacked into")
    sub.add_argument("--run-json", type=Path, required=True,
                     help=f"the output of gh run view --json {recheck_record.RUN_JSON_FIELDS}")
    sub.add_argument("--job", help="the name of the job, when the run has more than one")
    sub.add_argument("--lane", help="the name the record gives to the job's machine, such as arm64")
    sub.add_argument("--compare", type=Path, help="a written record that must agree with the draft")
    sub.add_argument("--out", help="write the draft here instead of printing it")
    sub.set_defaults(run=cmd_recheck_record)

    sub = commands.add_parser("upstream-hunks",
                              help="cut the changes of a pull request down to chosen hunks of chosen files")
    sub.add_argument("--diff", type=Path, required=True, help="the changes, as git diff writes them")
    sub.add_argument("--out", required=True, help="write the chosen hunks here")
    sub.add_argument("select", nargs="+", metavar="PATH:HUNK[,HUNK...]", help="a file and its hunks, from 1")
    sub.set_defaults(run=cmd_upstream_hunks)

    sub = commands.add_parser("upstream-tests",
                              help="read what guizo/ci/upstream-tests.sh left into one record")
    sub.add_argument("folder", nargs="+", type=Path, help="the output folder of one case")
    sub.add_argument("--run-json", type=Path,
                     help=f"the output of gh run view --json {upstream_tests.RUN_JSON_FIELDS}")
    sub.add_argument("--markdown", help="write the record as tables here")
    sub.add_argument("--compare", type=Path, help="a written record that the tests must still agree with")
    sub.add_argument("--out", help="write the record here instead of printing it")
    sub.set_defaults(run=cmd_upstream_tests)

    sub = commands.add_parser("original-tests",
                              help="read what guizo/ci/original-tests.sh left into one record")
    sub.add_argument("folder", nargs="+", type=Path, help="the output folder of one part")
    sub.add_argument("--run-json", type=Path,
                     help=f"the output of gh run view --json {original_tests.RUN_JSON_FIELDS}")
    sub.add_argument("--markdown", help="write the record as tables here")
    sub.add_argument("--compare", type=Path, help="a written record that the tests must still agree with")
    sub.add_argument("--out", help="write the record here instead of printing it")
    sub.set_defaults(run=cmd_original_tests)

    sub = commands.add_parser("outside-faults", help="ask the compiler about the faults that TwinRattle has a program for")
    sub.add_argument("items", type=Path, help="the folder of its items, one for each fault")
    sub.add_argument("--home", type=Path, required=True, help="the folder of the installed compiler")
    sub.add_argument("--out", type=Path, required=True, help="write what each program did here, as JSON")
    sub.set_defaults(run=cmd_outside_faults)

    sub = commands.add_parser("outside-tests", help="read what guizo/ci/outside-tests.sh left into one record")
    sub.add_argument("folder", nargs="+", type=Path, help="the output folder of one case")
    sub.add_argument("--run-json", type=Path, help=f"the output of gh run view --json {outside_tests.RUN_JSON_FIELDS}")
    sub.add_argument("--markdown", type=Path, help="write the record as tables here")
    sub.add_argument("--compare", type=Path, help="a written record: a fault that it says is gone may not show")
    sub.add_argument("--out", type=Path, help="write the record here")
    sub.set_defaults(run=cmd_outside_tests)

    args = parser.parse_args(argv)
    args.root = args.root.resolve()
    return args.run(args)
