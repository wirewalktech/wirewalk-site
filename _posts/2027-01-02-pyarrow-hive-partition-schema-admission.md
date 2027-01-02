---
layout: post
title: "PyArrow: admit scientific dataset partitions by typed identity"
seo_title: "PyArrow Hive Partitioning: Scientific Run IDs and Predicate Validation"
description: "Prevent accidental scientific cohort merges with explicit Hive partition types, manifest validation, null semantics and predicate correctness checks."
summary: "A native multi-file Parquet fixture demonstrates inferred numeric run IDs merging distinct labels, while an explicit partition schema preserves correct cohort and fragment selection."
date: "2027-01-02T02:33:32-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pyarrow-hive-partition-schema-admission/
tags: [PyArrow, Parquet, Dataset, Scientific I/O, Storage, Benchmarking]
content_type: How-to
domain: HPC application performance
application: PyArrow
app_family: scientific-computing
reference_topics: [applications, storage, benchmarking, reliability]
---

Large simulations and parameter sweeps frequently write tabular summaries under hierarchical directory labels such as experiment, replica, simulation step and run. A reader that discovers partitions from these paths may eliminate irrelevant files before decoding row data, an attractive property for repeatedly querying a shared archive. But path components can carry scientific identity rather than arithmetic values. Treating run 007 and run 7 as numbers may merge two distinct experimental cohorts even when every Parquet file is individually valid. Fragment pruning can then produce an efficient, cleanly executed but incorrect query.

The [Apache Arrow 25.0.1 HivePartitioning documentation](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.dataset.HivePartitioning.html) defines this key/value directory scheme, explicit field types, handling of missing or unrecognized keys, null fallback and path-segment encoding. The [dataset constructor reference](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.dataset.dataset.html) defines the source and partition-schema discovery interface. The [Dataset API](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.dataset.Dataset.html) describes filtering and fragment selection. The fixture below was executed with native PyArrow 25.0.1 using four tiny synthetic files in a temporary directory. It measures neither parallel-filesystem metadata load nor hardware scan throughput. It tests an observable error in partition identity and a version-specific correction.

## Define the dataset generation before trusting the inferred schema

A scientific partition schema is part of the data contract, distinct from the physical Parquet column schema. Define the exact identifier type, namespace, allowed representation, required versus optional keys, unit semantics for numerical keys, null encoding, and whether two labels that differ in case, punctuation or leading zeros are distinct. In this example run is a string and step is a signed 32-bit integer. That width is sufficient for the generated steps but must be validated against the permitted range of real simulation or acquisition step IDs. Numeric representation is desirable for true numerical steps, whereas an identifier may require the exact lexical form. Never convert an ID to a number merely to save storage or simplify a predicate.

Explicitly validate the expected directory inventory from the acquisition manifest. A parser that can read a directory is not a validator of the required keys; HivePartitioning intentionally ignores key order and missing or unrecognized field names. For the scientific release, separately reject missing required labels, unknown and repeated keys, unexpected field value representations, and files outside the approved data root. Decode and validate names consistently with the selected partitioning segment encoding; test percent-encoded values and path separators as data where permitted by the naming policy. A literal run label equal to an elected null marker would be ambiguous. Reserve that marker or choose a documented noncolliding convention and ensure producer, reader and manifest agree.

The source manifest should supply immutable record IDs and path-to-generation identity, expected counts per partition, explicit null and uniqueness policies, and payload checksums when available. Do not let a directory crawl alone determine which retry is authoritative, or combine a superseded partial generation with a completed rerun. Compare file payload schemas and data types independently; if a physical column also supplies a partition key, validate consistency rather than assuming discovery takes the precedence suitable for your analysis. Partition values inferred from paths are not an authentication mechanism and must not control privileged access. Limit the test to sanitized copies or job-owned scratch.

## Reproduce the identity failure on native files

Save as hive_schema.py. The four generated Parquet files contain row_id and value only. Their run and step keys are represented by the directory path. The first two files contain distinct run strings that are both parseable as integer 7. A third belongs to the first run at a different step, and a fourth uses the documented default null marker. The file paths contain deliberate leading zeros and no customer data. The test compares default Hive inference to a HivePartitioning object constructed with explicit Arrow field types.

```python
import tempfile
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq, pyarrow.dataset as ds
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    records=[('007',2,10),('7',2,20),('007',3,30),
              ('__HIVE_DEFAULT_PARTITION__',2,40)]
    for run,step,row in records:
        p=root/f'run={run}'/f'step={step}'/'part.parquet'
        p.parent.mkdir(parents=True)
        pq.write_table(pa.table({'row_id':[row],'value':[row/10]}),p)
    inferred=ds.dataset(root,format='parquet',partitioning='hive')
    schema=pa.schema([('run',pa.string()),('step',pa.int32())])
    typed=ds.dataset(root,format='parquet',
                     partitioning=ds.HivePartitioning(schema))
    def ids(d,pred):
        return sorted(d.to_table(columns=['row_id'],filter=pred)['row_id'].to_pylist())
    infer_pred=(ds.field('run')==7)&(ds.field('step')==2)
    typed_pred=(ds.field('run')=='007')&(ds.field('step')==2)
    print('PyArrow',pa.__version__)
    print('inferred run type:',inferred.schema.field('run').type)
    print('inferred run=7 step=2 IDs:',ids(inferred,infer_pred))
    print('typed run=007 step=2 IDs:',ids(typed,typed_pred))
    print('typed null IDs:',ids(typed,ds.field('run').is_null()))
    fragments=list(typed.get_fragments(filter=typed_pred))
    assert len(fragments)==1
    assert ids(typed,typed_pred)==[10]
    assert ids(typed,ds.field('run').is_null())==[40]
    assert ids(inferred,infer_pred)==[10,20]
    observed=sorted((r['row_id'],r['run'],r['step'])
                    for r in typed.to_table().to_pylist())
    assert observed==[(10,'007',2),(20,'7',2),(30,'007',3),(40,None,2)]
    print('PASS: 4 row identities, explicit null, one eligible fragment')
```

