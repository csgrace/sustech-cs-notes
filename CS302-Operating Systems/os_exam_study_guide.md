# Operating System Exam Study Guide

## How to Use This Guide

This guide is organized for exam preparation, not as a slide transcript.

- `Must Memorize`: definitions, named conditions, properties, and standard distinctions.
- `Must Understand`: mechanisms, causes, tradeoffs, and why a design works.
- `Algorithms / Procedures`: step-by-step content likely to appear in tracing or calculation questions.
- `Typical Exam Questions`: likely prompts based on the lecture style.
- `Common Confusions`: places where exam answers often go wrong.
- `Quick Recall Checklist`: last-minute review bullets.

## Most Likely Exam Topics

High-probability algorithm and reasoning topics from these lectures:

1. CPU scheduling: `SJF`, `SRTF`, `RR`, priority scheduling, waiting time, turnaround time, starvation, aging.
2. Synchronization: race conditions, critical section, Peterson's solution, spin locks, semaphores, producer-consumer.
3. Deadlock: four necessary conditions, starvation vs deadlock, resource-allocation graph reasoning.
4. I/O and storage: polling vs interrupt vs DMA, HDD timing terms, HDD vs SSD tradeoffs.
5. File systems: file abstraction, directories, allocation methods, FAT, inode-based design, hard link vs symbolic link.
6. Security: confinement, isolation, ACL vs capability, fuzzing, ASLR, stack canary, CFI, malware detection, HIDS.

## What Needs Memorization vs Understanding vs Algorithm Practice

### Mostly Memorization

- Deadlock's four necessary conditions.
- Definitions of race condition, critical section, semaphore, capability, ACL, ASLR, stack canary, CFI.
- HDD terms: seek time, rotational delay, transfer.
- File allocation categories: contiguous, linked, FAT, inode.
- Hard link vs symbolic link.

### Mostly Understanding

- Why preemption changes scheduling behavior.
- Why busy waiting wastes CPU and can cause priority inversion.
- Why sleeping with a lock can deadlock a system.
- Why interrupts are better than polling for many devices.
- Why inode-based systems scale better than simple contiguous allocation.
- Why capability systems are easier to delegate than ACLs.

### Mostly Algorithm / Trace Practice

- Scheduling timeline construction and metric calculation.
- Semaphore ordering in producer-consumer and deadlock scenarios.
- Resource-allocation graph reasoning.
- Comparing disk/file-system design tradeoffs from a given workload.

---

## Lecture 8: CPU Scheduling

### Topic Overview

CPU scheduling decides which ready process runs next on a CPU. The lecture focuses on optimization goals, preemptive vs non-preemptive behavior, and standard scheduling algorithms. This is one of the most exam-friendly chapters because it naturally leads to tracing questions and metric calculations.

### Must Memorize

- `CPU-bound` process: spends most time on CPU.
- `I/O-bound` process: spends most time waiting for I/O.
- `Turnaround time`: time from arrival to completion or blocking/termination as defined in the lecture.
- `Waiting time`: total time spent in the ready queue.
- `Context switch`: CPU changes from one running task to another.
- `Non-preemptive`: scheduling decisions only when a process blocks or terminates.
- `Preemptive`: scheduler may take CPU away before the process finishes its current burst.

### Must Understand

- Why scheduling matters only when multiple ready processes compete for CPU time.
- Why I/O-bound and CPU-bound tasks benefit differently from different schedulers.
- Why reducing average waiting time can increase context switches.
- Why preemptive scheduling improves responsiveness but adds overhead.
- Why starvation appears in priority-based designs.

### Algorithms / Procedures

#### Scheduling decision points

Scheduling may happen when a process:

1. switches from running to waiting
2. switches from running to ready
3. switches from waiting to ready
4. terminates

If only cases `1` and `4` trigger scheduling, the policy is non-preemptive. If `2` or `3` can also trigger it, the policy is preemptive.

#### Shortest Job First (`SJF`)

