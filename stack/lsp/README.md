# lsp

A language server for Rattle source files, `.rt` and `.rs` (issue
[#1163](https://github.com/openrattleorg/rattle/issues/1163)). An editor starts
the `lsp` program and speaks the
[Language Server Protocol](https://microsoft.github.io/language-server-protocol/)
with it over standard input and output. AnTT files have
[a server of their own](../../antt/docs/editor-setup.md).

| Feature | Where the answer comes from |
|---|---|
| Errors and warnings as you type | A command that you give, such as a step of the `rattle` compiler |
| Go to definition | The text of the crate, by names and scopes |
| Hover: the declaration and its doc comment | The same |
| Completion: variables, items, fields, methods, variants, keywords | The same |
| Find references | The same, over the workspace if the name is public |
| Document symbols: fields in their type, methods in their `impl` | The text of the file |
| Rename | The same as references, and only where no place is in doubt |

## Errors

Put the command after `--`:

```
lsp -- rattle mir src/lib.rt --crate-name hello --output {out} --interface /path/to/core.interface
```

- It runs when typing pauses for 300 ms. A further change stops it and starts
  again.
- It runs in a copy of the workspace that has the editor's text of each open
  file, so nothing has to be saved. All other files are links, so the copy is
  cheap, but a command that writes to one of them writes to your workspace.
- `{out}` is a file that is thrown away with the copy.
- It reads what the compiler prints: `error: MESSAGE` or
  `error[CODE]: MESSAGE`, then ` --> FILE:LINE:COLUMN`.
- The command comes from your editor's settings alone. Nothing in a workspace
  can choose what runs, but the command itself reads the workspace's files.

Without a command, everything else still works.

## Rename

A rename changes the text of one crate, so it must not guess. It is refused, with
the place and the reason, as soon as one place is in doubt:

- a field or method of a value, as in `p.x`, whose type only the compiler knows;
- a name with several declarations, or one that belongs to a trait;
- `P { x }`, which is a field and a variable at once, and `"{x}"` in a string;
- a name that a contract, a proof, a spec, an attribute or a macro's rule has;
- a name that another crate of the workspace has;
- a new name that is already used in one of the files that would change.

Expect a refusal for most fields and for many methods. A name that only a macro's output has is not seen, so build the
crate after a rename.

## What it does not know

It has no types. `x.len` therefore leads to every field and method `len` of the
crate, and completion after `x.` offers those of all types; after `self.` and
`Self::` only the type's own. Items that a macro writes, names renamed with `as`
and generic parameters are not found. When the crate has no such name, the rest
of the workspace is searched. The check needs symbolic links, so it runs on
macOS and Linux only.

For the same reason references show each place that has the name and could mean
it, which can be too many. Better answers need three things that no step of
`rattle` prints today: where each name was declared, the type of each
expression, and which name of AnTT each name in a contract or proof stands for.

## Use it in an editor

Build it with `stack/test.sh lsp`; with `STACK_OUT=DIR` the program is
`DIR/lsp`. Give an editor's generic language client that path, `--` and the
command as arguments, for files that end in `.rt`, and the folder that the
command's paths start from as the workspace.

Nothing here is proved. Tests: `stack/test.sh lsp`. Negative controls:
`stack/controls.py lsp`.
