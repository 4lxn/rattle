# What Linux says of a machine

The library `host_facts` reads the texts of `/proc`, and two programs use it. [`report_host`](../report_host/src/main.rt) prints one line of JSON about the machine. [`report_usage`](../report_usage/src/main.rt) reads texts of `/proc/stat`, a byte 0 at the end of each, and prints how busy the processors were from each one to the next, in hundredths of a percent. This is what the first one printed in [run 51456022090](https://github.com/cfigueiroa/guizo/actions/runs/51456022090):

```console
$ report_host
{"memory_total_kb":16367504,"memory_free_kb":898936,"memory_available_kb":13961528,"swap_total_kb":28311544,"swap_free_kb":28311500,"processors":4,"busy_ticks":25389,"all_ticks":100867,"started_at":1798065788,"uptime_seconds":255,"load_1_hundredths":496,"load_5_hundredths":183,"load_15_hundredths":70,"processes":171}
```

| Members | From | What they are |
|---|---|---|
| The five about memory and swap | `/proc/meminfo` | Units of 1024 bytes |
| `processors` | `/proc/stat` | The processors that are on |
| `busy_ticks`, `all_ticks` | `/proc/stat` | How long all of them worked, and how long they were there, since the start |
| `started_at` | `/proc/stat` | Seconds since 1970 |
| `uptime_seconds` | `/proc/uptime` | Whole seconds |
| The three about the load | `/proc/loadavg` | The load over 1, 5 and 15 minutes, times 100 |
| `processes` | `/proc` | How many names there are numbers. Threads don't count |

A member that Linux didn't write is `null`. A number that a word can't hold counts as the greatest one that it can.

## What is proved

| In the contract | In words |
|---|---|
| `result ≡ proc.host meminfo.now stat.now uptime.now loadavg.now processes` | Whatever the four texts are, each fact is the one that [Proc.antt](specs/Proc.antt) makes of them. |
| `result ≡ proc.line host.now` | The line has every member, in this order and in decimal. |
| `result ≡ proc.usages texts.now` | There is a line for each text but the first. It has the share of the ticks since the text before that were work, cut to a whole number. |
| `#![total]` | Every function of the library ends, and none panics. It may abort when memory runs out. |
| `specs.OnlyReports`, in `report_host` | It opens the four files and the folder `/proc`, each only to read, and nothing else. What it writes, to standard output, is the line about some machine: each write hands over all that the writes before it have left. This holds at every moment, so a run that is cut short has written the start of such a line. |
| `OnCourse` and `Exits`, in `report_usage` | It prints `proc.usages` of what it read and exits with 0. When a read or a write failed it exits with 1, and has printed the start of that. |

`Proc.antt` is the file to read to know what the facts mean. It has fewer than 200 lines.

## What is not proved

- **That the line is about this machine.** The contract of `report_host` says "some machine". It doesn't say that the program reads each file to its end, nor how many processes there are. The library of the language gives no contract for the names in a folder, so nothing can be proved from them.
- **That `report_host` writes the line to its end and only once, and that it exits with 1 when a call failed.** These and the one before are tested, as the next part says.
- **That Linux means this with its texts.** The comparison looks at that.
- **That the facts are of one moment.** The files are read one after the other.
- **The tools under the proof**, as for [the other programs](../README.md#what-is-not-proved).

## How it was compared with sysinfo

Programs in Rust ask the crate [sysinfo](https://crates.io/crates/sysinfo) for such facts. [A small program](../report_host/original/src/main.rs) prints the same line from sysinfo 0.40.5. The command `same-facts` puts other files over the four in `/proc`, in a mount namespace where nothing else sees them, and asks both programs. In [run 51467782519](https://github.com/cfigueiroa/guizo/actions/runs/51467782519) no member differed but where the table below says so (MEASURED). [run 51458978790](https://github.com/cfigueiroa/guizo/actions/runs/51458978790) said the same before, without the last item here.

- **17 sets of texts.** The ones of the runner, and others made from them: 8,192 processors, one, some that are off, no swap, a load over a thousand, an uptime of thirty years, the greatest numbers, each member of the memory left out.
- **36 more processes**, 12 of them with 64 threads between them. Both programs count 38, and a process that has ended and is still listed counts in both.
- **4,000 pairs of readings of `/proc/stat`**, drawn with the seed 20261223. Where no time was stolen, the two uses are at most 0.9985 hundredths of a percent apart. Guizo's is cut to a whole number.
- **The runner as it is**, one program after the other. No member had moved.
- **A standard output that takes 100 bytes.** Both programs of Guizo write the first 100 bytes of their answers and exit with 1. sysinfo has no part in this.

| Where they differ | Guizo | sysinfo |
|---|---|---|
| Linux leaves a member out | `null` | 0, and for `MemAvailable` a sum of other members |
| A number that a word can't hold | The greatest that it can | The line is left out. It counts bytes, so its word is full 1,024 times earlier |
| A member that comes twice | The first | The last |
| Time that was stolen for another machine | Not work | Work, which makes up to 5,625 hundredths of a percent in those pairs |
| Ticks | Given | Only the use between two readings |

[Linux's documentation](https://docs.kernel.org/filesystems/proc.html) calls stolen time an involuntary wait, so the program does not count it as work.

This work found one mistake in Guizo's own rule. It added the time of guests to the whole, and Linux has that in user and in nice already. The proof had nothing against it, because the rule itself was wrong. The rule, the code and the test were put right and proved again in [run 51456022090](https://github.com/cfigueiroa/guizo/actions/runs/51456022090).

## The mistakes

Each file in a folder `mistakes` changes one place, and the compiler has to refuse it with the words that the file names. There are 12 here, 6 in `report_host` and 2 in `report_usage`. [Run 51467782519](https://github.com/cfigueiroa/guizo/actions/runs/51467782519) refused them all (MEASURED). With two of them, `empty-line-first` and `wrong-half`, the first error had other words than the files had then. It says that the search for a proof stopped at its limit, and not that the claim is false. The files have these words now.

Two mistakes in `report_host` get past the proof, so they are in no folder: it counts every process twice, and it exits with 0 when a call failed. They are among the first two limits above. In [run 51467782519](https://github.com/cfigueiroa/guizo/actions/runs/51467782519) the comparison noticed both (MEASURED).