- Choose the process with the smallest next CPU burst.
- Non-preemptive version lets the chosen process finish its CPU burst.
- Good for average waiting time if burst lengths are known.
- Weakness: requires burst prediction and can delay long jobs.

#### Shortest Remaining Time First (`SRTF`)

- Preemptive version of `SJF`.
- Always run the process with the shortest remaining time.
- A newly arrived short job can preempt the current process.
- Usually lowers waiting and turnaround time relative to non-preemptive `SJF`, but causes more context switches.

#### Round Robin (`RR`)

- Preemptive.
- Each process gets a fixed time quantum.
- When quantum expires, the process goes to the tail of the ready queue if unfinished.
- Good for fairness and interactivity.
- Too small quantum: too many context switches.
- Too large quantum: behaves more like `FCFS`.

#### Priority scheduling

- Run the highest-priority process.
- Can be preemptive or non-preemptive.
- `SJF` is a special priority scheme if priority is defined by next burst length.
- Starvation can happen for low-priority jobs.
- `Aging` raises waiting jobs' priority over time to reduce starvation.

#### Linux `CFS`

- Modern Linux default scheduler.
- Aims for fairness rather than a fixed classical policy.
- `nice` value adjusts relative CPU share.
- Lower `nice` means higher priority / more CPU share.

### Typical Exam Questions

- Compute waiting time and turnaround time for a set of processes under `SJF`, `SRTF`, `RR`, or priority scheduling.
- Compare preemptive and non-preemptive `SJF`.
- Explain why `RR` is good for interactive systems.
- Explain how aging reduces starvation.
- Explain the tradeoff between response time and context-switch overhead.

### Common Confusions

- `Turnaround time` is not the same as `waiting time`.
- `RR` fairness does not mean minimum average waiting time.
- `SJF` and `SRTF` are related but not identical.
- Lower priority number may mean higher priority depending on the convention.
- More preemption does not always mean better total performance.

### Quick Recall Checklist

- Know the four scheduling decision points.
- Know the optimization criteria: waiting, turnaround, context switches.
- Be able to simulate `SJF`, `SRTF`, `RR`, priority.
- Remember starvation and aging.
- Remember `CFS` and `nice` at a high level.

---

## Lecture 9: Synchronization

### Topic Overview

Synchronization prevents incorrect behavior when threads or processes access shared state concurrently. The lecture centers on race conditions, mutual exclusion, critical sections, lock styles, semaphores, and classical synchronization problems.

### Must Memorize

- `Race condition`: result depends on execution order of concurrent code on shared state.
- `Mutual exclusion`: at most one execution context enters the critical section at a time.
- `Critical section`: code segment that accesses shared objects requiring synchronization.
- `Busy waiting` / `spinning`: repeatedly checking lock state instead of sleeping.
- `Semaphore`: synchronization object with integer state and waiting list.
- `sem_wait`: decrements and may block.
- `sem_post`: increments and may wake a waiter.

### Must Understand

- Why high-level operations like `x = x + 10` are not atomic.
- Why race conditions can occur even when source code looks simple.
- Why a critical section should be as short as possible.
- Why disabling interrupts is limited as a synchronization method.
- Why spin locks are acceptable only when wait time is short.
- Why sleeping while holding a lock is dangerous.
- Why semaphores solve both mutual exclusion and ordering problems.

### Algorithms / Procedures

#### Requirements for a correct critical-section solution

- `Mutual exclusion`
- `Progress`
- `Bounded waiting`

#### Disabling interrupts

- Works on a single core inside the kernel.
- Not acceptable for user space.
- Not sufficient on multicore unless all cores are controlled.

#### Lock-based synchronization

- Use a shared lock object.
- Lock operations must themselves be atomic.
- Spin locks use busy waiting.
- Sleep-based locks block the thread/process instead of consuming CPU.

#### Peterson's solution

