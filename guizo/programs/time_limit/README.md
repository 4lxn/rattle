# Running a program with a time limit

The library `time_limit` decides what to do with a command that has a time limit. The program [`run_with_limit`](../run_with_limit/src/main.rt) does it. It starts the command and waits for it. When the time is up it asks the command to end, and some time later it ends it. With `--alone FILE`, no second copy runs beside the first.

```console
$ run_with_limit 0.5 0.5 sleep 5; echo $?
124
$ run_with_limit 0.5 0.5 sh -c 'trap "" TERM; sleep 5; sleep 5'; echo $?
137
$ run_with_limit --alone lock 2 1 sleep 1 &
$ run_with_limit --alone lock 2 1 true; echo $?
run_with_limit: somebody else holds the lock
123
```

The form is `run_with_limit [--alone FILE] LIMIT GRACE PROGRAM [ARGUMENT]...`. Both times are in seconds, with at most three digits after a point, and neither may be 0. The status is the one that `timeout -k GRACE LIMIT` of the GNU coreutils gives, and 123 is this program's own:

| Status | When |
|---|---|
| The command's own | It ended in time |
| 128 and the number | A signal ended it in time |
| 124 | The time was up, and it ended when it was asked |
| 137 | The time was up, and it had to be ended |
| 123 | Somebody else holds the lock of `FILE` |
| 125 | The arguments can't be read, the lock can't be taken, or there is no memory or no room for a process |
| 126, 127 | The command can't be started, or is not there |

## What stands in for the pidfile, the second copy and the watchdog

| In a script | What goes wrong with it | What stands in for it here |
|---|---|---|
| A file with the number of a process, to end it later | The process has ended, Linux has given its number to another one, and that one gets the signal | Nobody writes the number down. The program is the parent, so the number stays the child's until it waits for the child. It is proved that no signal is sent after that |
| A look at whether another copy runs | Two copies look at once and both see none. Or the file that says "I run" is still there after a crash | `--alone FILE` takes a lock and never looks whether the file is there. Linux gives the lock back when the program ends, however it ends |
| A second process that sleeps and then ends the first, a watchdog | It outlives the work and ends something else, or it dies first and nobody notices | `LIMIT` and `GRACE`. The one that waits is the one that ends the command, and it is gone when the command is |

One hole is left. When `run_with_limit` itself gets a signal, it ends, and the command goes on with no limit. `timeout` passes the signal on.

## What is proved

| In the contract | In words |
|---|---|
| `result ≡ rules.next limits ended sent now` | What comes next is what [Rules.antt](specs/Rules.antt) says, for every two times, every moment and everything that was sent so far. |
| `asks_after_the_limit`, `forces_after_the_grace` | It says to ask the command to end only when the limit is up, nothing was sent yet and nobody has waited for it. It says to end it only when it was asked before and the time in between has passed. |
| `finishes_after_the_child`, `waits_for_a_child` | It says to finish only when it is known how the command ended, and to wait only while that is not known. |
| `result ≡ rules.status sent end`, `rules.not_started error`, `rules.end_of word` | The status is the one of the table above, and the word of `waitpid` is read as its manual page says. |
| `result ≡ rules.request arguments.now` | The arguments mean what the rules make of them. A word that is no time, a time of 0 and a missing command are refused. |
| `#![total]` | Every function of the library ends, and none panics. It may abort when memory runs out. |
| `still_runs`, on `signal` in [child.rt](../run_with_limit/src/child.rt) | A signal goes to the child only while the last answer of `waitpid` that the program noted was 0. That is what it says of a child that still runs. |
| `specs.Reads`, on `look` | How long the child has run is what Linux said when it was asked for the time just then, in milliseconds, less what was noted at the start. |
| `specs.MaySend`, on the same function | `SIGTERM`, and the `SIGCONT` after it, go out once the limit is up and nothing was sent. `SIGKILL` goes out only after them, and after the time in between. No other signal goes out. |
| `child <ℤ pos 0 -ℤ pos 1`, on `kill` | Each signal goes to one group of processes, and never to -1, which stands for all that the user has. |
| `waited_for`, on `finish` | It gives the status of the rules, and only for a child that was waited for. A `Child` can't be dropped, and no other function takes one away, so there is no other way out. |
| `specs.IsExpected`, on `main` | What the program itself asks of Linux is this and nothing else: it opens the file that `--alone` names, takes its lock, reads the clock, watches a process, waits, and writes to standard error. It opens no other file, and none when `--alone` is not there. This holds at every moment. |
| `#![never_panics]` | It never panics. It may abort when memory runs out. |

## The axioms

A proof in this language says nothing about what a function in C does. The program calls three, so its verdict is conditional, and it names them:

