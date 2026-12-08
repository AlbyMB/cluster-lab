# M0 Begin: 
Used WSL2 for a Ubuntu system to create the framework for a distributed Ai training system, with a coordinator to allocate and keep track of tasks ( stored on Postgre: not implemented yet) and workers that will work on allocated AI training tasks. Idea is to build locally first and then port to cloud. 
# M0 End : 
We have a simple health endpoint setup for the coordinator, and a worker that can poll the endpoint and keep track of health. For a distributed system observability is imoprtant and outages need to be immediately remedied, and at the end of M0 we have a system that broadcasts its health and a worker that can observe the broadcasted health. 

# M1 : 
Have a better grasp of the coordinator tasks leasing system, and why its important to have SKIP LOCKED so 2 workers never grab the same task. Working ground up with a system in mind seems much more intuitive now. 
## 1.5
Worker loop pulls tasks from the coordinator, works on them (just sleeps for now) and  returns complete when done. Workers pull instead of the coordinator pushing so a worker joining or crashing does not affect the coordinator and the system is able to recover. 