Actual local execution January 2, 2027 (ET):
```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python hive_schema.py
PyArrow 25.0.1
inferred run type: int32
inferred run=7 step=2 IDs: [10, 20]
typed run=007 step=2 IDs: [10]
typed null IDs: [40]
PASS: 4 row identities, explicit null, one eligible fragment
```

In the local run the inferred run field was int32, so the predicate run=7 and step=2 selected IDs 10 and 20. The explicit string schema preserved the distinction and selected only row 10 for run="007" at step 2. The null predicate selected the marker-defined row 40, and the unfiltered typed dataset retained all four expected row-key triples. A single eligible fragment under the typed filtered expression is a reported fragment-selection result for this fixture. It is not a measurement of actual scan I/O, remote filesystem traffic, physical file access count or database performance. The full tuple comparison checks correct identity regardless of scan ordering; actual file and row order should not be inferred from discovery.

## Verify the scientific schema and each important query

Before deployment create a compact independently specified golden manifest that enumerates the expected rows and their exact key tuples for a sanitized test generation. Exercise these cases:

- Leading zeros and nonnumeric IDs that should stay distinct, plus numerical boundaries such as the largest accepted step and invalid step values.
- Missing required keys, repeated partition keys, misspellings and unknown fields; reject them through the independent path validation even if a reader constructs a usable dataset.
- Explicit null sentinels, a genuinely missing key and allowed empty or special-character labels. Demonstrate why a missing required key cannot be treated as an intentional null.
- Retries and superseded files, plus source file fields that contradict the path manifest.
- Predicates on one and several typed keys, range comparisons of numerical keys, null checks and filters that ought to match no rows.

For each, compare the complete selected record identity set with the independently derived expected result. Retain counts and domain-specific observables, such as sums of particle counts or correct extrema per designated run, that can expose plausible but wrongly combined cohorts. If duplicates in the payload are scientifically legitimate, an appropriate multiset or richer composite key is required rather than dropping rows to make a uniqueness test pass. Record exact Arrow version, filesystem configuration, writer schema including scientific units, chosen partition base directory and the generation identity. Exercise the same published reader profile against all accepted layouts, not simply whichever profile currently returns a desired sample count.

A filtering fixture must also deliberately catch overpruning. A wrong filter that returns zero rows from every query is fast and useless. Verify both included and excluded logical identities and that representative range and null predicates retain all expected outputs. Using a typed predicate is necessary but insufficient if the paths themselves misrepresent a physical experiment or have been assigned to the wrong source generation.

## Compare query efficiency after identity admission

Start with a serial or bounded one-worker scan of a fixed authorized test generation. Compare projection and selective partition predicates against a known accepted unpruned logical read followed by independently validated filtering. Streaming reduction is appropriate for real-scale data, not necessarily collecting a large full table in memory. Record the same schema, exact query and accepted output, then measure end-to-end elapsed time, discovered and eligible fragment counts, rows read or returned as the measurement semantics allow, physical storage bytes where instrumentation supports them, memory utilization and task-level metadata and I/O latency.

Increasing partition cardinality may improve selective fragment pruning at the cost of more directories, files and distributed metadata operations; there is no universal partition depth or file count. Compare representative full scans and selective queries and account for workload concurrency instead of running an isolated tiny benchmark only. For example, retain an exact per-run predicate on one high-value query cohort and a whole-generation aggregate on another. Control cache state and worker/thread concurrency, and preserve compression and row-group geometry when measuring a change confined to partition layout. The [Parquet row group and streaming batch guide](/writing/pyarrow-parquet-scientific-scan-rowgroup-validation/) treats those different controls.

## Rollback and promotion

Create proposed layouts only in a new scratch generation with validated manifest and immutably referenced source. Test discovery and every key predicate before making that generation available. Preserve the earlier accepted reader configuration and dataset pointer as the rollback, with a separately approved promotion of the new pointer. If key or count mismatches occur, quarantine the candidate generation and retain validation logs rather than correcting directory labels in place on a shared live archive. A failed partition identity gate is a scientific integrity failure irrespective of measured scan time.

## Related engineering guides

- [PyArrow scientific schema and unit admission](/writing/pyarrow-scientific-schema-unit-admission/) — payload rather than path-schema validation.
- [PyArrow Parquet row groups and streaming batches](/writing/pyarrow-parquet-scientific-scan-rowgroup-validation/) — scan geometry and storage evidence.
- [Dask array chunk and task overhead](/writing/dask-array-chunk-task-overhead-hpc/) — operational file-layout tradeoffs.
- [HPC Applications](/applications/) and [Reference Library](/library/).
