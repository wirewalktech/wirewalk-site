---
layout: post
title: "Pandas categorical shards: qualify category identity before aggregation"
seo_title: "Pandas HPC Categorical Shards: Dictionary, Code and Missing Value Validation"
description: Reconcile categorical code dictionaries, schema changes and missing observations before aggregating scientific data across parallel pandas workers.
summary: A native pandas fixture detects false code-based counts, constructs a versioned scientific label dictionary and independently reconciles counts and missing records.
date: "2027-01-02T00:33:24-05:00"
category: HPC Applications
author: Wirewalk Editorial
author_url: /writing/
permalink: /writing/pandas-categorical-shard-dictionary-admission/
tags:
- pandas
- Categorical Data
- Scientific Data
- Data Partition
- Benchmarking
content_type: How-to
domain: HPC application performance
application: pandas
app_family: scientific-computing
reference_topics:
- applications
- parallel-programming
- benchmarking
- reliability
---

Scientific ensembles often produce tables with repetitive labels: species states, experimental treatments, sample phases, detector identities or simulation regimes. A categorical representation can reduce redundant labels and make grouped operations convenient. On an HPC system, separate job-array workers may build their own categorizations from local observations. An integer code is then meaningful within that shard's dictionary, not necessarily across every output file. This becomes a correctness hazard when an aggregator treats local codes as globally stable class IDs.

