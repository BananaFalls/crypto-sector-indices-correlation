# Crypto Sector Indices Correlation Analysis

A comprehensive cryptocurrency analysis project that examines sector-based correlations and performance metrics across different crypto categories.

## Features

- **Portfolio Backtesting**: Historical performance analysis of crypto portfolios
- **Sector Correlation Analysis**: Calculate correlation matrices between different crypto sectors
- **Performance Visualization**: Generate charts and graphs for sector performance tracking
- **Data Processing**: Handle and analyze cryptocurrency price data and market cap information

## Files

- `crypto_sector_indices.py` - Main analysis script for sector indices calculation
- `crypto_portfolio_backtest.py` - Portfolio backtesting functionality
- `crypto_price_data.csv` - Historical cryptocurrency price data
- `crypto_sector_indices.csv` - Calculated sector indices data
- `crypto_sector_marketcap_data.xlsx` - Market capitalization data by sector
- `crypto_correlation_matrix.png` - Correlation matrix visualization
- `crypto_sector_correlation_matrix.png` - Sector-specific correlation matrix
- `crypto_sector_indices_performance.png` - Performance charts

## Setup

1. Clone the repository:
```bash
git clone https://github.com/BananaFalls/crypto-sector-indices-correlation.git
cd crypto-sector-indices-correlation
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Run the analysis:
```bash
python crypto_sector_indices.py
```

## Dependencies

See `requirements.txt` for full list of dependencies including:
- pandas
- numpy
- matplotlib
- ccxt
- beautifulsoup4
- aiohttp

## Output

The analysis generates various visualizations and CSV files containing:
- Correlation matrices between crypto sectors
- Performance metrics and indices
- Historical data analysis results