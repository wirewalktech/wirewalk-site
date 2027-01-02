---
layout: post
title: "PyArrow: admit scientific result shards by schema and physical units"
seo_title: "PyArrow Scientific Tables: Schema Evolution and Unit Validation"
description: "Test permissive type promotion, first-shard metadata precedence, null semantics and explicit physical unit conversion before merging HPC result ensembles."
summary: "A native PyArrow fixture demonstrates that compatible column types and a successful concatenation do not prove that scientific observations share the same units."
date: "2027-01-01T20:36:14-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pyarrow-scientific-schema-unit-admission/
tags: [PyArrow, Scientific Data, Schema, HPC, Python, Reproducibility]
content_type: How-to
domain: HPC application performance
application: PyArrow
app_family: scientific-computing
reference_topics: [applications, storage, software-environments, reliability, benchmarking]
---

A multiyear scientific ensemble can contain result tables produced by different solver versions, acquisition instruments, or analysis code paths. A column may begin as an integer, later gain floating-point precision, and still keep the same name. Metadata might record a unit or coordinate convention, but matching names and type compatibility establish only a representation, not a shared scientific meaning. A permissive concatenation that silently merges Celsius and Kelvin values can produce a false physical trend even while a distributed data job finishes without errors.

This procedure uses the versioned [PyArrow 25.0.1 schema unification](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.unify_schemas.html), [concatenation](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.concat_tables.html), [Table cast](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.Table.html) and [compute cast](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.compute.cast.html) contracts. The local fixture actually executed with PyArrow 25.0.1; it is an in-memory correctness test, not a file-opening, cluster or throughput benchmark.

## Freeze a semantic schema, not merely a storage schema

Define the interpretation of every field before merging shards. The contract should include stable field identity, physical unit, coordinate frame, precision, scale and offsets where applicable, timestamp reference, missing-value policy, and identifiers for the source configuration and row. A temperature in degrees Celsius and a thermodynamic temperature in Kelvin may be explicitly convertible. A pressure recorded in gauge units and another recorded in absolute units need the appropriate reference pressure, not just a numeric type promotion. The intended unit must come from validated provenance.

Use an explicit approved destination schema rather than allowing an arbitrary first input shard to decide it. PyArrow's `unify_schemas` combines fields by name. Its default promotion policy rejects incompatible field types (apart from the documented null-type case); the permissive policy finds a common denominator. The documentation specifies inheritance of field metadata from the first schema defining that field and overall schema metadata from the first input. It does not promise to reconcile incompatible user-defined metadata.

Concatenation likewise offers strict structural compatibility with the `none` promotion option and optional default or permissive promotion. In particular, matching types can concatenate without equality of metadata; permissive mode may promote types and fill missing fields with null. Neither operation recognizes a field annotation such as unit as a request to perform a physical transformation. A deterministic file-sort order would make the inherited metadata repeatable but would not make the underlying mixed values scientifically valid.

## Run the deliberately conflicting shard fixture

Construct two small tables representing the same temperatures: source A stores integer Celsius values, source B floating-point Kelvin values. The second is missing a quality column. Treat absent quality as unknown, not equivalent to a pass/fail flag. Standardize both sources to an explicit target schema with binary unit metadata; reject any unit that is not in the approved conversion map. The script uses a checked type cast, not an unsafe narrowing conversion.

Save this code as `arrow_schema_units.py` in a private directory and use PyArrow 25.0.1. The rejected strict-unification attempt and the permissive concatenation are deliberate contrast cases, not approved ingestion methods.

```python
import pyarrow as pa, pyarrow.compute as pc

def make(ids,values,kind,unit,quality=None):
    fields=[pa.field("sample_id",pa.int64()),
            pa.field("temperature",kind,metadata={b"unit":unit})]
    arrays=[pa.array(ids,pa.int64()),pa.array(values,kind)]
    if quality is not None:
        fields.append(pa.field("quality",pa.int8()))
        arrays.append(pa.array(quality,pa.int8()))
    return pa.Table.from_arrays(arrays,schema=pa.schema(fields))
a=make([11,12],[20,22],pa.int32(),b"degC",[1,1])
b=make([13,14],[293.15,295.15],pa.float64(),b"K")
try:
    pa.unify_schemas([a.schema,b.schema])
except (pa.ArrowInvalid,pa.ArrowTypeError):
    print("strict_unify=reject")
else:
    raise AssertionError("type incompatibility was not detected")
bad=pa.concat_tables([a,b],promote_options="permissive")
reverse=pa.concat_tables([b,a],promote_options="permissive")
schema=pa.schema([pa.field("sample_id",pa.int64()),
                  pa.field("temperature",pa.float64(),metadata={b"unit":b"degC"}),
                  pa.field("quality",pa.int8())])
def normalize(t):
    unit=t.schema.field("temperature").metadata[b"unit"]
    temp=pc.cast(t["temperature"],pa.float64(),safe=True)
    if unit==b"K":
        temp=pc.subtract(temp,273.15)
    elif unit!=b"degC":
        raise ValueError("unapproved unit")
    quality=t["quality"] if "quality" in t.column_names else pa.nulls(t.num_rows,pa.int8())
    return pa.Table.from_arrays([t["sample_id"], temp,quality],schema=schema)
good=pa.concat_tables([normalize(x) for x in (a,b)],promote_options="none")
print(f"PyArrow {pa.__version__}")
print(f"naive metadata={bad.schema.field('temperature').metadata[b'unit'].decode()}; "
      f"reverse={reverse.schema.field('temperature').metadata[b'unit'].decode()}")
print(f"raw values={bad['temperature'].to_pylist()}")
print(f"normalized={good['temperature'].to_pylist()}; quality={good['quality'].to_pylist()}")
assert good["sample_id"].to_pylist()==[11,12,13,14]
assert good["temperature"].to_pylist()==[20.,22.,20.,22.]
assert good["quality"].to_pylist()==[1,1,None,None]
assert good.schema.equals(schema,check_metadata=True)
try:
    pc.cast(pa.array([128]),pa.int8(),safe=True)
except pa.ArrowInvalid:
    print("int8_overflow=reject")
else:
    raise AssertionError("unsafe narrow integer accepted")
```