- Software-only solution for two processes.
- Uses `interested[2]` and `turn`.
- Demonstrates mutual exclusion, progress, and bounded waiting.
- Important conceptually, less practical on modern hardware than atomic-instruction locks.

#### Semaphore semantics

For a semaphore `s`:

- `sem_wait(s)`: decrement `s`; if result is negative, sleep.
- `sem_post(s)`: increment `s`; if result is non-positive, wake one waiter.

Key idea:

- binary semaphore can enforce mutual exclusion
- counting semaphore can represent multiple resources

#### Producer-consumer with semaphores

Typical setup:

- `mutex = 1` protects buffer as critical section.
- `avail = N` counts empty slots.
- `fill = 0` counts full slots.

Producer order:

1. `wait(avail)`
2. `wait(mutex)`
3. insert item
4. `post(mutex)`
5. `post(fill)`

Consumer order:

1. `wait(fill)`
2. `wait(mutex)`
3. remove item
4. `post(mutex)`
5. `post(avail)`

Why order matters:

- If consumer skips `wait(fill)`, it may consume from an empty buffer.
- If a producer locks `mutex` before waiting for `avail`, it may sleep while holding the lock and deadlock the system.

### Typical Exam Questions

- Explain a race condition from a low-level interleaving.
- State the three critical-section requirements.
- Explain why disabling interrupts is limited.
- Simulate semaphore values in producer-consumer.
- Identify a deadlock or bug caused by wrong semaphore order.
- Explain priority inversion under busy waiting.

### Common Confusions

- `sem_wait` here is not the same as waiting for a child process.
- A semaphore is not just an integer; it also implies blocking/wakeup behavior.
- Spin locks and mutexes are not interchangeable in all contexts.
- Shorter code is not automatically a correct critical section.
- A lock implementation itself must avoid race conditions.

### Quick Recall Checklist

- Define race condition, mutual exclusion, critical section.
- Know the three correctness requirements.
- Know Peterson's variables: `interested[]`, `turn`.
- Know semaphore `wait/post` meaning.
- Know the correct producer-consumer ordering.
- Remember priority inversion and busy waiting cost.

---

## Lecture 10: Deadlock

### Topic Overview

Deadlock is a permanent circular waiting situation involving resources. This lecture distinguishes deadlock from starvation and introduces the necessary conditions and graph-based reasoning used to analyze deadlocks.

### Must Memorize

- `Starvation`: a thread/process waits indefinitely, but progress may still be possible elsewhere.
- `Deadlock`: circular waiting where involved parties cannot proceed without external intervention.
- Deadlock implies starvation, but starvation does not necessarily imply deadlock.
- Four necessary conditions:
  - mutual exclusion
  - hold and wait
  - no preemption
  - circular wait

### Must Understand

- Why deadlock may not always appear during testing even when the bug exists.
- Why multiple-resource systems are where deadlock becomes serious.
- Why solving each resource independently is not enough.
- Why removing any one of the four necessary conditions prevents deadlock.

### Algorithms / Procedures

#### Deadlock identification idea

Look for a circular dependency:

- thread `A` holds resource `R1`, waits for `R2`
- thread `B` holds resource `R2`, waits for `R1`

Neither can continue.

#### Resource-allocation graph reasoning

Graph contains:

- `request edge`: thread/process -> resource
- `assignment edge`: resource -> thread/process

Exam-level rule of thumb:

- A cycle is necessary for deadlock.
- In simple single-instance resource settings, a cycle strongly signals deadlock.

#### Deadlock prevention directions

Break any one necessary condition:

- remove mutual exclusion where sharable
- forbid hold-and-wait
- allow preemption
- impose a strict resource ordering to eliminate circular wait

### Typical Exam Questions

- Distinguish starvation from deadlock.
- State and explain the four necessary conditions.
- Given code or a graph, identify whether deadlock can occur.
- Explain how resource ordering avoids deadlock.
- Explain why a particular semaphore order produces deadlock.

### Common Confusions

