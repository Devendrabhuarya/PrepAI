"""Small retrieval smoke benchmark. Run from backend/: python -m app.scripts.evaluate_retrieval --k 4"""
import argparse

from app.knowledge import retrieve_context

CASES = [
    {"topic": "Operating Systems", "query": "Round Robin time quantum and context-switch overhead", "expected_source": "operating-systems.md"},
    {"topic": "Operating Systems", "query": "four necessary conditions for a deadlock", "expected_source": "operating-systems.md"},
    {"topic": "Operating Systems", "query": "page tables TLB and virtual to physical address translation", "expected_source": "operating-systems.md"},
    {"topic": "Computer Networks", "query": "TCP flow control receiver advertised window rwnd versus congestion window cwnd", "expected_source": "computer-networks.md"},
    {"topic": "Computer Networks", "query": "three way handshake SYN SYN ACK TCP", "expected_source": "computer-networks.md"},
    {"topic": "Computer Networks", "query": "latency and throughput queueing delay", "expected_source": "computer-networks.md"},
    {"topic": "DBMS", "query": "ACID atomicity consistency isolation durability", "expected_source": "dbms.md"},
    {"topic": "DBMS", "query": "index storage and write overhead query plan", "expected_source": "dbms.md"},
    {"topic": "DBMS", "query": "dirty reads non-repeatable reads phantom reads", "expected_source": "dbms.md"},
    {"topic": "Data Structures & Algorithms", "query": "BFS shortest path in an unweighted graph compared with DFS", "expected_source": "data-structures-algorithms.md"},
    {"topic": "Data Structures & Algorithms", "query": "memoization versus tabulation dynamic programming", "expected_source": "data-structures-algorithms.md"},
    {"topic": "Data Structures & Algorithms", "query": "array indexed access and linked list insertion complexity", "expected_source": "data-structures-algorithms.md"},
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=4, help="Number of retrieved chunks per query")
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be at least 1")

    hits = 0
    for i, case in enumerate(CASES, start=1):
        results = retrieve_context(case["topic"], case["query"], k=args.k)
        sources = [str(doc.metadata.get("source_name", "")) for doc in results]
        hit = case["expected_source"] in sources
        hits += int(hit)
        print(f"{i:02d}. {'HIT ' if hit else 'MISS'} topic={case['topic']!r} expected={case['expected_source']} retrieved={sources}")
    print(f"\nHit@{args.k}: {hits}/{len(CASES)} = {hits / len(CASES):.1%}")
    print("This is a small smoke benchmark, not a statistically robust quality measurement.")


if __name__ == "__main__":
    main()
