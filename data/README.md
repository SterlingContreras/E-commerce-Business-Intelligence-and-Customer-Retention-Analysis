
# Dataset

This project uses the Brazilian E-Commerce Public Dataset by Olist.

The original CSV files should be downloaded and placed in:

- `data/raw/`

The data cleaning script processes the original files and saves
the cleaned datasets in:

- `data/processed/`

The raw and processed CSV files are excluded from version
control to keep the GitHub repository lightweight.

To reproduce the project, download the dataset and run:

```bash
python src/data_cleaning.py
```

Then follow the database setup and import instructions
in the main project README.
