# Public species knowledge base — 50 species

2026-12-07: 50 unique accepted Hoya species, checked against individual POWO entries and the [genus accepted-species list](https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:60437256-2). Four seed records refreshed. Each JSON includes exact source, checked date, native range and biome; habit only when explicitly listed. 5 records omit habit because the source summary did not specify it. No guessed values. Chinese native ranges are paraphrases of the botanical source, not horticultural temperature guidance.

[50种索引](species-index.md) · [观叶研究索引](foliage-index.json) · [商品名映射](trade-names/aliases.json) · [结构规范](schemas/species.schema.json)

The six editorial groups prioritize leaf-vein/texture, broad/round/thick leaves, small/compact foliage, splash/texture, coloration, and unusual forms. They are **D-level research queues**, not confirmed genetic or cultivar traits. No ranking or claim of cultivar-wide effect. Variegation/splash/color must be checked against the actual clone. No cultivar optimum, trial dose or hardiness threshold has been imported as evidence; all 50 care_profiles are empty intentionally.

Sources: IPNI and World Checklist of Vascular Plants 2026 via POWO, Royal Botanic Gardens, Kew; Kew Names and Taxonomic Backbone and Kew Backbone Distributions are CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/). Per-record attribution and links supplied; Chinese summaries are adaptations. The repository's MIT license covers original code/documentation and does not override third-party data/image rights. No photos bundled.

Use the existing read-only lookup, refresh accepted names and ranges when generating cards, explicitly distinguish known from missing. Do not mistake broad native biome for optimal indoor conditions. Private SQLite records remain separate. The three historical trade-name records are preserved. Synonyms do not count toward species totals; Hoya villosa is mapped to globulosa in the taxonomic claim, not an additional species. Hoya macrophylla Wight is not Hoya macrophylla Blume; ambiguous authorless trade names must not be automatically resolved.

## Care Profile 开发补充
[50种独立试养档案](care-profiles/index.md) 已添加。原分类记录的 care_profiles 字段仍为空（保留给审核后的数据）；独立目录不意味着实测最优值。形态证据按来源分级，无法支持的留为待核实；精确养护均为D级。通过 `python scripts/hoya_kb.py profile "Hoya obovata"` 获取。