- Deadlock is not just "slow" or "stuck for a while".
- Starvation can end; deadlock cannot end on its own.
- A cycle discussion depends on the resource model.
- Mutual exclusion alone does not create deadlock; all four conditions matter.

### Quick Recall Checklist

- Be able to state the four conditions exactly.
- Be able to explain starvation vs deadlock cleanly.
- Be able to read a resource-allocation graph.
- Remember: prevent deadlock by breaking at least one necessary condition.

---

## Lecture 11: I/O and Storage

### Topic Overview

This lecture explains how the OS communicates with devices and how storage device properties affect performance. The most likely exam focus is on polling, interrupts, DMA, and HDD versus SSD design tradeoffs.

### Must Memorize

- Device interface components:
  - `status register`
  - `command register`
  - `data register`
- `Polling`: repeatedly check device status.
- `Interrupt`: device notifies CPU when service/completion is needed.
- `DMA`: direct memory access, device/controller transfers data without per-byte CPU copying.
- HDD timing terms:
  - `seek time`
  - `rotational delay`
  - `transfer time`

### Must Understand

- Why polling wastes CPU time for slow devices.
- Why interrupts are more efficient for asynchronous devices.
- Why DMA improves data movement efficiency.
- Why minimizing seek and rotational delay is important for HDDs.
- Why SSDs differ fundamentally from HDDs in latency behavior.

### Algorithms / Procedures

#### Basic polling I/O

To write data:

1. wait until device is ready by checking status
2. write data to data register
3. write command to command register
4. poll until operation completes

Problem:

- CPU time is wasted while waiting.

#### Interrupt-driven I/O

- CPU issues request and continues other work.
- Device interrupts when it needs attention or finishes.
- Better overlap of CPU and device activity.

#### DMA idea

- Controller transfers blocks directly between device and memory.
- CPU sets up transfer instead of moving each byte itself.
- Good for larger transfers and throughput.

#### HDD performance intuition

Access time comes from:

1. seek to correct track
2. wait for sector rotation
3. transfer data

Optimization principle:

- sequential access is much better than scattered random access on HDDs

#### HDD vs SSD

HDD:

- mechanical
- large penalty for seek and rotation
- sequential locality matters a lot

SSD:

- no moving parts
- lower random-access penalty
- different internal management concerns

### Typical Exam Questions

- Compare polling, interrupts, and DMA.
- Explain why polling is inefficient.
- Break down HDD access latency.
- Compare HDD and SSD performance implications for OS/file-system design.
- Explain why modern devices may use queues instead of a single command register.

### Common Confusions

- Interrupts do not mean the CPU does no work; they just avoid constant checking.
- DMA does not eliminate OS involvement; it reduces per-transfer CPU work.
- HDD optimization logic does not transfer directly to SSDs.
- Faster device hardware still needs OS coordination.

### Quick Recall Checklist

- Know status/command/data registers.
- Know polling steps.
- Know why interrupts beat polling for many workloads.
- Know what DMA changes.
- Know seek time vs rotational delay.
- Know the headline HDD vs SSD differences.

---

## Lecture 12: File System

### Topic Overview

The file system transforms low-level disk blocks into files and directories. This lecture moves from user-visible abstractions to on-disk layouts, allocation strategies, directories, inodes, and links. It is a likely exam chapter because it combines definitions, comparisons, and structural reasoning.

### Must Memorize

- File system roles:
  - naming
  - disk management
  - protection
  - reliability / durability
- User view of file: durable data structure.
- System-call view of file: sequence of bytes in UNIX.
- OS internal view: collection of blocks.
- `Block` is a logical transfer unit; sector is physical transfer unit.
- Allocation methods:
  - contiguous allocation
  - linked allocation
  - `FAT`
  - inode / indexed allocation
- `inode`: metadata structure describing a file and where its data blocks are.
- `Hard link`: another directory entry to the same inode.
- `Symbolic link`: separate inode storing a pathname target.

### Must Understand

