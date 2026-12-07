# Olist E-commerce Analytics Platform

> [!NOTE]
> **Consolidated Modern Data Stack Platform**
>
> This project is a unified platform created by merging three specialized systems into a locally deployable analytics platform:
> 1. [**olist-etl-pipeline**](https://github.com/Brightpmk/olist-etl-pipeline) — Data ingestion and validation.
> 2. [**olist-ecommerce-data-analysis**](https://github.com/Brightpmk/Basic_data-analysis-project_00) — KPI modeling and structured analytics.
> 3. [**ecommerce-ai-analytics-assistant**](https://github.com/Brightpmk/ecommerce-ai-analytics-assistant) — LLM-powered natural language interface.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-blue)
![dbt](https://img.shields.io/badge/dbt-Analytics--Engineering-orange)
![Prefect](https://img.shields.io/badge/Prefect-Orchestrator-red)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-red)
![OpenAI](https://img.shields.io/badge/LLM-OpenAI-purple)
![License](https://img.shields.io/badge/License-MIT-green)

An **end-to-end e-commerce analytics platform** built on the **Olist Brazilian E-commerce dataset**. This platform automates ingestion, validates schema constraints, generates analytics marts using dbt, serves six analytics marts through a Streamlit assistant with restricted database access.

---

## Architecture

```text
Olist CSVs -> Prefect -> transactional source tables -> dbt views and tested marts
                           writer: olist_warehouse
                                                      |
                                                      v
                           reader: olist_analytics <- Streamlit -> OpenAI
```

Database initialization uses an administrator. ETL and dbt share the warehouse writer.
The assistant and Python reporting use the analytics role and require a ready refresh.

### Data Lineage (dbt DAG)
The transformation layer maps staging views to clean analytical dimension and fact marts according to the following DAG:

```text
Orders + customers + items + payments + reviews -> fact_orders
fact_orders + items                              -> fact_sales
fact_orders + customers                          -> dim_customers
products + category translations                -> dim_products
orders                                           -> dim_date
sellers                                          -> dim_sellers
```
*(To view the interactive, fully detailed lineage graph and model descriptions, run `dbt docs generate && dbt docs serve` from the `/dbt` folder).*

---

## Key Features

### 🔄 Data Ingestion & Orchestration (Prefect)
- **Centralized Workflows**: Orchestrated using Prefect flows and tasks with explicit wait conditions and state dependency graphs.
- **Source replacement**: Validates the CSV snapshot before touching PostgreSQL, then replaces all eight source tables in one transaction. The load task retries failures.
- **Data quality**: Rejects malformed values and conflicting keys and writes a JSON summary of row counts and nulls.

### 📐 Analytics Engineering (dbt)
- **Logical Layer Separation**: Raw transactional schemas are mapped as staging views (`staging.stg_*`) to preserve source layout.
- **Star Schema Marts**: Materializes dimensions (`dim_customers`, `dim_products`, `dim_sellers`, `dim_date`) and facts (`fact_orders`, `fact_sales`) in the `public` schema.
- **RFM Customer Segmentation**: Custom analytical SQL metrics calculating Recency, Frequency, and Monetary scores per customer to power marketing insights.
- **Snapshot marts**: dbt rebuilds the facts and dimensions and runs data tests after the source transaction commits. A failed build can leave marts at different refresh states.

### Database access and assistant

- The assistant can read the six marts and the refresh-status record. PostgreSQL denies source-table access and writes.
- One PostgreSQL SELECT is validated with pglast and executed in a read-only transaction with a five-second statement timeout and a 1,000-row display cap.
- The assistant shows unsupported or failed requests without database error details. Charts are available for simple categorical or time-series results. Sending a small result preview to OpenAI for a summary is optional.
- Queries are generated per request. Warehouse readiness reflects the most recent pipeline build outcome.

## Dataset

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle)

To run this platform, download the dataset and place the raw CSV files into the `data/raw/` directory.

| File Name / Target | Description |
|--------------------|-------------|
| `olist_customers_dataset.csv` | Customer location and ZIP codes |
| `olist_orders_dataset.csv` | Order timestamps, state, and fulfillment status |
| `olist_order_items_dataset.csv` | Product IDs, seller IDs, shipping, and pricing |
| `olist_order_payments_dataset.csv`| Payment sequences, installments, and values |
| `olist_order_reviews_dataset.csv` | Customer satisfaction review scores |
| `olist_products_dataset.csv` | Product weight, categories, and dimension metrics |
| `olist_sellers_dataset.csv` | Seller location and ZIP codes |
| `product_category_name_translation.csv`| Portuguese-to-English translation mapping |

---

## Project Structure

```
olist-ecommerce-platform/
├── config/
│   └── config.yaml                 # Ingestion & quality report settings
├── db/
│   ├── schema.sql                  # Main PostgreSQL transactional schema
│   ├── init_db.py                  # Database initialization script
│   └── bootstrap_roles.sql   # Initialize warehouse and analytics roles
├── dbt/                            # dbt Analytics Project
│   ├── dbt_project.yml             # dbt configuration (schema mappings)
│   ├── profiles.yml                # Target connection profiles (env-injected)
│   ├── macros/
│   │   └── generate_schema_name.sql # Routes staging and marts to their schemas
│   └── models/
│       ├── staging/                # stg_*.sql views for raw tables
│       └── marts/                  # dim_*.sql and fact_*.sql analytics tables
├── etl/                            # Ingestion Sub-modules
│   ├── extract.py                  # CSV loading and directory verification
│   ├── transform.py                # Ingestion schema mapping
│   ├── validate.py                 # Out-of-bounds & data type validations
│   ├── load.py                     # PostgreSQL bulk loading
│   └── report.py                   # JSON quality report
├── app/                            # AI Assistant Streamlit Application
│   ├── main.py                     # Main dashboard layout and routing
│   ├── config.py                   # Environment setup configuration loader
│   ├── db.py                       # DB engine pool and query timeout controller
│   ├── llm.py                      # OpenAI SQL generation
│   ├── prompt_builder.py           # Context-aware DB prompt building
│   ├── validator.py                # PostgreSQL AST validation
│   ├── charts.py                   # Plotly charts generation
│   └── insights.py                 # Summary text generation using GPT
├── analysis/
│   └── scripts/
│       └── run_analysis.py         # Static reporting (generates graphs)
├── data/
│   └── raw/                        # Kaggle raw CSV directory
├── outputs/                        # Figures & summary CSV files output
├── tests/                          # Validation and profiling tests
├── main_etl.py                     # Prefect flow orchestrator entrypoint
├── pyproject.toml                   # Project dependencies
├── uv.lock                          # Locked dependencies
└── README.md
```

---

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Brightpmk/olist-ecommerce-platform.git
   cd olist-ecommerce-platform
   ```

2. **Sync the project virtual environment** with Python 3.11–3.13:
   This will automatically create a `.venv` virtual environment and install all pinned dependencies from `pyproject.toml` and `uv.lock`:
   ```bash
   uv sync
   ```

3. **Activate the virtual environment**:
   ```bash
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

---

## Database Configuration

Copy [.env.example](.env.example) to a local .env file. Set three distinct passwords:
POSTGRES_PASSWORD for Docker's administrator, WAREHOUSE_DB_PASSWORD for ETL and dbt,
and ANALYTICS_DB_PASSWORD for Streamlit and the reporting script. Set OPENAI_API_KEY
to enable natural-language SQL generation. Passwords previously copied from the
repository should be rotated. Existing PostgreSQL data volumes keep their original
administrator password until it is changed in PostgreSQL.

Docker initializes roles on a fresh volume. For an existing project volume, run
the bootstrap explicitly after updating .env and restarting the service with the
new environment:

```bash
docker compose up -d db
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /opt/olist-db/bootstrap_roles.sql'
```

For a local PostgreSQL server, create a dedicated project database. Export the
two service password variables from your local configuration and run
`psql -U postgres -d YOUR_DATABASE -f db/bootstrap_roles.sql` as
the administrator. Bootstrap revokes default PUBLIC privileges within this
dedicated database, transfers the project tables to the writer, and marks
the warehouse as waiting. Run the pipeline once after bootstrap.

The assistant intentionally retains ordinary catalog visibility. Its database
grants cover the six marts and refresh status. dbt reapplies mart SELECT grants
on rebuild. See [local warehouse operations](docs/application_operations.md).

## Usage

### Option A: Containerized Execution via Docker Compose (Recommended)

This is the easiest way to launch the entire stack (PostgreSQL, Prefect ETL/dbt orchestrator, and Streamlit AI Assistant) without manual local database setups.

> [!IMPORTANT]
> **Data Mounting Dependency**
>
> Before running the containers, ensure you have downloaded the raw Kaggle dataset CSV files and placed them into the `data/raw/` folder on your host machine. The Docker Compose configuration mounts this folder as a volume (`./data:/app/data`) so the ETL process can access the sources.

1. **Build and start the database and web assistant**:
   ```bash
   docker compose up --build -d db assistant
   ```

2. **Trigger the Orchestrated Ingestion & dbt Marts Pipeline**:
   ```bash
   docker compose run --rm etl
   ```
   *Note: This service waits for the database container to be healthy, validates raw inputs, populates the transactional tables, and runs dbt transforms in one go.*

3. **Access the Frontend App**:
   Open [http://localhost:8501](http://localhost:8501) in your browser.

---

### Option B: Local Manual Execution

If you prefer to run the components directly on your host machine (with or without activating the virtual environment):

1. **Run the Ingestion & Transformation Flow**
   Run the Prefect flow to validate the CSVs, replace the source snapshot in one transaction, and build and test the dbt marts:
   ```bash
   uv run main_etl.py
   ```

2. **Run Standalone dbt Executions**
   For dbt development against a separate target database, use this command from the repository root. Run the Prefect flow to publish a successful refresh status:
   ```bash
   uv run --env-file .env dbt build --project-dir dbt --profiles-dir dbt
   ```

3. **Generate Static Analytical Insights**
   Generate static charts and summary tables from the PostgreSQL marts directly into the `outputs/` folder:
   ```bash
   uv run python analysis/scripts/run_analysis.py
   ```

4. **Launch the AI Assistant Streamlit Web App**
   Start the conversational user interface:
   ```bash
   uv run streamlit run app/main.py
   ```

---

## Testing

Run unit tests to verify transformations, validator parsing rules, schema profilers, and assistant mechanisms:
```bash
uv run pytest
```

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
