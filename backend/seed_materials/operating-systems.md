# Operating Systems: Interview Study Notes

## Process and thread
A process is an instance of a running program with its own virtual address space and operating-system-managed resources. A thread is an execution path inside a process. Threads in the same process typically share code, heap, and process resources, but each thread has its own stack, registers, and execution state. Threads can make concurrent work cheaper than using multiple processes, but shared mutable state introduces synchronization concerns.

## CPU scheduling
A scheduler chooses which ready task should execute on a CPU. FCFS is simple but can cause the convoy effect. Shortest Job First minimizes average waiting time when burst lengths are known, but long jobs can starve. Round Robin assigns each ready process a time quantum and rotates among ready processes; a very small quantum increases context-switch overhead, while a very large quantum approaches FCFS behavior. Priority scheduling can starve low-priority tasks unless aging is used.

## Context switching
A context switch saves the execution state of one task and restores another. It enables multitasking but has overhead because useful application work pauses, and cache/TLB effects may add cost. A context switch is not itself the same thing as a mode switch.

## Synchronization
A race condition occurs when program correctness depends on the timing of concurrent operations. A critical section accesses shared state. Mutual exclusion ensures at most one participant enters a protected critical section at a time. Mutexes, semaphores, monitors, and condition variables are common synchronization primitives. Incorrect locking can cause deadlock or starvation.

## Deadlock
The Coffman conditions are mutual exclusion, hold-and-wait, no preemption, and circular wait. Deadlock prevention breaks at least one necessary condition. Avoidance makes allocation decisions using information about future resource needs, as in the Banker’s algorithm. Detection finds deadlocks after they occur; recovery can involve terminating processes or preempting resources when safe.

## Virtual memory
Virtual memory gives each process a virtual address space that the operating system and hardware map to physical memory. Paging divides virtual memory into fixed-size pages and physical memory into frames. A page table records mappings; a TLB caches recent translations. A page fault occurs when a needed page is not currently mapped as a usable resident page and may require disk I/O. Page replacement algorithms include FIFO, LRU approximations, and Clock.