- Why file systems abstract away raw disk blocks.
- Why naming and storage management are separate concerns.
- Why contiguous allocation is simple but hard for growth.
- Why linked allocation avoids external fragmentation but hurts random access.
- Why FAT centralizes block linkage.
- Why inode-based allocation scales well and supports direct and indirect indexing.
- Why deleting a file name is different from deleting underlying data immediately.

### Algorithms / Procedures

#### From user name to file data

Path lookup idea:

1. resolve path components using directories
2. find directory entry
3. obtain inode / file metadata
4. use inode pointers to locate data blocks

#### Contiguous allocation

- File occupies consecutive blocks.
- Easy sequential and random access by arithmetic.
- Suffers from external fragmentation.
- File growth is difficult if following space is occupied.
- Good fit for read-only images like ISO-style media.

#### Linked allocation

- Each block points to the next.
- No external fragmentation.
- Easy growth.
- Poor random access because pointer chain must be followed.

#### FAT

- Moves the "next block" links into a central file allocation table.
- Easier to traverse than storing links inside each block.
- Still conceptually linked allocation.

#### Inode / indexed allocation

- Inode stores metadata plus block pointers.
- Typical structure includes:
  - direct pointers
  - single indirect
  - double indirect
  - triple indirect
- Good balance for small and large files.

#### Ext2/3-style ideas from the lecture

- Disk divided into block groups.
- Locality improves performance.
- Directory entry maps file name to inode number.
- File deletion updates directory structure and eventually frees inode/data when link count reaches zero.

#### Links

Hard link:

- another directory entry points to the same inode
- increments link count
- two names, same file object

Symbolic link:

- new inode created
- stores target pathname
- can point across file systems
- is conceptually a name-to-name mapping

### Typical Exam Questions

- Compare user view, system-call view, and internal OS view of a file.
- Compare contiguous, linked, FAT, and inode-based allocation.
- Explain why contiguous allocation has external fragmentation.
- Explain hard link vs symbolic link.
- Explain what inode pointers are used for.
- Explain why link count matters during file deletion.

### Common Confusions

- File name is not the same thing as the file's inode.
- Deleting a directory entry is not always immediate deletion of file data.
- Hard links do not create a new inode; symbolic links do.
- Linked allocation is easy to grow but poor for random access.
- FAT is a refinement of linked allocation, not a completely unrelated idea.

### Quick Recall Checklist

- Remember file system responsibilities.
- Remember user view vs system view vs internal view.
- Be able to compare all allocation methods.
- Know inode direct/indirect pointer idea.
- Know directory entry vs inode.
- Know hard link vs symlink.

---

## Lecture 13: Operating System Security

### Topic Overview

This lecture surveys key OS security ideas: confinement, isolation, access control, trusted execution concepts, vulnerability discovery, exploit prevention, and detection. It is more concept-heavy than algorithm-heavy, so exam questions are likely to emphasize comparison, explanation, and definition.

### Must Memorize

- `Confinement`: restrict untrusted code so it cannot harm the rest of the system.
- `Isolation`: separation between components so faults or attacks do not spread.
- `Access control`: restrict subjects' permissions on objects.
- `Subject`: user/process.
- `Object`: file/device/resource.
- `ACL`: permissions attached to an object.
- `Capability`: unforgeable token held by a subject granting rights to an object.
- `Fuzzing`: test software with random/malformed/unexpected inputs to find bugs.
- `ASLR`: randomize memory layout.
- `Stack canary`: guard value near return control data to detect stack overflow.
- `CFI`: constrain execution to valid control-flow paths.
- `HIDS`: host-based intrusion detection system.

### Must Understand

- Why systems must run untrusted code and therefore need confinement.
- Why hardware and software isolation both matter.
- Why capabilities are easier to delegate than ACLs.
- Why exploit prevention does not remove vulnerabilities but reduces exploitability.
- Why fuzzing is useful for vulnerability discovery.
- Why detection mechanisms complement prevention instead of replacing it.

