#!/bin/bash
cd "$(dirname "$0")"
for s in S1 S2 S3; do python3 run_experiments.py $s 20 >> run.log 2>&1; done
echo "S1-S3 DONE" >> run.log
python3 get_data.py >> run.log 2>&1
python3 run_experiments.py S4 20 cora citeseer pubmed wikipedia twitch coauthor fbpages github >> run.log 2>&1
echo "ALL DONE" >> run.log
