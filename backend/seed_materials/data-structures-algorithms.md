# Data Structures and Algorithms: Interview Study Notes

## Complexity
Big-O describes an asymptotic upper bound, commonly used to express how time or space requirements grow with input size. O(1) is constant, O(log n) logarithmic, O(n) linear, O(n log n) commonly appears in efficient comparison sorting, and O(n²) often appears in simple nested-loop algorithms. Complexity claims depend on assumptions and on whether best, average, or worst case is being described.

## Arrays and linked lists
Arrays provide constant-time indexed access and good cache locality, but inserting in the middle generally requires shifting elements. Linked lists support local insertion and deletion when the node is already known, but finding a position requires traversal and random access is not constant time.

## Hash tables
Hash tables map keys to buckets using a hash function. Collisions are handled with methods such as chaining or open addressing. Average lookup can be O(1) under suitable assumptions, while pathological collisions or resizing behavior can increase cost.

## Trees and graphs
A binary search tree orders keys such that keys in the left subtree are smaller and keys in the right subtree are larger, depending on duplicate policy. A balanced search tree can offer O(log n) search, insertion, and deletion. BFS explores a graph in layers and can find shortest paths in an unweighted graph. DFS explores paths deeply and is useful for connectivity, cycle detection, and topological-sort algorithms on directed acyclic graphs.

## Common algorithm patterns
Binary search works on a monotonic or sorted search space and repeatedly halves the candidate interval. Two pointers can reduce nested scans for ordered arrays or linked lists. Sliding windows maintain a contiguous range. Dynamic programming stores subproblem solutions when optimal substructure and overlapping subproblems permit reuse.