### Algorithms / Procedures

#### Access control models

Access control matrix:

- conceptual table of subjects vs objects vs permissions

ACL:

- stored with each object
- answers "who can access this object?"

Capability:

- held by subject
- answers "what can this subject access?"
- must be unforgeable and validated by trusted mechanisms

#### Fuzzing workflow

1. generate or mutate inputs
2. execute the target
3. monitor crashes, hangs, or abnormal behavior
4. keep interesting cases, especially in coverage-guided fuzzing

#### ASLR

- randomize addresses of stack, heap, libraries, etc.
- makes exploit address prediction harder

#### Stack canary

1. compiler/runtime places canary near control data
2. overflow that corrupts stack also changes canary
3. check detects corruption before returning

#### CFI

- restrict indirect jumps/calls and returns to legitimate targets
- helps block `ROP`, `JOP`, and control-hijacking attacks
- may be forward-edge, backward-edge, fine-grained, or coarse-grained

#### Detection categories

Malware detection:

- signature-based
- heuristic-based
- behavioral
- ML-based
- sandboxing
- anomaly detection

HIDS:

- collects host events/logs
- analyzes for suspicious activity
- responds with alerts or mitigation

### Typical Exam Questions

- Compare ACL and capability.
- Explain why capabilities must be unforgeable.
- Explain what fuzzing does and how it differs from static analysis.
- Compare ASLR, stack canary, and CFI.
- Explain malware detection categories.
- Explain what HIDS monitors on a host.

### Common Confusions

- ACL and capability both implement access control, but they are attached to different sides.
- ASLR reduces exploit reliability; it does not "fix" the bug itself.
- Stack canary mainly targets stack corruption, not all memory errors.
- CFI constrains control flow; it is not the same as memory isolation.
- Detection is not the same as prevention.

### Quick Recall Checklist

- Know subject, object, permission.
- Know ACL vs capability cleanly.
- Know fuzzing basics.
- Know ASLR, stack canary, CFI roles.
- Know malware detection categories.
- Know HIDS purpose and components.

---

## Cross-Chapter Comparison Table

| Topic | Main Goal | Common Exam Angle | Key Risk/Tradeoff |
|---|---|---|---|
| CPU Scheduling | Share CPU fairly/efficiently | compute timeline and metrics | fairness vs overhead |
| Synchronization | Protect shared state | explain interleavings and semaphore order | correctness vs concurrency |
| Deadlock | avoid circular waiting | identify conditions/graphs | safety vs resource flexibility |
| I/O and Storage | communicate with devices efficiently | compare polling/interrupt/DMA | CPU overhead vs complexity |
| File System | map blocks to files/directories | compare allocation methods and links | simplicity vs scalability |
| Security | prevent/expose attacks | compare defenses and models | security vs performance/usability |

## Final 1-Hour Review List

If you only have one hour, prioritize this order:

1. Scheduling algorithms and metrics.
2. Race condition, critical section, semaphore, producer-consumer ordering.
3. Four deadlock conditions and starvation vs deadlock.
4. Polling vs interrupt vs DMA.
5. Contiguous vs linked vs FAT vs inode allocation.
6. Hard link vs symbolic link.
7. ACL vs capability.
8. Fuzzing, ASLR, stack canary, CFI.

## Fast Self-Test

Try answering these without notes:

1. Why is `SRTF` usually better than non-preemptive `SJF` for waiting time, and what does it cost?
2. What are the three requirements for a correct critical-section solution?
3. Why can holding `mutex` and then sleeping on `avail` deadlock producer-consumer?
4. What is the exact difference between starvation and deadlock?
5. Why is polling inefficient compared with interrupts?
6. Why is contiguous allocation bad for growing files?
7. What is the exact difference between a hard link and a symbolic link?
8. Why is capability delegation easier than ACL delegation?
9. What does ASLR protect against, and why is it not sufficient alone?
10. What does a stack canary detect?