Actual local execution January 1, 2027 (ET):

```console
$ python arrow_schema_units.py
strict_unify=reject
PyArrow 25.0.1
naive metadata=degC; reverse=K
raw values=[20.0, 22.0, 293.15, 295.15]
normalized=[20.0, 22.0, 20.0, 22.0]; quality=[1, 1, None, None]
int8_overflow=reject
```

The native execution demonstrates two independent problems: permissive promotion resolves the numeric representation but leaves inconsistent values, and reversing the order of input shards changes which unit label is retained. The explicit transform gives the intended common physical values and preserves missing data. The narrowing check separately shows that safe conversion rejects an out-of-range integer in this fixture. Exact equality here is appropriate for these chosen values; arbitrary unit conversions may need a justified floating-point error interval.

## Qualify a production-like reader on approved samples

Create a schema registry in the workflow's versioned configuration containing approved field names and semantic versions. Publish a unit/coordinate conversion policy alongside each schema, keeping source metadata distinguishable from approved canonical metadata. For file formats and readers that do not preserve every custom metadata attribute, identify the trusted external manifest and verify that it matches the immutable file identity before assigning the units. Do not infer a unit from typical magnitudes.

Select a small representative set of shards covering every source version and put a copy in isolated scratch storage. Inspect each schema before processing its heavy columns, reject unknown semantic versions, validate unique keys and required fields, and check null counts against the declared policy. Where a field exists in several versions with different names, document a rename only if invariant semantics are demonstrated. If converting units, compare physical values against an independently computed reference. For stateful scientific coordinates, compare invariant values or known landmarks as appropriate.

A safe numeric cast cannot detect the wrong physical unit and need not preserve arbitrary physical precision under every cast. Check integer overflow, exactness constraints, float error budget, nonfinite policy, and whether missing data are null rather than NaN or zero. For floating-point values choose absolute and relative tolerances informed by the instrument/model. For integer identifiers require exact values and appropriate range. Some field conversions may require row-level conditions or calibration records, not a single offset.

Require every output shard to match the explicit schema with metadata equality rather than relying on concatenation's structural acceptance. Verify complete row-count and key ledger, including any declared rejected rows, duplicate scientific identifiers or known repeated measurements. If the same identifier can legitimately appear at several times, require a documented compound key. Record rows read and retained, conversion counts per policy, unknown units rejected, and null counts per nullable field. Check representative downstream physical observables after merging: column minima and maxima, conserved quantities, calibration reference values and grouped statistics selected by the science owner.

When a conversion or schema is rejected, preserve the raw shard and diagnostics and quarantine the candidate output. Roll back to the last approved registry/schema and rerun the representative acceptance procedure before replacing an existing results collection. Do not update all raw file metadata in place to force compatibility.

## Budget schema evolution and validation as real HPC work

Promoting a fixed-width int32 array to float64 doubles its raw value-buffer size; for one billion non-null values that is modeled as 4 GB versus 8 GB in decimal units, before validity bitmaps, copies, compression, chunk overhead and concurrent workers. An explicit conversion can require both old and newly allocated buffers simultaneously. Null-type filling, string/dictionary conversion or a wide column batch can make peak memory very different from stored-file sizes.

Process representative row groups or record batches within approved memory bounds, writing a canonical output dataset and manifest rather than collecting every shard in one process. Do not assume permissive concatenation or a later call to combine chunks costs no memory. The documentation describes zero-copy concatenation only for the compatible none-promotion case; earlier transformations can allocate even if concatenation itself doesn't. Validate the resulting tables per batch and aggregate the correctness ledger, ensuring that one failed shard cannot silently disappear from a larger successful job.

Measure time and peak memory for reading, schema inspection, conversion, validation, writing and final manifest verification separately. Compare candidate node counts at fixed source bytes, identical approved conversion policy and accepted result count. Record the reader/writer file format, compression, allocation and storage path. Only compare performance across outputs whose physical data and row identity match; speed gained by skipping unit conversions or silently substituting nulls is not useful work.

## Related engineering guides

- [PyArrow Parquet row-group scan acceptance](/writing/pyarrow-parquet-scientific-scan-rowgroup-validation/) addresses scan geometry and real I/O costs.
- [Pandas scientific chunk aggregation](/writing/pandas-scientific-chunk-aggregation-correctness/) covers correctness of merged statistics.
- [xarray coordinate alignment](/writing/xarray-coordinate-alignment-scientific-reduction-acceptance/) explains why compatible arrays alone are not a scientific alignment contract.
- [HPC Applications](/applications/) and [Reference Library](/library/) connect data correctness and performance.