| Axiom | What it takes for true | Why it holds |
|---|---|---|
| `run_with_limit::child::kill` | It returns and touches no memory of the program | By its manual page it only sends a signal. It gets two numbers and no address |
| `run_with_limit::child::waitpid` | It doesn't panic, and writes one number where it is told to. It may wait forever | Its manual page says so. The program tells it not to wait, and nothing proved needs that |
| `run_with_limit::child::start_program` | It returns, reads the words that it gets, writes one number and leaves all other memory alone | It is the 40 lines of [start.c](../run_with_limit/src/start.c), over `posix_spawnp` |

None of them says what an answer means. That `kill` sends the signal, that `waitpid` says the truth and that `start_program` starts that command is not in any proof. The contract of `kill` asks for a number below -1, which binds the program and assumes nothing.

`start.c` is there because `posix_spawnp` takes lists of pointers. The contract of an import would have to own all that they lead to. The logic refuses `fork`, `execve`, `wait4` and `kill` as calls of Linux, on purpose, and this program does not change that. It calls libc, as the programs in [rattle/tests/ffi](../../../rattle/tests/ffi) do.

## What is not proved

- **What libc and Linux do.** Not that a signal arrives, that the clock is right, or that the lock keeps others out. The comparison looks at that. What the three functions of C ask of Linux is not in the claim about `main` either: `posix_spawnp` looks for the command in the folders of `PATH`.
- **That the child is what the user meant.** The first program of that name in `PATH` is started.
- **That the program notes what `waitpid` answered.** A contract can't speak of what a function in C answered once the call is over. So the note is taken as it is, and what follows from it is proved.
- **That a signal was sent, and not only noted.** The proof forbids a signal that is too early or too late. It can't see one that is missing, because nothing in the logic says that `kill` was called.
- **That what was noted at the start is what the clock said then, and that `main` ends with the status that `finish` gave.** No contract ties these together.
- **That it ends.** `SIGKILL` ends every process that Linux can end, but the program waits for as long as `waitpid` says that the child runs.
- **The tools under the proof**, as for [the other programs](../README.md#what-is-not-proved).

## How it was compared with timeout

The command [`same-limits`](../../tools/guizo_tools/same_limits.py) runs the same commands under `timeout -k GRACE LIMIT` of the GNU coreutils 9.4 and under `run_with_limit`. It compares the status, what the command wrote on both outputs, whether a process that it started is still there, and how long the run took. That may be one second more than it has to be, and not more. In [run 51495346905](https://github.com/cfigueiroa/guizo/actions/runs/51495346905) they differed only where the table below says so (MEASURED, [record](../../measurements/programs-run-51495346905.json)).

- **36 commands.** They end at once with one of six statuses, end by one of four signals, sleep past the limit, ignore `SIGTERM`, catch it, or have stopped by then. They leave processes behind, in their group and outside of it. They are not there, or can't be executed. They write a million bytes into a pipe, read their input, and need `SIGPIPE`.
- **200 times a command that ends just when its time is up.** It sleeps for 50 milliseconds, and the limit goes from 50 to 59. It ended in time 159 times under `timeout` and 156 times here. The other times gave 124. Nothing else came of it, and nothing was left behind.
- **Two at once with one lock**, beside `flock -n -o`. The second one gets 123, and its command doesn't run. The next one runs once the first has ended, and also once the first was killed with `SIGKILL`.
- **The time.** The slowest run took 0.072 seconds more than it had to, and 0.109 under `timeout`.

| Where they differ | `run_with_limit` | `timeout` |
|---|---|---|
| A limit of 0 | Refused with 125 | No limit |
| A time with a unit, such as `1m` | Refused with 125 | Taken |
| A script without a `#!` line | 126 | `sh` runs it |
| A `SIGTERM` to the program itself | It ends, and the command goes on | The command gets it too |

## The mistakes

Each file in a folder `mistakes` changes one place, and the compiler has to refuse it with the words that the file names. There are 10 here and 12 in `run_with_limit`. In [run 51495346905](https://github.com/cfigueiroa/guizo/actions/runs/51495346905) it refused them all (MEASURED, [record](../../measurements/programs-run-51495346905.json)).

Four other changes get past the proof, so they are in no folder. The comparison noticed each of them in [run 51489393446](https://github.com/cfigueiroa/guizo/actions/runs/51489393446) (MEASURED). There a run was ended after five seconds.

| What is changed | Why the proof has nothing against it | What the comparison saw |
|---|---|---|
| `wait` asks `waitpid`, and notes that the child still runs whatever it said | The contract can't speak of what a function in C answered | A command that had ended at once was never noticed |
| `ask` notes that it asked, and sends nothing | Nothing in the logic says that a function of C was called | A command over its limit of half a second was still there after five seconds |
| `waitpid` may wait for as long as the child runs | Its contract says nothing about its options | The same |
| `main` ends with 0, whatever the child did | The contract of `main` doesn't speak of its status | 0 in place of 1, of 124 and of 137 |
