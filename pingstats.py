import sys
import subprocess
from typing import List
import statistics
import time
import pprint
import matplotlib.pyplot as plt
import os
import json

args = sys.argv

def main(args):
    if "-h" in args:
        print("""optional arguments:
  -h, --help       show this help message and exit
  -d DELAY         Number of seconds to wait between two consecutive ping packets
  -m MAX_PINGS     Number of max ping packets to send
  -o OUTPUT        Path and name of output JSON file containing the stats 
  -g GRAPH         Path and name of output PDF file containing stats graph
  -t TARGET        A target domain name or IP address""")
        return
    
    args = sort_args(args)

    results = run_ping(args[4], args[1], args[0])
    times = parse_results(results)

    pprint.pprint(to_stats(times, args[4]))
    
    if args[3] != 0:
        to_graph(times, args[3])
    if args[2] != 0:
        print_stats_output(times, args[2])
   
    
def sort_args(args):        #returns [delay, max pings, output, graph, target]
    rtn = []


    if "-d" in args:
        index = args.index("-d")
        rtn.append(args[index + 1])
    else:
        rtn.append(1)
    if "-m" in args:
        index = args.index("-m")
        rtn.append(args[index + 1])
    else:
        rtn.append(1)
    if "-o" in args:
        index = args.index("-o")
        rtn.append(args[index + 1])
    else:
        rtn.append(0)
    if "-g" in args:
        index = args.index("-g")
        rtn.append(args[index + 1])
    else:
        rtn.append(0)
    if "-t" in args:
            index = args.index("-t")
            rtn.append(args[index + 1])
    else:
        rtn.append(0)
    return rtn

def run_ping(destination: str, max_pings: str, delay: str):
    result = subprocess.run(
        ["ping", "-c", max_pings, "-i", delay, destination],
        capture_output=True,
        text=True
    )
    return result.stdout

def parse_results(results):
    times = []
    for line in results.splitlines():
        line = "".join(line)
        parts = line.split()
        
        if "ms" in line and '64' in line:
            time = parts[parts.index("ms") - 1]
            time = time.split("=")[1]
            times.append(float(time))
    
    return times

def to_stats(times, destination):
    return {
        "avg": statistics.mean(times),
        "host": destination,
        "max": max(times),
        "median": statistics.median(times),
        "min": min(times)
    }

def to_graph(times: list[float], destination: str):
    data = [times]  # boxplot needs a list of lists
    labels = ["Hop 1"]  # or make this configurable

    plt.figure(figsize=(10, 6))
    plt.boxplot(data, labels=labels, patch_artist=True)

    plt.title("Box and Whisker Plot of Traceroute Times")
    plt.xlabel("Hop")
    plt.ylabel("Latency (ms)")
    plt.grid(axis="y", linestyle="--", alpha=0.7)

    plt.savefig(destination)
    plt.close()

def print_stats_output(stats, destination: str):
    with open(destination, "w") as f:
        json.dump(stats, f, indent=4)

main(args)