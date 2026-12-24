# A test with a running service

```bash
bazel test //...
```

- `load_stock` is a task. It creates a SQLite file with three keyboards and ends.
- `stock` is a service. It starts after the task, listens on a free port and
  answers `/ready` with 503 for one second before it is ready.
- `sell_test` sells one keyboard and expects two to be left. `sell_test_again` is
  the same test. Both pass, because each gets a service and a database of its own.
- `rules_itest` adds `load_stock_hygiene_test` and `stock_hygiene_test`. Each
  checks only that this one program can start, together with its `deps`.

Start only the service, for example to try it with `curl`. The log shows its
address in the lines about the health check:

```bash
bazel run //:stock
```
