import sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import boto3, httpx
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest

URL, BUCKET, REGION = sys.argv[1], sys.argv[2], "eu-west-1"
creds = boto3.Session().get_credentials().get_frozen_credentials()
s3 = boto3.client("s3", region_name=REGION)


def count(prefix):
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix)
    return sum(1 for p in pages for o in p.get("Contents", []) if o["Key"].endswith(".json"))


def signed_post(client, body):
    req = AWSRequest(method="POST", url=URL, data=body,
                     headers={"Content-Type": "application/json"})
    SigV4Auth(creds, "lambda", REGION).add_auth(req)
    t0 = time.perf_counter()
    r = client.post(URL, content=body, headers=dict(req.headers))
    return r.status_code, (time.perf_counter() - t0) * 1000


lines = [l.encode() for l in open("data/sample_events.jsonl", encoding="utf-8") if l.strip()]
raw_before, q_before = count("raw/events/"), count("quarantine/")

start = time.perf_counter()
with httpx.Client(timeout=30) as client, ThreadPoolExecutor(8) as pool:
    results = list(pool.map(lambda b: signed_post(client, b), lines))
elapsed = time.perf_counter() - start

codes = Counter(c for c, _ in results)
lat = sorted(ms for _, ms in results)
p95 = lat[int(len(lat) * 0.95) - 1]
raw_new, q_new = count("raw/events/") - raw_before, count("quarantine/") - q_before

print(f"sent {len(lines)} in {elapsed:.1f}s | p95 {p95:.0f} ms | status codes {dict(codes)}")
print(f"new files: raw {raw_new} | quarantine {q_new}")
