"""A posting that names a whole subject ("Operating systems", "DBMS") asks for every topic in it.

M04's ontology is deliberately fine-grained: "DSA is too coarse to act on", so it holds Deadlocks and Database Indexing
and no concept called "Operating systems". A requirement that names the subject therefore resolved to nothing and the
screen said "no concept yet", though operating systems, networks, databases and data structures are the platform's own
interview tracks (20 Dec live run, row 37).

Such a requirement is now grounded in the concepts under that subject. The members are the ontology's own sections, the
same grouping M05 uses to choose the round a concept is asked in, so a question about the subject is a question about
one of its topics. At run time only ids M04 actually serves are used: a member the ontology no longer has is dropped,
and with M04 unreachable nothing is guessed (an id nobody confirmed is how a dead id reached sixty students once; see
`FALLBACK_RESOLUTIONS`).

The table is a copy of M04's section headings. When a concept is added to one of these sections in
`packages/knowledge/ontology/concepts.yaml`, add its id here, or the subject will not cover it.
"""

from __future__ import annotations

from ai_core.concepts import normalise_alias

#: subject -> the concepts under it.
SUBJECT_CONCEPTS: dict[str, tuple[str, ...]] = {
    "os": (
        "concept:process_vs_thread",
        "concept:process_scheduling",
        "concept:context_switching",
        "concept:concurrency_synchronisation",
        "concept:deadlocks",
        "concept:inter_process_communication",
        "concept:system_calls",
        "concept:memory_management",
        "concept:virtual_memory",
        "concept:paging_and_segmentation",
        "concept:page_replacement",
        "concept:file_systems",
    ),
    "dbms": (
        "concept:relational_model",
        "concept:sql_queries",
        "concept:joins",
        "concept:aggregation_and_grouping",
        "concept:functional_dependencies",
        "concept:normalisation",
        "concept:indexing",
        "concept:query_optimisation",
        "concept:transactions_acid",
        "concept:concurrency_control",
        "concept:isolation_levels",
        "concept:nosql_vs_relational",
    ),
    "cn": (
        "concept:osi_and_tcp_ip_model",
        "concept:ip_addressing",
        "concept:subnetting",
        "concept:tcp_vs_udp",
        "concept:tcp_reliability",
        "concept:congestion_control",
        "concept:routing",
        "concept:dns",
        "concept:http_and_rest",
        "concept:https_and_tls",
        "concept:sockets",
        "concept:network_security_basics",
    ),
    "dsa": (
        "concept:variables_and_types",
        "concept:control_flow",
        "concept:functions_and_scope",
        "concept:pointers_and_references",
        "concept:time_complexity",
        "concept:space_complexity",
        "concept:amortized_analysis",
        "concept:recurrence_relations",
        "concept:arrays",
        "concept:strings",
        "concept:matrix_operations",
        "concept:hashing",
        "concept:prefix_sums",
        "concept:two_pointers",
        "concept:sliding_window",
        "concept:linked_lists",
        "concept:stacks",
        "concept:queues",
        "concept:monotonic_stack",
        "concept:heaps",
        "concept:sorting",
        "concept:non_comparison_sorting",
        "concept:binary_search",
        "concept:binary_search_on_answer",
        "concept:string_matching",
        "concept:recursion",
        "concept:divide_and_conquer",
        "concept:backtracking",
        "concept:dynamic_programming",
        "concept:dp_on_grids",
        "concept:knapsack",
        "concept:longest_increasing_subsequence",
        "concept:edit_distance",
        "concept:dp_on_trees",
        "concept:greedy",
        "concept:interval_scheduling",
        "concept:trees",
        "concept:tree_traversals",
        "concept:binary_search_trees",
        "concept:balanced_trees",
        "concept:tries",
        "concept:segment_trees",
        "concept:fenwick_trees",
        "concept:graphs_representation",
        "concept:graph_traversal_bfs",
        "concept:graph_traversal_dfs",
        "concept:topological_sort",
        "concept:shortest_paths",
        "concept:minimum_spanning_tree",
        "concept:union_find",
        "concept:strongly_connected_components",
        "concept:bit_manipulation",
        "concept:number_theory",
        "concept:modular_arithmetic",
        "concept:combinatorics",
    ),
}

#: The ways a posting names each subject. A whole label only: "operating systems internals" is not this.
_ALIASES: dict[str, tuple[str, ...]] = {
    "os": ("operating systems", "operating system", "os", "os concepts", "os fundamentals"),
    "dbms": (
        "dbms", "database management systems", "database management system", "databases", "database",
        "database concepts", "dbms concepts",
    ),
    "cn": (
        "computer networks", "computer network", "computer networking", "networking", "networks",
        "networking concepts", "cn",
    ),
    "dsa": (
        "data structures and algorithms", "data structures & algorithms", "algorithms and data structures",
        "data structures", "algorithms", "dsa",
    ),
}

SUBJECT_BY_LABEL: dict[str, str] = {
    normalise_alias(alias): subject for subject, aliases in _ALIASES.items() for alias in aliases
}


def subject_of(label: str) -> str | None:
    """The subject a requirement label names as a whole, or None."""
    return SUBJECT_BY_LABEL.get(normalise_alias(label))


def expand_subjects(
    labels: list[str], taken: set[str], known_ids: set[str]
) -> tuple[dict[str, list[str]], list[str]]:
    """Which of `labels` are whole subjects, and the concepts under each.

    `taken` is the labels already resolved to something (never replaced). `known_ids` is what M04 serves; with none,
    nothing is expanded. A subject is expanded once, under the first label that names it, so "Data structures and
    algorithms" is not also "Data structures" and "algorithms". Returns (label -> member ids, later labels that name a
    subject already covered, to drop).
    """
    expanded: dict[str, list[str]] = {}
    covered_by: dict[str, str] = {}
    redundant: list[str] = []
    if not known_ids:
        return expanded, redundant
    for label in labels:
        if label in taken:
            continue
        subject = subject_of(label)
        if subject is None:
            continue
        if subject in covered_by:
            redundant.append(label)
            continue
        members = [c for c in SUBJECT_CONCEPTS[subject] if c in known_ids]
        if len(members) < 2:
            continue
        covered_by[subject] = label
        expanded[label] = members
    return expanded, redundant
