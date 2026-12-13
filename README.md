# Cereal Forecast — Casablanca-Settat

A batch data pipeline that collects weekly rainfall, temperature and vegetation (NDVI) data for the Casablanca-Settat region of Morocco, and forecasts rain-fed cereal production before the harvest.

## Problem

In Morocco, most cereals are rain-fed, so a dry winter means a smaller harvest and more imports. The earlier the State knows how big the harvest will be, the better it can plan imports, stocks and budget. This project gives a regional analyst an early production forecast, with its margin of error, and the rainfall and vegetation signals that explain it.

## Data sources

| Data | Source | Format |
|---|---|---|
| Rainfall | CHIRPS v3 (Climate Hazards Center) | Raster, daily |
| Temperature (and rainfall cross-check) | NASA POWER API | JSON / CSV, daily |
| Vegetation (NDVI) | MODIS MOD13Q1 via NASA AppEEARS | Raster, every 16 days |
| Cereal area, production and yield | HCP statistical yearbooks | PDF, yearly |
| Province boundaries | To be chosen (geoBoundaries or GADM) | GeoJSON / Shapefile |

All sources are free and public.

## Project status

- [x] Step 1: Requirements (business, stakeholder, system)
- [x] Step 2: Upstream data sources
- [ ] Step 3: Tool choices
- [ ] Step 4: Architecture
- [ ] Step 5: Ingestion
- [ ] Step 6: Storage and data model
- [ ] Step 7: Transformation (rainfall anomalies, NDVI anomalies)
- [ ] Step 8: Production forecast (regression with uncertainty)
- [ ] Step 9: Orchestration (weekly runs)
- [ ] Step 10: Dashboard

## Documentation

Design documents (in French):

- [Step 1: Requirements](docs/01_besoins_parties_prenantes.md)
- [Step 2: Upstream sources](docs/02_sources_amont.md)

## Project structure

```
├── data/
│   ├── raw/          # downloaded data, not versioned
│   └── processed/    # cleaned data, not versioned
├── docs/             # design documents
├── notebooks/        # exploration
├── src/
│   ├── ingestion/
│   └── transformation/
├── tests/
└── requirements.txt
```
