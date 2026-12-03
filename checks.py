"""Assertions run against the mocked AWS account after `terraform apply` (see local-test.sh)."""
import json
import os

import boto3

EP = os.environ.get("AWS_ENDPOINT_URL")  # unset = real AWS
OUT = {k: v["value"] for k, v in json.load(open(os.environ["TF_OUTPUTS"])).items()}
ec2 = boto3.client("ec2", endpoint_url=EP)
s3 = boto3.client("s3", endpoint_url=EP)
iam = boto3.client("iam", endpoint_url=EP)
PASSED = []


def check(name, cond, detail=""):
    if not cond:
        raise SystemExit(f"FAIL: {name} {detail}")
    PASSED.append(name)
    print(f"PASS: {name}" + (f" ({detail})" if detail else ""))

import json as _j
cf = boto3.client("cloudfront", endpoint_url=EP)
d = cf.get_distribution(Id=OUT["distribution_id"])["Distribution"]["DistributionConfig"]
check("CloudFront serves index.html by default", d["DefaultRootObject"] == "index.html")
check("viewers are redirected to HTTPS", d["DefaultCacheBehavior"]["ViewerProtocolPolicy"] == "redirect-to-https")
check("origin is the S3 bucket via OAC", OUT["bucket"] in d["Origins"]["Items"][0]["DomainName"] and d["Origins"]["Items"][0].get("OriginAccessControlId"))
pab = s3.get_public_access_block(Bucket=OUT["bucket"])["PublicAccessBlockConfiguration"]
check("bucket blocks all public access", all(pab.values()))
pol = _j.loads(s3.get_bucket_policy(Bucket=OUT["bucket"])["Policy"])["Statement"][0]
check("bucket policy: only this distribution may GetObject", pol["Principal"]["Service"] == "cloudfront.amazonaws.com" and pol["Condition"]["StringEquals"]["AWS:SourceArn"] == OUT["distribution_arn"])
keys = sorted(o["Key"] for o in s3.list_objects_v2(Bucket=OUT["bucket"])["Contents"])
check("website files uploaded", keys == ["config.js", "index.html", "script.js", "style.css"], str(keys))

print(f"ALL {len(PASSED)} CHECKS PASSED")
