# Data Manifest Schema

The manifest is a YAML or JSON file with this top-level shape:

```yaml
version: 1
project: "my-paper"
data_sources: []
```

Each item in `data_sources` needs:

- `id`: stable identifier used by figure specs.
- `mode`: `script-generated` or `user-imported`.
- `source.path`: input file, input directory, or generated output location.
- `source.format`: file or directory format, such as `csv`, `xlsx`, `mat`, `npz`, `image-folder`, or `directory`.
- `source.description`: user-facing explanation of what the data represents.
- `usage.figures`: figure ids that use this source.
- `visibility.publishable`: whether the source itself may be shared.
- `visibility.contains_sensitive_data`: whether it contains sensitive information.

Optional fields:

- `columns`: CSV/Excel column meanings.
- `variables`: MAT/NPZ variable meanings.
- `generator`: command, script, parameters, and working directory for `script-generated` sources.
- `inspection`: automatically recorded file size, modification time, checksum, columns, variables, or directory summary.
- `validation.required_columns`: columns that must exist before plotting.
- `validation.required_variables`: MAT/NPZ variables that must exist before plotting.

Prefer project-relative paths or environment variables such as `%PAPER_DATA_ROOT%`. Avoid publishing private absolute paths.
