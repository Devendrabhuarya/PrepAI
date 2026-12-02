# DBMS: Interview Study Notes

## ACID properties
Atomicity means a transaction happens completely or not at all. Consistency means a transaction preserves defined integrity constraints. Isolation controls how concurrent transactions interact. Durability means committed changes survive failures according to the database’s durability guarantees.

## Normalization
Normalization organizes relational schemas to reduce undesirable redundancy and update anomalies. First Normal Form requires attributes to hold values from the defined domains without repeating groups. Second Normal Form removes partial dependencies of non-prime attributes on a proper subset of a candidate key. Third Normal Form constrains transitive dependencies; informally, non-key attributes should depend on keys, the whole key, and nothing but the key, subject to the formal definition.

## Indexes
An index is an auxiliary data structure that can speed up lookups, filtering, sorting, or joins. B-tree indexes support ordered access and range scans. Indexes consume storage and impose write-maintenance overhead, so indexing every column is not automatically beneficial. Query plans help determine whether the database can use an index effectively.

## Joins
INNER JOIN returns rows satisfying the join condition. LEFT JOIN preserves all rows from the left input and fills unmatched right-side columns with NULL. FULL OUTER JOIN preserves unmatched rows from both sides where supported. Join output cardinality depends on matching multiplicities and the join condition.

## Isolation and anomalies
Concurrent transactions can experience anomalies such as dirty reads, non-repeatable reads, and phantom reads depending on the isolation level and database implementation. Serializable isolation aims to produce outcomes equivalent to some serial ordering, though implementations use different mechanisms and may abort transactions to preserve that guarantee.
