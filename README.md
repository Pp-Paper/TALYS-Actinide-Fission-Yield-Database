# TALYS 2.2 Brosa actinide fission yields

Neutron-induced fission of 31 actinide targets at 1–40 MeV in 1 MeV steps. The 1,240 calculations use TALYS 2.2 with `fymodel 1` and `ffevaporation y`. All yields are original model outputs in products per fission. No experimental yields, fitted curves or renormalized substitutes are included.

[Excel index](run_summary.xlsx) · [Post-neutron yields](main/talys.csv.gz) · [Pre-neutron yields](auxiliary/pre_ind/talys.csv.gz) · [Run index](run_index.csv) · [Model notes](MODEL_NOTES.md)

**Before using the data**  
Every run contains at least one post-neutron yield printed as zero with a positive product cross section. There are 125,727 such records. The post-neutron yield sum ranges from 1.989789946 to 1.999998875. In 1,190 runs its absolute difference from 2 exceeds 0.0001. The largest shortfall is about 0.51% of 2 for Es-254 at 17 MeV. See the [flagged rows](audit/zero_yield_positive_xs.csv.gz) and [per-run checks](audit/run_counts.csv). Do not treat printed zeros as evidence that a product cannot occur.

## 31 个锕系靶核的中子诱发裂变产额

每个靶核覆盖 40 个整数能点。各表保留 TALYS 输出数值和原始零值，未重新归一。Brosa 计算采用确定性加权分布，随机种子、蒙特卡洛事件数和统计误差均留空。能量和产额单位分别为 MeV 和每次裂变的产物数。

[下载 Excel 索引](run_summary.xlsx)可以按靶核、能量和质量标记筛选。完整核素长表请用下列 CSV 读取。逐点文件与汇总表对应同一批计算，合并时请避免重复计数。

| 数据表 | 行数 | 内容 |
| --- | ---: | --- |
| [发射后独立产额](main/talys.csv.gz) | 1,247,499 | 每个运行中各产物的原始 FP_yield |
| [发射前独立产额](auxiliary/pre_ind/talys.csv.gz) | 1,247,499 | 同一批核素的 FF_yield |
| [质量产额](auxiliary/mass/talys.csv.gz) | 306,552 | 按 A 求和，区分 pre 和 post |
| [电荷产额](auxiliary/charge/talys.csv.gz) | 119,872 | 按 Z 求和，区分 pre 和 post |
| [裂变母核截面](auxiliary/prefission_chances.csv) | 19,358 | TALYS 打印的母核截面及其占总裂变截面的比例 |
| [各次裂变机会](auxiliary/chance_fractions.csv) | 6,410 | 纯中子机会及母核电荷变化的分支合计 |
| [裂变前中子条件均值](auxiliary/neutron_balance.csv) | 1,240 | 只对电荷未变的母核计算，另列各类通道份额 |
| [逐点核查](audit/run_counts.csv) | 1,240 | 产额合计、差额、零值行数、总裂变截面 |
| [零产额与正截面明细](audit/zero_yield_positive_xs.csv.gz) | 125,727 | 保留对应产物、阶段和原始截面 (mb) |

## Reading one run

Use the [target list](targets.csv) and [coverage table](coverage.csv) to identify a reaction. For a single energy, download one folder such as [Th-232 at 14 MeV](runs/Th232/E14/). The example below uses only the Python standard library. Run it from the repository root.

```python
from pathlib import Path
import csv, gzip, math

folder = Path("runs/Th232/E14")
with gzip.open(folder / "yields.csv.gz", "rt", encoding="utf8", newline="") as f:
    rows = list(csv.DictReader(f))
xe140 = next(r for r in rows if (r["z"], r["a"]) == ("54", "140"))
print(xe140["dataset"], xe140["value"])  # 0.001446643 per fission
print(len(rows), math.fsum(float(r["value"]) for r in rows))  # 871, 1.999790921634392
```

读取主表时用 `reaction` 筛选靶核，例如 `Th232(n,f)`。入口复合核 `system` 为 `Th233`。异能态 Am-242m1 使用 `Am242m1(n,f)`。每个 `dataset` 与 [run_index.csv](run_index.csv) 的 `run_id` 一一对应。

## Yield columns

All four yield tables follow the same 15-column UTF-8 CSV schema. The [machine-readable fields](schemas/tables.json) and [run record schema](schemas/run_record.schema.json) describe types and missing values.

| Fields | Meaning |
| --- | --- |
| corpus, system, reaction | Model, initial compound nucleus, target reaction |
| e_inc_mev, e_star_mev | Incident neutron energy and common initial excitation-energy label in MeV |
| z, a | Product charge and mass number. A mass projection leaves z blank. A charge projection leaves a blank. |
| obs, stage | ind, mass or charge. pre and post refer to prompt fragment neutron emission. |
| value, err, unit | Unadjusted yield, empty uncertainty, per_fission |
| dataset, route, note | Run ID, model route and output convention |

## Reproducibility

Each run folder contains the input, a structured run record, four gzip-compressed yield tables and `isotope_xs.csv.gz` with the two printed product cross sections in mb. The source records include hashes for the archived native output. The raw archives, code distribution and execution logs are not part of this dataset.

Use `python verify.py --full` with Python 3.9 or later. The script checks the [file manifest](audit/SHA256SUMS.csv), target grid, aggregate tables, cross sections, reported fractions and retained flags. See [validation totals](audit/validation.json). The uncompressed main table matches the original aggregate byte for byte.

**物理使用限制**  
全部 1,240 个运行中均有发射后产额为零、对应产物截面为正的记录。按产额总和与 2 的绝对差大于 0.0001 筛选，共标记 1,190 个能点。请结合截面和模型说明复核，尤其是低产额产物。运行记录保留 `training_approved=false`。
