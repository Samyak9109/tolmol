# Evaluation

Test set: about 100 real requests, labelled by hand, built from sanitised recorded responses.

| Metric | Why | Target |
|---|---|---|
| Item match accuracy | A wrong item makes the product useless | set after first baseline |
| Total price accuracy | A wrong total destroys the comparison | 100% on fixtures |
| Unapproved or duplicate orders | Money safety | 0 |
| Limit violations | Money safety | 0 |
| Outage handling pass rate | One failure must not break the rest | 100% |
| Task completion | The flow works end to end | set after baseline |
| Top pick accepted | The suggestion is useful | track in real use |
| Response time | Must beat opening the apps | track p50 and p95 |

Include adversarial cases: injected text in product names, two similar breads, missing item, empty results, timeout, price change.

Report only measured numbers in the README and resume.
