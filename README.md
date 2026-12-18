# Missing store feed detection

When a store disappears from an inventory report, a planner needs to know whether the store reported zero stock or failed to send its file. This daily check starts from a roster of expected stores and compares it to the snapshots actually delivered.

## Run the sample

Use Python 3.9 or later from this directory. The sample store inventory is synthetic and runs with the Python standard library.

```sh
python3 detect.py --date 2025-02-03
python3 -m unittest -v
```

| Store | Report status | Units | Evidence |
| --- | --- | ---: | --- |
| S01 | received | 0 | Both SKUs have zero stock |
| S02 | missing | null | Roster entry with no file |
| S03 | replayed | 11 | Two files contain the same SKU quantities in different row orders |

## Delivery contract

Each CSV under `data/inbox/YYYY-MM-DD/` is one full snapshot for one store. A SKU appears once per file. The roster applies to all dates in this sample. Run the check after the expected daily cutoff. A missing date folder under an existing inbox represents a day with no deliveries.

The JSON output lists the source filenames for each store. To detect a replay, the check compares the full set of SKU quantities, which tolerates reordered rows. If two deliveries disagree on any SKU, the store is flagged as `conflicting` and the published quantity is null until an operator resolves the discrepancy. The tests include a conflict in which both files have the same total units.

To check a late delivery, drop its file into the date folder and rerun the command. The report is computed from the current inbox and roster on each run.
