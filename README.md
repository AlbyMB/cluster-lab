# cluster-lab
Cluster Lab is a small distributed system. A coordinator keeps a queue of tasks in
PostgreSQL. Workers on your laptops (later a cloud VM) pull tasks, run them, and report
results. The first workload is training a 2048-playing agent with evolution strategies (ES):
a trainer submits one batch of tasks per generation, waits for the scores, and updates the
agent. Then you measure the whole system: how it scales, how it behaves under load, and
what happens when you kill machines on purpose.