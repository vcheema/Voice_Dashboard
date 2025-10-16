# Voice Department Order Processing Dashboard

A comprehensive real-time dashboard system for monitoring Voice Department order processing, including SSTK and DA (Direct Address) operations.

## Features

### 📊 Dual-System Monitoring
- **SSTK Operations**: Track picked units, remaining cases, and order drops
- **DA Operations**: Monitor Direct Address picked and unpicked labels
- Separate completion bars and metrics for each system

### 📈 Real-Time Analytics
- **Detail Data Tab**: 
  - Completion bars for SSTK and DA
  - Side-by-side key metrics
  - Detailed data tables by section
  - Hour-by-hour breakdown
  - Interactive date buttons for SSTK Pick Dates and DA Unpicked Labels

- **Analytics Tab**:
  - Visual performance charts by section
  - Completion percentage tracking
  - Stacked bar charts showing picked vs remaining cases

### 🔄 Auto-Refresh
- Automatic data refresh every hour
- Database query execution with fallback support
- Data processing with pivots and analytics

## Files

### Main Scripts
- `run_voice_dashboard_tabs.py` - Main runner script that executes queries and launches dashboard
- `voice_sstk_dashboard_tabs.py` - Streamlit dashboard application

### SQL Queries
- `Voice picked_query.sql` - SSTK picked cases query
- `Voice_remaining_to_pick.sql` - SSTK remaining cases query
- `voice_order_drop.sql` - Order drop query
- `Voice DA picked_query.sql` - DA picked query
- `Voice_DA_remaining_to_pick.sql` - DA remaining query

## Requirements

- Python 3.x
- Streamlit
- pandas
- pyodbc
- plotly
- psutil

## Usage

Run the main dashboard system:
```bash
python run_voice_dashboard_tabs.py
```

The system will:
1. Execute SQL queries to fetch fresh data
2. Process data with pivots and analytics
3. Launch the tabbed dashboard at http://localhost:8502
4. Auto-refresh data every hour

## Dashboard Features

- **Voice Department Header**: Clean interface with last updated timestamp
- **SSTK Completion Bar**: Color-coded progress (Green ≥80%, Orange 50-79%, Red <50%)
- **DA Completion Bar**: Purple-themed progress tracking
- **Split Metrics**: Separate SSTK and DA key metrics
- **Interactive Tables**: Clickable date buttons for detailed data views
- **Hour Filtering**: Only shows current and past hours (hides future hours with zero data)

## Database Connection

Connects to Informix database with the following configuration:
- Host: dsinfmxro.s07101.ca.wal-mart.com
- Database: dc_sys_common
- Optimized with dirty read isolation for performance

## Author

Created for Walmart Voice Department Operations

