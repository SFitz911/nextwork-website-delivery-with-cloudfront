#!/usr/bin/env bash
# Real-AWS evidence: the site loads through CloudFront over HTTPS, the edge cache warms up (Miss -> Hit),
# and the S3 bucket itself stays private (direct S3 URL -> 403).
set -u
CDN=$(jq -r .cdn_domain.value $TF_OUTPUTS); B=$(jq -r .bucket.value $TF_OUTPUTS)
echo "--- waiting for the distribution to finish deploying"
aws cloudfront wait distribution-deployed --id $(jq -r .distribution_id.value $TF_OUTPUTS) && echo deployed
for i in 1 2 3; do
  echo "\$ curl -sI https://$CDN/   (request $i)"
  curl -s -o /dev/null -D - "https://$CDN/" | grep -iE '^(HTTP|x-cache|content-type)' 
  curl -s -o /dev/null -w "time_total %{time_total}s\n" "https://$CDN/"
done
echo "\$ curl -sI http://$CDN/   (HTTP should redirect to HTTPS)"
curl -s -o /dev/null -D - "http://$CDN/" | grep -iE '^(HTTP|location)'
echo "\$ curl https://$CDN/ | grep <title>"
curl -s "https://$CDN/" | grep -o '<title>.*</title>'
echo "\$ curl -sI https://$B.s3.amazonaws.com/index.html   (direct S3 access should be denied)"
curl -s -o /dev/null -w "HTTP %{http_code} (time_total %{time_total}s)\n" "https://$B.s3.amazonaws.com/index.html"