The [pandas 2.2.3 categorical codes reference](https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.Categorical.codes.html) defines codes as integer positions within the categories. The [categorical user guide](https://pandas.pydata.org/pandas-docs/version/2.2.3/user_guide/categorical.html) describes categorical dtype, missing-value code behavior, memory considerations and category combination. The [union_categoricals API](https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.api.types.union_categoricals.html) describes union of categorical arrays and restrictions for ordered categories. This article executes pandas 2.2.3 locally on a tiny synthetic population. It does not measure a multi-node pandas workload, Parquet performance or storage savings.

## Separate category identity, codes and schema order

For a sample with labels "ion", "neutral" and "excited", the literal category values (or externally assigned scientific identifiers) determine scientific identity. A categorical array maps those values into a local set of integer positions. A second process is free to create its categories in a different order, or to omit categories absent from that process's shard. A local code of zero can therefore map to "ion" in one part and "neutral" in another. Correctness requires the reader to resolve each local code through the dictionary it was created with before comparing or aggregating by category.

A global domain dictionary should come from an approved versioned scientific schema, not from whatever labels appear in the first completed shard. Record the allowed label values, their exact type, label normalization rules, missing-value policy and whether category order carries scientific meaning. For nominal species identifiers different category order can be semantically harmless when the corresponding values are respected. For ordered categories such as graded regime severity or stage, ordering is part of the meaning. The same set of strings in different orders is not necessarily an equivalent ordered scale. The pandas union API has restrictions for combining ordered categoricals; forcing an unordered union may remove information you need.

Pandas uses categorical code minus one for missing values, rather than treating missing as an ordinary member of the category dictionary. In domain-specific pipelines, an absent measurement, a defined scientific category called "unknown state", a malformed label and an unexpected new category may be four separate conditions. Avoid mapping all of them to one missing value. Checking whether a conversion succeeds is insufficient: a source label outside a fixed dictionary can become missing during construction and be invisible downstream. Validate observed nonmissing labels against the approved dictionary before conversion. An intentionally allowed unknown category should be explicit in the schema, not manufactured by the intake stage whenever it finds a surprising string.

## Exercise two incompatible shard dictionaries

Save this fixture as `categorical_shards.py`. There are eight rows spread over two independent shard arrays, including one explicitly missing observation. The first shard has category order ion, neutral; the second neutral, excited, ion. The global unordered dictionary is intentionally ordered excited, ion, neutral for canonical encoding. The independent Python Counter processes the actual nonmissing labels rather than their representation. The fixture separately calls the pandas union function to demonstrate that a combined dictionary may differ from both the chosen global schema and individual shard ordering.

```python
from collections import Counter
import pandas as pd
from pandas.api.types import union_categoricals

x = pd.Categorical(["ion", "neutral", None, "ion"],
                   categories=["ion","neutral"])
y = pd.Categorical(["neutral", "neutral", "ion", "excited"],
                   categories=["neutral","excited","ion"])
merged = union_categoricals([x,y])
global_dtype = pd.CategoricalDtype(["excited","ion","neutral"])

def checked(labels):
    unknown = set(v for v in labels if not pd.isna(v)) - set(global_dtype.categories)
    if unknown:
        raise ValueError("unexpected category")
    return pd.Categorical(labels, dtype=global_dtype)

sx, sy = checked(x.tolist()), checked(y.tolist())
oracle = Counter(v for v in list(x)+list(y) if not pd.isna(v))
all_labels = checked(list(x)+list(y))
counts = pd.Series(all_labels).value_counts(sort=False)
print("pandas", pd.__version__)
print("local codes:", x.codes.tolist(), y.codes.tolist())
print("naive code-zero count:", int((x.codes == 0).sum() + (y.codes == 0).sum()))
print("union dictionary:", merged.categories.tolist())
print("global codes:", sx.codes.tolist(), sy.codes.tolist())
print("counts:", {k:int(v) for k,v in counts.items()})
print("missing:", int((all_labels.codes == -1).sum()))
try:
    checked(["ion","unregistered"])
except ValueError as exc:
    print("unexpected label:", exc)
else:
    raise AssertionError("schema drift not rejected")
assert counts.to_dict() == dict(oracle)
assert int((all_labels.codes == -1).sum()) == 1
assert list(merged.dropna()) == [v for v in list(x)+list(y) if not pd.isna(v)]
assert int((x.codes == 0).sum()+ (y.codes == 0).sum()) != oracle["ion"] and x.categories[0] != y.categories[0]
```

Actual local execution January 2, 2027 (ET):

```console
$ OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python categorical_shards.py
pandas 2.2.3
local codes: [0, 1, -1, 0] [0, 0, 2, 1]
naive code-zero count: 4
union dictionary: ['ion', 'neutral', 'excited']
global codes: [1, 2, -1, 1] [2, 2, 1, 0]
counts: {'excited': 1, 'ion': 3, 'neutral': 3}
missing: 1
unexpected label: unexpected category
```

The local code zero count of four is not an ion count. Some zero codes correspond to neutral observations in the second shard. The explicit global category mapping gives three ions, three neutral observations and one excited observation, with one missing record. The category union places ion first in its own dictionary; the predetermined global schema places excited first. Both can represent the same nominal observation values if their respective code mappings are respected, but their integers are not drop-in replacements. A schema-drift test rejects the unregistered label rather than silently coding it as missing.

The fixture verifies counts only. In a real scientific workload compare category-wise sufficient statistics, weighted sums and sample IDs, not just the total row count. For example if a species-specific mean combines shards with different sizes, preserve counts and sums under the same label identity and derive the combined mean with the approved weights. Averaging per-shard means without accounting for sample counts is a separate mathematical error. Validate a known small result with varied category prevalence and different per-shard dictionary orders. Include a case where one approved category is absent entirely and distinguish zero observations of that known category from an absent dictionary entry.

## Design a versioned shard contract

Every worker result should identify the schema version, source shard ID and generation, category dictionary and ordering, record count, missing count, and input range or stable observation identifiers. If the worker emits only grouped partials, encode actual label identity or an approved globally defined ID as the grouping key. If it emits arrays of local categorical codes, preserve local dictionaries for decoding along with dtype and validity information. A byte digest of a code array without its dictionary and null representation is not a scientific integrity proof.

Choose an explicit policy for unseen labels. In a workflow with a fixed physical taxonomy, hold a result that contains unexpected labels until its generating version and schema can be reconciled. In an exploratory nominal analysis where novel categories are genuinely allowed, construct the union deterministically under an approved ordering and record the resulting dictionary version. If an ordered domain changes, treat the ordering change as a schema migration and evaluate dependent analyses. Do not promote the first worker's categories as the authoritative list based on output arrival order. If categories are labels with types that are not simple strings, use a lossless typed representation rather than coercing to strings and conflating distinct values.

For partition merges, ensure all expected shard IDs appear exactly once or have explicitly selected generation outputs. Grouping by label correctly does not fix repeated shard membership. If stored categorical data is exchanged through a format with dictionary encoding, verify the chosen reader and writer's actual schema behavior with a representative artifact. Pandas categorical API behavior alone does not establish storage interoperability, dictionary preservation across serialization, or conversion to another library's categorical or factor representation. Independently check a round trip and explicitly test missing and unknown labels along with ordering.

## Resource measurements and decision gates

An assumed billion-row code buffer using one-byte integers has a one-billion-byte logical payload, before dictionary, index, temporary masks, null-handling work, or output structures. If the approved domain or library encoding causes a wider actual integer dtype, that payload changes. Record the observed code dtype and actual memory use rather than assuming categorical always occupies one byte or is always smaller than an ordinary array. Dictionary sizes and label uniqueness matter; where category cardinality approaches row count, savings may be reduced or absent. Creating a global dictionary and recoding may require temporary arrays as well as both source and destination data. A memory-efficient reduction may decode or recode each bounded shard independently and aggregate label-keyed sufficient statistics; benchmark the actual implementation on approved test data.

Use a fixed immutable input set, source ranges and expected scientific output. First validate mismatched dictionaries, missing and extra labels, absent classes, ordered categories, integer dtype changes and suspected duplicate shard generations on a small fixture. Verify that the category counts and physically relevant statistics match a separately computed reference. Then compare elapsed time, actual process memory and input/output bytes for candidate layouts using representative data and stable execution context. Include conversion, dictionary synchronization and final aggregation in timing scope. Any change that alters approved category identity, missing policy or output order where scientifically meaningful must be a held result, not a performance success. Revert to the last accepted reader and category schema, keep failed artifacts isolated, and reprocess the affected generation only when its provenance reconciles.

## Related engineering guides

- [Pandas scientific chunk aggregation correctness](/writing/pandas-scientific-chunk-aggregation-correctness/) — combine partial statistics safely.
- [Pandas scientific join cardinality admission](/writing/pandas-scientific-join-cardinality-admission/) — verify observation identity and join multiplicity.
- [NumPy weighted histogram shard edge qualification](/writing/numpy-weighted-histogram-shard-edge-qualification/) — align bin boundaries before distributed counts.
- [HPC Applications](/applications/) and [Reference Library](/library/).
