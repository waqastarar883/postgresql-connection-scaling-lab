# PostgreSQL Connection Sprawl Benchmark: Direct vs. PgBouncer

## Objective
Demonstrate the physical infrastructure degradation caused by unpooled connection sprawl in PostgreSQL, and quantify the resource stabilization provided by PgBouncer in transaction mode.

## The Architecture Problem
Modern serverless architectures, multi-tenant SaaS applications (like Supabase), and microservices frequently suffer from connection sprawl. Because PostgreSQL uses a process-per-connection model, excessive idle/active connections lead to:
1. **Memory Exhaustion:** ~10MB+ RAM consumed per connection process.
2. **Linux Scheduler Thrashing:** Massive spikes in context switching.
3. **CPU Starvation:** Processor time wasted on connection state management rather than query execution.

**Conclusion:** Systems usually degrade under scheduler pressure long before hitting the hard `max_connections` limit.

## Lab Environment
- **Instance:** AWS EC2 `m7i-flex.large`
- **OS:** Ubuntu 24.04 LTS
- **Database:** PostgreSQL 16
- **Pooler:** PgBouncer 1.22 (Transaction Mode)
- **Workload:** Python `psycopg2` script simulating 2,000 concurrent threaded connections.

---

## 📊 Benchmark Results

### 1️⃣ Baseline: Direct Connections (Unpooled)
Simulating 2,000 concurrent clients connecting directly to PostgreSQL (Port `5432`).

- **Active Backend Processes:** ~300 (before failure)
- **CPU Utilization:** 99.4% (Saturated across both vCPUs)
- **System Load Average:** Spiked to `8.59`
- **Context Switches:** Exploded to `~30,000/sec`
- **Result:** System degradation followed by failure.
- **Error:** `FATAL: remaining connection slots are reserved...`

![Direct Connection Failure - HTOP & FATAL Error](./images/before_pgbouncer_implemntation.png)


### 2️⃣ Optimized: PgBouncer (Transaction Pooling)
Routing the exact same 2,000 concurrent clients through PgBouncer (Port `6432`).

- **Active Backend Processes:** Stabilized at `~52`
- **CPU Utilization:** Dropped to `12.7%`
- **System Load Average:** Normalized to `0.08`
- **Context Switches:** Reduced to `~5,000/sec`
- **Result:** 100% stable execution. Zero connection drops. Stable latency.

![PgBouncer Stabilized - HTOP](./images/after_pgbouncer_implementataion.png)

---

## 💡 Business Impact & Engineering Takeaways
- **Hardware is not the bottleneck.** Throwing vertical scaling (bigger AWS RDS instances) at connection sprawl is a waste of cloud budget.
- **Context switches kill throughput.** The dramatic reduction in CPU load (99% -> 12%) proves that the database was choking on process scheduling, not data retrieval.
- **PgBouncer is a workload stabilizer.** Decoupling the application's connection footprint from PostgreSQL's backend processes allows the database to stay highly concurrent with a tiny memory footprint.

---

## How to Reproduce

### 1. The Load Test Script (`load_test.py`)
This script uses `psycopg2` and threading to rapidly open 2,000 connections and simulate work using `pg_sleep()`.

```python
import psycopg2
import threading
import time

DB_CONFIG = {
    "host": "localhost",
    "database": "poollab",
    "user": "labuser",
    "password": "labuser",
    "port": 6432 # Change to 5432 to test direct crash
}

def worker():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        while True:
            cur.execute("SELECT pg_sleep(0.05);")
            cur.fetchone()
    except Exception as e:
        print(e)

threads = []
for i in range(2000):
    t = threading.Thread(target=worker)
    t.start()
    threads.append(t)
    time.sleep(0.01)

for t in threads:
    t.join()
```

### 2. Run the Lab
1. Clone this repository.
2. Review the provided `pgbouncer.ini` and `userlist.txt` configurations.
3. Start PgBouncer.
4. Run the python script pointed at port `5432` to watch the database crash.
5. Point the python script at port `6432` to watch PgBouncer stabilize the workload.


### Author
**Waqas Ahmad**  
*PostgreSQL Performance & Reliability Specialist*  
I conduct fixed-price diagnostic audits for SaaS companies experiencing database bottlenecks, connection limits, and performance degradation.  
[Connect with me on LinkedIn](https://www.linkedin.com/in/waqas-ahmad-2110aa15b/)
