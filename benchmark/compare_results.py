import pandas as pd
import matplotlib.pyplot as plt

mysql_file = "benchmark/mysql_results.csv"
mongo_file = "benchmark/mongo_results.csv"

mysql = pd.read_csv(mysql_file)
mongo = pd.read_csv(mongo_file)

comparison = pd.merge(
    mongo,
    mysql,
    on="Test",
    suffixes=("_MongoDB", "_MySQL")
)

print()
print("===== MYSQL VS MONGODB =====")
print()

print(
    comparison[
        [
            "Test",
            "Time_Seconds_MongoDB",
            "Time_Seconds_MySQL"
        ]
    ].to_string(index=False)
)

# Create graph
tests = comparison["Test"]
mongo_times = comparison["Time_Seconds_MongoDB"]
mysql_times = comparison["Time_Seconds_MySQL"]

x = range(len(tests))
width = 0.35

plt.figure(figsize=(10, 6))

plt.bar(
    [i - width / 2 for i in x],
    mongo_times,
    width=width,
    label="MongoDB"
)

plt.bar(
    [i + width / 2 for i in x],
    mysql_times,
    width=width,
    label="MySQL"
)

plt.xticks(list(x), tests, rotation=15)
plt.ylabel("Time (seconds)")
plt.xlabel("Workload")
plt.title("MySQL vs MongoDB Performance Comparison")
plt.legend()

plt.tight_layout()

plt.savefig(
    "benchmark/mysql_vs_mongodb_comparison.png",
    dpi=300
)

plt.show()

print()
print("Graph saved to:")
print("benchmark/mysql_vs_mongodb_comparison.png")