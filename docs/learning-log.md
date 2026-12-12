# M0 Begin: 
Used WSL2 for a Ubuntu system to create the framework for a distributed Ai training system, with a coordinator to allocate and keep track of tasks ( stored on Postgre: not implemented yet) and workers that will work on allocated AI training tasks. Idea is to build locally first and then port to cloud. 
# M0 End : 
We have a simple health endpoint setup for the coordinator, and a worker that can poll the endpoint and keep track of health. For a distributed system observability is imoprtant and outages need to be immediately remedied, and at the end of M0 we have a system that broadcasts its health and a worker that can observe the broadcasted health. 

# M1 : 
Have a better grasp of the coordinator tasks leasing system, and why its important to have SKIP LOCKED so 2 workers never grab the same task. Working ground up with a system in mind seems much more intuitive now. 
## 1.5
Worker loop pulls tasks from the coordinator, works on them (just sleeps for now) and  returns complete when done. Workers pull instead of the coordinator pushing so a worker joining or crashing does not affect the coordinator and the system is able to recover. 
# M1 End: 
Have a simulated worker class that pulls tasks form the coordinator. Pulls check for free tasks and pull at the same request, so no tasks is ever leased to 2 workers. We have proper tests to verify every part of the system and a list of 200 tasks being worked on by 8 workers proved to be a successful test. We now have the foundation for a training lab with proper leasing system. Proper failsafes and fallback are still not implemented, but they are coming in the future. 

# M2

We are buillding an ES ai that is essentially a black box learning algorithm that learns to do tasks based on running generations of agents that perform a task and is rewarded, and we use each generation to make slight changes in action,  consider their reward and as such the best actions make it the furthest. I have not completely understood the math yet, but for the sake of not stagnating we move on and will come back to this later

# M3 
Now we are building the proper leasing system for the workers, making it so a task can only be worked on X number of times, cannot be leased when it already is, and attempts is properly counted. 