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
        print("""-h, --help       show this help message and exit
  -n NUM_RUNS      Number of times traceroute will run
  -d RUN_DELAY     Number of seconds to wait between two consecutive runs
  -m MAX_HOPS      Number of max hops per traceroute run
  -o OUTPUT        Path and name of output JSON file containing the stats 
  -g GRAPH         Path and name of output PDF file containing stats graph
  -t TARGET        A target domain name or IP address (required if --test 
                   is absent)
  --test TEST_DIR  Directory containing num_runs text files, each of which
                   contains the output of a traceroute run. If present, this
                   will override all other options and traceroute will not be
                   invoked. Stats will be computed over the traceroute output
                   stored in the text files""")
        return
    
    args = sort_args(args)
    
    hops = [{}] 

    if args[5] != 0:
        results = load_test_files(args[5])   # args[5] is the directory
    else:
        results = [run_traceroute(args[6])]  # actual target (if provided)

    for i, result in enumerate(results):
        if i == 0:
            hops = first_run(result, hops, int(args[2]))
        else:
            hops = other_runs(result, hops, int(args[2]))
        if args[1] != 0:
            time.sleep(int(args[1]))
    
    hops = hop_n(hops)
    
    if args[4] != 0:
        to_graph(hops, args[4])
    hops_stats = to_stats(hops)
    if(args[3] == 0):
        pprint.pprint(hops_stats)
    else:
        print_stats_output(args[3], hops_stats)
    
def sort_args(args):        #returns [times run, delay, max hops, output, graph, test, target]
    rtn = []
    if "-h" in args:
        print("Help message")
    if "-n" in args:
        index = args.index("-n")
        rtn.append(args[index + 1])
    else:
        rtn.append(1)

    if "-d" in args:
        index = args.index("-d")
        rtn.append(args[index + 1])
    else:
        rtn.append(0)
    if "-m" in args:
        index = args.index("-m")
        rtn.append(args[index + 1])
    else:
        rtn.append(0)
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
    if "--test" in args:
        index = args.index("--test")
        rtn.append(args[index + 1])
    else:
        rtn.append(0)
    if "-t" in args:
            index = args.index("-t")
            rtn.append(args[index + 1])
    else:
        rtn.append(0)
    return rtn
        
def run_traceroute(destination: str):
    result = subprocess.run(
        ["traceroute", destination],
        capture_output=True,
        text=True
    )
    return result.stdout

def load_test_files(test_dir: str):
    results = []
    
    for filename in sorted(os.listdir(test_dir)):
        if filename.endswith(".out"):
            file_path = os.path.join(test_dir, filename)
            with open(file_path, "r") as f:
                results.append(f.read())
    return results

def extract_times(parts):
    times = []
    for p in parts:
        if '.' in p and p.replace('.', '', 1).isdigit():
            times.append(p)
    return times

def hop_n(dictionary: List[dict]):
    times = []

    for entry in dictionary:
        if entry != {}:
            times.extend(entry["times"])
    
    dictionary.append({
                        "hop": "N",
                        "hosts": [],
                        "times": times
                        })
    return dictionary

def first_run(result: str, dictionary: List[dict], max_hops: int):
    hops = 1
    for line in result.splitlines():
    
        if(max_hops == 0 or hops <= max_hops):
            parts = line.split()
            parts = [part for part in parts if part != "*"]
            
            length = len(parts)
            times = []


            if length > 1:
                if(parts[0] == str(hops)):

                    times.extend(extract_times(parts))
                    dictionary.append({
                        "hop": hops,
                        "hosts": [parts[1], parts[2]],
                        "times": times
                        })
                    hops += 1
                else:
                    if dictionary[hops - 1] != {}:
                        if parts[0] not in dictionary[hops - 1]["hosts"]:
                            dictionary[hops - 1]["hosts"].append(parts[0])
                        if parts[1] not in dictionary[hops - 1]["hosts"]:
                            dictionary[hops - 1]["hosts"].append(parts[1])

                    times.append(parts[2])
                    if(length > 4):
                        times.append(parts[4])
                    if dictionary[hops - 1] != {}:
                        dictionary[hops - 1]["times"].extend(times)
            else: 
                dictionary.append({
                    "hop": hops,
                    "hosts": [],

                    "times": []
                    })
                hops += 1

        



                    
    return dictionary

def other_runs(result: str, dictionary: List[dict], max_hops: int):
    hops = 1
    for line in result.splitlines():
        if max_hops == 0 or hops <= max_hops:
            parts = line.split()
            parts = [part for part in parts if part != "*"]
            times = extract_times(parts)

            if len(parts) > 1:
                if parts[0] == str(hops):
                    if dictionary[hops] != {}:
                        dictionary[hops]["times"].extend(times)
                    hops += 1
                else:
                    if dictionary[hops] != {}:
                        dictionary[hops]["times"].extend(times)
            else:
                hops += 1

    return dictionary

def to_string(dictionary: List[dict]):
    for entry in dictionary:
        if(entry != {}):
            print("Hop: ", entry["hop"])
            print("Hosts: ", entry["hosts"])
            print("Times: ", entry["times"])
            print()

def to_stats(dictionary: List[dict]):
    stats = []
    for entry in dictionary:
        

        if entry != {}:
            times = [float(t) for t in entry["times"]]
            if times:
                stats.append({
                    "avg": sum(times) / len(times),
                    "hop": entry["hop"],
                    "hosts": entry["hosts"],
                    "max": max(times),
                    "median": statistics.median(times),
                    "min": min(times)
                    })
            else:
                stats.append({
                    "avg": None,
                    "hop": entry["hop"],
                    "hosts": entry["hosts"],
                    "max": None,
                    "median": None,
                    "min": None
                    })
    return stats

def to_graph(hops, destination: str):
    data = []
    labels = []

    for entry in hops:
        
        times = entry.get("times", [])
        if times:  # only add if hop has times
            times = [float(t) for t in times]
            data.append(times)
            labels.append(f"Hop {entry['hop']}")

    if not data:
        print("No hop data available to plot.")
        return

   
    plt.figure(figsize=(10, 6))
    plt.boxplot(data, labels=labels, patch_artist=True)

    plt.title("Box and Whisker Plot of Traceroute Times")
    plt.xlabel("Hop")
    plt.ylabel("Latency (ms)")
    plt.grid(axis="y", linestyle="--", alpha=0.7)

    plt.savefig(destination)
    plt.close()

def stats_to_string(dictionary: List[dict]):
    result = ""
    for entry in dictionary:
        if entry != {}:
            result += "avg: " + str(entry["avg"])
            result += "\n"
            result += " hop: " + str(entry["hop"])
            result += "\n"
            result += " hosts: " + str(entry["hosts"])
            result += "\n"
            result += " max: " + str(entry["max"])
            result += "\n"
            result += " median: " + str(entry["median"])
            result += "\n"
            result += " min: " + str(entry["min"])
            result += "\n"
            result += "\n"
            
    return result

def print_stats_output(destination: str, stats):
    with open(destination, "w") as f:
        json.dump(stats, f, indent=4)

main(args)

