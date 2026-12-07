# 1.1 
Global connection pool broke the test. The AI gave me a pool created at module level. The second test failed with PoolClosed because the pool can't be reopened after the first test's app shutdown closed it. I caught it by running the tests. Fix: build the pool inside the app's lifespan and store it on app.state, so every app start gets its own pool.
# 1.2
Something that a ruff check caught, basically did a catch all for the exception that hid the difference between a "database down" and "code has a bug". Fixed by catching only specific psycopg operational error. 
# 1.3 
Leasing distint task did not account for leftover tasks from previous runs or test, which is fine because it doesnt need to. But that means we had to make sure the dev db is truncated every run so tests can run properly. Fixed by adding test config file to reset table every run